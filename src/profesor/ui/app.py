"""App shell: theme, responsive navigation (rail on desktop, bottom bar on phones) and view routing."""

from __future__ import annotations

import flet as ft

from ..config import Settings, SettingsStore
from ..db import Database
from ..services.ai import Tutor
from .widgets import AudioPlayer

WIDE_BREAKPOINT = 840

NAV = [
    # key, label, icon, selected icon, shown in mobile bottom bar
    ("home", "Home", ft.Icons.HOME_OUTLINED, ft.Icons.HOME_ROUNDED, True),
    ("reading", "Reading", ft.Icons.MENU_BOOK_OUTLINED, ft.Icons.MENU_BOOK_ROUNDED, True),
    ("listening", "Listening", ft.Icons.HEADPHONES_OUTLINED, ft.Icons.HEADPHONES_ROUNDED, True),
    ("speaking", "Speaking", ft.Icons.RECORD_VOICE_OVER_OUTLINED, ft.Icons.RECORD_VOICE_OVER_ROUNDED, True),
    ("writing", "Writing", ft.Icons.EDIT_NOTE_OUTLINED, ft.Icons.EDIT_NOTE_ROUNDED, True),
    ("vocabulary", "Words", ft.Icons.STYLE_OUTLINED, ft.Icons.STYLE_ROUNDED, False),
    ("settings", "Settings", ft.Icons.SETTINGS_OUTLINED, ft.Icons.SETTINGS_ROUNDED, False),
]


