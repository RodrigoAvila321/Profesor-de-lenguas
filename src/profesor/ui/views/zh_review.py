"""Repaso: spaced repetition of learned characters (write them from memory) and words (meaning)."""

from __future__ import annotations

import random

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import ZhBaseView

SESSION_SIZE = 20
FREE_SIZE = 10
MAX_MISTAKES_OK = 3


class ZhReviewView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.session: dict | None = None
            self.rng = random.Random()
        super().prepare(**kwargs)
        if not self.session:
            self.render()

    def render(self) -> None:
        body = self._session_card() if self.session else self._overview()
        self.set(
            [
                zw.header("Repaso", "Repetición espaciada: lo que fallas vuelve pronto; lo que recuerdas, cada vez más tarde (1, 2, 4, 8 y 16 días).", ft.Icons.AUTORENEW_ROUNDED),
                body,
            ]
        )

    def _overview(self) -> ft.Control:
        due = self.db.zh_due(limit=500)
        chars_due = sum(d["kind"] == "char" for d in due)
        words_due = len(due) - chars_due
        n_chars = len(self.db.zh_learned("char"))
        n_words = len(self.db.zh_learned("word"))
        tiles = ft.ResponsiveRow(
            [
                ft.Container(col={"xs": 6, "md": 3}, content=w.kpi_tile("Para hoy", str(len(due)), "elementos", ft.Icons.TODAY_ROUNDED)),
                ft.Container(col={"xs": 6, "md": 3}, content=w.kpi_tile("Caracteres", str(chars_due), "a escribir de memoria", ft.Icons.DRAW_ROUNDED)),
                ft.Container(col={"xs": 6, "md": 3}, content=w.kpi_tile("Palabras", str(words_due), "a reconocer", ft.Icons.MENU_BOOK_ROUNDED)),
                ft.Container(col={"xs": 6, "md": 3}, content=w.kpi_tile("En tu mazo", str(n_chars + n_words), f"{n_chars} caracteres · {n_words} palabras", ft.Icons.STYLE_OUTLINED)),
            ],
            spacing=10,
            run_spacing=10,
        )
        if due:
            action = zw.note(
                f"Tienes {len(due)} elementos por repasar. Cada carácter se escribe de memoria y cada palabra se reconoce por su significado.",
                "info",
                ft.FilledButton(f"Empezar repaso ({min(len(due), SESSION_SIZE)})", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self._start, "due")),
            )
        elif n_chars + n_words:
            action = zw.note(
                "¡Al día! No tienes repasos pendientes hoy. Si quieres, haz una práctica libre con lo que ya aprendiste (no cambia tus fechas de repaso).",
                "ok",
                ft.OutlinedButton("Práctica libre", icon=ft.Icons.SHUFFLE_ROUNDED, on_click=lambda _: self.page.run_task(self._start, "free")),
            )
        else:
            action = zw.note(
                "Todavía no hay nada que repasar. Aprende caracteres en «Caracteres» o practica palabras en «Palabras»: se agregarán aquí automáticamente.",
                "tip",
                ft.FilledButton("Ir a Caracteres", icon=ft.Icons.DRAW_ROUNDED, on_click=self.go_to("zh_chars")),
            )
        return ft.Column([tiles, action], spacing=12)

    # ------------------------------------------------------------------ session
    async def _start(self, kind: str) -> None:
        if kind == "due":
            items = [{"kind": d["kind"], "key": d["item"]} for d in self.db.zh_due(limit=SESSION_SIZE)]
        else:
            pool = [{"kind": "char", "key": k} for k in self.db.zh_learned("char")] + [{"kind": "word", "key": k} for k in self.db.zh_learned("word")]
            self.rng.shuffle(pool)
            items = pool[:FREE_SIZE]
        items = [it for it in items if (zh.char_info(it["key"]) if it["kind"] == "char" else zh.word_info(it["key"]))]
        if not items:
            self.toast("No hay elementos para repasar.")
            return
        self.session = {"kind": kind, "items": items, "n": 0, "ok": 0, "answered": False, "failed": False}
        self.refresh()
        await self._prepare_item()

    def _item(self) -> dict:
        return self.session["items"][self.session["n"]]

    def _session_card(self) -> ft.Control:
        s = self.session
        total = len(s["items"])
        if s["n"] >= total:
            return w.card(
                ft.Column(
                    [
                        ft.Text("Repaso terminado", size=18, weight=ft.FontWeight.W_700),
                        ft.Text(f"{s['ok']}/{total} correctos", size=28, weight=ft.FontWeight.W_700, color=th.SUCCESS if s["ok"] >= total * 0.8 else th.WARNING),
                        zw.note("Lo que fallaste volverá mañana; lo que acertaste, más adelante." if s["kind"] == "due" else "Práctica libre terminada.", "ok"),
                        ft.FilledButton("Volver al resumen", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=lambda _: self._finish()),
                    ],
                    spacing=12,
                ),
                padding=22,
            )
        it = self._item()
        head = ft.Row([ft.Text("Repaso" if s["kind"] == "due" else "Práctica libre", size=18, weight=ft.FontWeight.W_700, expand=True), ft.Text(f"{s['n'] + 1} de {total} · {s['ok']} correctos", size=13, color=w.MUTED)])
        bar = ft.ProgressBar(value=s["n"] / total, bar_height=4, border_radius=2)
        self._next_btn = ft.FilledButton("Siguiente", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._next), visible=s["answered"])
        if it["kind"] == "char":
            c = zh.char_info(it["key"])
            if getattr(self, "_bench_for", None) != (id(s), s["n"]):
                self.bench = zw.Workbench(self.page, c["c"], size=260, on_complete=self._on_char_done, modes=("quiz",))
                self._bench_for = (id(s), s["n"])
                self.result_msg = None
            prompt = ft.Column(
                [
                    w.overline("Escribe de memoria"),
                    ft.Text(f"«{c['es']}»", size=22, weight=ft.FontWeight.W_700),
                    ft.Row([zw.colored_pinyin(c["py"], 20), self.play_button(c["c"])], spacing=4),
                    ft.Text("Escribe el carácter en el cuadro, trazo a trazo y en orden.", size=13, color=w.MUTED),
                    ft.OutlinedButton("No lo recuerdo", icon=ft.Icons.HELP_OUTLINE_ROUNDED, on_click=lambda _: self.page.run_task(self._give_up), visible=not s["answered"]),
                    self.result_msg or ft.Container(),
                    self._next_btn,
                ],
                spacing=10,
            )
            body = ft.ResponsiveRow(
                [
                    ft.Container(col={"xs": 12, "md": 5}, content=self.bench.control, alignment=ft.Alignment.TOP_CENTER),
                    ft.Container(col={"xs": 12, "md": 7}, content=prompt),
                ],
                spacing=18,
                run_spacing=18,
            )
        else:
            wd = zh.word_info(it["key"])
            pool = [x["es"] for x in zh.words()]
            options, answer = zw.shuffled_options(wd["es"], pool, 4, self.rng)
            prompt = ft.Row([ft.Text(wd["w"], size=54), ft.Column([ft.Text("¿Qué significa?", size=15, weight=ft.FontWeight.W_600)], tight=True), self.play_button(wd["w"])], spacing=18)
            body = ft.Column([zw.ChoiceRound(prompt, options, answer, self._on_word_answer, f"{wd['w']} ({wd['py']}) = {wd['es']}.", option_size=15), self._next_btn], spacing=12)
        return w.card(ft.Column([head, bar, body], spacing=14), padding=22)

    async def _prepare_item(self) -> None:
        if not self.session or self.session["n"] >= len(self.session["items"]):
            return
        it = self._item()
        if it["kind"] == "char":
            await self.bench.set_mode("quiz")
            await self.play_zh(it["key"])
        else:
            await self.play_zh(zh.word_info(it["key"])["w"])

    def _grade(self, ok: bool) -> None:
        s = self.session
        it = self._item()
        s["ok"] += int(ok)
        s["answered"] = True
        if s["kind"] == "due":
            self.db.zh_review(it["kind"], it["key"], ok)

    async def _on_char_done(self, mode: str, mistakes: int) -> None:
        if self.session["answered"]:
            return
        ok = mistakes <= MAX_MISTAKES_OK
        self._grade(ok)
        self.result_msg = zw.note("¡Correcto! Volverá más adelante." if ok else f"Lo completaste, pero con {mistakes} errores: volverá pronto.", "ok" if ok else "warn")
        self.refresh()

    async def _give_up(self) -> None:
        if self.session["answered"]:
            return
        self._grade(False)
        self.result_msg = zw.note("Mira cómo se escribe. Volverá en tu repaso de mañana.", "tip")
        self.refresh()
        await self.bench.set_mode("view")

    def _on_word_answer(self, ok: bool) -> None:
        self._grade(ok)
        self._next_btn.visible = True
        self.update()

    async def _next(self) -> None:
        s = self.session
        s["n"] += 1
        s["answered"] = False
        if s["n"] >= len(s["items"]):
            title = "Repaso diario" if s["kind"] == "due" else "Práctica libre de repaso"
            self.db.zh_log("review", title, {"score": s["ok"], "total": len(s["items"])})
        self.refresh()
        await self.app.scroll_top()
        await self._prepare_item()

    def _finish(self) -> None:
        self.session = None
        self.refresh()
