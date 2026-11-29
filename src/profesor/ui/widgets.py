"""Reusable UI pieces in the corporate style: bilingual text, cards, KPI tiles, quiz, audio player."""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

import flet as ft

from .. import levels as lv
from . import theme as th

SKILL_COLORS = th.SKILL_COLORS

SKILL_ICONS = {
    "reading": ft.Icons.ARTICLE_OUTLINED,
    "listening": ft.Icons.HEADSET_OUTLINED,
    "speaking": ft.Icons.RECORD_VOICE_OVER_OUTLINED,
    "writing": ft.Icons.EDIT_DOCUMENT,
    "vocabulary": ft.Icons.TRANSLATE_ROUNDED,
    "grammar": ft.Icons.TUNE_ROUNDED,
    "placement": ft.Icons.ASSESSMENT_OUTLINED,
}

MUTED = ft.Colors.ON_SURFACE_VARIANT


def bilingual(
    en: str,
    es: str | None,
    size: int | None = None,
    weight: ft.FontWeight | None = None,
    italic: bool = False,
    selectable: bool = True,
    color=None,
) -> ft.Control:
    """English first; Spanish translation revealed on demand."""
    main = ft.Text(en, size=size, weight=weight, italic=italic, selectable=selectable, color=color)
    if not es or es.strip() == en.strip():
        return main
    trans = ft.Container(
        content=ft.Text(es, size=(size - 1) if size else None, italic=True, selectable=selectable, color=MUTED),
        visible=False,
        padding=ft.Padding.only(left=10),
        border=ft.Border.only(left=ft.BorderSide(2, th.ACCENT)),
    )
    btn = ft.TextButton(
        "Ver traducción",
        icon=ft.Icons.TRANSLATE_ROUNDED,
        style=ft.ButtonStyle(
            padding=ft.Padding.symmetric(horizontal=4, vertical=0),
            text_style=ft.TextStyle(size=12, weight=ft.FontWeight.W_500),
            icon_size=14,
            color=th.ACCENT,
            visual_density=ft.VisualDensity.COMPACT,
            shape=ft.RoundedRectangleBorder(radius=4),
        ),
        height=24,
    )

    def toggle(_):
        trans.visible = not trans.visible
        btn.content = "Ocultar traducción" if trans.visible else "Ver traducción"
        trans.update()
        btn.update()

    btn.on_click = toggle
    return ft.Column([main, ft.Row([btn], spacing=0), trans], spacing=2, tight=True)


def level_chip(level: str, small: bool = False) -> ft.Control:
    """Neutral, consistent level badge."""
    return ft.Container(
        content=ft.Text(level, weight=ft.FontWeight.W_700, size=11 if small else 13, color=ft.Colors.PRIMARY),
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        border_radius=4,
        padding=ft.Padding.symmetric(horizontal=7 if small else 10, vertical=2 if small else 4),
    )


def tag(text: str, color: str) -> ft.Control:
    return ft.Container(
        content=ft.Text(text.upper(), size=10, weight=ft.FontWeight.W_700, color=color, style=ft.TextStyle(letter_spacing=0.6)),
        bgcolor=ft.Colors.with_opacity(0.10, color),
        border_radius=4,
        padding=ft.Padding.symmetric(horizontal=7, vertical=3),
    )


def overline(text: str, color=None) -> ft.Control:
    return ft.Text(text.upper(), size=11, weight=ft.FontWeight.W_700, color=color or MUTED, style=ft.TextStyle(letter_spacing=1.1))


