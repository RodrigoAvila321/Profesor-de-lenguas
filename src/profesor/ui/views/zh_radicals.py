"""Radicales: frequent components with their meaning, a memory hook and HSK 1 examples."""

from __future__ import annotations

import random

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import DRILL_TARGET, ZhBaseView

QUIZ_ROUNDS = 10


def _pad_char(r: dict) -> str:
    """Character drawn on the pad (some variant shapes have no stroke data: use the full form)."""
    if zh.stroke_data(r["r"]):
        return r["r"]
    return r["full"] if zh.stroke_data(r["full"]) else r["r"]


class ZhRadicalsView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.index = 0
            self.quiz: dict | None = None
            self.rng = random.Random()
            self.bench = zw.Workbench(self.page, _pad_char(zh.course()["radicals"][0]), size=220)
        self._mark_seen()
        super().prepare(**kwargs)

    async def on_show(self) -> None:
        if not self.quiz:
            await self.bench.set_mode("view")

    def _mark_seen(self) -> None:
        self.db.zh_update_progress("radicals", seen=[zh.course()["radicals"][self.index]["r"]])

    def render(self) -> None:
        rads = zh.course()["radicals"]
        seen = set(self.db.zh_progress().get("radicals", {}).get("seen", []))
        grid = []
        for i, r in enumerate(rads):
            selected = i == self.index
            grid.append(
                ft.Container(
                    col={"xs": 4, "md": 3, "lg": 2},
                    content=ft.Container(
                        content=ft.Column(
                            [
                                ft.Row(
                                    [ft.Text(r["r"], size=30, weight=ft.FontWeight.W_500), ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=14, color=th.SUCCESS, visible=r["r"] in seen)],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    vertical_alignment=ft.CrossAxisAlignment.START,
                                ),
                                ft.Text(r["es"], size=12, color=w.MUTED, max_lines=2),
                            ],
                            spacing=2,
                            tight=True,
                        ),
                        padding=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
                        border=ft.Border.all(2 if selected else 1, th.ACCENT if selected else ft.Colors.OUTLINE_VARIANT),
                        border_radius=8,
                        ink=True,
                        on_click=lambda _, i=i: self.page.run_task(self._select, i),
                    ),
                )
            )
        top = self._quiz_card() if self.quiz else self._detail()
        best = self.db.zh_progress().get("radicals", {}).get("best_quiz", 0)
        self.set(
            [
                zw.header("Radicales", "Los radicales son las piezas que se repiten dentro de los caracteres. Suelen indicar de qué trata la palabra.", ft.Icons.EXTENSION_ROUNDED),
                top,
                ft.Row(
                    [
                        w.section_title(f"{len(rads)} radicales frecuentes · vistos {len(seen & {r['r'] for r in rads})}", ft.Icons.GRID_VIEW_ROUNDED),
                        ft.Container(expand=True),
                        ft.Text(f"Mejor prueba: {best}/{QUIZ_ROUNDS}", size=13, color=w.MUTED),
                        ft.FilledTonalButton("Ponte a prueba", icon=ft.Icons.QUIZ_ROUNDED, on_click=lambda _: self.page.run_task(self._start_quiz)),
                    ],
                    spacing=10,
                ),
                ft.ResponsiveRow(grid, spacing=8, run_spacing=8),
            ]
        )

    def _detail(self) -> ft.Control:
        r = zh.course()["radicals"][self.index]
        examples = []
        for ch in r["examples"]:
            info = zh.char_info(ch)
            if not info:
                continue
            examples.append(
                ft.Container(
                    content=ft.Column(
                        [ft.Text(ch, size=26), ft.Text(info["py"], size=12, color=th.ACCENT, weight=ft.FontWeight.W_600), ft.Text(info["es"].split(";")[0], size=11, color=w.MUTED, max_lines=1, width=84, text_align=ft.TextAlign.CENTER)],
                        spacing=0,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=8,
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    border_radius=8,
                    ink=True,
                    tooltip="Escuchar",
                    on_click=lambda _, c=ch: self.page.run_task(self.play_zh, c),
                )
            )
        full = f" · forma completa: {r['full']}" if r["full"] != r["r"] else ""
        info = ft.Column(
            [
                w.overline(f"Radical {self.index + 1} de {len(zh.course()['radicals'])}"),
                ft.Row([zw.hanzi_text(r["r"], 44), ft.Column([zw.colored_pinyin(r["pinyin"], 18), ft.Text(full.strip(" ·"), size=12, color=w.MUTED, visible=bool(full))], spacing=0, tight=True)], spacing=14),
                ft.Text(r["es"].capitalize(), size=22, weight=ft.FontWeight.W_700),
                zw.note(r["hint"], "tip"),
                ft.Text("Aparece en estos caracteres del HSK 1:" if examples else "En el HSK 1 aparece sobre todo como carácter propio.", size=13, color=w.MUTED),
                ft.Row(examples, wrap=True, spacing=8, run_spacing=8),
                ft.Row(
                    [
                        ft.OutlinedButton("Anterior", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=lambda _: self.page.run_task(self._select, max(0, self.index - 1)), disabled=self.index == 0),
                        ft.FilledButton("Siguiente", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._select, min(len(zh.course()["radicals"]) - 1, self.index + 1))),
                    ],
                    spacing=10,
                ),
            ],
            spacing=10,
        )
        return w.card(
            ft.ResponsiveRow(
                [
                    ft.Container(col={"xs": 12, "md": 4}, content=self.bench.control, alignment=ft.Alignment.TOP_CENTER),
                    ft.Container(col={"xs": 12, "md": 8}, content=info),
                ],
                spacing=18,
                run_spacing=18,
            ),
            padding=20,
        )

    async def _select(self, i: int) -> None:
        self.quiz = None
        self.index = i
        self._mark_seen()
        self.bench.set_char(_pad_char(zh.course()["radicals"][i]))
        self.refresh()
        await self.bench.set_mode("view")

    # ------------------------------------------------------------------ quiz
    async def _start_quiz(self) -> None:
        rads = zh.course()["radicals"]
        order = list(range(len(rads)))
        self.rng.shuffle(order)
        self.quiz = {"order": order[:QUIZ_ROUNDS], "n": 0, "score": 0, "answered": False}
        self.refresh()
        await self.app.scroll_top()

    def _quiz_card(self) -> ft.Control:
        q = self.quiz
        rads = zh.course()["radicals"]
        if q["n"] >= len(q["order"]):
            score, total = q["score"], len(q["order"])
            return w.card(
                ft.Column(
                    [
                        ft.Text("Prueba de radicales", size=18, weight=ft.FontWeight.W_700),
                        ft.Text(f"Resultado: {score}/{total}", size=28, weight=ft.FontWeight.W_700, color=th.SUCCESS if score >= DRILL_TARGET else th.WARNING),
                        ft.Row(
                            [
                                ft.FilledButton("Otra vez", icon=ft.Icons.REPLAY_ROUNDED, on_click=lambda _: self.page.run_task(self._start_quiz)),
                                ft.TextButton("Volver a los radicales", on_click=lambda _: self.page.run_task(self._select, self.index)),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=12,
                ),
                padding=22,
            )
        r = rads[q["order"][q["n"]]]
        pool = [x["es"] for x in rads]
        options, answer = zw.shuffled_options(r["es"], pool, 4, self.rng)
        prompt = ft.Row([ft.Text(r["r"], size=64), ft.Text("¿Qué significa este radical?", size=16, weight=ft.FontWeight.W_600)], spacing=20)
        self._next_btn = ft.FilledButton("Siguiente", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self._next(), visible=False)
        return w.card(
            ft.Column(
                [
                    ft.Row([ft.Text("Prueba de radicales", size=18, weight=ft.FontWeight.W_700, expand=True), ft.Text(f"Pregunta {q['n'] + 1} de {len(q['order'])}", size=13, color=w.MUTED)]),
                    ft.ProgressBar(value=q["n"] / len(q["order"]), bar_height=4, border_radius=2),
                    zw.ChoiceRound(prompt, options, answer, self._on_answer, f"{r['r']} = {r['es']}. {r['hint']}"),
                    self._next_btn,
                ],
                spacing=14,
            ),
            padding=22,
        )

    def _on_answer(self, ok: bool) -> None:
        self.quiz["score"] += int(ok)
        self._next_btn.visible = True
        self.update()

    def _next(self) -> None:
        q = self.quiz
        q["n"] += 1
        if q["n"] >= len(q["order"]):
            self.db.zh_update_progress("radicals", best_quiz=q["score"])
            self.db.zh_log("radicals", "Prueba de radicales", {"score": q["score"], "total": len(q["order"])})
        self.refresh()
