"""Shared logic for the Mandarin Chinese views: audio, progress and the learning route."""

from __future__ import annotations

from datetime import date

import flet as ft

from ...services import zh
from ...services.speech import SpeechError
from .base import BaseView

STAGES = [
    # key, title, description, icon, view
    ("pinyin", "Pinyin y tonos", "Los sonidos del chino: 4 tonos, consonantes y vocales.", ft.Icons.GRAPHIC_EQ_ROUNDED, "zh_pinyin"),
    ("strokes", "Trazos", "Los 8 trazos básicos y las reglas del orden de escritura.", ft.Icons.GESTURE_ROUNDED, "zh_strokes"),
    ("radicals", "Radicales", "Los componentes que se repiten y dan pistas del significado.", ft.Icons.EXTENSION_ROUNDED, "zh_radicals"),
    ("chars", "Caracteres HSK 1", "300 caracteres: ver, calcar y escribir de memoria.", ft.Icons.DRAW_ROUNDED, "zh_chars"),
    ("words", "Palabras y frases", "500 palabras y frases simples con pinyin y audio.", ft.Icons.MENU_BOOK_ROUNDED, "zh_words"),
]

PINYIN_SECTIONS = ("tones", "initials", "finals", "rules")
DRILL_TARGET = 8  # correct answers out of 10 to consider a drill mastered

WEEKDAYS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def spanish_date(d: date | None = None) -> str:
    d = d or date.today()
    return f"{WEEKDAYS_ES[d.weekday()]} {d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def course_progress(db) -> dict:
    """Fraction completed (0..1) of each stage plus raw counts."""
    prog = db.zh_progress()
    c = zh.course()
    learned_chars = db.zh_learned("char")
    learned_words = db.zh_learned("word")
    pin = prog.get("pinyin", {})
    seen = set(pin.get("seen", [])) & set(PINYIN_SECTIONS)
    drills = (min(pin.get("best_tone", 0), DRILL_TARGET) + min(pin.get("best_listen", 0), DRILL_TARGET)) / (2 * DRILL_TARGET)
    st = prog.get("strokes", {})
    strokes = (len(set(st.get("strokes", []))) / len(c["strokes"]) + len(set(st.get("rules", []))) / len(c["stroke_rules"])) / 2
    rd = prog.get("radicals", {})
    radicals = 0.6 * len(set(rd.get("seen", []))) / len(c["radicals"]) + 0.4 * min(rd.get("best_quiz", 0), DRILL_TARGET) / DRILL_TARGET
    return {
        "pinyin": 0.5 * len(seen) / len(PINYIN_SECTIONS) + 0.5 * drills,
        "strokes": min(1.0, strokes),
        "radicals": min(1.0, radicals),
        "chars": len(learned_chars) / len(zh.chars()),
        "words": len(learned_words) / len(zh.words()),
        "n_chars": len(learned_chars),
        "n_words": len(learned_words),
        "learned_chars": learned_chars,
        "learned_words": learned_words,
    }


def next_char_lesson(learned_chars: dict) -> int:
    """1-based number of the first character lesson that is not finished."""
    for i, lesson in enumerate(zh.char_lessons(), start=1):
        if any(c["c"] not in learned_chars for c in lesson):
            return i
    return len(zh.char_lessons())


class ZhBaseView(BaseView):
    skill = ""

    async def play_zh(self, text: str, slow: bool = False) -> None:
        from ...services.speech import synthesize

        try:
            data = await synthesize(self.settings, text, slow=slow, voice=self.settings.zh_voice or zh.DEFAULT_VOICE, provider="edge")
            await self.app.player.play(data)
        except SpeechError:
            self.toast("No se pudo reproducir el audio. Revisa tu conexión a internet.", error=True)
        except Exception as e:  # noqa: BLE001
            self.toast(f"Error de audio: {e}", error=True)

    def play_button(self, text: str, slow: bool = False, tooltip: str | None = None, size: int = 20) -> ft.Control:
        return ft.IconButton(
            ft.Icons.SLOW_MOTION_VIDEO_ROUNDED if slow else ft.Icons.VOLUME_UP_ROUNDED,
            icon_size=size,
            icon_color=ft.Colors.PRIMARY,
            tooltip=tooltip or ("Escuchar lento" if slow else "Escuchar"),
            on_click=lambda _: self.page.run_task(self.play_zh, text, slow),
        )

    def go_to(self, key: str, **kw):
        return lambda _: self.page.run_task(self.app.go, key, **kw)