def header(title: str, subtitle_en: str, subtitle_es: str, skill: str) -> ft.Control:
    color = SKILL_COLORS.get(skill, th.NAVY)
    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(SKILL_ICONS.get(skill, ft.Icons.SCHOOL_OUTLINED), color=color, size=26),
                    bgcolor=ft.Colors.with_opacity(0.10, color),
                    border_radius=10,
                    padding=12,
                ),
                ft.Column(
                    [
                        ft.Text(title, size=26, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE),
                        bilingual(subtitle_en, subtitle_es, size=14, selectable=False, color=MUTED),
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


def card(content: ft.Control, padding: int = 18, color=None, on_click=None) -> ft.Control:
    return ft.Container(
        content=content,
        padding=padding,
        bgcolor=color or ft.Colors.SURFACE_CONTAINER_LOWEST,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=10,
        on_click=on_click,
        ink=on_click is not None,
    )


def kpi_tile(label: str, value: str, caption: str = "", icon=None, on_dark: bool = False) -> ft.Control:
    fg = ft.Colors.WHITE if on_dark else ft.Colors.ON_SURFACE
    muted = ft.Colors.with_opacity(0.75, ft.Colors.WHITE) if on_dark else MUTED
    head = [ft.Text(label.upper(), size=11, weight=ft.FontWeight.W_600, color=muted, style=ft.TextStyle(letter_spacing=0.9))]
    if icon:
        head.insert(0, ft.Icon(icon, size=14, color=muted))
    return ft.Container(
        content=ft.Column(
            [
                ft.Row(head, spacing=6),
                ft.Text(value, size=26, weight=ft.FontWeight.W_700, color=fg),
                ft.Text(caption, size=12, color=muted) if caption else ft.Container(height=0),
            ],
            spacing=4,
            tight=True,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.WHITE) if on_dark else ft.Colors.SURFACE_CONTAINER_LOWEST,
        border=ft.Border.all(1, ft.Colors.with_opacity(0.14, ft.Colors.WHITE) if on_dark else ft.Colors.OUTLINE_VARIANT),
        border_radius=8,
    )


def loading(text: str = "Working on it...") -> ft.Control:
    return ft.Row([ft.ProgressRing(width=20, height=20, stroke_width=2.5), ft.Text(text, color=MUTED)], spacing=12)


def notice(text_en: str, text_es: str = "", kind: str = "info", action: ft.Control | None = None) -> ft.Control:
    colors = {
        "info": (th.INFO, ft.Icons.INFO_OUTLINE_ROUNDED),
        "warn": (th.WARNING, ft.Icons.ERROR_OUTLINE_ROUNDED),
        "error": (th.DANGER, ft.Icons.REPORT_GMAILERRORRED_OUTLINED),
        "ok": (th.SUCCESS, ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED),
    }
    color, icon = colors.get(kind, colors["info"])
    body = [bilingual(text_en, text_es, size=14)]
    if action:
        body.append(action)
    return ft.Container(
        content=ft.Row([ft.Icon(icon, color=color, size=20), ft.Column(body, expand=True, tight=True, spacing=4)], vertical_alignment=ft.CrossAxisAlignment.START, spacing=12),
        bgcolor=ft.Colors.with_opacity(0.06, color),
        border=ft.Border.only(left=ft.BorderSide(3, color)),
        border_radius=6,
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
    )


def section_title(text: str, icon=None) -> ft.Control:
    row = [ft.Text(text, size=16, weight=ft.FontWeight.W_700)]
    if icon:
        row.insert(0, ft.Icon(icon, size=18, color=ft.Colors.PRIMARY))
    return ft.Row(row, spacing=8)


def snack(page: ft.Page, message: str, error: bool = False) -> None:
    page.show_dialog(
        ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=th.DANGER if error else th.NAVY,
            duration=ft.Duration(seconds=4),
        )
    )


def level_up_message(info: dict, skill: str) -> str | None:
    name = lv.SKILL_NAMES[skill][0]
    if info.get("change", 0) > 0:
        return f"Progress update: your {name} level is now {info['level']}."
    if info.get("change", 0) < 0:
        return f"Your {name} level has been adjusted to {info['level']} so that sessions match your current performance."
    return None


def correction(original: str, fixed: str, size: int = 15, leading: ft.Control | None = None) -> ft.Control:
    """`original` struck through, an arrow, then the corrected wording."""
    items = [leading] if leading else []
    items += [
        ft.Text(original, size=size, color=th.DANGER, style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH), selectable=True),
        ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=16, color=MUTED),
        ft.Text(fixed, size=size, color=th.SUCCESS, weight=ft.FontWeight.W_600, selectable=True),
    ]
    return ft.Row(items, wrap=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)


class Quiz(ft.Column):
    """Multiple-choice questions with explanations. Calls on_done(correct, total) once."""

    def __init__(self, questions: list[dict], on_done: Callable[[int, int], Awaitable[None] | None] | None = None):
        super().__init__(spacing=14, tight=True)
        self.questions = questions
        self.on_done = on_done
        self.groups: list[ft.RadioGroup] = []
        self.feedback: list[ft.Container] = []
        self.result = ft.Text(size=15, weight=ft.FontWeight.W_700)
        self.check_btn = ft.FilledButton("Check answers", icon=ft.Icons.CHECK_ROUNDED, on_click=self._check)
        for i, q in enumerate(questions):
            group = ft.RadioGroup(
                content=ft.Column([ft.Radio(value=str(j), label=opt) for j, opt in enumerate(q["options"])], spacing=0, tight=True)
            )
            fb = ft.Container(visible=False)
            self.groups.append(group)
            self.feedback.append(fb)
            self.controls.append(
                ft.Column([ft.Text(f"{i + 1}. {q['question']}", weight=ft.FontWeight.W_600), group, fb], spacing=4, tight=True)
            )
        self.controls.append(ft.Row([self.check_btn, self.result], spacing=16, wrap=True))

    async def _check(self, _):
        correct = 0
        for q, group, fb in zip(self.questions, self.groups, self.feedback):
            chosen = int(group.value) if group.value not in (None, "") else None
            ok = chosen == q["answer_index"]
            correct += ok
            right = q["options"][q["answer_index"]] if 0 <= q["answer_index"] < len(q["options"]) else ""
            fb.content = notice(
                ("Correct. " if ok else f"Not quite. The answer is: {right}. ") + q.get("explanation", ""),
                q.get("explanation_es", ""),
                "ok" if ok else "warn",
            )
            fb.visible = True
            group.disabled = True
        self.result.value = f"Score: {correct}/{len(self.questions)}"
        self.check_btn.disabled = True
        self.update()
        if self.on_done:
            res = self.on_done(correct, len(self.questions))
            if asyncio.iscoroutine(res):
                await res


class AudioPlayer:
    """Plays MP3 bytes. Keeps a live reference so Flet does not dispose the service."""

    def __init__(self):
        self._audio = None

    async def play(self, data: bytes) -> None:
        import flet_audio as fta

        await self.stop()
        self._audio = fta.Audio(src=data, release_mode=fta.ReleaseMode.STOP)
        await asyncio.sleep(0.2)
        await self._audio.play()

    async def pause(self) -> None:
        if self._audio is not None:
            try:
                await self._audio.pause()
            except Exception:  # noqa: BLE001 - player may already be gone
                pass

    async def stop(self) -> None:
        if self._audio is not None:
            try:
                await self._audio.release()
            except Exception:  # noqa: BLE001
                pass
            self._audio = None
