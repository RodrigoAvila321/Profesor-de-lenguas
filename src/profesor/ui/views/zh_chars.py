"""Caracteres: the 300 HSK 1 characters in lessons of six. Each one: watch, trace, write from memory."""

from __future__ import annotations

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import ZhBaseView, next_char_lesson

STEPS = [("1", "Ver"), ("2", "Calcar"), ("3", "De memoria"), ("4", "¡Listo!")]
MAX_MISTAKES_TO_LEARN = 4


class ZhCharsView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        if not self._built:
            learned = self.db.zh_learned("char")
            self.lesson = (kwargs.get("lesson") or next_char_lesson(learned)) - 1
            self.pos = self._first_pending(learned)
            self.step = 1
            self.last_mistakes: int | None = None
            self.bench = zw.Workbench(self.page, self._char()["c"], size=270, on_complete=self._on_complete, on_mode=self._on_mode)
            self._built = True
            self.render()
            self._autoplay = True
            return
        if kwargs.get("lesson"):
            self.lesson = kwargs["lesson"] - 1
            self.pos = self._first_pending(self.db.zh_learned("char"))
            self._load_char()
        self.render()
        self._autoplay = True

    async def on_show(self) -> None:
        if self._autoplay:
            self._autoplay = False
            await self.bench.set_mode("view")

    # ------------------------------------------------------------------ helpers
    @property
    def lessons(self) -> list[list[dict]]:
        return zh.char_lessons()

    def _char(self) -> dict:
        return self.lessons[self.lesson][self.pos]

    def _first_pending(self, learned: dict) -> int:
        for i, c in enumerate(self.lessons[self.lesson]):
            if c["c"] not in learned:
                return i
        return 0

    def _load_char(self) -> None:
        self.step = 1
        self.last_mistakes = None
        self.bench.set_char(self._char()["c"])

    # ------------------------------------------------------------------ render
    def render(self) -> None:
        learned = self.db.zh_learned("char")
        self.set(
            [
                zw.header("Caracteres", f"Los {len(zh.chars())} caracteres del HSK 1 en {len(self.lessons)} lecciones de 6. Míralos, cálcalos y escríbelos de memoria.", ft.Icons.DRAW_ROUNDED),
                self._lesson_bar(learned),
                self._studio(learned),
            ]
        )

    def _lesson_bar(self, learned: dict) -> ft.Control:
        options = []
        for i, lesson in enumerate(self.lessons):
            n = sum(c["c"] in learned for c in lesson)
            options.append(ft.DropdownOption(key=str(i), text=f"Lección {i + 1} · {' '.join(c['c'] for c in lesson)}  ({n}/{len(lesson)})"))
        chips = []
        for i, c in enumerate(self.lessons[self.lesson]):
            selected = i == self.pos
            is_learned = c["c"] in learned
            chips.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(c["c"], size=30, weight=ft.FontWeight.W_500),
                            ft.Row(
                                [ft.Text(c["py"], size=11, color=th.ACCENT, weight=ft.FontWeight.W_600), ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=12, color=th.SUCCESS, visible=is_learned)],
                                spacing=2,
                                alignment=ft.MainAxisAlignment.CENTER,
                            ),
                        ],
                        spacing=0,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    width=74,
                    padding=6,
                    border_radius=8,
                    bgcolor=ft.Colors.with_opacity(0.06, th.SUCCESS) if is_learned and not selected else ft.Colors.SURFACE_CONTAINER_LOWEST,
                    border=ft.Border.all(2 if selected else 1, th.ACCENT if selected else ft.Colors.OUTLINE_VARIANT),
                    ink=True,
                    on_click=lambda _, i=i: self.page.run_task(self._pick, i),
                )
            )
        return w.card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.IconButton(ft.Icons.CHEVRON_LEFT_ROUNDED, tooltip="Lección anterior", disabled=self.lesson == 0, on_click=lambda _: self.page.run_task(self._change_lesson, self.lesson - 1)),
                            ft.Dropdown(value=str(self.lesson), options=options, on_select=self._on_lesson, expand=True, dense=True),
                            ft.IconButton(ft.Icons.CHEVRON_RIGHT_ROUNDED, tooltip="Lección siguiente", disabled=self.lesson >= len(self.lessons) - 1, on_click=lambda _: self.page.run_task(self._change_lesson, self.lesson + 1)),
                        ],
                        spacing=6,
                    ),
                    ft.Row(chips, spacing=8, wrap=True, run_spacing=8),
                ],
                spacing=10,
            ),
            padding=14,
        )

    def _steps(self) -> ft.Control:
        pills = []
        for n, label in STEPS:
            k = int(n)
            active, done = k == self.step, k < self.step
            color = th.SUCCESS if done else (th.ACCENT if active else w.MUTED)
            pills.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                ft.Icon(ft.Icons.CHECK_ROUNDED, size=12, color=ft.Colors.WHITE) if done else ft.Text(n, size=11, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                                width=20,
                                height=20,
                                border_radius=10,
                                bgcolor=color,
                                alignment=ft.Alignment.CENTER,
                            ),
                            ft.Text(label, size=13, weight=ft.FontWeight.W_700 if active else None, color=color),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                    border_radius=16,
                    bgcolor=ft.Colors.with_opacity(0.08, color) if active else None,
                )
            )
        return ft.Row(pills, spacing=4, wrap=True)

    def _step_hint(self) -> ft.Control:
        c = self._char()
        if self.step == 1:
            return zw.note(
                f"Mira cómo se escribe {c['c']} trazo a trazo. Cuando estés listo, cálcalo sobre la guía.",
                "tip",
                ft.FilledButton("Paso 2: calcar", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._goto_step, 2)),
            )
        if self.step == 2:
            return zw.note("Dibuja cada trazo encima de la guía gris, en orden y en la dirección correcta. El trazo se vuelve negro cuando es correcto.", "info")
        if self.step == 3:
            extra = ""
            if self.last_mistakes is not None and self.last_mistakes > MAX_MISTAKES_TO_LEARN:
                extra = f" El intento anterior tuvo {self.last_mistakes} errores; inténtalo de nuevo (máximo {MAX_MISTAKES_TO_LEARN})."
            return zw.note("Ahora escríbelo sin guía, de memoria. Si te equivocas 3 veces en un trazo, verás una pista." + extra, "warn" if extra else "info")
        learned_all = all(x["c"] in self.db.zh_learned("char") for x in self.lessons[self.lesson])
        action = (
            ft.FilledButton("Siguiente lección", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._change_lesson, self.lesson + 1))
            if learned_all and self.lesson < len(self.lessons) - 1
            else ft.FilledButton("Siguiente carácter", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._next_char))
        )
        mistakes = self.last_mistakes or 0
        text = f"¡Aprendiste {c['c']}! " + ("Sin errores. " if mistakes == 0 else f"Con {mistakes} {'error' if mistakes == 1 else 'errores'}. ") + "Lo verás de nuevo en tu repaso de mañana."
        if learned_all:
            text += f" Completaste la lección {self.lesson + 1}."
        return zw.note(text, "ok", action)

    def _studio(self, learned: dict) -> ft.Control:
        c = self._char()
        alt = f"También se lee: {', '.join(c['alt'])}" if c.get("alt") else ""
        radical = c.get("radical", "")
        rad_py, rad_es = zh.component_info(radical) if radical else ("", "")
        facts = [
            self._fact("Trazos", str(c["strokes"])),
            self._fact("Radical", f"{radical}  {rad_es}".strip() if radical else "—"),
            self._fact("Lección", f"{c['lesson']} de {len(self.lessons)}"),
        ]
        parts = []
        if len(c.get("parts", [])) >= 2 and c.get("etym", {}).get("type") != "pictographic":
            for p in c["parts"]:
                py, es = zh.component_info(p)
                parts.append(
                    ft.Container(
                        content=ft.Row(
                            [ft.Text(p, size=22), ft.Column([ft.Text(py, size=11, color=th.ACCENT), ft.Text(es.split(";")[0], size=11, color=w.MUTED)], spacing=0, tight=True)],
                            spacing=6,
                            tight=True,
                        ),
                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        border_radius=8,
                    )
                )
        ety = zh.etymology_text(c) or ("Se compone de estas piezas:" if parts else "")
        word_rows = []
        for wd in zh.words_with_char(c["c"]):
            word_rows.append(
                ft.Row(
                    [
                        ft.Text(wd["w"], size=20, width=86),
                        ft.Column([zw.colored_pinyin(wd["py"], 13), ft.Text(wd["es"], size=12, color=w.MUTED)], spacing=0, expand=True, tight=True),
                        self.play_button(wd["w"], size=18),
                    ],
                    spacing=8,
                )
            )
        info = ft.Column(
            [
                self._steps(),
                ft.Row(
                    [
                        ft.Text(c["c"], size=56, weight=ft.FontWeight.W_500),
                        ft.Column(
                            [
                                ft.Row([zw.colored_pinyin(c["py"], 24), self.play_button(c["c"]), self.play_button(c["c"], slow=True)], spacing=0),
                                ft.Text(c["es"], size=18, weight=ft.FontWeight.W_700),
                                ft.Text(alt, size=12, color=w.MUTED, visible=bool(alt)),
                            ],
                            spacing=2,
                            expand=True,
                            tight=True,
                        ),
                    ],
                    spacing=16,
                ),
                ft.Row(facts, spacing=8, wrap=True, run_spacing=8),
                ft.Column(
                    [ft.Text("Cómo se forma", size=14, weight=ft.FontWeight.W_700), ft.Text(ety, size=13, color=w.MUTED), ft.Row(parts, wrap=True, spacing=8, run_spacing=8, visible=bool(parts))],
                    spacing=6,
                    visible=bool(ety or parts),
                ),
                ft.Column([ft.Text(f"Palabras del HSK 1 con {c['c']}", size=14, weight=ft.FontWeight.W_700)] + word_rows, spacing=4, visible=bool(word_rows)),
                self._step_hint(),
            ],
            spacing=12,
        )
        return w.card(
            ft.ResponsiveRow(
                [
                    ft.Container(col={"xs": 12, "md": 5}, content=self.bench.control, alignment=ft.Alignment.TOP_CENTER),
                    ft.Container(col={"xs": 12, "md": 7}, content=info),
                ],
                spacing=18,
                run_spacing=18,
            ),
            padding=20,
        )

    def _fact(self, label: str, value: str) -> ft.Control:
        return ft.Container(
            content=ft.Column([ft.Text(label.upper(), size=10, color=w.MUTED, weight=ft.FontWeight.W_600), ft.Text(value, size=14, weight=ft.FontWeight.W_600)], spacing=0, tight=True),
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border_radius=8,
        )

    # ------------------------------------------------------------------ actions
    async def _pick(self, i: int) -> None:
        self.pos = i
        self._load_char()
        self.refresh()
        await self.bench.set_mode("view")

    async def _change_lesson(self, i: int) -> None:
        if not 0 <= i < len(self.lessons):
            return
        self.lesson = i
        self.pos = self._first_pending(self.db.zh_learned("char"))
        self._load_char()
        self.refresh()
        await self.bench.set_mode("view")

    async def _on_lesson(self, e) -> None:
        await self._change_lesson(int(e.control.value))

    async def _next_char(self) -> None:
        learned = self.db.zh_learned("char")
        lesson = self.lessons[self.lesson]
        for k in list(range(self.pos + 1, len(lesson))) + list(range(0, self.pos)):
            if lesson[k]["c"] not in learned:
                await self._pick(k)
                return
        if self.lesson < len(self.lessons) - 1:
            await self._change_lesson(self.lesson + 1)
        else:
            await self._pick((self.pos + 1) % len(lesson))

    async def _goto_step(self, step: int) -> None:
        self.step = step
        self.refresh()
        if step == 2:
            await self.bench.set_mode("trace")
        elif step == 3:
            await self.bench.set_mode("quiz")

    def _on_mode(self, mode: str) -> None:
        """The learner picked a mode with the pad buttons: keep the step indicator in sync."""
        self.step = {"view": 1, "trace": 2, "quiz": 3}.get(mode, self.step)
        self.refresh()

    async def _on_complete(self, mode: str, mistakes: int) -> None:
        if mode == "trace":
            await self._goto_step(3)
            return
        if mode != "quiz":
            return
        self.last_mistakes = mistakes
        c = self._char()
        if mistakes <= MAX_MISTAKES_TO_LEARN:
            new = self.db.zh_learn("char", c["c"])
            if new:
                self.db.zh_log("chars", f"Carácter aprendido: {c['c']} ({c['py']})", {"mistakes": mistakes})
            lesson = self.lessons[self.lesson]
            learned = self.db.zh_learned("char")
            if new and all(x["c"] in learned for x in lesson):
                self.db.zh_log("chars", f"Lección {self.lesson + 1} de caracteres completada", {"score": len(lesson), "total": len(lesson)})
            self.step = 4
            self.refresh()
            self.bench.pad.show_full()
            await self.play_zh(c["c"])
        else:
            self.refresh()
            await self.bench.set_mode("quiz")
