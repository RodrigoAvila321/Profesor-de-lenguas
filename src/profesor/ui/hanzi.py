"""Writing pad for Chinese characters.

Draws a character on a rice-paper grid (米字格) from Make Me a Hanzi stroke outlines, animates
the stroke order and lets the learner write each stroke with the mouse, trackpad or pen. Every
stroke is checked (position, direction, length, shape and order) with `services.zh.stroke_matches`.
"""

from __future__ import annotations

import asyncio
from typing import Callable

import flet as ft
import flet.canvas as cv

from ..services import zh
from . import theme as th

PAPER = "#FFFDF7"
GRID = "#E3B5B5"
OUTLINE = "#DCE2EA"
INK = "#1E293B"
HINT = ft.Colors.with_opacity(0.35, th.ACCENT)
USER_INK = "#B42318"

EventHandler = Callable[[str, dict], None]


def _round(v: float) -> float:
    return round(v, 1)


def path_elements(d: str, size: float) -> list:
    els: list = []
    for cmd in zh.parse_path(d):
        op = cmd[0]
        if op == "M":
            x, y = zh.to_screen(cmd[1], cmd[2], size)
            els.append(cv.Path.MoveTo(_round(x), _round(y)))
        elif op == "L":
            x, y = zh.to_screen(cmd[1], cmd[2], size)
            els.append(cv.Path.LineTo(_round(x), _round(y)))
        elif op == "Q":
            cx, cy = zh.to_screen(cmd[1], cmd[2], size)
            x, y = zh.to_screen(cmd[3], cmd[4], size)
            els.append(cv.Path.QuadraticTo(_round(cx), _round(cy), _round(x), _round(y)))
        elif op == "C":
            c1x, c1y = zh.to_screen(cmd[1], cmd[2], size)
            c2x, c2y = zh.to_screen(cmd[3], cmd[4], size)
            x, y = zh.to_screen(cmd[5], cmd[6], size)
            els.append(cv.Path.CubicTo(_round(c1x), _round(c1y), _round(c2x), _round(c2y), _round(x), _round(y)))
        elif op == "Z":
            els.append(cv.Path.Close())
    return els


def _fill(d: str, size: float, color) -> cv.Path:
    return cv.Path(path_elements(d, size), paint=ft.Paint(color=color, style=ft.PaintingStyle.FILL))


def grid_shapes(size: float) -> list:
    dash = ft.Paint(color=GRID, stroke_width=1, style=ft.PaintingStyle.STROKE, stroke_dash_pattern=[5, 5])
    solid = ft.Paint(color=GRID, stroke_width=1.5, style=ft.PaintingStyle.STROKE)
    m = size / 2
    return [
        cv.Line(0, m, size, m, paint=dash),
        cv.Line(m, 0, m, size, paint=dash),
        cv.Line(0, 0, size, size, paint=dash),
        cv.Line(size, 0, 0, size, paint=dash),
        cv.Rect(0.75, 0.75, size - 1.5, size - 1.5, paint=solid),
    ]


