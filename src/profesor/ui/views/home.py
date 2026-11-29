from __future__ import annotations

import flet as ft

from ... import levels as lv
from .. import widgets as w
from .base import BaseView

SKILL_BLURB = {
    "reading": ("Real news and graded texts", "Noticias reales y textos por nivel"),
    "listening": ("News audio adapted to you", "Audios de noticias adaptados a ti"),
    "speaking": ("Speak and get corrected", "Habla y recibe correcciones"),
    "writing": ("Write and improve your vocabulary", "Escribe y mejora tu vocabulario"),
}


class HomeView(BaseView):
    def prepare(self, **kwargs) -> None:
        # Always re-render: levels and stats change after every activity.
        self._built = True
        self.render()

    def render(self) -> None:
        levels = self.db.get_levels()
        counts = self.db.activity_counts()
        streak = self.db.streak()
        overall = self.db.overall_level()
        controls: list[ft.Control] = []

        greeting = ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Welcome back!" if self.db.placement_done else "Welcome!", size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text("Let's practise a little English today.", color=ft.Colors.WHITE, size=15),
                            ft.Row(
                                [
                                    ft.Container(
                                        content=ft.Row([ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, color=ft.Colors.ORANGE_200, size=18), ft.Text(f"{streak}-day streak", color=ft.Colors.WHITE)], spacing=4, tight=True),
                                        bgcolor=ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
                                        border_radius=20,
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                    ),
                                    ft.Container(
                                        content=ft.Text(f"Overall level: {overall} · {lv.LEVEL_NAMES[overall][0]}", color=ft.Colors.WHITE),
                                        bgcolor=ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
                                        border_radius=20,
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                    ),
                                ],
                                wrap=True,
                                spacing=8,
                            ),
                        ],
                        spacing=6,
                        expand=True,
                    ),
                    ft.Icon(ft.Icons.EMOJI_PEOPLE_ROUNDED, size=64, color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE)),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            gradient=ft.LinearGradient(colors=[ft.Colors.INDIGO_500, ft.Colors.PURPLE_400], begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT),
            border_radius=20,
            padding=20,
        )
        controls.append(greeting)

        if not self.db.placement_done:
            controls.append(
                w.card(
                    ft.Column(
                        [
                            w.section_title("Start here: placement test", ft.Icons.FLAG_ROUNDED),
                            w.bilingual(
                                "Answer about 15-24 short questions so the app can find your level and build your study plan.",
                                "Responde entre 15 y 24 preguntas cortas para que la app encuentre tu nivel y arme tu plan de estudio.",
                            ),
                            ft.FilledButton("Take the placement test", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self.app.go, "placement")),
                        ],
                        spacing=8,
                    )
                )
            )

        if not self.settings.has_ai:
            controls.append(
                w.notice(
                    "Tip: add your Anthropic API key in Settings to unlock AI corrections, explanations and news adapted to your level.",
                    "Consejo: agrega tu clave de API de Anthropic en Ajustes para activar las correcciones, explicaciones y noticias adaptadas a tu nivel.",
                    "info",
                    ft.TextButton("Open Settings", icon=ft.Icons.SETTINGS, on_click=lambda _: self.page.run_task(self.app.go, "settings")),
                )
            )

        controls.append(w.section_title("Your skills", ft.Icons.INSIGHTS_ROUNDED))
        tiles = []
        for skill in lv.SKILLS:
            info = levels[skill]
            color = w.SKILL_COLORS[skill]
            tiles.append(
                ft.Container(
                    col={"xs": 12, "sm": 6, "lg": 3},
                    content=w.card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Container(content=ft.Icon(w.SKILL_ICONS[skill], color=ft.Colors.WHITE), bgcolor=color, border_radius=12, padding=8),
                                        ft.Text(lv.SKILL_NAMES[skill][0], size=17, weight=ft.FontWeight.BOLD, expand=True),
                                        w.level_chip(info["level"]),
                                    ],
                                    spacing=10,
                                ),
                                ft.Text(SKILL_BLURB[skill][0], size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.ProgressBar(value=min(1.0, info["points"] / lv.LEVEL_UP_AT), color=color, bgcolor=ft.Colors.with_opacity(0.15, color), bar_height=8, border_radius=8),
                                ft.Row(
                                    [
                                        ft.Text(f"{counts[skill]} {'activity' if counts[skill] == 1 else 'activities'}", size=12, color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                                        ft.TextButton("Practise", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _, s=skill: self.page.run_task(self.app.go, s)),
                                    ]
                                ),
                            ],
                            spacing=8,
                        ),
                        padding=14,
                    ),
                )
            )
        controls.append(ft.ResponsiveRow(tiles, spacing=8, run_spacing=8))

        plan = self.db.get("study_plan")
        if plan:
            items = [
                w.bilingual(plan.get("summary", ""), plan.get("summary_es", "")),
            ]
            for f in plan.get("focus_areas", []):
                items.append(
                    ft.Row(
                        [ft.Icon(w.SKILL_ICONS.get(f.get("skill"), ft.Icons.STAR_ROUNDED), color=w.SKILL_COLORS.get(f.get("skill"), ft.Colors.PRIMARY), size=20), ft.Container(w.bilingual(f.get("goal", ""), f.get("goal_es", "")), expand=True)],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
            week = []
            for d in plan.get("weekly_plan", []):
                week.append(
                    ft.ListTile(
                        leading=ft.Icon(w.SKILL_ICONS.get(d.get("skill"), ft.Icons.EVENT), color=w.SKILL_COLORS.get(d.get("skill"))),
                        title=ft.Text(f"{d.get('day', '')} · {d.get('minutes', 15)} min", weight=ft.FontWeight.W_500),
                        subtitle=w.bilingual(d.get("activity", ""), d.get("activity_es", ""), size=13),
                        dense=True,
                    )
                )
            items.append(ft.ExpansionTile(title=ft.Text("This week's plan"), leading=ft.Icon(ft.Icons.CALENDAR_MONTH_ROUNDED), controls=week, expanded=False))
            controls.append(w.card(ft.Column([w.section_title("Your study plan", ft.Icons.ROUTE_ROUNDED), *items], spacing=10)))

        recent = self.db.recent_activities(6)
        if recent:
            rows = [
                ft.ListTile(
                    leading=ft.Icon(w.SKILL_ICONS.get(a["skill"]), color=w.SKILL_COLORS.get(a["skill"])),
                    title=ft.Text(a["title"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    subtitle=ft.Text(f"{'Placement' if a['kind'] == 'placement' else lv.SKILL_NAMES[a['skill']][0]} · {a['ts'][:10]}", size=12),
                    trailing=ft.Text(f"{'+' if a['points_delta'] >= 0 else ''}{a['points_delta']} pts", color=ft.Colors.GREEN if a["points_delta"] >= 0 else ft.Colors.RED),
                    dense=True,
                )
                for a in recent
            ]
            controls.append(w.card(ft.Column([w.section_title("Recent activity", ft.Icons.HISTORY_ROUNDED), *rows], spacing=0)))

        if self.db.placement_done:
            controls.append(
                ft.Row(
                    [ft.TextButton("Retake placement test", icon=ft.Icons.REFRESH_ROUNDED, on_click=lambda _: self.page.run_task(self.app.go, "placement", restart=True))],
                    alignment=ft.MainAxisAlignment.CENTER,
                )
            )
        self.set(controls)
