"""UI pieces for the Mandarin Chinese course (explanations in Spanish)."""

from __future__ import annotations

import asyncio
import random
from typing import Awaitable, Callable

import flet as ft
import flet.canvas as cv

from ..services import zh
from . import theme as th
from . import widgets as w
from .hanzi import HanziPad

RED = "#B42318"  # traditional accent for the Chinese course (used sparingly)
TONE_COLORS = {1: "#C0392B", 2: "#D68910", 3: "#1E8449", 4: "#1F618D", 0: "#5B6B7F"}


def header(title: str, subtitle: str, icon, color: str = th.NAVY) -> ft.Control:
    return ft.Container(
        content=ft.Row(
            [
                ft.Container(content=ft.Icon(icon, color=color, size=26), bgcolor=ft.Colors.with_opacity(0.10, color), border_radius=10, padding=12),
                ft.Column(
                    [
                        ft.Text(title, size=26, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE),
                        ft.Text(subtitle, size=14, color=w.MUTED),
                    ],
                    spacing=2,
                    expand=True,
                    tight=True,
                ),
            ],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.Padding.only(bottom=6),
    )


def note(text: str, kind: str = "info", action: ft.Control | None = None) -> ft.Control:
    """Spanish-only notice (the English notice widget adds a translation button)."""
    colors = {
        "info": (th.INFO, ft.Icons.INFO_OUTLINE_ROUNDED),
        "warn": (th.WARNING, ft.Icons.ERROR_OUTLINE_ROUNDED),
        "error": (th.DANGER, ft.Icons.REPORT_GMAILERRORRED_OUTLINED),
        "ok": (th.SUCCESS, ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED),
        "tip": (th.GOLD, ft.Icons.LIGHTBULB_OUTLINE_ROUNDED),
    }
    color, icon = colors.get(kind, colors["info"])
    body: list[ft.Control] = [ft.Text(text, size=14)]
    if action:
        body.append(action)
    return ft.Container(
        content=ft.Row([ft.Icon(icon, color=color, size=20), ft.Column(body, expand=True, tight=True, spacing=6)], vertical_alignment=ft.CrossAxisAlignment.START, spacing=12),
        bgcolor=ft.Colors.with_opacity(0.06, color),
        border=ft.Border.only(left=ft.BorderSide(3, color)),
        border_radius=6,
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
    )


def hanzi_text(text: str, size: int = 40, color=None, weight=ft.FontWeight.W_500) -> ft.Text:
    return ft.Text(text, size=size, weight=weight, color=color or ft.Colors.ON_SURFACE, selectable=True)


def pinyin_text(py: str, size: int = 16, color=None) -> ft.Text:
    return ft.Text(py, size=size, color=color or th.ACCENT, weight=ft.FontWeight.W_600, selectable=True)


def colored_pinyin(py: str, size: int = 16) -> ft.Control:
    """Pinyin with each tone-marked vowel colored by its tone (helps to *see* the tones)."""
    spans = []
    buf = ""
    for ch in py:
        t = zh.syllable_tone(ch)
        if t:
            if buf:
                spans.append(ft.TextSpan(buf))
                buf = ""
            spans.append(ft.TextSpan(ch, ft.TextStyle(color=TONE_COLORS[t], weight=ft.FontWeight.W_800)))
        else:
            buf += ch
    if buf:
        spans.append(ft.TextSpan(buf))
    return ft.Text(spans=spans, size=size, weight=ft.FontWeight.W_600, color=th.ACCENT)


def tone_contour(tone: int, width: int = 64, height: int = 40, color: str | None = None) -> ft.Control:
    """Pitch contour (Chao tone letters 55, 35, 214, 51) on a five-level staff."""
    levels = {1: [5, 5], 2: [3, 5], 3: [2, 1, 4], 4: [5, 1], 0: [3]}.get(tone, [3])
    color = color or TONE_COLORS.get(tone, th.ACCENT)

    def y(level: float) -> float:
        return height - 4 - (level - 1) * (height - 8) / 4

    staff = [cv.Line(0, y(lv), width, y(lv), paint=ft.Paint(color=ft.Colors.with_opacity(0.15, ft.Colors.ON_SURFACE), stroke_width=1)) for lv in range(1, 6)]
    if len(levels) == 1:
        mark = [cv.Circle(width / 2, y(levels[0]), 4, paint=ft.Paint(color=color))]
    else:
        step = (width - 12) / (len(levels) - 1)
        pts = [(6 + i * step, y(lv)) for i, lv in enumerate(levels)]
        mark = [cv.Points(points=pts, point_mode=cv.PointMode.POLYGON, paint=ft.Paint(color=color, stroke_width=4, style=ft.PaintingStyle.STROKE, stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND))]
    return cv.Canvas(width=width, height=height, shapes=staff + mark)


def progress_row(label: str, value: float, caption: str = "", color: str = th.ACCENT) -> ft.Control:
    value = max(0.0, min(1.0, value))
    return ft.Column(
        [
            ft.Row([ft.Text(label, size=13, weight=ft.FontWeight.W_600, expand=True), ft.Text(caption or f"{round(value * 100)}%", size=12, color=w.MUTED)]),
            ft.ProgressBar(value=value, color=color, bgcolor=ft.Colors.with_opacity(0.12, color), bar_height=6, border_radius=3),
        ],
        spacing=4,
        tight=True,
    )


def token_line(tokens: list[dict], show_pinyin: bool = True, size: int = 28) -> ft.Control:
    """A sentence with the pinyin of each word written above it."""
    items = []
    for t in tokens:
        if not t["py"]:
            items.append(ft.Column([ft.Text(" ", size=12), ft.Text(t["t"], size=size)], spacing=0, tight=True))
            continue
        items.append(
            ft.Column(
                [
                    ft.Text(t["py"] if show_pinyin else " ", size=12, color=th.ACCENT, weight=ft.FontWeight.W_600),
                    ft.Text(t["t"], size=size, weight=ft.FontWeight.W_500),
                ],
                spacing=0,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
    return ft.Row(items, wrap=True, spacing=6, run_spacing=8)


class ChoiceRound(ft.Column):
    """One multiple-choice question. Calls on_answer(ok) once."""

    def __init__(
        self,
        prompt: ft.Control,
        options: list[str],
        answer: int,
        on_answer: Callable[[bool], Awaitable[None] | None],
        explanation: str = "",
        option_size: int = 16,
    ):
        super().__init__(spacing=12, tight=True)
        self.answer = answer
        self.on_answer = on_answer
        self.explanation = explanation
        self.answered = False
        self.buttons = [
            ft.OutlinedButton(
                content=ft.Text(opt, size=option_size, style=th.text_style(weight=ft.FontWeight.W_600)),
                on_click=lambda e, i=i: e.control.page.run_task(self._choose, i),
                style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=16, vertical=12), shape=ft.RoundedRectangleBorder(radius=8)),
            )
            for i, opt in enumerate(options)
        ]
        self.feedback = ft.Container(visible=False)
        self.controls = [prompt, ft.Row(self.buttons, wrap=True, spacing=8, run_spacing=8), self.feedback]

    async def _choose(self, i: int) -> None:
        if self.answered:
            return
        self.answered = True
        ok = i == self.answer
        for j, b in enumerate(self.buttons):
            if j == self.answer:
                b.style = ft.ButtonStyle(bgcolor=ft.Colors.with_opacity(0.12, th.SUCCESS), side=ft.BorderSide(2, th.SUCCESS), padding=ft.Padding.symmetric(horizontal=16, vertical=12), shape=ft.RoundedRectangleBorder(radius=8))
            elif j == i:
                b.style = ft.ButtonStyle(bgcolor=ft.Colors.with_opacity(0.10, th.DANGER), side=ft.BorderSide(2, th.DANGER), padding=ft.Padding.symmetric(horizontal=16, vertical=12), shape=ft.RoundedRectangleBorder(radius=8))
        text = ("¡Correcto! " if ok else "No es correcto. ") + self.explanation
        self.feedback.content = note(text.strip(), "ok" if ok else "warn")
        self.feedback.visible = True
        try:
            self.update()
        except Exception:  # noqa: BLE001
            pass
        res = self.on_answer(ok)
        if asyncio.iscoroutine(res):
            await res


def shuffled_options(correct: str, pool: list[str], n: int = 4, rng: random.Random | None = None) -> tuple[list[str], int]:
    rng = rng or random.Random()
    others = [p for p in dict.fromkeys(pool) if p != correct]
    rng.shuffle(others)
    opts = others[: n - 1] + [correct]
    rng.shuffle(opts)
    return opts, opts.index(correct)


class Workbench:
    """Writing pad + mode buttons + live feedback, shared by Trazos, Radicales, Caracteres and Repaso."""

    MODES = {
        "view": ("Ver orden", ft.Icons.PLAY_CIRCLE_OUTLINE_ROUNDED),
        "trace": ("Calcar", ft.Icons.GESTURE_ROUNDED),
        "quiz": ("De memoria", ft.Icons.EDIT_ROUNDED),
    }

    def __init__(
        self,
        page: ft.Page,
        ch: str,
        size: int = 280,
        on_complete: Callable[[str, int], Awaitable[None] | None] | None = None,
        highlight: set[int] | None = None,
        modes: tuple[str, ...] = ("view", "trace", "quiz"),
        on_mode: Callable[[str], None] | None = None,
    ):
        self.page = page
        self.on_complete = on_complete
        self.on_mode = on_mode
        self.modes = modes
        self.pad = HanziPad(ch, size=size, on_event=self._on_event, highlight=highlight)
        self.status = ft.Text("", size=14, color=w.MUTED)
        self.counter = ft.Text("", size=12, color=w.MUTED)
        self.mode_buttons = {m: self._mode_button(m) for m in modes}
        self.control = ft.Column(
            [
                self.pad.control,
                ft.Row(list(self.mode_buttons.values()), spacing=6, wrap=True, run_spacing=6, alignment=ft.MainAxisAlignment.CENTER),
                ft.Container(content=ft.Column([self.status, self.counter], spacing=2, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER), width=size),
            ],
            spacing=10,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.mode = "view"
        self._paint_buttons()

    def _mode_button(self, mode: str) -> ft.Control:
        label, icon = self.MODES[mode]
        return ft.OutlinedButton(label, icon=icon, on_click=lambda _, m=mode: self.page.run_task(self._user_mode, m), style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=12, vertical=8)))

    async def _user_mode(self, mode: str) -> None:
        if self.on_mode:
            self.on_mode(mode)
        await self.set_mode(mode)

    def _paint_buttons(self) -> None:
        for m, b in self.mode_buttons.items():
            active = m == self.mode
            b.style = ft.ButtonStyle(
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                bgcolor=ft.Colors.PRIMARY_CONTAINER if active else None,
                side=ft.BorderSide(1.5 if active else 1, ft.Colors.PRIMARY if active else ft.Colors.OUTLINE_VARIANT),
            )

    def _say(self, text: str, color=None) -> None:
        self.status.value = text
        self.status.color = color or w.MUTED
        self.counter.value = f"Trazo {min(self.pad.done + 1, self.pad.n)} de {self.pad.n}" if self.pad.interactive else (f"{self.pad.n} trazo{'s' if self.pad.n != 1 else ''}" if self.pad.n else "")

    def update(self) -> None:
        try:
            self.control.update()
        except Exception:  # noqa: BLE001
            pass

    def set_char(self, ch: str, highlight: set[int] | None = None) -> None:
        self.pad.set_char(ch, highlight)
        self.mode = "view"
        self._paint_buttons()
        self._say("")

    async def set_mode(self, mode: str) -> None:
        self.mode = mode
        self._paint_buttons()
        if mode == "view":
            self._say("Observa el orden y la dirección de cada trazo.")
            self.update()
            await self.pad.animate()
            if self.mode == "view":
                self._say("Ahora prueba a calcarlo." if "trace" in self.modes else "")
                self.update()
        elif mode == "trace":
            self.pad.start_trace()
            self._say("Dibuja cada trazo sobre la guía gris, en orden.")
            self.update()
        else:
            self.pad.start_quiz()
            self._say("Escríbelo sin guía. Tras 3 errores en un trazo verás una pista.")
            self.update()

    async def animate_strokes(self, only: list[int]) -> None:
        self.mode = "view"
        self._paint_buttons()
        self._say("")
        self.update()
        await self.pad.animate(only=only)

    def _on_event(self, event: str, info: dict) -> None:
        if event == "stroke_ok":
            self._say("¡Bien! Sigue con el próximo trazo.", th.SUCCESS)
        elif event == "stroke_bad":
            if info.get("backwards"):
                msg = "Casi: ese trazo va en la dirección contraria."
            elif info.get("hint"):
                msg = "Mira la pista azul: ese es el trazo que sigue."
            else:
                msg = "Ese no es el trazo que sigue. Revisa el orden, la posición y la dirección."
            self._say(msg, th.WARNING)
        elif event == "complete":
            mistakes = info.get("mistakes", 0)
            self._say("¡Excelente, sin errores!" if mistakes == 0 else f"Completado con {mistakes} {'error' if mistakes == 1 else 'errores'}.", th.SUCCESS)
            self.counter.value = ""
            if self.on_complete:
                if asyncio.iscoroutinefunction(self.on_complete):
                    self.page.run_task(self.on_complete, self.mode, mistakes)
                else:
                    self.on_complete(self.mode, mistakes)
        self.update()
