from __future__ import annotations

import flet as ft

from ... import content
from ... import levels as lv
from ...services import free_tools
from ...services import letters as letters_svc
from .. import theme as th
from .. import widgets as w
from .base import BaseView

ERROR_COLORS = {
    "grammar": th.DANGER,
    "spelling": "#9F1239",
    "vocabulary": "#1E4E8C",
    "punctuation": "#475569",
    "word_order": th.WARNING,
    "style": "#0F766E",
    "tone": th.NAVY,
}


class WritingView(BaseView):
    skill = "writing"

    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.prompts = content.writing_prompts(self.level)
            self.task_idx = 0
            self.draft = ""
            self.feedback: dict | None = None
            # Professional letter examples (free library from GitHub, bundled fallback)
            self.letters: list[dict] = letters_svc.bundled_letters()
            self.letters_source = "bundled"
            self.letters_synced = False
            self.letter_seen: set[str] = set()
            self.letter_category: str | None = None  # None = follow the selected task
            self.letter: dict | None = None
            self.letter_related = False
            self.letter_show_es = False
            self.letter_translations: dict[str, list[str]] = {}
            self._next_letter()
        super().prepare(**kwargs)

    async def on_show(self) -> None:
        if self.letters_synced:
            return
        self.letters_synced = True
        try:
            letters, source = await self.run_blocking(letters_svc.load_letters)
        except Exception:  # noqa: BLE001 - keep the bundled library
            return
        if letters:
            self.letters, self.letters_source = letters, source
            self._refresh_example()

    def _task(self) -> dict:
        if self.task_idx >= len(self.prompts):
            return {"task": "Free writing: write about any topic you like.", "es": "Escritura libre: escribe sobre el tema que quieras.", "min_words": 50}
        return self.prompts[self.task_idx]

    def render(self) -> None:
        task = self._task()
        options = [ft.DropdownOption(key=str(i), text=p["task"][:70] + ("..." if len(p["task"]) > 70 else "")) for i, p in enumerate(self.prompts)]
        options.append(ft.DropdownOption(key=str(len(self.prompts)), text="Free writing (any topic)"))
        self.counter = ft.Text(self._count_text(self.draft), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.editor = ft.TextField(
            value=self.draft,
            multiline=True,
            min_lines=10,
            max_lines=24,
            hint_text="Start writing here...",
            border_radius=12,
            on_change=self._on_type,
            text_size=16,
        )
        self.status_area = ft.Container(visible=False)
        controls: list[ft.Control] = [
            w.header("Writing", f"Draft professional documents and receive detailed feedback on accuracy, tone and vocabulary. Current level: {self.level}.", f"Redacta documentos profesionales y recibe retroalimentación detallada sobre precisión, tono y vocabulario. Nivel actual: {self.level}.", "writing"),
            w.card(
                ft.Column(
                    [
                        ft.Dropdown(label="Choose a task", value=str(self.task_idx), options=options, on_select=self._on_task),
                        w.bilingual(task["task"], task.get("es"), size=16, weight=ft.FontWeight.W_500),
                        ft.Text(f"Aim for at least {task['min_words']} words.", size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                        self.editor,
                        ft.Row(
                            [
                                self.counter,
                                ft.Container(expand=True),
                                ft.IconButton(ft.Icons.DELETE_SWEEP_ROUNDED, tooltip="Clear", on_click=self._clear),
                                ft.FilledButton("Submit for review", icon=ft.Icons.SPELLCHECK_ROUNDED, on_click=self._check, disabled=not self.tutor.available),
                            ],
                        ),
                    ],
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=20,
            ),
        ]
        if not self.tutor.available:
            controls.append(self.need_ai_notice())
        controls.append(self.status_area)
        if self.feedback:
            controls.extend(self._feedback_cards(self.feedback))
        self.example_area = ft.Container(content=self._example_card())
        controls.append(self.example_area)
        self.set(controls)

    @staticmethod
    def _count_text(text: str) -> str:
        return f"{len(text.split())} words"

    def _on_type(self, e) -> None:
        self.draft = e.control.value or ""
        self.counter.value = self._count_text(self.draft)
        self.counter.update()

    def _on_task(self, e) -> None:
        self.task_idx = int(e.control.value or 0)
        self.feedback = None
        if self.letter_category is None:
            self._next_letter()
        self.refresh()

    def _clear(self, _=None) -> None:
        self.draft = ""
        self.feedback = None
        self.refresh()

    async def _check(self, _=None) -> None:
        text = self.draft.strip()
        if len(text.split()) < 8:
            self.toast("Write a little more first (at least 8 words).", error=True)
            return
        task = self._task()

        async def go():
            return await self.run_blocking(self.tutor.evaluate_writing, task["task"], text, self.level)

        fb = await self.guarded(self.status_area, "Your coach is reviewing your document...", go)
        if not fb:
            return
        self.feedback = fb
        enough = len(text.split()) >= task["min_words"] * 0.7
        delta = lv.points_for_ai_estimate(self.level, fb.get("estimated_level"), fb.get("score")) if enough else 2
        self.record("essay", task["task"][:120], delta, {"score": fb.get("score"), "estimated_level": fb.get("estimated_level"), "errors": len(fb.get("errors", []))})
        self.refresh()

    # ---------------------------------------------------------------- results
    def _feedback_cards(self, fb: dict) -> list[ft.Control]:
        score = fb.get("score", 0)
        color = th.SUCCESS if score >= 80 else (th.WARNING if score >= 55 else th.DANGER)
        summary = w.card(
            ft.Column(
                [
                    w.section_title("Result", ft.Icons.ASSESSMENT_ROUNDED),
                    ft.Row(
                        [
                            ft.Text(f"{score}/100", size=26, weight=ft.FontWeight.BOLD, color=color),
                            ft.Text("Level shown in this text:", size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                            w.level_chip(fb.get("estimated_level", self.level)),
                        ],
                        wrap=True,
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    w.bilingual(fb.get("overall_comment", ""), fb.get("overall_comment_es", "")),
                    *(
                        [ft.Text("What you did well", weight=ft.FontWeight.W_600)]
                        + [ft.Row([ft.Icon(ft.Icons.CHECK_ROUNDED, color=th.SUCCESS, size=18), ft.Text(s, expand=True)]) for s in fb.get("strengths", [])]
                        if fb.get("strengths")
                        else []
                    ),
                ],
                spacing=10,
            ),
            padding=20,
        )
        corrected = w.card(
            ft.Column(
                [
                    ft.Row(
                        [
                            w.section_title("Corrected text", ft.Icons.FACT_CHECK_ROUNDED),
                            ft.Container(expand=True),
                            ft.IconButton(ft.Icons.COPY_ROUNDED, tooltip="Copy", on_click=lambda _: self.page.run_task(self._copy, fb.get("corrected_text", ""))),
                            ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, tooltip="Listen", on_click=lambda _: self.page.run_task(self.play_text, fb.get("corrected_text", ""))),
                        ]
                    ),
                    ft.Text(fb.get("corrected_text", ""), size=16, selectable=True),
                ],
                spacing=8,
            ),
            padding=20,
        )
        cards = [summary]
        if fb.get("register_feedback"):
            cards.append(
                w.card(
                    ft.Column(
                        [
                            w.section_title("Professional tone", ft.Icons.BUSINESS_CENTER_OUTLINED),
                            w.bilingual(fb["register_feedback"], fb.get("register_feedback_es", ""), size=15),
                        ],
                        spacing=8,
                    ),
                    padding=20,
                )
            )
        cards.append(corrected)

        errors = fb.get("errors", [])
        if errors:
            rows: list[ft.Control] = [w.section_title(f"Mistakes to review ({len(errors)})", ft.Icons.ERROR_OUTLINE_ROUNDED)]
            for e in errors:
                kind = e.get("type", "grammar")
                rows.append(
                    ft.Container(
                        ft.Column(
                            [
                                w.correction(
                                    e.get("original", ""),
                                    e.get("correction", ""),
                                    leading=w.tag(kind.replace("_", " "), ERROR_COLORS.get(kind, th.NAVY)),
                                ),
                                w.bilingual(e.get("explanation", ""), e.get("explanation_es", ""), size=14),
                            ],
                            spacing=4,
                        ),
                        padding=ft.Padding.symmetric(vertical=6),
                        border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
                    )
                )
            cards.append(w.card(ft.Column(rows, spacing=6), padding=20))

        upgrades = fb.get("vocabulary_upgrades", [])
        if upgrades:
            rows = [
                w.section_title("Expand your vocabulary", ft.Icons.TRENDING_UP_ROUNDED),
                w.bilingual("Try these richer alternatives next time:", "Prueba estas alternativas más ricas la próxima vez:", size=14),
            ]
            for u in upgrades:
                rows.append(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(spans=[ft.TextSpan("Instead of "), ft.TextSpan(f"“{u.get('instead_of', '')}”", style=ft.TextStyle(weight=ft.FontWeight.BOLD)), ft.TextSpan(" try: "), ft.TextSpan(", ".join(u.get("try", [])), style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=w.SKILL_COLORS["writing"]))]),
                                    w.bilingual(f"e.g. {u.get('example', '')}", u.get("note_es", ""), size=14, italic=True),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.IconButton(ft.Icons.BOOKMARK_ADD_ROUNDED, tooltip="Save to my words", on_click=lambda _, u=u: self._save_upgrade(u)),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
            cards.append(w.card(ft.Column(rows, spacing=10), padding=20))

        steps = fb.get("next_steps", [])
        if steps:
            es = fb.get("next_steps_es", [])
            rows = [w.section_title("Next steps", ft.Icons.FLAG_ROUNDED)]
            for i, s in enumerate(steps):
                rows.append(ft.Row([ft.Icon(ft.Icons.ARROW_RIGHT_ROUNDED), ft.Container(w.bilingual(s, es[i] if i < len(es) else ""), expand=True)], vertical_alignment=ft.CrossAxisAlignment.START))
            cards.append(w.card(ft.Column(rows, spacing=6), padding=20))
        return cards

    async def _copy(self, text: str) -> None:
        try:
            await ft.Clipboard().set(text)
            self.toast("Copied!")
        except Exception:  # noqa: BLE001
            self.toast("Could not copy.", error=True)

    def _save_upgrade(self, u: dict) -> None:
        words = u.get("try", [])
        if not words:
            return
        added = self.db.add_word(words[0], u.get("note_es", ""), f"Instead of: {u.get('instead_of', '')}. Also: {', '.join(words[1:])}".strip(), u.get("example", ""), "Writing feedback")
        self.toast(f"Saved '{words[0]}' to your words." if added else f"'{words[0]}' is already in your words.")

    # ---------------------------------------------------------------- professional example
    def _example_category(self) -> str:
        return self.letter_category or self._task().get("category", "any")

    def _next_letter(self) -> None:
        letter, related = letters_svc.pick_next(self.letters, self._example_category(), self.letter_seen)
        if letter:
            self.letter_seen.add(letter["id"])
        self.letter, self.letter_related = letter, related
        self.letter_show_es = False

    def _refresh_example(self) -> None:
        if hasattr(self, "example_area"):
            self.example_area.content = self._example_card()
            self.update()

    def _on_new_example(self, _=None) -> None:
        self._next_letter()
        self._refresh_example()

    def _on_letter_type(self, e) -> None:
        value = e.control.value or "task"
        self.letter_category = None if value == "task" else value
        self._next_letter()
        self._refresh_example()

    def _example_card(self) -> ft.Control:
        L = self.letter
        type_options = [ft.DropdownOption(key="task", text="Same type as my task")] + [
            ft.DropdownOption(key=k, text=v[0]) for k, v in letters_svc.CATEGORIES.items()
        ]
        head: list[ft.Control] = [
            ft.Row([w.section_title("Professional example", ft.Icons.HISTORY_EDU_ROUNDED), ft.Container(expand=True), w.tag("Free", th.SUCCESS)]),
            w.bilingual(
                "A model text written at professional level. Read it, notice the highlighted expressions and imitate its structure in your own writing.",
                "Un texto modelo escrito a nivel profesional. Léelo, fíjate en las expresiones destacadas e imita su estructura en tu propio texto.",
                size=13,
                color=w.MUTED,
            ),
            ft.Row(
                [
                    ft.Dropdown(label="Type of letter", value=self.letter_category or "task", options=type_options, on_select=self._on_letter_type, expand=True, dense=True),
                    ft.FilledTonalButton("New example", icon=ft.Icons.REFRESH_ROUNDED, on_click=self._on_new_example),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ]
        if not L:
            return w.card(ft.Column(head + [w.notice("No examples available right now.", "No hay ejemplos disponibles en este momento.", "warn")], spacing=10), padding=20)

        cat_en, cat_es = letters_svc.CATEGORIES.get(L["category"], (L["category"], L["category"]))
        title_row = [ft.Text(L["title"], size=17, weight=ft.FontWeight.W_700, expand=True), w.level_chip(L.get("level", "B2"), small=True)]
        meta = [w.tag(cat_en, th.SKILL_COLORS["writing"])]
        if self.letter_related:
            meta.append(w.tag("Related type", th.WARNING))
        head += [ft.Row(title_row, vertical_alignment=ft.CrossAxisAlignment.START), ft.Row(meta, spacing=6, wrap=True)]
        if L.get("context"):
            head.append(w.bilingual(L["context"], L.get("context_es", ""), size=13, color=w.MUTED, italic=True))

        phrases = [p["phrase"] for p in L.get("phrases", [])]
        translations = self.letter_translations.get(L["id"]) if self.letter_show_es else None
        hl_style = ft.TextStyle(weight=ft.FontWeight.W_600, color=th.ACCENT, bgcolor=ft.Colors.with_opacity(0.10, th.ACCENT))

        def rich(text: str, size: int = 15) -> ft.Control:
            spans = [
                ft.TextSpan(seg, style=hl_style if idx is not None else None)
                for seg, idx in letters_svc.split_with_phrases(text, phrases)
            ]
            return ft.Text(spans=spans, size=size, selectable=True)

        def translation(i: int) -> ft.Control:
            if not translations or i >= len(translations) or not translations[i]:
                return ft.Container()
            return ft.Container(
                ft.Text(translations[i], italic=True, size=13, color=w.MUTED, selectable=True),
                padding=ft.Padding.only(left=10),
                border=ft.Border.only(left=ft.BorderSide(2, th.ACCENT)),
            )

        body: list[ft.Control] = []
        if L.get("subject"):
            body.append(ft.Text(spans=[ft.TextSpan("Subject: ", style=ft.TextStyle(weight=ft.FontWeight.W_700)), ft.TextSpan(L["subject"])], size=14, selectable=True))
            body.append(ft.Divider(height=8))
        body.append(rich(L.get("greeting", "")))
        for i, para in enumerate(L["paragraphs"]):
            body.append(
                ft.Column(
                    [w.overline(para.get("role", ""), th.SKILL_COLORS["writing"]), rich(para["text"]), translation(i)],
                    spacing=4,
                    tight=True,
                )
            )
        body.append(rich(L.get("closing", "")))
        if L.get("signature"):
            body.append(ft.Text(L["signature"], size=14, weight=ft.FontWeight.W_500, selectable=True))
        paper = ft.Container(
            content=ft.Column(body, spacing=12),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=4,
            padding=ft.Padding.symmetric(horizontal=24, vertical=22),
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK), offset=ft.Offset(0, 2)),
        )
        self.letter_status = ft.Container(visible=False)
        tools = ft.Row(
            [
                ft.Switch(label="Spanish translation", value=self.letter_show_es, on_change=self._toggle_letter_translation),
                ft.TextButton("Listen", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, " ".join(p["text"] for p in L["paragraphs"]))),
            ],
            wrap=True,
        )

        explained: list[ft.Control] = [
            w.section_title("Key expressions explained", ft.Icons.LIGHTBULB_OUTLINE_ROUNDED),
            w.bilingual(
                "What each highlighted expression means and why the writer chose it.",
                "Qué significa cada expresión destacada y por qué la eligió quien escribe.",
                size=13,
                color=w.MUTED,
            ),
        ]
        for n, ph in enumerate(L.get("phrases", []), start=1):
            explained.append(
                ft.Container(
                    ft.Row(
                        [
                            ft.Container(ft.Text(str(n), size=12, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE), bgcolor=th.ACCENT, border_radius=12, width=24, height=24, alignment=ft.Alignment.CENTER),
                            ft.Column(
                                [
                                    ft.Text(f"“{ph['phrase']}”", weight=ft.FontWeight.W_700, color=th.ACCENT, selectable=True),
                                    ft.Row([ft.Text("Meaning:", size=12, weight=ft.FontWeight.W_700, color=w.MUTED)]),
                                    w.bilingual(ph.get("meaning", ""), ph.get("meaning_es", ""), size=14),
                                    ft.Row([ft.Text("Why it is used:", size=12, weight=ft.FontWeight.W_700, color=w.MUTED)]),
                                    w.bilingual(ph.get("why", ""), ph.get("why_es", ""), size=14),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.Column(
                                [
                                    ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, tooltip="Listen", on_click=lambda _, t=ph["phrase"]: self.page.run_task(self.play_text, t, True)),
                                    ft.IconButton(ft.Icons.BOOKMARK_ADD_OUTLINED, tooltip="Save to vocabulary", on_click=lambda _, ph=ph: self._save_phrase(ph)),
                                ],
                                spacing=0,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        spacing=12,
                    ),
                    padding=ft.Padding.symmetric(vertical=8),
                    border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
                )
            )

        source = {"online": "updated from GitHub", "cache": "saved copy from GitHub", "bundled": "copy included in the app"}.get(self.letters_source, "")
        footer = ft.Text(f"Library: {len(self.letters)} letters · {source}", size=11, color=w.MUTED)
        return w.card(
            ft.Column(head + [paper, tools, self.letter_status] + explained + [footer], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=20,
        )

    async def _toggle_letter_translation(self, e) -> None:
        L = self.letter
        self.letter_show_es = bool(e.control.value)
        if self.letter_show_es and L["id"] not in self.letter_translations:
            async def go():
                return await self.run_blocking(free_tools.translate_paragraphs, [p["text"] for p in L["paragraphs"]], self.settings.mymemory_email)

            result = await self.guarded(self.letter_status, "Translating with MyMemory (free)...", go)
            if not result:
                self.letter_show_es = False
                e.control.value = False
                self.update()
                return
            self.letter_translations[L["id"]] = result
        self._refresh_example()

    def _save_phrase(self, ph: dict) -> None:
        added = self.db.add_word(ph["phrase"], ph.get("meaning_es", ""), f"{ph.get('meaning', '')} {ph.get('why', '')}".strip(), "", f"Letter: {self.letter.get('title', '')}")
        self.toast(f"Saved “{ph['phrase']}” to your vocabulary." if added else "Already in your vocabulary.")
