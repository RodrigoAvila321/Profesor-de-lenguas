"""App shell (desktop: Mac and Windows): theme, side navigation per language and view routing."""

from __future__ import annotations

import flet as ft

from .. import __version__
from ..config import Settings, SettingsStore
from ..db import Database
from ..services.ai import Tutor
from . import theme as th
from .widgets import AudioPlayer

MIN_WIDTH = 960
MIN_HEIGHT = 640
NAV_WIDTH = 96

NAV_EN = [
    # key, label, icon, selected icon
    ("home", "Dashboard", ft.Icons.DASHBOARD_OUTLINED, ft.Icons.DASHBOARD_ROUNDED),
    ("reading", "Reading", ft.Icons.ARTICLE_OUTLINED, ft.Icons.ARTICLE_ROUNDED),
    ("listening", "Listening", ft.Icons.HEADSET_OUTLINED, ft.Icons.HEADSET_ROUNDED),
    ("speaking", "Speaking", ft.Icons.RECORD_VOICE_OVER_OUTLINED, ft.Icons.RECORD_VOICE_OVER_ROUNDED),
    ("writing", "Writing", ft.Icons.EDIT_DOCUMENT, ft.Icons.EDIT_DOCUMENT),
    ("vocabulary", "Vocabulary", ft.Icons.TRANSLATE_OUTLINED, ft.Icons.TRANSLATE_ROUNDED),
    ("language", "Idioma", ft.Icons.LANGUAGE_OUTLINED, ft.Icons.LANGUAGE_ROUNDED),
    ("settings", "Settings", ft.Icons.SETTINGS_OUTLINED, ft.Icons.SETTINGS_ROUNDED),
]
NAV_ZH = [
    ("zh_home", "Panel", ft.Icons.DASHBOARD_OUTLINED, ft.Icons.DASHBOARD_ROUNDED),
    ("zh_pinyin", "Pinyin", ft.Icons.GRAPHIC_EQ_ROUNDED, ft.Icons.GRAPHIC_EQ_ROUNDED),
    ("zh_strokes", "Trazos", ft.Icons.GESTURE_ROUNDED, ft.Icons.GESTURE_ROUNDED),
    ("zh_radicals", "Radicales", ft.Icons.EXTENSION_OUTLINED, ft.Icons.EXTENSION_ROUNDED),
    ("zh_chars", "Caracteres", ft.Icons.DRAW_OUTLINED, ft.Icons.DRAW_ROUNDED),
    ("zh_words", "Palabras", ft.Icons.MENU_BOOK_OUTLINED, ft.Icons.MENU_BOOK_ROUNDED),
    ("zh_review", "Repaso", ft.Icons.AUTORENEW_ROUNDED, ft.Icons.AUTORENEW_ROUNDED),
    ("language", "Idioma", ft.Icons.LANGUAGE_OUTLINED, ft.Icons.LANGUAGE_ROUNDED),
    ("settings", "Ajustes", ft.Icons.SETTINGS_OUTLINED, ft.Icons.SETTINGS_ROUNDED),
]
NAV = NAV_EN

LANGUAGES = {
    "en": {"logo": "PL", "tagline": "BUSINESS\nENGLISH", "home": "home"},
    "zh": {"logo": "中", "tagline": "CHINO\nMANDARÍN", "home": "zh_home"},
}

RAIL_FG = ft.Colors.with_opacity(0.70, ft.Colors.WHITE)