class App:
    def __init__(self, page: ft.Page, settings_store: SettingsStore | None = None, db: Database | None = None):
        self.page = page
        self.store = settings_store or SettingsStore()
        self.settings: Settings = self.store.load()
        self.db = db or Database()
        self.tutor = Tutor(self.settings)
        self.player = AudioPlayer()
        self.recorder = None
        self.news_cache: list = []
        self._views: dict = {}
        self.current = "home"
        self._wide: bool | None = None
        self.body = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=16, vertical=12))
        self.inner = ft.Container()
        self.scroller = ft.Column([self.inner], scroll=ft.ScrollMode.AUTO, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.body.content = self.scroller

    # -- setup --------------------------------------------------------------
    def start(self) -> None:
        p = self.page
        p.title = "Profesor de Lenguas"
        p.padding = 0
        p.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO, use_material3=True)
        p.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO, use_material3=True)
        self.apply_theme_mode()
        p.on_resize = self._on_resize
        self._layout()
        first = "home" if self.db.placement_done else "placement"
        p.run_task(self.go, first)

    def apply_theme_mode(self) -> None:
        self.page.theme_mode = {
            "light": ft.ThemeMode.LIGHT,
            "dark": ft.ThemeMode.DARK,
        }.get(self.settings.theme_mode, ft.ThemeMode.SYSTEM)

    @property
    def is_wide(self) -> bool:
        return (self.page.width or 1000) >= WIDE_BREAKPOINT

    @property
    def is_web(self) -> bool:
        return bool(self.page.web)

    def _content_width(self) -> float:
        w = self.page.width or 1000
        nav = 100 if self.is_wide else 0
        return max(280, min(920, w - nav - 32))

    def _on_resize(self, _=None) -> None:
        if self._wide != self.is_wide:
            self._layout()
        self.inner.width = self._content_width()
        self.page.update()

    def _layout(self) -> None:
        p = self.page
        self._wide = self.is_wide
        self.inner.width = self._content_width()
        p.controls.clear()
        if self._wide:
            self.rail = ft.NavigationRail(
                selected_index=self._nav_index(self.current, mobile=False),
                label_type=ft.NavigationRailLabelType.ALL,
                min_width=90,
                group_alignment=-0.85,
                leading=ft.Container(
                    content=ft.Column(
                        [ft.Icon(ft.Icons.SCHOOL_ROUNDED, size=34, color=ft.Colors.PRIMARY), ft.Text("Profesor", size=12, weight=ft.FontWeight.BOLD)],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2,
                    ),
                    padding=ft.Padding.only(top=12, bottom=12),
                ),
                destinations=[ft.NavigationRailDestination(icon=i, selected_icon=si, label=label) for _, label, i, si, _m in NAV],
                on_change=self._on_rail,
            )
            p.appbar = None
            p.navigation_bar = None
            p.add(ft.SafeArea(content=ft.Row([self.rail, ft.VerticalDivider(width=1), self.body], expand=True, spacing=0), expand=True))
        else:
            mobile = [n for n in NAV if n[4]]
            self.bar = ft.NavigationBar(
                selected_index=self._nav_index(self.current, mobile=True) or 0,
                destinations=[ft.NavigationBarDestination(icon=i, selected_icon=si, label=label) for _, label, i, si, _m in mobile],
                on_change=self._on_bar,
                label_behavior=ft.NavigationBarLabelBehavior.ONLY_SHOW_SELECTED,
            )
            p.navigation_bar = self.bar
            p.appbar = ft.AppBar(
                title=ft.Row([ft.Icon(ft.Icons.SCHOOL_ROUNDED, color=ft.Colors.PRIMARY), ft.Text("Profesor de Lenguas", weight=ft.FontWeight.BOLD)], spacing=8),
                actions=[
                    ft.IconButton(ft.Icons.STYLE_ROUNDED, tooltip="My words", on_click=lambda _: self.page.run_task(self.go, "vocabulary")),
                    ft.IconButton(ft.Icons.SETTINGS_ROUNDED, tooltip="Settings", on_click=lambda _: self.page.run_task(self.go, "settings")),
                ],
            )
            p.add(ft.SafeArea(content=self.body, expand=True))
        if self.current in self._views:
            self.inner.content = self._views[self.current].root

    def _nav_index(self, key: str, mobile: bool) -> int | None:
        items = [n for n in NAV if n[4]] if mobile else NAV
        for i, n in enumerate(items):
            if n[0] == key:
                return i
        return None

    async def _on_rail(self, e) -> None:
        await self.go(NAV[e.control.selected_index][0])

    async def _on_bar(self, e) -> None:
        await self.go([n for n in NAV if n[4]][e.control.selected_index][0])

    # -- routing ------------------------------------------------------------
    def view(self, key: str):
        if key not in self._views:
            from .views import VIEW_CLASSES

            self._views[key] = VIEW_CLASSES[key](self)
        return self._views[key]

    async def go(self, key: str, **kwargs) -> None:
        await self.player.stop()
        self.current = key
        v = self.view(key)
        v.prepare(**kwargs)
        self.inner.content = v.root
        if self._wide:
            self.rail.selected_index = self._nav_index(key, mobile=False)
        else:
            # NavigationBar needs a valid index; screens outside the bar keep the last tab highlighted.
            idx = self._nav_index(key, mobile=True)
            if idx is not None:
                self.bar.selected_index = idx
        self.page.update()
        await self.scroll_top()
        await v.on_show()

    async def scroll_top(self) -> None:
        try:
            await self.scroller.scroll_to(offset=0, duration=0)
        except Exception:  # noqa: BLE001 - not critical (e.g. before first render)
            pass

    def reset_view(self, key: str) -> None:
        self._views.pop(key, None)

    # -- settings -----------------------------------------------------------
    def save_settings(self, settings: Settings) -> None:
        self.store.save(settings)
        self.settings = settings
        self.tutor = Tutor(settings)
        self.apply_theme_mode()
        # Views read settings when shown; rebuild those that cache tutor/voice state.
        for key in ("reading", "listening", "speaking", "writing"):
            self.reset_view(key)

    # -- microphone ---------------------------------------------------------
    def get_recorder(self):
        if self.recorder is None:
            import flet_audio_recorder as far

            self.recorder = far.AudioRecorder(
                configuration=far.AudioRecorderConfiguration(
                    encoder=far.AudioEncoder.WAV, channels=1, sample_rate=16000, suppress_noise=True, auto_gain=True
                )
            )
        return self.recorder


def main(page: ft.Page) -> None:
    App(page).start()
