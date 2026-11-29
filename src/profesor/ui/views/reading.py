from __future__ import annotations

import flet as ft

from ... import content
from ... import levels as lv
from ...config import TOPICS
from ...services import free_tools, news
from .. import theme as th
from .. import widgets as w
from .base import BaseView


class ReadingView(BaseView):
    skill = "reading"

    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.mode = "news"
            self.article: dict | None = None
            self.list_area = ft.Container()
            self.loading_news = False
            self.news_errors: list[str] = []
        super().prepare(**kwargs)

    async def on_show(self) -> None:
        if self.mode == "news" and not self.app.news_cache and not self.loading_news and self.article is None:
            await self._load_news()

    # ---------------------------------------------------------------- list
    def render(self) -> None:
        if self.article is not None:
            self._render_article()
            return
        selector = ft.SegmentedButton(
            selected=[self.mode],
            segments=[
                ft.Segment(value="news", label=ft.Text("Business news"), icon=ft.Icon(ft.Icons.NEWSPAPER_ROUNDED)),
                ft.Segment(value="library", label=ft.Text("Library"), icon=ft.Icon(ft.Icons.LOCAL_LIBRARY_OUTLINED)),
            ],
            on_change=self._on_mode,
            show_selected_icon=False,
        )
        controls: list[ft.Control] = [
            w.header("Reading", f"Business and industry news from official sources, free to read with translation and key vocabulary. Current level: {self.level}.", f"Noticias de negocios e industria de fuentes oficiales, gratuitas, con traducción y vocabulario clave. Nivel actual: {self.level}.", "reading"),
            selector,
            self.list_area,
        ]
        self.set(controls)
        self._fill_list()

    def _on_mode(self, e) -> None:
        self.mode = next(iter(e.control.selected), "news")
        self._fill_list()
        self.update()
        if self.mode == "news" and not self.app.news_cache:
            self.page.run_task(self._load_news)

    def _fill_list(self) -> None:
        if self.mode == "library":
            items = []
            for t in content.library(self.level):
                items.append(
                    w.card(
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.ARTICLE_OUTLINED, color=w.SKILL_COLORS["reading"]),
                                ft.Column(
                                    [
                                        ft.Text(t["title"], weight=ft.FontWeight.W_600),
                                        ft.Row([w.tag(TOPICS.get(t.get("topic", ""), ("Business",))[0], w.SKILL_COLORS["reading"]), ft.Text(f"{len(' '.join(t['paragraphs']).split())} words", size=12, color=w.MUTED)], spacing=8),
                                    ],
                                    expand=True,
                                    spacing=4,
                                ),
                                w.level_chip(t["level"], small=True),
                            ],
                            spacing=12,
                        ),
                        on_click=lambda _, t=t: self._open_library(t),
                    )
                )
            self.list_area.content = ft.Column(
                [w.bilingual("Business texts written for each level, with translation, glossary and questions. Available offline.", "Textos de negocios escritos para cada nivel, con traducción, glosario y preguntas. Disponibles sin conexión.", size=13, color=w.MUTED), *items],
                spacing=8,
            )
            return

        head = ft.Row(
            [
                ft.Text("Latest business and industry headlines", weight=ft.FontWeight.W_600, expand=True),
                ft.IconButton(ft.Icons.REFRESH_ROUNDED, tooltip="Reload", on_click=lambda _: self.page.run_task(self._load_news)),
            ]
        )
        if self.loading_news:
            self.list_area.content = ft.Column([head, w.loading("Downloading the latest news...")])
            return
        rows: list[ft.Control] = [head]
        if self.news_errors:
            rows.append(w.notice(f"Some sources could not be reached: {', '.join(self.news_errors)}.", f"No se pudo acceder a algunas fuentes: {', '.join(self.news_errors)}.", "warn"))
        if not self.app.news_cache:
            rows.append(
                w.notice(
                    "No news could be loaded. Check your internet connection or use the Library.",
                    "No se cargaron noticias. Revisa tu conexión a internet o usa la biblioteca por niveles.",
                    "info",
                )
            )
        if self.app.news_cache:
            rows.append(
                w.bilingual(
                    "Each article shows its estimated level. Translation, key vocabulary and the exercise are free; adapting an article to your level is an optional AI feature.",
                    "Cada artículo muestra su nivel estimado. La traducción, el vocabulario clave y el ejercicio son gratuitos; adaptar un artículo a tu nivel es una función opcional con IA.",
                    size=13,
                    italic=True,
                )
            )
        seen = self.db.seen_titles("reading")
        for item in self.app.news_cache[:40]:
            rows.append(
                w.card(
                    ft.Column(
                        [
                            ft.Text(item.title, weight=ft.FontWeight.W_600, size=15),
                            ft.Text(item.summary[:180] + ("..." if len(item.summary) > 180 else ""), size=13, color=ft.Colors.ON_SURFACE_VARIANT) if item.summary else ft.Container(),
                            ft.Row(
                                [
                                    ft.Text(f"{item.source}{' · ' + item.published if item.published else ''}".upper(), size=11, weight=ft.FontWeight.W_600, color=w.SKILL_COLORS["reading"], expand=True),
                                    ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=16, color=th.SUCCESS) if item.title in seen else ft.Container(),
                                ]
                            ),
                        ],
                        spacing=4,
                    ),
                    padding=14,
                    on_click=lambda _, it=item: self.page.run_task(self._open_news, it),
                )
            )
        self.list_area.content = ft.Column(rows, spacing=8)

    async def _load_news(self) -> None:
        self.loading_news = True
        self._fill_list()
        self.update()
        try:
            items, errors = await self.run_blocking(news.fetch_headlines, self.settings.enabled_sources or None)
            self.app.news_cache = items
            self.news_errors = errors
        except Exception:  # noqa: BLE001
            self.news_errors = ["all sources"]
        self.loading_news = False
        if self.article is None:
            self._fill_list()
            self.update()

    # ---------------------------------------------------------------- open
    def _new_article(self, **fields) -> dict:
        a = {
            "title": "", "source": "", "published": "", "link": "",
            "paragraphs": [], "original": [], "translations": None, "level": "B1",
            "glossary": None, "questions": None, "builtin": False,
            "key_words": [], "exercise": [], "glossary_loading": False,
            "lookup": None, "ai": None, "rated": False, "adapted": False, "show_es": False,
        }
        a.update(fields)
        return a

    def _prepare_free_tools(self, a: dict) -> None:
        """Pick key words and build the gap-fill exercise from the text (offline, instant)."""
        if a["builtin"]:
            return
        a["key_words"] = free_tools.extract_glossary_words(a["paragraphs"], self.level, limit=8)
        a["exercise"] = free_tools.make_gap_fill(a["paragraphs"], a["key_words"], n=5)
        a["glossary"] = [{"word": k} for k in a["key_words"]]

    def _open_library(self, t: dict) -> None:
        self.article = self._new_article(
            title=t["title"], source="Profesor Library", paragraphs=t["paragraphs"], original=t["paragraphs"],
            translations=t["translation_es"], level=t["level"], glossary=t["glossary"], questions=t["questions"], builtin=True,
        )
        self.refresh()
        self.page.run_task(self.app.scroll_top)

    async def _open_news(self, item: news.NewsItem) -> None:
        self.list_area.content = w.loading(f"Opening: {item.title}")
        self.update()
        try:
            loaded = await self.run_blocking(news.load_article, item)
        except news.NewsError as e:
            self._fill_list()
            self.update()
            self.toast(str(e), error=True)
            return
        a = self._new_article(
            title=loaded.title, source=loaded.source, published=loaded.published, link=loaded.link,
            paragraphs=loaded.paragraphs, original=loaded.paragraphs, level=lv.estimate_text_level(" ".join(loaded.paragraphs)),
        )
        self._prepare_free_tools(a)
        self.article = a
        self.refresh()
        await self.app.scroll_top()
        await self._load_glossary(a)

    def _back(self, _=None) -> None:
        self.article = None
        self.refresh()

    # ---------------------------------------------------------------- article
    def _render_article(self) -> None:
        a = self.article
        self.trans_area = ft.Container(visible=False)
        self.lookup_area = ft.Container(content=self._lookup_result())
        self.glossary_area = ft.Container(content=self._glossary_card())
        self.ai_area = ft.Container(visible=False)
        self.rating_area = ft.Container(content=self._rating_card())
        meta = [ft.Text(a["source"] + (f" · {a['published']}" if a["published"] else ""), size=13, color=w.MUTED), w.level_chip(a["level"], small=True)]
        if a["adapted"]:
            meta.append(w.tag(f"Adapted to {self.level} (AI)", th.SKILL_COLORS["listening"]))
        toolbar = [
            ft.Switch(label="Spanish translation", value=a["show_es"], on_change=self._toggle_translation),
            ft.TextButton("Listen", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, " ".join(a["paragraphs"]))),
        ]
        if a["adapted"]:
            toolbar.append(ft.TextButton("Show original", icon=ft.Icons.UNDO_ROUNDED, on_click=self._show_original))
        if a["link"]:
            toolbar.append(ft.TextButton("Open original", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url=a["link"]))

        paragraphs: list[ft.Control] = []
        for i, p in enumerate(a["paragraphs"]):
            block = [ft.Text(p, size=17, selectable=True)]
            if a["show_es"] and a["translations"] and i < len(a["translations"]) and a["translations"][i]:
                block.append(
                    ft.Container(
                        ft.Text(a["translations"][i], italic=True, size=15, color=w.MUTED, selectable=True),
                        padding=ft.Padding.only(left=10),
                        border=ft.Border.only(left=ft.BorderSide(3, th.ACCENT)),
                    )
                )
            paragraphs.append(ft.Column(block, spacing=6))

        controls: list[ft.Control] = [
            ft.Row([ft.TextButton("All texts", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=self._back)]),
            ft.Text(a["title"], size=24, weight=ft.FontWeight.W_700, selectable=True),
            ft.Row(meta, wrap=True, spacing=8),
            ft.Row(toolbar, wrap=True, spacing=4),
            self.trans_area,
            w.card(ft.Column(paragraphs, spacing=14), padding=20),
            self.glossary_area,
            self._exercise_card(),
        ]
        if self.settings.has_ai or a.get("ai"):
            controls.append(self._ai_card())
        controls.append(self.rating_area)
        self.set(controls)

    # -- free vocabulary -------------------------------------------------------
    def _glossary_card(self) -> ft.Control:
        a = self.article
        parts: list[ft.Control] = [
            ft.Row([w.section_title("Key vocabulary", ft.Icons.TRANSLATE_ROUNDED), ft.Container(expand=True), w.tag("Free", th.SUCCESS)]),
        ]
        if not a["builtin"]:
            parts.append(ft.Text("Words in this article that are less common at your level. Definitions: Free Dictionary · translations: MyMemory.", size=12, color=w.MUTED))
        if a["glossary_loading"]:
            parts.append(w.loading("Looking up definitions..."))
        for g in a["glossary"] or []:
            head = [ft.Text(g["word"], weight=ft.FontWeight.W_700, color=w.SKILL_COLORS["reading"])]
            if g.get("phonetic"):
                head.append(ft.Text(g["phonetic"], size=12, color=w.MUTED))
            if g.get("part_of_speech"):
                head.append(w.tag(g["part_of_speech"], th.NAVY))
            body: list[ft.Control] = [ft.Row(head, spacing=8, wrap=True)]
            if g.get("definition"):
                body.append(w.bilingual(g["definition"], g.get("translation_es", ""), size=14))
            elif g.get("translation_es"):
                body.append(ft.Text(g["translation_es"], size=14, italic=True, color=w.MUTED))
            elif not a["glossary_loading"] and g.get("missing"):
                body.append(ft.Text("No definition found.", size=13, color=w.MUTED))
            if g.get("example"):
                body.append(ft.Text(f"e.g. {g['example']}", italic=True, size=13))
            parts.append(
                ft.Row(
                    [
                        ft.Column(body, spacing=2, expand=True),
                        ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, tooltip="Listen", on_click=lambda _, t=g["word"]: self.page.run_task(self.play_text, t, True)),
                        ft.IconButton(ft.Icons.BOOKMARK_ADD_OUTLINED, tooltip="Save to vocabulary", on_click=lambda _, g=g: self._save_word(g)),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                )
            )
        if not a["builtin"] and not a["glossary"]:
            parts.append(ft.Text("No uncommon words detected for your level.", size=13, color=w.MUTED))
        self.lookup_field = ft.TextField(label="Look up any word", dense=True, expand=True, on_submit=lambda _: self.page.run_task(self._lookup))
        parts += [
            ft.Divider(),
            ft.Row([self.lookup_field, ft.FilledTonalButton("Look up", icon=ft.Icons.SEARCH_ROUNDED, on_click=lambda _: self.page.run_task(self._lookup))], spacing=8),
            self.lookup_area,
        ]
        return w.card(ft.Column(parts, spacing=10))

    def _lookup_result(self) -> ft.Control:
        r = (self.article or {}).get("lookup")
        if not r:
            return ft.Container()
        if r.get("error"):
            return w.notice(r["error"], kind="warn")
        body: list[ft.Control] = [ft.Row([ft.Text(r["word"], weight=ft.FontWeight.W_700, size=16), ft.Text(r.get("phonetic", ""), size=12, color=w.MUTED)], spacing=8)]
        if r.get("definition"):
            body.append(w.bilingual(r["definition"], r.get("translation_es", ""), size=14))
        elif r.get("translation_es"):
            body.append(ft.Text(r["translation_es"], italic=True))
        else:
            body.append(ft.Text("No definition found.", color=w.MUTED))
        if r.get("example"):
            body.append(ft.Text(f"e.g. {r['example']}", italic=True, size=13))
        return ft.Container(
            ft.Row([ft.Column(body, spacing=2, expand=True), ft.IconButton(ft.Icons.BOOKMARK_ADD_OUTLINED, tooltip="Save to vocabulary", on_click=lambda _: self._save_word(r))], vertical_alignment=ft.CrossAxisAlignment.START),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border_radius=8,
            padding=12,
        )

    async def _load_glossary(self, a: dict) -> None:
        """Fill definitions/translations for the article's key words (free services, cached)."""
        if a["builtin"] or not a["glossary"]:
            return
        a["glossary_loading"] = True
        self._refresh_glossary(a)
        email = self.settings.mymemory_email
        translation_error = None
        for g in a["glossary"]:
            try:
                d = await self.run_blocking(free_tools.define_word, g["word"])
            except free_tools.FreeToolsError:
                d = None
            if d:
                g.update({k: d.get(k, "") for k in ("phonetic", "part_of_speech", "definition", "example")})
            else:
                g["missing"] = True
            if translation_error is None:
                try:
                    g["translation_es"] = await self.run_blocking(free_tools.translate_text, g["word"], email)
                except free_tools.FreeToolsError as e:
                    translation_error = str(e)
        a["glossary_loading"] = False
        self._refresh_glossary(a)
        if translation_error:
            self.toast(translation_error, error=True)

    def _refresh_glossary(self, a: dict) -> None:
        if self.article is a and hasattr(self, "glossary_area"):
            self.glossary_area.content = self._glossary_card()
            self.update()

    async def _lookup(self) -> None:
        a = self.article
        word = (self.lookup_field.value or "").strip().split(" ")[0].strip(".,;:!?\"'()")
        if not word:
            return
        self.lookup_area.content = w.loading(f"Looking up “{word}”...")
        self.update()
        result: dict = {"word": word}
        try:
            d = await self.run_blocking(free_tools.define_word, word)
            if d:
                result.update(d)
                result["word"] = word
        except free_tools.FreeToolsError as e:
            result["error"] = str(e)
        if not result.get("error"):
            try:
                result["translation_es"] = await self.run_blocking(free_tools.translate_text, word, self.settings.mymemory_email)
            except free_tools.FreeToolsError as e:
                if not result.get("definition"):
                    result["error"] = str(e)
        a["lookup"] = result
        self.lookup_area.content = self._lookup_result()
        self.update()

    def _exercise_card(self) -> ft.Control:
        a = self.article
        if a["builtin"]:
            if not a["questions"]:
                return ft.Container()
            return w.card(ft.Column([ft.Row([w.section_title("Comprehension questions", ft.Icons.QUIZ_OUTLINED), ft.Container(expand=True), w.tag("Free", th.SUCCESS)]), w.Quiz(a["questions"], on_done=self._quiz_done)], spacing=10))
        if not a["exercise"]:
            return ft.Container()
        return w.card(
            ft.Column(
                [
                    ft.Row([w.section_title("Vocabulary in context", ft.Icons.QUIZ_OUTLINED), ft.Container(expand=True), w.tag("Free", th.SUCCESS)]),
                    w.bilingual("Choose the word that completes each sentence from the article.", "Elige la palabra que completa cada oración del artículo.", size=13, color=w.MUTED),
                    w.Quiz(a["exercise"], on_done=self._quiz_done),
                ],
                spacing=10,
            )
        )

    # -- optional AI -----------------------------------------------------------
    def _ai_card(self) -> ft.Control:
        a = self.article
        parts: list[ft.Control] = [
            ft.Row([w.section_title("Advanced analysis", ft.Icons.AUTO_AWESOME_OUTLINED), ft.Container(expand=True), w.tag("Optional · uses Anthropic tokens", th.WARNING)], wrap=True),
            w.bilingual(
                "For a greater challenge. These options use tokens from your Anthropic account and only run when you press a button.",
                "Para un mayor desafío. Estas opciones usan tokens de tu cuenta de Anthropic y solo se ejecutan cuando presionas un botón.",
                size=13,
                color=w.MUTED,
            ),
        ]
        buttons = []
        if not a["builtin"] and not a["adapted"]:
            buttons.append(ft.OutlinedButton("Adapt to my level", icon=ft.Icons.AUTO_FIX_HIGH_OUTLINED, on_click=self._adapt))
        if not a.get("ai"):
            buttons.append(ft.OutlinedButton("Executive summary & advanced questions", icon=ft.Icons.INSIGHTS_OUTLINED, on_click=self._ai_analysis))
        if buttons:
            parts.append(ft.Row(buttons, wrap=True, spacing=8, run_spacing=8))
        ai = a.get("ai")
        if ai:
            parts.append(ft.Text("Executive summary", weight=ft.FontWeight.W_600))
            parts.append(w.bilingual(ai.get("summary", ""), ai.get("summary_es", ""), size=14))
            if ai.get("glossary"):
                parts.append(ft.Text("Advanced vocabulary", weight=ft.FontWeight.W_600))
                for g in ai["glossary"]:
                    parts.append(
                        ft.Row(
                            [
                                ft.Column([ft.Text(g["word"], weight=ft.FontWeight.W_700, color=w.SKILL_COLORS["reading"]), w.bilingual(g.get("definition", ""), g.get("translation_es", ""), size=14)], spacing=2, expand=True),
                                ft.IconButton(ft.Icons.BOOKMARK_ADD_OUTLINED, tooltip="Save to vocabulary", on_click=lambda _, g=g: self._save_word(g)),
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.START,
                        )
                    )
            if ai.get("questions"):
                parts.append(ft.Text("Advanced questions", weight=ft.FontWeight.W_600))
                parts.append(w.Quiz(ai["questions"], on_done=self._quiz_done))
        parts.append(self.ai_area)
        return w.card(ft.Column(parts, spacing=10), color=ft.Colors.SURFACE_CONTAINER_LOWEST)

    def _rating_card(self) -> ft.Control:
        a = self.article
        if a["rated"]:
            return w.notice("Thank you. Your rating calibrates the difficulty of future texts.", "Gracias. Tu evaluación calibra la dificultad de los próximos textos.", "ok")
        opts = [("easy", "Easy", ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED, th.SUCCESS), ("ok", "Appropriate", ft.Icons.DRAG_HANDLE_ROUNDED, th.ACCENT), ("hard", "Challenging", ft.Icons.KEYBOARD_ARROW_UP_ROUNDED, th.DANGER)]
        return w.card(
            ft.Column(
                [
                    w.bilingual("How would you rate the difficulty of this text?", "¿Cómo evaluarías la dificultad de este texto?", size=16, weight=ft.FontWeight.W_500),
                    ft.Row(
                        [ft.OutlinedButton(label, icon=ft.Icon(icon, color=color), on_click=lambda _, k=k: self._rate(k)) for k, label, icon, color in opts],
                        wrap=True,
                    ),
                ],
                spacing=8,
            )
        )

    # ---------------------------------------------------------------- actions
    async def _toggle_translation(self, e) -> None:
        a = self.article
        a["show_es"] = bool(e.control.value)
        if a["show_es"] and not a["translations"]:
            async def go():
                return await self.run_blocking(free_tools.translate_paragraphs, a["paragraphs"], self.settings.mymemory_email)

            result = await self.guarded(self.trans_area, "Translating with MyMemory (free)...", go)
            if not result:
                a["show_es"] = False
                e.control.value = False
                self.update()
                return
            a["translations"] = result
        self.refresh()

    async def _adapt(self, _=None) -> None:
        a = self.article
        if not self.tutor.available:
            self.ai_area.content = self.need_ai_notice()
            self.ai_area.visible = True
            self.update()
            return

        async def go():
            return await self.run_blocking(self.tutor.adapt_text, self.level, a["title"], "\n\n".join(a["original"]))

        result = await self.guarded(self.ai_area, f"Rewriting the article for level {self.level}...", go)
        if result and result.get("paragraphs"):
            a.update(paragraphs=result["paragraphs"], adapted=True, translations=None, show_es=False, level=self.level, lookup=None)
            self._prepare_free_tools(a)
            self.refresh()
            await self._load_glossary(a)

    async def _show_original(self, _=None) -> None:
        a = self.article
        a.update(paragraphs=a["original"], adapted=False, translations=None, show_es=False, lookup=None, level=lv.estimate_text_level(" ".join(a["original"])))
        self._prepare_free_tools(a)
        self.refresh()
        await self._load_glossary(a)

    async def _ai_analysis(self, _=None) -> None:
        a = self.article

        async def go():
            return await self.run_blocking(self.tutor.reading_support, self.level, a["title"], "\n\n".join(a["paragraphs"]))

        result = await self.guarded(self.ai_area, "Preparing the executive summary and advanced questions...", go)
        if result:
            a["ai"] = result
            self.refresh()

    def _save_word(self, g: dict) -> None:
        added = self.db.add_word(g["word"], g.get("translation_es", ""), g.get("definition", ""), g.get("example", ""), self.article["title"])
        self.toast(f"Saved '{g['word']}' to your vocabulary." if added else f"'{g['word']}' is already in your vocabulary.")

    def _rate(self, rating: str) -> None:
        a = self.article
        a["rated"] = True
        delta = lv.FEEDBACK_POINTS[rating]
        # Reading a text above your level that felt fine is worth more.
        if rating != "hard" and lv.level_index(a["level"]) > lv.level_index(self.level):
            delta += 5
        self.record("article" if not a["builtin"] else "library", a["title"], delta, {"rating": rating, "text_level": a["level"], "adapted": a["adapted"]})
        self.rating_area.content = self._rating_card()
        self.update()

    def _quiz_done(self, correct: int, total: int) -> None:
        self.record("quiz", f"Quiz: {self.article['title']}", lv.points_for_quiz(correct, total), {"correct": correct, "total": total})