class App:
    def __init__(self, page: ft.Page, settings_store: SettingsStore | None = None, db: Database | None = None):
        self.page = page
        self.store = settings_store or SettingsStore()
        self.settings: Settings = self.store.load()
        if self.settings.language not in LANGUAGES:
            self.settings.language = "en"
        self.db = db or Database()
        self.tutor = Tutor(self.settings)
        self.player = AudioPlayer()
        self.recorder = None
        self.news_cache: list = []
        self._views: dict = {}
        self.current = LANGUAGES[self.language]["home"]
        self.body = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=16, vertical=16))
        self.inner = ft.Container()
        self.scroller = ft.Column([self.inner], scroll=ft.ScrollMode.AUTO, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.body.content = self.scroller
        self.nav_column = ft.Column(spacing=2, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.nav = ft.Container(content=self.nav_column, width=NAV_WIDTH, bgcolor=th.NAVY)

    @property
    def language(self) -> str:
        return self.settings.language

    @property
    def nav_items(self) -> list[tuple]:
        return NAV_ZH if self.language == "zh" else NAV_EN

    # -- setup --------------------------------------------------------------
    def start(self) -> None:
        p = self.page
        p.title = "Profesor de Lenguas"
        p.padding = 0
        p.theme = th.build_theme(dark=False)
        p.dark_theme = th.build_theme(dark=True)
        p.bgcolor = ft.Colors.SURFACE_CONTAINER_LOW
        try:
            p.window.min_width = MIN_WIDTH
            p.window.min_height = MIN_HEIGHT
        except Exception:  # noqa: BLE001 - not available in every host (e.g. tests)
            pass
        self.apply_theme_mode()
        p.on_resize = self._on_resize
        self._layout()
        if self.language == "zh":
            first = "zh_home"
        else:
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
        return True  # desktop only (Mac and Windows)

    @property
    def is_web(self) -> bool:
        return bool(self.page.web)

    def _content_width(self) -> float:
        w = self.page.width or 1000
        return max(320, min(960, w - NAV_WIDTH - 32))

    def _on_resize(self, _=None) -> None:
        self.inner.width = self._content_width()
        self.page.update()

    def _layout(self) -> None:
        p = self.page
        self.inner.width = self._content_width()
        self._build_nav()
        p.controls.clear()
        p.appbar = None
        p.navigation_bar = None
        p.add(ft.Row([self.nav, ft.SafeArea(content=self.body, expand=True)], expand=True, spacing=0))
        if self.current in self._views:
            self.inner.content = self._views[self.current].root

    # -- side navigation (scrolls on short windows) ---------------------------
    def _nav_item(self, key: str, label: str, icon, selected_icon) -> ft.Control:
        selected = key == self.current
        color = ft.Colors.WHITE if selected else RAIL_FG
        return ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=ft.Icon(selected_icon if selected else icon, color=color, size=22),
                        width=56,
                        height=30,
                        border_radius=8,
                        bgcolor=ft.Colors.with_opacity(0.16, ft.Colors.WHITE) if selected else None,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Text(label, size=12, color=color, weight=ft.FontWeight.W_600 if selected else None, text_align=ft.TextAlign.CENTER),
                ],
                spacing=3,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
            ),
            width=NAV_WIDTH - 8,
            padding=ft.Padding.symmetric(vertical=6),
            border_radius=8,
            ink=True,
            on_click=lambda _, k=key: self.page.run_task(self.go, k),
        )

    def _build_nav(self) -> None:
        lang = LANGUAGES[self.language]
        leading = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=ft.Text(lang["logo"], size=16 if self.language == "en" else 21, weight=ft.FontWeight.W_800, color=th.NAVY),
                        bgcolor=ft.Colors.WHITE,
                        border_radius=8,
                        width=40,
                        height=40,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Text(lang["tagline"], size=9, weight=ft.FontWeight.W_700, color=RAIL_FG, text_align=ft.TextAlign.CENTER, style=ft.TextStyle(letter_spacing=1.2)),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
            padding=ft.Padding.only(top=18, bottom=12),
        )
        trailing = ft.Container(
            content=ft.Column(
                [
                    ft.IconButton(ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, icon_color=RAIL_FG, tooltip="Check for updates", on_click=self.check_updates),
                    ft.Text(f"v{__version__}", size=10, color=RAIL_FG),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0,
            ),
            padding=ft.Padding.only(top=10, bottom=12),
        )
        self.nav_column.controls = [leading] + [self._nav_item(*item) for item in self.nav_items] + [trailing]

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
        self._build_nav()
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

    def reset_all_views(self, keep: tuple[str, ...] = ()) -> None:
        for key in list(self._views):
            if key not in keep:
                self._views.pop(key, None)

    def home_key(self) -> str:
        if self.language == "zh":
            return "zh_home"
        return "home" if self.db.placement_done else "placement"

    async def set_language(self, language: str) -> None:
        """Switch the course (English / Chinese): new menu, same app and data."""
        if language not in LANGUAGES:
            return
        if language != self.language:
            from dataclasses import replace

            self.save_settings(replace(self.settings, language=language))
        await self.go(self.home_key())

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
