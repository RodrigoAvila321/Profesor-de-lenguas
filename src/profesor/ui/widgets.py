"""Reusable UI pieces: bilingual text with a "Ver traducción" button, cards, quiz, audio player."""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

import flet as ft

from .. import levels as lv

SKILL_COLORS = {
    "reading": ft.Colors.BLUE,
    "listening": ft.Colors.PURPLE,
    "speaking": ft.Colors.ORANGE,
    "writing": ft.Colors.GREEN,
    "vocabulary": ft.Colors.TEAL,
    "grammar": ft.Colors.INDIGO,
    "placement": ft.Colors.PINK,
}

SKILL_ICONS = {
    "reading": ft.Icons.MENU_BOOK_ROUNDED,
    "listening": ft.Icons.HEADPHONES_ROUNDED,
    "speaking": ft.Icons.RECORD_VOICE_OVER_ROUNDED,
    "writing": ft.Icons.EDIT_NOTE_ROUNDED,
    "vocabulary": ft.Icons.STYLE_ROUNDED,
    "grammar": ft.Icons.RULE_ROUNDED,
    "placement": ft.Icons.FLAG_ROUNDED,
}

LEVEL_COLORS = {
    "A1": ft.Colors.LIGHT_GREEN,
    "A2": ft.Colors.GREEN,
    "B1": ft.Colors.AMBER,
    "B2": ft.Colors.ORANGE,
    "C1": ft.Colors.DEEP_ORANGE,
    "C2": ft.Colors.RED,
}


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
        content=ft.Text(es, size=(size - 1) if size else None, italic=True, selectable=selectable, color=ft.Colors.ON_SURFACE_VARIANT),
        visible=False,
        padding=ft.Padding.only(left=10),
        border=ft.Border.only(left=ft.BorderSide(3, ft.Colors.PRIMARY)),
    )
    btn = ft.TextButton(
        "Ver traducción",
        icon=ft.Icons.TRANSLATE_ROUNDED,
        style=ft.ButtonStyle(
            padding=ft.Padding.symmetric(horizontal=6, vertical=0),
            text_style=ft.TextStyle(size=12),
            icon_size=15,
            visual_density=ft.VisualDensity.COMPACT,
        ),
        height=26,
    )

    def toggle(_):
        trans.visible = not trans.visible
        btn.content = "Ocultar traducción" if trans.visible else "Ver traducción"
        trans.update()
        btn.update()

    btn.on_click = toggle
    return ft.Column([main, ft.Row([btn], spacing=0), trans], spacing=2, tight=True)


def level_chip(level: str, small: bool = False) -> ft.Control:
    color = LEVEL_COLORS.get(level, ft.Colors.GREY)
    return ft.Container(
        content=ft.Text(level, weight=ft.FontWeight.BOLD, size=11 if small else 13, color=ft.Colors.WHITE),
        bgcolor=color,
        border_radius=20,
        padding=ft.Padding.symmetric(horizontal=8 if small else 12, vertical=2 if small else 4),
    )


def header(title: str, subtitle_en: str, subtitle_es: str, skill: str) -> ft.Control:
    color = SKILL_COLORS.get(skill, ft.Colors.PRIMARY)
    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(SKILL_ICONS.get(skill, ft.Icons.SCHOOL), color=ft.Colors.WHITE, size=30),
                    bgcolor=color,
                    border_radius=16,
                    padding=12,
                ),
                ft.Column(
                    [ft.Text(title, size=24, weight=ft.FontWeight.BOLD), bilingual(subtitle_en, subtitle_es, size=14, selectable=False)],
                    spacing=0,
                    expand=True,
                    tight=True,
                ),
            ],
            spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.Padding.only(bottom=8),
    )


def card(content: ft.Control, padding: int = 16, color=None, on_click=None) -> ft.Control:
    return ft.Card(
        content=ft.Container(content=content, padding=padding, on_click=on_click, border_radius=12),
        bgcolor=color,
        elevation=1,
    )


