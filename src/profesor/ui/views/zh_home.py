"""Panel of the Chinese course: KPIs, the five-stage route and the recommended next step."""

from __future__ import annotations

import json

import flet as ft

from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import STAGES, ZhBaseView, course_progress, next_char_lesson, spanish_date

METHOD = [
    ("1", "Escucha y di los tonos", "El pinyin escribe los sonidos con letras latinas; el tono cambia el significado."),
    ("2", "Aprende los trazos y su orden", "Todo carácter se escribe con unos pocos trazos básicos y reglas fijas."),
    ("3", "Reconoce los radicales", "Los componentes que se repiten te dan pistas del significado y del sonido."),
    ("4", "Mira, calca y escribe de memoria", "Cada carácter: animación, calco sobre la guía y escritura sin ayuda."),
    ("5", "Repasa en el momento justo", "La repetición espaciada te devuelve lo que olvidas antes de que se borre."),
]


class ZhHomeView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        self._built = True
        self.render()

    def render(self) -> None:
        prog = course_progress(self.db)
        due = self.db.zh_due_count()
        controls: list[ft.Control] = [self._banner(prog, due), self._next_step(prog, due)]
        controls.append(
            ft.ResponsiveRow(
                [
                    ft.Container(col={"xs": 12, "lg": 7}, content=self._route(prog)),
                    ft.Container(col={"xs": 12, "lg": 5}, content=self._method()),
                ],
                spacing=12,
                run_spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.START,
            )
        )
        recent = self.db.recent_activities(6, language="zh")
        if recent:
            controls.append(self._recent(recent))
        self.set(controls)

    def _banner(self, prog: dict, due: int) -> ft.Control:
        streak = self.db.streak()
        kpis = [
            ("Caracteres", f"{prog['n_chars']}/{len(zh.chars())}", "aprendidos", ft.Icons.DRAW_ROUNDED),
            ("Palabras", f"{prog['n_words']}/{len(zh.words())}", "aprendidas", ft.Icons.MENU_BOOK_ROUNDED),
            ("Repasos hoy", str(due), "pendientes", ft.Icons.AUTORENEW_ROUNDED),
            ("Racha", f"{streak} {'día' if streak == 1 else 'días'}", "de práctica seguida", ft.Icons.TRENDING_UP_ROUNDED),
        ]
        return ft.Container(
            content=ft.Column(
                [
                    w.overline(spanish_date(), ft.Colors.with_opacity(0.7, ft.Colors.WHITE)),
                    ft.Row(
                        [
                            ft.Text("中文", size=30, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                            ft.Text("Chino mandarín", size=28, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                        ],
                        spacing=12,
                    ),
                    ft.Text("Ruta desde cero · HSK 1 · caracteres simplificados", size=14, color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE)),
                    ft.Container(height=6),
                    ft.ResponsiveRow(
                        [ft.Container(col={"xs": 6, "md": 3}, content=w.kpi_tile(label, value, caption, icon, on_dark=True)) for label, value, caption, icon in kpis],
                        spacing=10,
                        run_spacing=10,
                    ),
                ],
                spacing=4,
            ),
            bgcolor=th.NAVY,
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=24, vertical=22),
        )

    def _recommend(self, prog: dict, due: int) -> tuple[str, str, str, dict]:
        """(title, explanation, view key, kwargs) of the most useful next activity."""
        if due >= 5:
            return "Haz tu repaso de hoy", f"Tienes {due} elementos por repasar. Repasarlos ahora evita que se olviden.", "zh_review", {}
        if prog["pinyin"] < 0.5:
            return "Empieza por los tonos", "Aprende a escuchar y reconocer los 4 tonos antes de escribir.", "zh_pinyin", {}
        if prog["strokes"] < 0.5:
            return "Aprende los trazos básicos", "Conoce los 8 trazos y las reglas de orden: son la base de todos los caracteres.", "zh_strokes", {}
        if prog["radicals"] < 0.3:
            return "Conoce los radicales", "Los componentes frecuentes te ayudan a recordar el significado de cada carácter.", "zh_radicals", {}
        if prog["n_chars"] < len(zh.chars()):
            lesson = next_char_lesson(prog["learned_chars"])
            chars = "".join(c["c"] for c in zh.char_lessons()[lesson - 1])
            return f"Lección {lesson} de caracteres", f"Siguiente grupo: {chars}. Míralos, cálcalos y escríbelos de memoria.", "zh_chars", {"lesson": lesson}
        if due:
            return "Haz tu repaso de hoy", f"Tienes {due} elementos por repasar.", "zh_review", {}
        return "Practica palabras y frases", "Ya conoces los 300 caracteres del HSK 1. Úsalos en palabras y frases.", "zh_words", {}

    def _next_step(self, prog: dict, due: int) -> ft.Control:
        title, text, key, kw = self._recommend(prog, due)
        return w.card(
            ft.Row(
                [
                    ft.Container(ft.Icon(ft.Icons.FLAG_ROUNDED, color=zw.RED, size=26), bgcolor=ft.Colors.with_opacity(0.08, zw.RED), border_radius=10, padding=12),
                    ft.Column([w.overline("Siguiente paso"), ft.Text(title, size=18, weight=ft.FontWeight.W_700), ft.Text(text, size=14, color=w.MUTED)], spacing=2, expand=True, tight=True),
                    ft.FilledButton("Continuar", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=self.go_to(key, **kw)),
                ],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )

    def _route(self, prog: dict) -> ft.Control:
        rows: list[ft.Control] = [w.section_title("Tu ruta desde cero", ft.Icons.ROUTE_ROUNDED)]
        for i, (key, title, desc, icon, view) in enumerate(STAGES, start=1):
            value = prog[key]
            caption = f"{prog['n_chars']}/{len(zh.chars())}" if key == "chars" else (f"{prog['n_words']}/{len(zh.words())}" if key == "words" else f"{round(value * 100)}%")
            rows.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=ft.Text(str(i), weight=ft.FontWeight.W_700, color=ft.Colors.WHITE if value >= 0.999 else th.NAVY),
                                width=30,
                                height=30,
                                border_radius=15,
                                bgcolor=th.SUCCESS if value >= 0.999 else ft.Colors.PRIMARY_CONTAINER,
                                alignment=ft.Alignment.CENTER,
                            ),
                            ft.Column(
                                [
                                    ft.Row([ft.Icon(icon, size=16, color=th.ACCENT), ft.Text(title, size=15, weight=ft.FontWeight.W_700)], spacing=6),
                                    ft.Text(desc, size=13, color=w.MUTED),
                                    zw.progress_row("", value, caption),
                                ],
                                spacing=4,
                                expand=True,
                                tight=True,
                            ),
                            ft.TextButton("Abrir", on_click=self.go_to(view)),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    padding=ft.Padding.symmetric(vertical=6),
                )
            )
        return w.card(ft.Column(rows, spacing=6))

    def _method(self) -> ft.Control:
        items: list[ft.Control] = [
            w.section_title("Cómo aprenderás a escribir", ft.Icons.LIGHTBULB_OUTLINE_ROUNDED),
            ft.Text("El método que recomiendan los cursos y guías de chino para quien parte de cero:", size=13, color=w.MUTED),
        ]
        for n, title, text in METHOD:
            items.append(
                ft.Row(
                    [
                        ft.Container(ft.Text(n, size=12, weight=ft.FontWeight.W_700, color=zw.RED), width=22, height=22, border_radius=11, border=ft.Border.all(1.5, zw.RED), alignment=ft.Alignment.CENTER),
                        ft.Column([ft.Text(title, size=14, weight=ft.FontWeight.W_600), ft.Text(text, size=13, color=w.MUTED)], spacing=1, expand=True, tight=True),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                )
            )
        return w.card(ft.Column(items, spacing=10))

    def _recent(self, recent: list[dict]) -> ft.Control:
        rows: list[ft.Control] = [w.section_title("Actividad reciente", ft.Icons.HISTORY_ROUNDED)]
        for a in recent:
            try:
                result = json.loads(a.get("result") or "{}")
            except ValueError:
                result = {}
            score = f"{result['score']}/{result['total']}" if "score" in result and "total" in result else ""
            rows.append(
                ft.Row(
                    [
                        ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED, size=16, color=th.SUCCESS),
                        ft.Text(a["title"], size=14, expand=True),
                        ft.Text(score, size=13, color=w.MUTED),
                        ft.Text(a["ts"][:10], size=12, color=w.MUTED),
                    ],
                    spacing=8,
                )
            )
        return w.card(ft.Column(rows, spacing=6))
