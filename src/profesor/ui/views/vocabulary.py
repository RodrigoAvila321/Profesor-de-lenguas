from __future__ import annotations

import flet as ft

from .. import theme as th
from .. import widgets as w
from .base import BaseView


class VocabularyView(BaseView):
    skill = "vocabulary"

    def prepare(self, **kwargs) -> None:
        self._built = True
        self.reviewing = getattr(self, "reviewing", False)
        self.render()

    def render(self) -> None:
        if self.reviewing:
            self._render_review()
            return
        words = self.db.words()
        due = self.db.due_words()
        self.new_word = ft.TextField(label="Word or expression", expand=True, dense=True)
        self.new_trans = ft.TextField(label="Translation (Spanish)", expand=True, dense=True)
        controls: list[ft.Control] = [
            w.header("Vocabulary", "Business terms you have saved, with spaced review.", "Términos de negocios que has guardado, con repaso espaciado.", "vocabulary"),
            w.card(
                ft.Row(
                    [
                        ft.Icon(ft.Icons.STYLE_ROUNDED, size=40, color=w.SKILL_COLORS["vocabulary"]),
                        ft.Column([ft.Text(f"{len(due)} words to review today", size=18, weight=ft.FontWeight.BOLD), ft.Text(f"{len(words)} words saved", color=ft.Colors.ON_SURFACE_VARIANT)], expand=True, spacing=2),
                        ft.FilledButton("Review", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=self._start_review, disabled=not due),
                    ],
                ),
                padding=20,
            ),
            w.card(
                ft.Column(
                    [
                        w.section_title("Add a word", ft.Icons.ADD_ROUNDED),
                        ft.Row([self.new_word, self.new_trans], wrap=False),
                        ft.Row([ft.FilledTonalButton("Save", icon=ft.Icons.SAVE_ROUNDED, on_click=self._add)]),
                    ],
                    spacing=8,
                )
            ),
        ]
        if words:
            tiles = []
            for wd in words:
                tiles.append(
                    ft.ListTile(
                        title=ft.Text(wd["word"], weight=ft.FontWeight.BOLD),
                        subtitle=w.bilingual(wd["definition"] or wd["example"] or "-", wd["translation"], size=13, selectable=False),
                        leading=ft.CircleAvatar(content=ft.Text(str(wd["box"])), bgcolor=w.SKILL_COLORS["vocabulary"], color=ft.Colors.WHITE, radius=16, tooltip="Review box (1 = new, 5 = mastered)"),
                        trailing=ft.Row(
                            [
                                ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _, t=wd["word"]: self.page.run_task(self.play_text, t)),
                                ft.IconButton(ft.Icons.DELETE_OUTLINE_ROUNDED, on_click=lambda _, i=wd["id"]: self._delete(i)),
                            ],
                            tight=True,
                            spacing=0,
                        ),
                    )
                )
            controls.append(w.card(ft.Column([w.section_title("All words", ft.Icons.LIST_ROUNDED), *tiles], spacing=0)))
        else:
            controls.append(
                w.notice(
                    "No words yet. Tap the bookmark icon next to any word in Reading, Listening or Writing to save it.",
                    "Aún no hay palabras. Toca el ícono de marcador junto a cualquier palabra en Reading, Listening o Writing para guardarla.",
                )
            )
        self.set(controls)

    def _add(self, _=None) -> None:
        word = (self.new_word.value or "").strip()
        if not word:
            return
        if self.db.add_word(word, (self.new_trans.value or "").strip(), source="Added manually"):
            self.toast(f"Saved '{word}'.")
        else:
            self.toast(f"'{word}' is already saved.")
        self.refresh()

    def _delete(self, word_id: int) -> None:
        self.db.delete_word(word_id)
        self.refresh()

    # ---------------------------------------------------------------- review
    def _start_review(self, _=None) -> None:
        self.queue = self.db.due_words()
        self.reviewing = True
        self.revealed = False
        self.known = 0
        self.total = len(self.queue)
        self.refresh()

    def _render_review(self) -> None:
        if not self.queue:
            self.set(
                [
                    w.header("Review finished", f"You knew {self.known} of {self.total} words.", f"Sabías {self.known} de {self.total} palabras.", "vocabulary"),
                    ft.FilledButton("Back to my words", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=self._end_review),
                ]
            )
            return
        wd = self.queue[0]
        back = [
            ft.Divider(),
            ft.Text(wd["translation"] or "-", size=20, color=w.SKILL_COLORS["vocabulary"], weight=ft.FontWeight.W_500),
            ft.Text(wd["definition"], size=15) if wd["definition"] else ft.Container(),
            ft.Text(f"e.g. {wd['example']}", italic=True) if wd["example"] else ft.Container(),
            ft.Row(
                [
                    ft.FilledButton("I knew it", icon=ft.Icons.CHECK_ROUNDED, on_click=lambda _: self._answer(True), style=ft.ButtonStyle(bgcolor=th.SUCCESS, color=ft.Colors.WHITE)),
                    ft.OutlinedButton("I didn't know it", icon=ft.Icons.CLOSE_ROUNDED, on_click=lambda _: self._answer(False)),
                ],
                wrap=True,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        ]
        self.set(
            [
                ft.Row([ft.TextButton("Stop review", icon=ft.Icons.CLOSE_ROUNDED, on_click=self._end_review), ft.Container(expand=True), ft.Text(f"{self.total - len(self.queue) + 1} / {self.total}")]),
                w.card(
                    ft.Column(
                        [
                            ft.Text(wd["word"], size=32, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                            ft.Row([ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, wd["word"]))], alignment=ft.MainAxisAlignment.CENTER),
                            *(back if self.revealed else [ft.FilledTonalButton("Show answer", icon=ft.Icons.VISIBILITY_ROUNDED, on_click=self._reveal)]),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=12,
                    ),
                    padding=28,
                ),
            ]
        )

    def _reveal(self, _=None) -> None:
        self.revealed = True
        self.refresh()

    def _answer(self, knew: bool) -> None:
        wd = self.queue.pop(0)
        self.db.review_word(wd["id"], knew)
        self.known += knew
        self.revealed = False
        self.refresh()

    def _end_review(self, _=None) -> None:
        self.reviewing = False
        self.refresh()