def loading(text: str = "Working on it...") -> ft.Control:
    return ft.Row([ft.ProgressRing(width=22, height=22, stroke_width=3), ft.Text(text, italic=True)], spacing=12)


def notice(text_en: str, text_es: str = "", kind: str = "info", action: ft.Control | None = None) -> ft.Control:
    colors = {
        "info": (ft.Colors.BLUE_50, ft.Colors.BLUE_700, ft.Icons.INFO_OUTLINE_ROUNDED),
        "warn": (ft.Colors.AMBER_50, ft.Colors.AMBER_900, ft.Icons.WARNING_AMBER_ROUNDED),
        "error": (ft.Colors.RED_50, ft.Colors.RED_700, ft.Icons.ERROR_OUTLINE_ROUNDED),
        "ok": (ft.Colors.GREEN_50, ft.Colors.GREEN_800, ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED),
    }
    bg, fg, icon = colors.get(kind, colors["info"])
    body = [bilingual(text_en, text_es, color=fg)]
    if action:
        body.append(action)
    return ft.Container(
        content=ft.Row([ft.Icon(icon, color=fg), ft.Column(body, expand=True, tight=True, spacing=4)], vertical_alignment=ft.CrossAxisAlignment.START),
        bgcolor=bg,
        border_radius=12,
        padding=12,
    )


def section_title(text: str, icon=None) -> ft.Control:
    row = [ft.Text(text, size=17, weight=ft.FontWeight.W_600)]
    if icon:
        row.insert(0, ft.Icon(icon, size=20, color=ft.Colors.PRIMARY))
    return ft.Row(row, spacing=8)


def snack(page: ft.Page, message: str, error: bool = False) -> None:
    page.show_dialog(
        ft.SnackBar(
            content=ft.Text(message),
            bgcolor=ft.Colors.RED_700 if error else None,
            duration=ft.Duration(seconds=4),
        )
    )


def level_up_message(info: dict, skill: str) -> str | None:
    name = lv.SKILL_NAMES[skill][0]
    if info.get("change", 0) > 0:
        return f"🎉 Level up! Your {name} is now {info['level']}."
    if info.get("change", 0) < 0:
        return f"Your {name} level was adjusted to {info['level']} so the practice fits you better."
    return None


class Quiz(ft.Column):
    """Multiple-choice questions with explanations. Calls on_done(correct, total) once."""

    def __init__(self, questions: list[dict], on_done: Callable[[int, int], Awaitable[None] | None] | None = None):
        super().__init__(spacing=14, tight=True)
        self.questions = questions
        self.on_done = on_done
        self.groups: list[ft.RadioGroup] = []
        self.feedback: list[ft.Container] = []
        self.result = ft.Text(size=16, weight=ft.FontWeight.BOLD)
        self.check_btn = ft.FilledButton("Check answers", icon=ft.Icons.CHECK_ROUNDED, on_click=self._check)
        for i, q in enumerate(questions):
            group = ft.RadioGroup(
                content=ft.Column([ft.Radio(value=str(j), label=opt) for j, opt in enumerate(q["options"])], spacing=0, tight=True)
            )
            fb = ft.Container(visible=False)
            self.groups.append(group)
            self.feedback.append(fb)
            self.controls.append(
                ft.Column([ft.Text(f"{i + 1}. {q['question']}", weight=ft.FontWeight.W_500), group, fb], spacing=4, tight=True)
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
                ("Correct! " if ok else f"Not quite. The answer is: {right}. ") + q.get("explanation", ""),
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


def correction(original: str, fixed: str, size: int = 15, leading: ft.Control | None = None) -> ft.Control:
    """`original` struck through in red, an arrow, then the fix in green."""
    items = [leading] if leading else []
    items += [
        ft.Text(original, size=size, color=ft.Colors.RED_700, style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH), selectable=True),
        ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=16, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Text(fixed, size=size, color=ft.Colors.GREEN_700, weight=ft.FontWeight.BOLD, selectable=True),
    ]
    return ft.Row(items, wrap=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)