class HanziPad:
    """One character on a square pad. Modes: "view" (show/animate), "trace" (outline visible), "quiz" (from memory)."""

    def __init__(
        self,
        ch: str,
        size: int = 280,
        on_event: EventHandler | None = None,
        leniency: float = 1.1,
        highlight: set[int] | None = None,
        hint_after: int = 3,
    ):
        self.size = size
        self.on_event = on_event
        self.leniency = leniency
        self.hint_after = hint_after
        self.canvas = cv.Canvas(width=size, height=size, shapes=[])
        self.detector = ft.GestureDetector(
            content=self.canvas,
            on_pan_start=self._pan_start,
            on_pan_update=self._pan_update,
            on_pan_end=self._pan_end,
            drag_interval=12,
            mouse_cursor=ft.MouseCursor.PRECISE,
        )
        self.control = ft.Container(
            content=self.detector,
            width=size,
            height=size,
            bgcolor=PAPER,
            border_radius=6,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        )
        self._grid = grid_shapes(size)
        self._anim_token = 0
        self._points: list[tuple[float, float]] = []
        self.set_char(ch, highlight)

    # ------------------------------------------------------------------ state
    def set_char(self, ch: str, highlight: set[int] | None = None) -> None:
        self.ch = ch
        data = zh.stroke_data(ch)
        self.available = data is not None
        self.strokes: list[str] = data["s"] if data else []
        self.medians: list = data["m"] if data else []
        self.n = len(self.strokes)
        self.highlight = set(highlight or [])
        self._outline = [_fill(d, self.size, OUTLINE) for d in self.strokes]
        self._ink = [_fill(d, self.size, INK) for d in self.strokes]
        self._accent = [_fill(d, self.size, th.ACCENT) for d in self.strokes]
        self._hint = [_fill(d, self.size, HINT) for d in self.strokes]
        self.mode = "view"
        self.done = self.n
        self.misses = 0
        self.mistakes = 0
        self.hinting = False
        self._anim_shape = None
        self._ink_shape = None
        self._anim_token += 1
        self._compose()

    @property
    def interactive(self) -> bool:
        return self.mode in ("trace", "quiz") and self.done < self.n

    def _compose(self) -> None:
        shapes = list(self._grid)
        if not self.available:
            shapes.append(cv.Text(self.size / 2, self.size / 2, self.ch, alignment=ft.Alignment.CENTER, style=ft.TextStyle(size=self.size * 0.7, color=INK)))
            self.canvas.shapes = shapes
            return
        show_outline = self.mode == "trace" or (self.mode == "view" and self.done < self.n)
        if show_outline:
            shapes += self._outline
        for i in range(min(self.done, self.n)):
            shapes.append(self._accent[i] if i in self.highlight else self._ink[i])
        if self.hinting and self.done < self.n:
            shapes.append(self._hint[self.done])
        if self._anim_shape is not None:
            shapes.append(self._anim_shape)
        if self._ink_shape is not None:
            shapes.append(self._ink_shape)
        self.canvas.shapes = shapes

    def refresh(self) -> None:
        self._compose()
        try:
            self.canvas.update()
        except Exception:  # noqa: BLE001 - not mounted yet
            pass

    def _emit(self, event: str, **info) -> None:
        if self.on_event:
            self.on_event(event, info)

    # ------------------------------------------------------------------ modes
    def show_full(self) -> None:
        self._anim_token += 1
        self.mode, self.done, self.hinting = "view", self.n, False
        self._anim_shape = self._ink_shape = None
        self.refresh()

    def start_trace(self) -> None:
        self._start("trace")

    def start_quiz(self) -> None:
        self._start("quiz")

    def _start(self, mode: str) -> None:
        self._anim_token += 1
        self.mode, self.done, self.misses, self.mistakes, self.hinting = mode, 0, 0, 0, False
        self._anim_shape = self._ink_shape = None
        self.refresh()

    def show_hint(self) -> None:
        if self.interactive:
            self.hinting = True
            self.refresh()

    async def animate(self, only: list[int] | None = None, speed: float = 1.0) -> None:
        """Stroke-order animation: a brush follows each stroke's median, then the stroke is inked."""
        if not self.available:
            return
        self._anim_token += 1
        token = self._anim_token
        self.mode, self.hinting = "view", False
        order = only if only is not None else list(range(self.n))
        self.done = 0 if only is None else self.n
        self._ink_shape = None
        brush = max(6.0, self.size * 0.075)
        for i in order:
            pts = [zh.to_screen(x, y, self.size) for x, y in self.medians[i]]
            frames = max(6, min(26, int(zh.median_length(self.medians[i]) / 28 / speed)))
            for f in range(1, frames + 1):
                if token != self._anim_token:
                    return
                part = zh.partial_polyline(pts, f / frames)
                self._anim_shape = cv.Points(
                    points=[(_round(x), _round(y)) for x, y in part],
                    point_mode=cv.PointMode.POLYGON,
                    paint=ft.Paint(color=th.ACCENT, stroke_width=brush, style=ft.PaintingStyle.STROKE, stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND),
                )
                self.refresh()
                await asyncio.sleep(0.018 / speed)
            self._anim_shape = None
            if only is None:
                self.done = i + 1
            self.refresh()
            await asyncio.sleep(0.16 / speed)
        if token == self._anim_token:
            self.done = self.n
            self.refresh()

    # ------------------------------------------------------------------ drawing
    def _ink_paint(self) -> ft.Paint:
        return ft.Paint(color=USER_INK, stroke_width=max(4.0, self.size * 0.02), style=ft.PaintingStyle.STROKE, stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND)

    def _pan_start(self, e) -> None:
        if not self.interactive:
            return
        p = e.local_position
        self._points = [(p.x, p.y)]
        self._ink_shape = cv.Points(points=[(p.x, p.y)], point_mode=cv.PointMode.POLYGON, paint=self._ink_paint())
        self.refresh()

    def _pan_update(self, e) -> None:
        if not self.interactive or not self._points:
            return
        p = e.local_position
        self._points.append((p.x, p.y))
        if self._ink_shape is not None:
            self._ink_shape.points = [(_round(x), _round(y)) for x, y in self._points]
            try:
                self.canvas.update()
            except Exception:  # noqa: BLE001
                pass

    def _pan_end(self, e) -> None:
        if not self.interactive or len(self._points) < 2:
            self._points = []
            self._ink_shape = None
            self.refresh()
            return
        pts = [zh.to_data(x, y, self.size) for x, y in self._points]
        self._points = []
        self._ink_shape = None
        self.submit_stroke(pts)

    def submit_stroke(self, data_points: list[tuple[float, float]]) -> bool:
        """Check one stroke given in data coordinates (also used by tests)."""
        k = self.done
        res = zh.stroke_matches(data_points, self.medians, k, leniency=self.leniency, outline_visible=self.mode == "trace")
        if res.is_match:
            self.done += 1
            self.misses = 0
            self.hinting = False
            self.refresh()
            self._emit("stroke_ok", index=k, total=self.n)
            if self.done >= self.n:
                self._emit("complete", mistakes=self.mistakes, total=self.n)
            return True
        self.misses += 1
        self.mistakes += 1
        if self.misses >= self.hint_after:
            self.hinting = True
        self.refresh()
        self._emit("stroke_bad", index=k, backwards=res.backwards, misses=self.misses, total=self.n, hint=self.hinting)
        return False
