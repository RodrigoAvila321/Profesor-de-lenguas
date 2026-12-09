"""Pinyin y tonos: the sound system, explained in Spanish, with free audio and two listening drills."""

from __future__ import annotations

import random

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import DRILL_TARGET, ZhBaseView

SECTIONS = [
    ("tones", "Tonos", ft.Icons.GRAPHIC_EQ_ROUNDED),
    ("initials", "Consonantes", ft.Icons.TEXT_FIELDS_ROUNDED),
    ("finals", "Vocales", ft.Icons.FONT_DOWNLOAD_OUTLINED),
    ("rules", "Cambios de tono", ft.Icons.SWAP_HORIZ_ROUNDED),
    ("practice", "Práctica", ft.Icons.HEARING_ROUNDED),
]
ROUNDS = 10


class ZhPinyinView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.section = kwargs.get("section", "tones")
            self.drill: dict | None = None
            self.rng = random.Random()
        elif kwargs.get("section"):
            self.section = kwargs["section"]
        super().prepare(**kwargs)
        self._mark_seen()

    def _mark_seen(self) -> None:
        if self.section in ("tones", "initials", "finals", "rules"):
            self.db.zh_update_progress("pinyin", seen=[self.section])

    def render(self) -> None:
        selector = ft.SegmentedButton(
            selected=[self.section],
            segments=[ft.Segment(value=k, label=ft.Text(label), icon=ft.Icon(icon)) for k, label, icon in SECTIONS],
            on_change=self._on_section,
            show_selected_icon=False,
        )
        body = {
            "tones": self._tones,
            "initials": lambda: self._sound_grid(zh.course()["initials"], "Consonantes iniciales", "Cada sílaba china empieza (casi siempre) con una consonante. Fíjate en las parejas sin aire / con aire: b-p, d-t, g-k, j-q, zh-ch, z-c."),
            "finals": lambda: self._sound_grid(zh.course()["finals"], "Vocales y finales", "La parte final de la sílaba. Algunas se escriben abreviadas: iu = iou, ui = uei, un = uen."),
            "rules": self._rules,
            "practice": self._practice,
        }[self.section]()
        self.set(
            [
                zw.header("Pinyin y tonos", "El pinyin escribe los sonidos del chino con letras latinas. Cada sílaba tiene un tono que cambia su significado.", ft.Icons.GRAPHIC_EQ_ROUNDED),
                ft.Row([selector], scroll=ft.ScrollMode.AUTO),
                body,
            ]
        )

    async def _on_section(self, e) -> None:
        self.section = next(iter(e.control.selected), "tones")
        self.drill = None
        self._mark_seen()
        self.refresh()

    # ------------------------------------------------------------------ tones
    def _tones(self) -> ft.Control:
        tones = zh.course()["tones"]
        cards = []
        for t in tones:
            color = zw.TONE_COLORS[t["tone"]]
            cards.append(
                ft.Container(
                    col={"xs": 12, "md": 6, "lg": 4},
                    content=w.card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(t["mark"], size=40, weight=ft.FontWeight.W_700, color=color),
                                        zw.tone_contour(t["tone"], 72, 44),
                                        ft.Container(expand=True),
                                        w.tag(t["shape"], color),
                                    ],
                                    spacing=14,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                ft.Text(t["name"], size=16, weight=ft.FontWeight.W_700),
                                ft.Text(t["tip"], size=13, color=w.MUTED),
                                ft.Row(
                                    [
                                        zw.hanzi_text(t["example"], 30),
                                        ft.Column([zw.colored_pinyin(t["pinyin"], 18), ft.Text(t["meaning"], size=12, color=w.MUTED)], spacing=0, tight=True),
                                        ft.Container(expand=True),
                                        self.play_button(t["example"]),
                                    ],
                                    spacing=10,
                                ),
                            ],
                            spacing=8,
                        )
                    ),
                )
            )
        all_four = "，".join(t["example"] for t in tones[:4])
        return ft.Column(
            [
                zw.note(
                    "El mandarín tiene 4 tonos y un tono neutro. La misma sílaba «ma» significa «mamá», «cáñamo», «caballo» o «regañar» según el tono. Las líneas muestran cómo sube o baja la voz (de 1, grave, a 5, agudo).",
                    "tip",
                    ft.OutlinedButton(content=ft.Text("Escuchar mā · má · mǎ · mà", style=th.text_style(weight=ft.FontWeight.W_600)), icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self.play_zh, all_four, True)),
                ),
                ft.ResponsiveRow(cards, spacing=12, run_spacing=12),
                zw.note("Cuando domines los tonos, ve a «Práctica» y pon a prueba tu oído.", "info"),
            ],
            spacing=14,
        )

    # ------------------------------------------------------------------ initials / finals
    def _sound_grid(self, items: list[dict], title: str, intro: str) -> ft.Control:
        cards = []
        for it in items:
            cards.append(
                ft.Container(
                    col={"xs": 6, "md": 4, "lg": 3},
                    content=w.card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(it["p"], size=26, weight=ft.FontWeight.W_700, color=th.ACCENT),
                                        ft.Container(expand=True),
                                        zw.hanzi_text(it["ex"], 22),
                                        self.play_button(it["ex"], size=18),
                                    ],
                                    spacing=4,
                                ),
                                ft.Text(it["tip"], size=12, color=w.MUTED),
                                zw.colored_pinyin(it["py"], 14),
                            ],
                            spacing=4,
                        ),
                        padding=14,
                    ),
                )
            )
        return ft.Column([w.section_title(title, ft.Icons.RECORD_VOICE_OVER_ROUNDED), zw.note(intro), ft.ResponsiveRow(cards, spacing=10, run_spacing=10)], spacing=12)

    # ------------------------------------------------------------------ rules
    def _rules(self) -> ft.Control:
        cards = []
        for r in zh.course()["tone_rules"]:
            cards.append(
                w.card(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(r["title"], size=16, weight=ft.FontWeight.W_700),
                                    ft.Text(r["rule"], size=14),
                                    ft.Row(
                                        [
                                            zw.hanzi_text(r["example"], 28),
                                            ft.Column(
                                                [
                                                    ft.Row([ft.Text("Se escribe:", size=12, color=w.MUTED), zw.colored_pinyin(r["written"], 15)], spacing=6),
                                                    ft.Row([ft.Text("Se dice:", size=12, color=w.MUTED), zw.colored_pinyin(r["said"], 15)], spacing=6),
                                                ],
                                                spacing=0,
                                                tight=True,
                                            ),
                                            ft.Text(f"«{r['meaning']}»", size=13, color=w.MUTED, italic=True),
                                        ],
                                        spacing=14,
                                        wrap=True,
                                    ),
                                ],
                                spacing=6,
                                expand=True,
                            ),
                            self.play_button(r["example"]),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
            )
        return ft.Column([zw.note("En la conversación algunos tonos cambian según la sílaba que sigue. No tienes que memorizarlo hoy: basta con reconocerlo cuando lo escuches.")] + cards, spacing=12)

    # ------------------------------------------------------------------ practice
    def _practice(self) -> ft.Control:
        if self.drill:
            return self._drill_card()
        best = self.db.zh_progress().get("pinyin", {})
        return ft.ResponsiveRow(
            [
                ft.Container(
                    col={"xs": 12, "md": 6},
                    content=self._drill_intro(
                        "¿Qué tono escuchaste?",
                        "Escucha una sílaba y elige su tono. Entrena el oído con los 4 tonos.",
                        ft.Icons.GRAPHIC_EQ_ROUNDED,
                        best.get("best_tone", 0),
                        "tone",
                    ),
                ),
                ft.Container(
                    col={"xs": 12, "md": 6},
                    content=self._drill_intro(
                        "Escucha y elige el pinyin",
                        "Escucha una palabra del HSK 1 y elige cómo se escribe en pinyin, con sus tonos.",
                        ft.Icons.HEARING_ROUNDED,
                        best.get("best_listen", 0),
                        "listen",
                    ),
                ),
            ],
            spacing=12,
            run_spacing=12,
        )

    def _drill_intro(self, title: str, text: str, icon, best: int, kind: str) -> ft.Control:
        return w.card(
            ft.Column(
                [
                    ft.Row([ft.Icon(icon, color=th.ACCENT), ft.Text(title, size=17, weight=ft.FontWeight.W_700)], spacing=8),
                    ft.Text(text, size=14, color=w.MUTED),
                    ft.Text(f"Mejor resultado: {best}/{ROUNDS}" + (" · dominado" if best >= DRILL_TARGET else ""), size=13, color=th.SUCCESS if best >= DRILL_TARGET else w.MUTED),
                    ft.FilledButton("Empezar (10 preguntas)", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self._start_drill, kind)),
                ],
                spacing=10,
            ),
            padding=20,
        )

    def _make_round(self, kind: str) -> dict:
        if kind == "tone":
            drill = self.rng.choice(zh.course()["tone_drills"])
            choices = [i for i, c in enumerate(drill["chars"]) if c]
            k = self.rng.choice(choices)
            return {"audio": drill["chars"][k], "options": drill["pinyin"], "answer": k, "explain": f"Era {drill['chars'][k]} ({drill['pinyin'][k]}), {zh.TONE_NAMES[k + 1]}."}
        pool = [x for x in zh.words() if zh.tones_of(x["py"]) and len(x["w"]) <= 3]
        word = self.rng.choice(pool)
        options = [word["py"]] + zh.pinyin_variants(word["py"], 3, self.rng)
        self.rng.shuffle(options)
        return {"audio": word["w"], "options": options, "answer": options.index(word["py"]), "explain": f"{word['w']} = {word['py']}: {word['es']}."}

    async def _start_drill(self, kind: str) -> None:
        self.drill = {"kind": kind, "n": 0, "score": 0, "round": self._make_round(kind), "answered": False}
        self.refresh()
        await self.play_zh(self.drill["round"]["audio"])

    def _drill_card(self) -> ft.Control:
        d = self.drill
        title = "¿Qué tono escuchaste?" if d["kind"] == "tone" else "Escucha y elige el pinyin"
        if d["n"] >= ROUNDS:
            score = d["score"]
            return w.card(
                ft.Column(
                    [
                        ft.Text(title, size=18, weight=ft.FontWeight.W_700),
                        ft.Text(f"Resultado: {score}/{ROUNDS}", size=28, weight=ft.FontWeight.W_700, color=th.SUCCESS if score >= DRILL_TARGET else th.WARNING),
                        zw.note("¡Muy bien! Tu oído ya distingue los tonos." if score >= DRILL_TARGET else "Sigue practicando: repasa la sección «Tonos» y vuelve a intentarlo.", "ok" if score >= DRILL_TARGET else "tip"),
                        ft.Row(
                            [
                                ft.FilledButton("Otra vez", icon=ft.Icons.REPLAY_ROUNDED, on_click=lambda _: self.page.run_task(self._start_drill, d["kind"])),
                                ft.TextButton("Volver a la práctica", on_click=lambda _: self._end_drill()),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=12,
                ),
                padding=22,
            )
        r = d["round"]
        prompt = ft.Row(
            [
                ft.FilledTonalButton("Escuchar", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_zh, r["audio"])),
                ft.OutlinedButton("Lento", icon=ft.Icons.SLOW_MOTION_VIDEO_ROUNDED, on_click=lambda _: self.page.run_task(self.play_zh, r["audio"], True)),
            ],
            spacing=10,
        )
        question = zw.ChoiceRound(prompt, r["options"], r["answer"], self._on_answer, r["explain"], option_size=20)
        next_btn = ft.FilledButton("Siguiente", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self._next_round), visible=d["answered"])
        self._next_btn = next_btn
        return w.card(
            ft.Column(
                [
                    ft.Row([ft.Text(title, size=18, weight=ft.FontWeight.W_700, expand=True), ft.Text(f"Pregunta {d['n'] + 1} de {ROUNDS} · {d['score']} correctas", size=13, color=w.MUTED)]),
                    ft.ProgressBar(value=d["n"] / ROUNDS, bar_height=4, border_radius=2),
                    question,
                    next_btn,
                ],
                spacing=14,
            ),
            padding=22,
        )

    def _on_answer(self, ok: bool) -> None:
        self.drill["score"] += int(ok)
        self.drill["answered"] = True
        self._next_btn.visible = True
        self.update()

    async def _next_round(self) -> None:
        d = self.drill
        d["n"] += 1
        d["answered"] = False
        if d["n"] >= ROUNDS:
            key = "best_tone" if d["kind"] == "tone" else "best_listen"
            self.db.zh_update_progress("pinyin", **{key: d["score"]})
            title = "Práctica de tonos" if d["kind"] == "tone" else "Práctica: escucha y elige el pinyin"
            self.db.zh_log("pinyin", title, {"score": d["score"], "total": ROUNDS})
            self.refresh()
            return
        d["round"] = self._make_round(d["kind"])
        self.refresh()
        await self.play_zh(d["round"]["audio"])

    def _end_drill(self) -> None:
        self.drill = None
        self.refresh()
