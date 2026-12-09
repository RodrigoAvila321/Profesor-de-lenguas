"""Trazos: the eight basic strokes and the stroke-order rules, animated and practised on the pad."""

from __future__ import annotations

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from ..hanzi import HanziPad
from .zh_base import ZhBaseView


class ZhStrokesView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        if not self._built:
            first = zh.course()["strokes"][0]
            self.selected = ("stroke", 0)
            self.bench = zw.Workbench(self.page, first["char"], size=260, on_complete=self._on_complete, highlight={first["index"]})
        super().prepare(**kwargs)

    async def on_show(self) -> None:
        await self._play_selected()

    def render(self) -> None:
        c = zh.course()
        stroke_cards = [
            ft.Container(col={"xs": 6, "md": 3}, content=self._mini_card(s["char"], {s["index"]}, f"{s['name']} {s['pinyin']}", s["es"], ("stroke", i)))
            for i, s in enumerate(c["strokes"])
        ]
        rule_cards = [
            ft.Container(col={"xs": 6, "md": 4, "lg": 3}, content=self._mini_card(r["char"], set(), r["rule"], r["es"], ("rule", i)))
            for i, r in enumerate(c["stroke_rules"])
        ]
        self.info = ft.Container(content=self._info())
        self.set(
            [
                zw.header("Trazos", "Todos los caracteres se escriben con unos pocos trazos básicos y siguiendo reglas de orden fijas.", ft.Icons.GESTURE_ROUNDED),
                w.card(
                    ft.ResponsiveRow(
                        [
                            ft.Container(col={"xs": 12, "md": 5}, content=self.bench.control, alignment=ft.Alignment.TOP_CENTER),
                            ft.Container(col={"xs": 12, "md": 7}, content=self.info),
                        ],
                        spacing=18,
                        run_spacing=18,
                    ),
                    padding=20,
                ),
                w.section_title("Los 8 trazos básicos", ft.Icons.GESTURE_ROUNDED),
                ft.ResponsiveRow(stroke_cards, spacing=10, run_spacing=10),
                w.section_title("Reglas del orden de los trazos", ft.Icons.FORMAT_LIST_NUMBERED_ROUNDED),
                ft.ResponsiveRow(rule_cards, spacing=10, run_spacing=10),
            ]
        )

    def _mini_card(self, ch: str, highlight: set[int], title: str, subtitle: str, key: tuple) -> ft.Control:
        pad = HanziPad(ch, size=96, highlight=highlight)
        selected = key == self.selected
        done = self._is_done(key)
        return ft.Container(
            content=ft.Column(
                [
                    ft.Row([pad.control, ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=th.SUCCESS, size=18, visible=done)], vertical_alignment=ft.CrossAxisAlignment.START, spacing=4),
                    ft.Text(title, size=15, weight=ft.FontWeight.W_700),
                    ft.Text(subtitle, size=12, color=w.MUTED),
                ],
                spacing=6,
                tight=True,
            ),
            padding=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            border=ft.Border.all(2 if selected else 1, th.ACCENT if selected else ft.Colors.OUTLINE_VARIANT),
            border_radius=10,
            ink=True,
            on_click=lambda _, k=key: self.page.run_task(self._select, k),
        )

    def _is_done(self, key: tuple) -> bool:
        prog = self.db.zh_progress().get("strokes", {})
        c = zh.course()
        if key[0] == "stroke":
            return c["strokes"][key[1]]["name"] in prog.get("strokes", [])
        return c["stroke_rules"][key[1]]["rule"] in prog.get("rules", [])

    def _current(self) -> dict:
        kind, i = self.selected
        return zh.course()["strokes"][i] if kind == "stroke" else zh.course()["stroke_rules"][i]

    def _info(self) -> ft.Control:
        kind, _ = self.selected
        item = self._current()
        if kind == "stroke":
            return ft.Column(
                [
                    w.overline("Trazo básico"),
                    ft.Row([zw.hanzi_text(item["name"], 34), zw.colored_pinyin(item["pinyin"], 20), self.play_button(item["name"])], spacing=12),
                    ft.Text(item["es"], size=20, weight=ft.FontWeight.W_700),
                    ft.Text(item["how"], size=15),
                    zw.note(f"Aquí lo ves en azul dentro del carácter {item['char']}. Pulsa «Ver orden» para ver cómo se escribe todo el carácter, y luego cálcalo.", "tip"),
                    ft.OutlinedButton("Ver solo este trazo", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self._play_selected)),
                ],
                spacing=10,
            )
        info = zh.char_info(item["char"])
        return ft.Column(
            [
                w.overline("Regla de orden"),
                ft.Row([zw.hanzi_text(item["rule"], 28)], spacing=12),
                ft.Text(item["es"], size=20, weight=ft.FontWeight.W_700),
                ft.Text(item["detail"], size=15),
                ft.Row(
                    [
                        ft.Text("Ejemplo:", size=13, color=w.MUTED),
                        zw.hanzi_text(item["char"], 24),
                        zw.colored_pinyin(info["py"], 15) if info else ft.Container(),
                        ft.Text(f"«{info['es']}»" if info else "", size=13, color=w.MUTED),
                        self.play_button(item["char"]),
                    ],
                    spacing=8,
                    wrap=True,
                ),
                zw.note("Mira la animación y después elige «Calcar» o «De memoria» para practicar.", "tip"),
            ],
            spacing=10,
        )

    async def _select(self, key: tuple) -> None:
        self.selected = key
        item = self._current()
        self.bench.set_char(item["char"], {item["index"]} if key[0] == "stroke" else set())
        self.render()
        self.update()
        await self._play_selected()

    async def _play_selected(self) -> None:
        kind, _ = self.selected
        item = self._current()
        if kind == "stroke":
            await self.bench.animate_strokes([item["index"]])
            self.db.zh_update_progress("strokes", strokes=[item["name"]])
        else:
            await self.bench.set_mode("view")
            self.db.zh_update_progress("strokes", rules=[item["rule"]])

    async def _on_complete(self, mode: str, mistakes: int) -> None:
        kind, _ = self.selected
        item = self._current()
        if kind == "stroke":
            self.db.zh_update_progress("strokes", strokes=[item["name"]], practiced=[item["char"]])
        else:
            self.db.zh_update_progress("strokes", rules=[item["rule"]], practiced=[item["char"]])
        if mode == "quiz":
            self.db.zh_log("strokes", f"Trazos: escribiste {item['char']} de memoria", {"mistakes": mistakes})
