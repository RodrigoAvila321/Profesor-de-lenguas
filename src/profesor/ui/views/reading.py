from __future__ import annotations

import flet as ft

from ... import content
from ... import levels as lv
from ...config import TOPICS
from ...services import news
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
            w.header("Reading", f"Business and industry news from official sources, adapted to your level. Current level: {self.level}.", f"Noticias de negocios e industria de fuentes oficiales, adaptadas a tu nivel. Nivel actual: {self.level}.", "reading"),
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
        if lv.level_index(self.level) <= 2 and self.app.news_cache:
            rows.append(
                w.bilingual(
                    "Original articles may be above your current level. Open an article and select \"Adapt to my level\" for an accessible version that keeps the key business terms.",
                    "Los artículos originales pueden superar tu nivel actual. Abre un artículo y selecciona \"Adapt to my level\" para obtener una versión accesible que conserva los términos de negocios clave.",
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
    def _open_library(self, t: dict) -> None:
        self.article = {
            "title": t["title"],
            "source": "Profesor Library",
            "published": "",
            "link": "",
            "paragraphs": t["paragraphs"],
            "original": t["paragraphs"],
            "translations": t["translation_es"],
            "level": t["level"],
            "glossary": t["glossary"],
            "questions": t["questions"],
            "rated": False,
            "adapted": False,
            "show_es": False,
            "builtin": True,
        }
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
        text = " ".join(loaded.paragraphs)
        self.article = {
            "title": loaded.title,
            "source": loaded.source,
            "published": loaded.published,
            "link": loaded.link,
            "paragraphs": loaded.paragraphs,
            "original": loaded.paragraphs,
            "translations": None,
            "level": lv.estimate_text_level(text),
            "glossary": None,
            "questions": None,
            "summary": None,
            "rated": False,
            "adapted": False,
            "show_es": False,
            "builtin": False,
        }
        self.refresh()
        await self.app.scroll_top()

    def _back(self, _=None) -> None:
        self.article = None
        self.refresh()

    # ---------------------------------------------------------------- article
    def _render_article(self) -> None:
        a = self.article
        self.tools_area = ft.Container(visible=False)
        self.trans_area = ft.Container(visible=False)
        self.rating_area = ft.Container(content=self._rating_card())
        meta =[ft.Text(a["source"] + (f" · {a['published']}" if a["published"] else ""), size=13, color=ft.Colors.ON_SURFACE_VARIANT), w.level_chip(a["level"], small=True)]
        if a["adapted"]:
            meta.append(w.tag(f"Adapted to {self.level}", th.SKILL_COLORS["listening"]))
        toolbar = [
            ft.Switch(label="Spanish translation", value=a["show_es"], on_change=self._toggle_translation),
            ft.TextButton("Listen", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, " ".join(a["paragraphs"]))),
        ]
        if not a["builtin"]:
            if a["adapted"]:
                toolbar.append(ft.TextButton("Show original", icon=ft.Icons.UNDO_ROUNDED, on_click=self._show_original))
            else:
                toolbar.append(ft.TextButton("Adapt to my level", icon=ft.Icons.AUTO_FIX_HIGH_ROUNDED, on_click=self._adapt))
            if a["link"]:
                toolbar.append(ft.TextButton("Open original", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url=a["link"]))

        paragraphs: list[ft.Control] = []
        for i, p in enumerate(a["paragraphs"]):
            block = [ft.Text(p, size=17, selectable=True)]
            if a["show_es"] and a["translations"] and i < len(a["translations"]) and a["translations"][i]:
                block.append(
                    ft.Container(
                        ft.Text(a["translations"][i], italic=True, size=15, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True),
                        padding=ft.Padding.only(left=10),
                        border=ft.Border.only(left=ft.BorderSide(3, ft.Colors.PRIMARY)),
                    )
                )
            paragraphs.append(ft.Column(block, spacing=6))

        controls: list[ft.Control] = [
            ft.Row([ft.TextButton("All texts", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=self._back)]),
            ft.Text(a["title"], size=24, weight=ft.FontWeight.BOLD, selectable=True),
            ft.Row(meta, wrap=True, spacing=8),
            ft.Row(toolbar, wrap=True, spacing=4),
            self.trans_area,
            w.card(ft.Column(paragraphs, spacing=14), padding=20),
            self._study_tools(),
            self.tools_area,
            self.rating_area,
        ]
        self.set(controls)

    def _study_tools(self) -> ft.Control:
        a = self.article
        parts: list[ft.Control] = [w.section_title("Study tools", ft.Icons.SCHOOL_ROUNDED)]
        if a.get("summary"):
            parts.append(w.bilingual(a["summary"]["en"], a["summary"]["es"]))
        if a["glossary"]:
            parts.append(ft.Text("Key vocabulary", weight=ft.FontWeight.W_600))
            for g in a["glossary"]:
                parts.append(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(g["word"], weight=ft.FontWeight.BOLD, color=w.SKILL_COLORS["reading"]),
                                    w.bilingual(g.get("definition", ""), g.get("translation_es", ""), size=14),
                                    ft.Text(f"e.g. {g['example']}", italic=True, size=13) if g.get("example") else ft.Container(),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.IconButton(ft.Icons.BOOKMARK_ADD_ROUNDED, tooltip="Save to my words", on_click=lambda _, g=g: self._save_word(g)),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
        if a["questions"]:
            parts.append(ft.Text("Comprehension questions", weight=ft.FontWeight.W_600))
            parts.append(w.Quiz(a["questions"], on_done=self._quiz_done))
        if not a["glossary"] and not a["questions"]:
            if self.tutor.available:
                parts.append(w.bilingual("Get a summary, key vocabulary and comprehension questions for this article.", "Obtén un resumen, vocabulario clave y preguntas de comprensión para este artículo.", size=14))
                parts.append(ft.FilledTonalButton("Create study tools (AI)", icon=ft.Icons.AUTO_AWESOME_ROUNDED, on_click=self._make_tools))
            else:
                parts.append(self.need_ai_notice())
        return w.card(ft.Column(parts, spacing=10))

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
            if not self.tutor.available:
                a["show_es"] = False
                self.trans_area.content = self.need_ai_notice()
                self.trans_area.visible = True
                e.control.value = False
                self.update()
                return

            async def go():
                return await self.run_blocking(self.tutor.translate, a["paragraphs"])

            result = await self.guarded(self.trans_area, "Translating...", go)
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
            self.trans_area.content = self.need_ai_notice()
            self.trans_area.visible = True
            self.update()
            return

        async def go():
            return await self.run_blocking(self.tutor.adapt_text, self.level, a["title"], "\n\n".join(a["original"]))

        result = await self.guarded(self.trans_area, f"Rewriting the article for level {self.level}...", go)
        if result and result.get("paragraphs"):
            a["paragraphs"] = result["paragraphs"]
            a["adapted"] = True
            a["translations"] = None
            a["show_es"] = False
            a["level"] = self.level
            a["glossary"] = a["questions"] = a["summary"] = None
            self.refresh()

    def _show_original(self, _=None) -> None:
        a = self.article
        a["paragraphs"] = a["original"]
        a["adapted"] = False
        a["translations"] = None
        a["show_es"] = False
        a["level"] = lv.estimate_text_level(" ".join(a["original"]))
        a["glossary"] = a["questions"] = a["summary"] = None
        self.refresh()

    async def _make_tools(self, _=None) -> None:
        a = self.article

        async def go():
            return await self.run_blocking(self.tutor.reading_support, self.level, a["title"], "\n\n".join(a["paragraphs"]))

        result = await self.guarded(self.tools_area, "Preparing vocabulary and questions...", go)
        if result:
            a["glossary"] = result.get("glossary", [])
            a["questions"] = result.get("questions", [])
            a["summary"] = {"en": result.get("summary", ""), "es": result.get("summary_es", "")}
            if not a["adapted"] and result.get("estimated_level") in lv.LEVELS:
                a["level"] = result["estimated_level"]
            self.refresh()

    def _save_word(self, g: dict) -> None:
        added = self.db.add_word(g["word"], g.get("translation_es", ""), g.get("definition", ""), g.get("example", ""), self.article["title"])
        self.toast(f"Saved '{g['word']}' to your words." if added else f"'{g['word']}' is already in your words.")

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
