from __future__ import annotations

import flet as ft

from ... import content
from ... import levels as lv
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
        super().prepare(**kwargs)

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
