from __future__ import annotations

from datetime import date, datetime, timedelta

import flet as ft

from ... import levels as lv
from .. import theme as th
from .. import widgets as w
from .base import BaseView

SKILL_BLURB = {
    "reading": "Business and industry news",
    "listening": "Reports and meeting simulations",
    "speaking": "Role-plays with coach feedback",
    "writing": "Emails, reports and proposals",
}


def _greeting() -> str:
    h = datetime.now().hour
    return "Good morning" if h < 12 else ("Good afternoon" if h < 19 else "Good evening")


class HomeView(BaseView):
    def prepare(self, **kwargs) -> None:
        # Always re-render: levels and stats change after every activity.
        self._built = True
        self.render()

    def _go(self, key: str, **kw):
        return lambda _: self.page.run_task(self.app.go, key, **kw)

    def render(self) -> None:
        levels = self.db.get_levels()
        counts = self.db.activity_counts()
        overall = self.db.overall_level()
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        s = self.settings
        controls: list[ft.Control] = [self._banner(overall, week_start, s)]

        if not self.db.placement_done:
            controls.append(
                w.card(
                    ft.Row(
                        [
                            ft.Container(ft.Icon(ft.Icons.ASSESSMENT_OUTLINED, color=th.NAVY, size=28), bgcolor=ft.Colors.PRIMARY_CONTAINER, border_radius=10, padding=12),
                            ft.Column(
                                [
                                    ft.Text("Assess your level", size=17, weight=ft.FontWeight.W_700),
                                    w.bilingual(
                                        "A 10-minute assessment in workplace contexts establishes your level in each skill and builds your development plan.",
                                        "Una evaluación de 10 minutos en contextos laborales establece tu nivel en cada habilidad y genera tu plan de desarrollo.",
                                        size=14,
                                        color=w.MUTED,
                                    ),
                                ],
                                spacing=4,
                                expand=True,
                            ),
                            ft.FilledButton("Begin assessment", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=self._go("placement")),
                        ],
                        spacing=16,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            )

        if not s.has_ai:
            controls.append(
                w.notice(
                    "Connect the AI coach in Settings to enable corrections, explanations and content tailored to your role.",
                    "Conecta el coach de IA en Ajustes para activar correcciones, explicaciones y contenido adaptado a tu cargo.",
                    "info",
                    ft.TextButton("Open Settings", icon=ft.Icons.SETTINGS_OUTLINED, on_click=self._go("settings")),
                )
            )

        controls.append(w.overline("Skills"))
        tiles = []
        for skill in lv.SKILLS:
            info = levels[skill]
            color = w.SKILL_COLORS[skill]
            idx = lv.level_index(info["level"])
            nxt = lv.LEVELS[idx + 1] if idx + 1 < len(lv.LEVELS) else None
            pct = min(100, max(0, round(info["points"] / lv.LEVEL_UP_AT * 100)))
            n = counts[skill]
            tiles.append(
                ft.Container(
                    col={"xs": 12, "sm": 6, "lg": 3},
                    content=w.card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Container(ft.Icon(w.SKILL_ICONS[skill], color=color, size=20), bgcolor=ft.Colors.with_opacity(0.10, color), border_radius=8, padding=8),
                                        ft.Text(lv.SKILL_NAMES[skill][0], size=16, weight=ft.FontWeight.W_700, expand=True),
                                        w.level_chip(info["level"]),
                                    ],
                                    spacing=10,
                                ),
                                ft.Text(SKILL_BLURB[skill], size=13, color=w.MUTED),
                                ft.Text(f"{n} {'session' if n == 1 else 'sessions'} completed", size=12, color=w.MUTED),
                                ft.Row(
                                    [
                                        ft.Text(f"Progress to {nxt}" if nxt else "Top level reached", size=12, color=w.MUTED, expand=True),
                                        ft.Text(f"{pct}%", size=12, weight=ft.FontWeight.W_700),
                                    ]
                                ),
                                ft.ProgressBar(value=pct / 100, color=color, bgcolor=ft.Colors.with_opacity(0.12, color), bar_height=6, border_radius=3),
                                ft.OutlinedButton("Start session", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=self._go(skill)),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            spacing=8,
                        ),
                        padding=16,
                    ),
                )
            )
        controls.append(ft.ResponsiveRow(tiles, spacing=12, run_spacing=12))

        lower: list[ft.Control] = []
        plan = self.db.get("study_plan")
        if plan:
            lower.append(ft.Container(col={"xs": 12, "lg": 7}, content=self._plan_card(plan)))
        recent = self.db.recent_activities(7)
        if recent:
            lower.append(ft.Container(col={"xs": 12, "lg": 5 if plan else 12}, content=self._activity_card(recent)))
        if lower:
            controls.append(ft.ResponsiveRow(lower, spacing=12, run_spacing=12, vertical_alignment=ft.CrossAxisAlignment.START))

        if self.db.placement_done:
            controls.append(
                ft.Row(
                    [ft.TextButton("Reassess my level", icon=ft.Icons.REFRESH_ROUNDED, on_click=self._go("placement", restart=True))],
                    alignment=ft.MainAxisAlignment.CENTER,
                )
            )
        self.set(controls)

    # ------------------------------------------------------------------ parts
    def _banner(self, overall: str, week_start: date, s) -> ft.Control:
        profile = " · ".join(x for x in [s.job_title.strip(), s.industry.strip()] if x)
        sub = (
            ft.Text(profile, size=14, color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE))
            if profile
            else ft.TextButton(
                "Complete your professional profile to tailor your sessions",
                icon=ft.Icons.PERSON_OUTLINE_ROUNDED,
                on_click=self._go("settings"),
                style=ft.ButtonStyle(color=ft.Colors.with_opacity(0.9, ft.Colors.WHITE), padding=0),
            )
        )
        streak = self.db.streak()
        kpis = [
            ("Overall level", overall, lv.LEVEL_NAMES[overall][0], ft.Icons.INSIGHTS_ROUNDED),
            ("Streak", f"{streak} {'day' if streak == 1 else 'days'}", "Consecutive days of practice", ft.Icons.TRENDING_UP_ROUNDED),
            ("This week", str(self.db.sessions_since(week_start)), "Completed sessions", ft.Icons.EVENT_AVAILABLE_ROUNDED),
            ("Vocabulary due", str(len(self.db.due_words())), "Terms to review today", ft.Icons.TRANSLATE_ROUNDED),
        ]
        return ft.Container(
            content=ft.Column(
                [
                    w.overline(datetime.now().strftime("%A, %d %B %Y"), ft.Colors.with_opacity(0.7, ft.Colors.WHITE)),
                    ft.Text(_greeting(), size=28, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                    sub,
                    ft.Container(height=6),
                    ft.ResponsiveRow(
                        [ft.Container(col={"xs": 6, "md": 3}, content=w.kpi_tile(label, value, caption, icon, on_dark=True)) for label, value, caption, icon in kpis],
                        spacing=10,
                        run_spacing=10,
                    ),
                ],
                spacing=4,
            ),
            gradient=ft.LinearGradient(colors=[th.NAVY, th.NAVY_2], begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=24, vertical=22),
        )

    def _plan_card(self, plan: dict) -> ft.Control:
        items: list[ft.Control] = [
            ft.Row([w.section_title("Development plan", ft.Icons.ROUTE_OUTLINED)]),
            w.bilingual(plan.get("summary", ""), plan.get("summary_es", ""), size=14),
        ]
        for f in plan.get("focus_areas", []):
            color = w.SKILL_COLORS.get(f.get("skill"), th.NAVY)
            items.append(
                ft.Row(
                    [
                        ft.Container(width=3, height=36, bgcolor=color, border_radius=2),
                        ft.Column([w.tag(lv.SKILL_NAMES.get(f.get("skill"), (f.get("skill", ""),))[0], color), w.bilingual(f.get("goal", ""), f.get("goal_es", ""), size=14)], spacing=4, expand=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=12,
                )
            )
        week = []
        for d in plan.get("weekly_plan", []):
            week.append(
                ft.Container(
                    ft.Row(
                        [
                            ft.Text(d.get("day", "")[:3].upper(), size=12, weight=ft.FontWeight.W_700, color=w.MUTED, width=40),
                            ft.Icon(w.SKILL_ICONS.get(d.get("skill"), ft.Icons.EVENT), color=w.SKILL_COLORS.get(d.get("skill"), th.NAVY), size=18),
                            ft.Container(w.bilingual(d.get("activity", ""), d.get("activity_es", ""), size=13), expand=True),
                            ft.Text(f"{d.get('minutes', 15)} min", size=12, color=w.MUTED),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    padding=ft.Padding.symmetric(vertical=6),
                    border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
                )
            )
        items.append(ft.ExpansionTile(title=ft.Text("Weekly schedule", weight=ft.FontWeight.W_600), leading=ft.Icon(ft.Icons.CALENDAR_MONTH_OUTLINED), controls=week, expanded=False, tile_padding=0))
        return w.card(ft.Column(items, spacing=12))

    def _activity_card(self, recent: list[dict]) -> ft.Control:
        rows: list[ft.Control] = [w.section_title("Recent activity", ft.Icons.HISTORY_ROUNDED)]
        for a in recent:
            skill = a["skill"]
            label = "Assessment" if a["kind"] == "placement" else lv.SKILL_NAMES[skill][0]
            pts = a["points_delta"]
            rows.append(
                ft.Container(
                    ft.Row(
                        [
                            ft.Icon(w.SKILL_ICONS.get("placement" if a["kind"] == "placement" else skill), size=18, color=w.SKILL_COLORS.get(skill, th.NAVY)),
                            ft.Column(
                                [
                                    ft.Text(a["title"], size=13, weight=ft.FontWeight.W_600, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                    ft.Text(f"{label} · {a['ts'][:10]}", size=11, color=w.MUTED),
                                ],
                                spacing=0,
                                expand=True,
                            ),
                            ft.Text(f"{'+' if pts >= 0 else ''}{pts}", size=12, weight=ft.FontWeight.W_700, color=th.SUCCESS if pts >= 0 else th.DANGER),
                        ],
                        spacing=10,
                    ),
                    padding=ft.Padding.symmetric(vertical=7),
                    border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
                )
            )
        return w.card(ft.Column(rows, spacing=0))
