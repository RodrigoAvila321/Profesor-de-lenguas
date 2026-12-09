"""Corporate visual identity: navy, slate and white with a single accent."""

from __future__ import annotations

import flet as ft

NAVY = "#0B2545"
NAVY_2 = "#13315C"
ACCENT = "#1D70B8"
GOLD = "#C9A227"  # used sparingly (streak, highlights)

SKILL_COLORS = {
    "reading": "#1E4E8C",
    "listening": "#0F766E",
    "speaking": "#9A6A1C",
    "writing": "#475569",
    "vocabulary": "#334E68",
    "grammar": "#334E68",
    "placement": NAVY,
}

SUCCESS = "#2E7D5B"
WARNING = "#B7791F"
DANGER = "#B42318"
INFO = ACCENT

LIGHT = ft.ColorScheme(
    primary=NAVY,
    on_primary="#FFFFFF",
    primary_container="#DCE6F2",
    on_primary_container=NAVY,
    secondary=ACCENT,
    on_secondary="#FFFFFF",
    secondary_container="#E3EEF8",
    on_secondary_container=NAVY,
    surface="#FFFFFF",
    on_surface="#1E293B",
    on_surface_variant="#5B6B7F",
    outline="#94A3B8",
    outline_variant="#E2E8F0",
    surface_container_lowest="#FFFFFF",
    surface_container_low="#F4F6F9",
    surface_container="#EEF1F5",
    surface_container_high="#E7EBF0",
    surface_container_highest="#E1E6EC",
)

DARK = ft.ColorScheme(
    primary="#9DBCE3",
    on_primary=NAVY,
    primary_container=NAVY_2,
    on_primary_container="#DCE6F2",
    secondary="#7FB2E5",
    on_secondary=NAVY,
    secondary_container="#1B3556",
    on_secondary_container="#DCE6F2",
    surface="#0F1724",
    on_surface="#E2E8F0",
    on_surface_variant="#94A3B8",
    outline="#5B6B7F",
    outline_variant="#2A3850",
    surface_container_lowest="#131C2B",
    surface_container_low="#0F1724",
    surface_container="#1C273A",
    surface_container_high="#223047",
    surface_container_highest="#283750",
)


# System fonts with simplified Chinese glyphs (macOS, then Windows, then common Linux/open fonts).
# Listing them as fallbacks keeps Latin text in the default font while Han characters are drawn in
# their simplified-Chinese form instead of whichever CJK font the OS would pick (often Japanese).
CJK_FALLBACK = [
    "PingFang SC",
    "Hiragino Sans GB",
    "Heiti SC",
    "Microsoft YaHei UI",
    "Microsoft YaHei",
    "Noto Sans CJK SC",
    "Noto Sans SC",
    "Source Han Sans SC",
]
_TEXT_THEME_KEYS = (
    "display_large", "display_medium", "display_small",
    "headline_large", "headline_medium", "headline_small",
    "title_large", "title_medium", "title_small",
    "body_large", "body_medium", "body_small",
    "label_large", "label_medium", "label_small",
)


def text_style(**kwargs) -> ft.TextStyle:
    return ft.TextStyle(font_family_fallback=list(CJK_FALLBACK), **kwargs)


def _button_style() -> ft.ButtonStyle:
    return ft.ButtonStyle(
        shape=ft.RoundedRectangleBorder(radius=6),
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        text_style=ft.TextStyle(weight=ft.FontWeight.W_600, letter_spacing=0.2),
    )


def build_theme(dark: bool = False) -> ft.Theme:
    scheme = DARK if dark else LIGHT
    return ft.Theme(
        color_scheme_seed=NAVY,
        color_scheme=scheme,
        use_material3=True,
        visual_density=ft.VisualDensity.COMFORTABLE,
        filled_button_theme=ft.FilledButtonTheme(style=_button_style()),
        outlined_button_theme=ft.OutlinedButtonTheme(style=_button_style()),
        text_theme=ft.TextTheme(**{key: text_style() for key in _TEXT_THEME_KEYS}),
        text_button_theme=ft.TextButtonTheme(style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), text_style=ft.TextStyle(weight=ft.FontWeight.W_600))),
        button_theme=ft.ButtonTheme(style=_button_style()),
        segmented_button_theme=ft.SegmentedButtonTheme(style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6))),
        appbar_theme=ft.AppBarTheme(
            bgcolor=NAVY,
            color="#FFFFFF",
            elevation=0,
            title_text_style=ft.TextStyle(size=18, weight=ft.FontWeight.W_600, color="#FFFFFF"),
        ),
        input_decoration_theme=ft.InputDecorationTheme(
            filled=True,
            fill_color=scheme.surface_container_lowest,
        ),
        divider_color=scheme.outline_variant,
    )
