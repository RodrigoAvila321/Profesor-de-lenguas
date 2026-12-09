"""Palabras y frases: the 500 HSK 1 words (ordered by the characters they need) and simple sentences."""

from __future__ import annotations

import random

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import ZhBaseView

SENTENCE_QUIZ = 5


class ZhWordsView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.mode = "words"
            self.lesson = 0
            self.show_pinyin = True
            self.show_meaning = True
            self.quiz: dict | None = None
            self.rng = random.Random()
            self.open_meanings: set[int] = set()
        super().prepare(**kwargs)

    def render(self) -> None:
        selector = ft.SegmentedButton(
            selected=[self.mode],
            segments=[
                ft.Segment(value="words", label=ft.Text("Palabras"), icon=ft.Icon(ft.Icons.MENU_BOOK_ROUNDED)),
                ft.Segment(value="sentences", label=ft.Text("Frases"), icon=ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE_ROUNDED)),
            ],
            on_change=self._on_mode,
            show_selected_icon=False,
        )
        if self.quiz:
            body = self._quiz_card()
        else:
            body = self._words() if self.mode == "words" else self._sentences()
        self.set(
            [
                zw.header("Palabras y frases", "Las 500 palabras del HSK 1, ordenadas según los caracteres que vas aprendiendo, y frases para usarlas.", ft.Icons.MENU_BOOK_ROUNDED),
                selector,
                body,
            ]
        )

    def _on_mode(self, e) -> None:
        self.mode = next(iter(e.control.selected), "words")
        self.quiz = None
        self.refresh()

    def _toggles(self) -> ft.Control:
        return ft.Row(
            [
                ft.Switch(label="Pinyin", value=self.show_pinyin, on_change=self._toggle_pinyin),
                ft.Switch(label="Significado", value=self.show_meaning, on_change=self._toggle_meaning, visible=self.mode == "words"),
            ],
            spacing=18,
            wrap=True,
        )

    def _toggle_pinyin(self, e) -> None:
        self.show_pinyin = bool(e.control.value)
        self.refresh()

    def _toggle_meaning(self, e) -> None:
        self.show_meaning = bool(e.control.value)
        self.refresh()

    # ------------------------------------------------------------------ words
    def _words(self) -> ft.Control:
        lessons = zh.word_lessons()
        learned_words = self.db.zh_learned("word")
        learned_chars = self.db.zh_learned("char")
        options = []
        for i, lesson in enumerate(lessons):
            n = sum(x["id"] in learned_words for x in lesson)
            options.append(ft.DropdownOption(key=str(i), text=f"Lección {i + 1} · {'、'.join(x['w'] for x in lesson[:5])}…  ({n}/{len(lesson)})"))
        lesson = lessons[self.lesson]
        order = {c["c"]: i for i, c in enumerate(zh.chars())}
        missing = sorted({ch for x in lesson for ch in x["chars"] if ch not in learned_chars}, key=lambda ch: order.get(ch, 0))
        if missing:
            need = max(zh.char_info(ch)["lesson"] for ch in missing)
            readiness = zw.note(
                f"Estas palabras usan caracteres que aún no escribes ({' '.join(missing[:8])}{'…' if len(missing) > 8 else ''}). Puedes estudiarlas igual: aprenderás a escribirlos al completar la lección {need} de Caracteres.",
                "info",
            )
        else:
            readiness = zw.note("Ya sabes escribir todos los caracteres de estas palabras.", "ok")
        cards = []
        for x in lesson:
            done = x["id"] in learned_words
            cards.append(
                ft.Container(
                    col={"xs": 6, "md": 4, "lg": 3},
                    content=w.card(
                        ft.Column(
                            [
                                ft.Row(
                                    [ft.Text(x["w"], size=28, weight=ft.FontWeight.W_500, expand=True), ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=16, color=th.SUCCESS, visible=done)],
                                    vertical_alignment=ft.CrossAxisAlignment.START,
                                ),
                                zw.colored_pinyin(x["py"], 15) if self.show_pinyin else ft.Text("· · ·", size=15, color=w.MUTED),
                                ft.Text(x["es"] if self.show_meaning else "", size=13, color=w.MUTED, max_lines=2),
                                ft.Row([self.play_button(x["w"], size=18), self.play_button(x["w"], slow=True, size=18)], spacing=0),
                            ],
                            spacing=2,
                        ),
                        padding=12,
                    ),
                )
            )
        return ft.Column(
            [
                w.card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.IconButton(ft.Icons.CHEVRON_LEFT_ROUNDED, disabled=self.lesson == 0, on_click=lambda _: self._set_lesson(self.lesson - 1)),
                                    ft.Dropdown(value=str(self.lesson), options=options, on_select=lambda e: self._set_lesson(int(e.control.value)), expand=True, dense=True),
                                    ft.IconButton(ft.Icons.CHEVRON_RIGHT_ROUNDED, disabled=self.lesson >= len(lessons) - 1, on_click=lambda _: self._set_lesson(self.lesson + 1)),
                                ],
                                spacing=6,
                            ),
                            ft.Row(
                                [
                                    self._toggles(),
                                    ft.Container(expand=True),
                                    ft.FilledButton("Practicar esta lección", icon=ft.Icons.QUIZ_ROUNDED, on_click=lambda _: self.page.run_task(self._start_word_quiz)),
                                ],
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=14,
                ),
                readiness,
                ft.ResponsiveRow(cards, spacing=10, run_spacing=10),
                zw.note("Las palabras que aciertas en la práctica se agregan a tu repaso diario.", "tip"),
            ],
            spacing=12,
        )

    def _set_lesson(self, i: int) -> None:
        if 0 <= i < len(zh.word_lessons()):
            self.lesson = i
            self.refresh()

    # ------------------------------------------------------------------ sentences
    def _sentences(self) -> ft.Control:
        sentences = zh.course()["sentences"]
        learned = self.db.zh_learned("char")
        cards = []
        for i, s in enumerate(sentences):
            ready = all(ch in learned for t in s["tokens"] for ch in t["t"] if zh.char_info(ch))
            meaning = ft.Text(s["es"], size=14, italic=True, color=w.MUTED, visible=i in self.open_meanings)
            cards.append(
                w.card(
                    ft.Column(
                        [
                            zw.token_line(s["tokens"], self.show_pinyin, 26),
                            ft.Row(
                                [
                                    self.play_button(s["zh"]),
                                    self.play_button(s["zh"], slow=True),
                                    ft.TextButton("Ver significado" if i not in self.open_meanings else "Ocultar significado", icon=ft.Icons.TRANSLATE_ROUNDED, on_click=lambda _, i=i: self._toggle_sentence(i)),
                                    ft.Container(expand=True),
                                    w.tag("Ya puedes escribirla" if ready else f"Para escribirla: lección {s['need_lesson']}", th.SUCCESS if ready else th.ACCENT),
                                ],
                                spacing=0,
                            ),
                            meaning,
                        ],
                        spacing=6,
                    ),
                    padding=14,
                )
            )
        return ft.Column(
            [
                ft.Row(
                    [self._toggles(), ft.Container(expand=True), ft.FilledButton("Ponte a prueba", icon=ft.Icons.QUIZ_ROUNDED, on_click=lambda _: self.page.run_task(self._start_sentence_quiz))],
                ),
                zw.note("Escucha cada frase, léela con ayuda del pinyin y luego intenta entenderla sin él.", "tip"),
            ]
            + cards,
            spacing=10,
        )

    def _toggle_sentence(self, i: int) -> None:
        if i in self.open_meanings:
            self.open_meanings.discard(i)
        else:
            self.open_meanings.add(i)
        self.refresh()

    # ------------------------------------------------------------------ quizzes
    async def _start_word_quiz(self) -> None:
        items = list(zh.word_lessons()[self.lesson])
        self.rng.shuffle(items)
        self.quiz = {"kind": "words", "items": items, "n": 0, "score": 0}
        self.refresh()
        await self.app.scroll_top()
        await self.play_zh(items[0]["w"])

    async def _start_sentence_quiz(self) -> None:
        items = list(zh.course()["sentences"])
        self.rng.shuffle(items)
        self.quiz = {"kind": "sentences", "items": items[:SENTENCE_QUIZ], "n": 0, "score": 0}
        self.refresh()
        await self.app.scroll_top()
        await self.play_zh(self.quiz["items"][0]["zh"])

    def _quiz_card(self) -> ft.Control:
        q = self.quiz
        total = len(q["items"])
        title = f"Práctica · lección {self.lesson + 1} de palabras" if q["kind"] == "words" else "Práctica de frases"
        if q["n"] >= total:
            good = q["score"] >= total * 0.8
            return w.card(
                ft.Column(
                    [
                        ft.Text(title, size=18, weight=ft.FontWeight.W_700),
                        ft.Text(f"Resultado: {q['score']}/{total}", size=28, weight=ft.FontWeight.W_700, color=th.SUCCESS if good else th.WARNING),
                        zw.note("¡Muy bien!" if good else "Repasa las tarjetas y vuelve a intentarlo.", "ok" if good else "tip"),
                        ft.Row(
                            [
                                ft.FilledButton("Otra vez", icon=ft.Icons.REPLAY_ROUNDED, on_click=lambda _: self.page.run_task(self._start_word_quiz if q["kind"] == "words" else self._start_sentence_quiz)),
                                ft.TextButton("Volver", on_click=lambda _: self._end_quiz()),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=12,
                ),
                padding=22,
            )
        item = q["items"][q["n"]]
        if q["kind"] == "words":
            pool = [x["es"] for x in zh.words()]
            options, answer = zw.shuffled_options(item["es"], pool, 4, self.rng)
            prompt = ft.Row(
                [ft.Text(item["w"], size=54), ft.Column([zw.colored_pinyin(item["py"], 18) if self.show_pinyin else ft.Container(), ft.Text("¿Qué significa?", size=15, weight=ft.FontWeight.W_600)], spacing=4, tight=True), self.play_button(item["w"])],
                spacing=18,
            )
            explain = f"{item['w']} ({item['py']}) = {item['es']}."
        else:
            pool = [s["es"] for s in zh.course()["sentences"]]
            options, answer = zw.shuffled_options(item["es"], pool, 4, self.rng)
            prompt = ft.Column([zw.token_line(item["tokens"], self.show_pinyin, 28), ft.Row([self.play_button(item["zh"]), ft.Text("¿Qué significa esta frase?", size=15, weight=ft.FontWeight.W_600)], spacing=4)], spacing=6)
            explain = f"«{item['es']}»"
        self._next_btn = ft.FilledButton("Siguiente", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._next), visible=False)
        return w.card(
            ft.Column(
                [
                    ft.Row([ft.Text(title, size=18, weight=ft.FontWeight.W_700, expand=True), ft.Text(f"{q['n'] + 1} de {total} · {q['score']} correctas", size=13, color=w.MUTED)]),
                    ft.ProgressBar(value=q["n"] / total, bar_height=4, border_radius=2),
                    zw.ChoiceRound(prompt, options, answer, self._on_answer, explain, option_size=15),
                    self._next_btn,
                ],
                spacing=14,
            ),
            padding=22,
        )

    def _on_answer(self, ok: bool) -> None:
        q = self.quiz
        q["score"] += int(ok)
        if ok and q["kind"] == "words":
            self.db.zh_learn("word", q["items"][q["n"]]["id"])
        self._next_btn.visible = True
        self.update()

    async def _next(self) -> None:
        q = self.quiz
        q["n"] += 1
        if q["n"] >= len(q["items"]):
            title = f"Palabras: lección {self.lesson + 1}" if q["kind"] == "words" else "Práctica de frases"
            self.db.zh_log("words", title, {"score": q["score"], "total": len(q["items"])})
            self.refresh()
            return
        self.refresh()
        item = q["items"][q["n"]]
        await self.play_zh(item["w"] if q["kind"] == "words" else item["zh"])

    def _end_quiz(self) -> None:
        self.quiz = None
        self.refresh()
