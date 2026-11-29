"""App shell: theme, responsive navigation (rail on desktop, bottom bar on phones) and view routing."""

from __future__ import annotations

import flet as ft

from .. import __version__
from ..config import Settings, SettingsStore
from ..db import Database
from ..services.ai import Tutor
from . import theme as th
from .widgets import AudioPlayer

WIDE_BREAKPOINT = 840

NAV = [
    # key, label, icon, selected icon, shown in mobile bottom bar
    ("home", "Dashboard", ft.Icons.DASHBOARD_OUTLINED, ft.Icons.DASHBOARD_ROUNDED, True),
    ("reading", "Reading", ft.Icons.ARTICLE_OUTLINED, ft.Icons.ARTICLE_ROUNDED, True),
    ("listening", "Listening", ft.Icons.HEADSET_OUTLINED, ft.Icons.HEADSET_ROUNDED, True),
    ("speaking", "Speaking", ft.Icons.RECORD_VOICE_OVER_OUTLINED, ft.Icons.RECORD_VOICE_OVER_ROUNDED, True),
    ("writing", "Writing", ft.Icons.EDIT_DOCUMENT, ft.Icons.EDIT_DOCUMENT, True),
    ("vocabulary", "Vocabulary", ft.Icons.TRANSLATE_OUTLINED, ft.Icons.TRANSLATE_ROUNDED, False),
    ("settings", "Settings", ft.Icons.SETTINGS_OUTLINED, ft.Icons.SETTINGS_ROUNDED, False),
]

RAIL_FG = ft.Colors.with_opacity(0.70, ft.Colors.WHITE)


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
        self.body = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=16, vertical=16))
        self.inner = ft.Container()
        self.scroller = ft.Column([self.inner], scroll=ft.ScrollMode.AUTO, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.body.content = self.scroller

    # -- setup --------------------------------------------------------------
    def start(self) -> None:
        p = self.page
        p.title = "Profesor de Lenguas"
        p.padding = 0
        p.theme = th.build_theme(dark=False)
        p.dark_theme = th.build_theme(dark=True)
        p.bgcolor = ft.Colors.SURFACE_CONTAINER_LOW
        self.apply_theme_mode()
        p.on_resize = self._on_resize
        self._layout()
        first = "home" if self.db.placement_done else "placement"
        p.run_task(self.go, first)
        p.run_task(self._after_start)

    async def _after_start(self) -> None:
        from ..services import updater

        try:
            updater.mark_started_ok()
            failed = updater.update_failed_before()
        except Exception:  # noqa: BLE001 - never block the app on update bookkeeping
            failed = None
        if failed:
            from .widgets import snack

            snack(self.page, f"Version {failed} could not start, so the app is using version {__version__}. Try updating again later.", error=True)

    def check_updates(self, _=None) -> None:
        from .updates import UpdateDialog

        UpdateDialog(self).open()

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
                min_width=96,
                group_alignment=-0.8,
                bgcolor=th.NAVY,
                indicator_color=ft.Colors.with_opacity(0.16, ft.Colors.WHITE),
                indicator_shape=ft.RoundedRectangleBorder(radius=8),
                selected_label_text_style=ft.TextStyle(color=ft.Colors.WHITE, size=12, weight=ft.FontWeight.W_600),
                unselected_label_text_style=ft.TextStyle(color=RAIL_FG, size=12),
                leading=ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Text("PL", size=16, weight=ft.FontWeight.W_800, color=th.NAVY),
                                bgcolor=ft.Colors.WHITE,
                                border_radius=8,
                                width=40,
                                height=40,
                                alignment=ft.Alignment.CENTER,
                            ),
                            ft.Text("BUSINESS\nENGLISH", size=9, weight=ft.FontWeight.W_700, color=RAIL_FG, text_align=ft.TextAlign.CENTER, style=ft.TextStyle(letter_spacing=1.2)),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    padding=ft.Padding.only(top=18, bottom=18),
                ),
                destinations=[
                    ft.NavigationRailDestination(icon=ft.Icon(i, color=RAIL_FG), selected_icon=ft.Icon(si, color=ft.Colors.WHITE), label=label)
                    for _, label, i, si, _m in NAV
                ],
                trailing=ft.Container(
                    content=ft.Column(
                        [
                            ft.IconButton(ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, icon_color=RAIL_FG, tooltip="Check for updates", on_click=self.check_updates),
                            ft.Text(f"v{__version__}", size=10, color=RAIL_FG),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=0,
                    ),
                    padding=ft.Padding.only(top=12),
                ),
                on_change=self._on_rail,
            )
            p.appbar = None
            p.navigation_bar = None
            p.add(ft.Row([self.rail, ft.SafeArea(content=self.body, expand=True)], expand=True, spacing=0))
        else:
            mobile = [n for n in NAV if n[4]]
            self.bar = ft.NavigationBar(
                selected_index=self._nav_index(self.current, mobile=True) or 0,
                destinations=[ft.NavigationBarDestination(icon=i, selected_icon=si, label=label) for _, label, i, si, _m in mobile],
                on_change=self._on_bar,
                label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
                indicator_color=ft.Colors.PRIMARY_CONTAINER,
                border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            )
            p.navigation_bar = self.bar
            p.appbar = ft.AppBar(
                bgcolor=th.NAVY,
                title=ft.Row(
                    [
                        ft.Container(
                            content=ft.Text("PL", size=13, weight=ft.FontWeight.W_800, color=th.NAVY),
                            bgcolor=ft.Colors.WHITE,
                            border_radius=6,
                            width=30,
                            height=30,
                            alignment=ft.Alignment.CENTER,
                        ),
                        ft.Column(
                            [
                                ft.Text("Profesor de Lenguas", size=16, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                                ft.Text("BUSINESS ENGLISH FOR MANAGERS", size=9, weight=ft.FontWeight.W_600, color=RAIL_FG, style=ft.TextStyle(letter_spacing=1.0)),
                            ],
                            spacing=0,
                            tight=True,
                        ),
                    ],
                    spacing=10,
                ),
                actions=[
                    ft.IconButton(ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, icon_color=ft.Colors.WHITE, tooltip="Check for updates", on_click=self.check_updates),
                    ft.IconButton(ft.Icons.TRANSLATE_ROUNDED, icon_color=ft.Colors.WHITE, tooltip="Vocabulary", on_click=lambda _: self.page.run_task(self.go, "vocabulary")),
                    ft.IconButton(ft.Icons.SETTINGS_OUTLINED, icon_color=ft.Colors.WHITE, tooltip="Settings", on_click=lambda _: self.page.run_task(self.go, "settings")),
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
