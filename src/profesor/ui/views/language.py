"""Idioma: choose the course (Business English or Mandarin Chinese)."""

from __future__ import annotations

from dataclasses import replace

import flet as ft

from ... import levels as lv
from ...services import zh
from .. import theme as th
from .. import widgets as w
from .. import zh_widgets as zw
from .zh_base import ZhBaseView, course_progress


class LanguageView(ZhBaseView):
    def prepare(self, **kwargs) -> None:
        self._built = True
        self.render()

    def render(self) -> None:
        current = self.app.language
        prog = course_progress(self.db)
        overall = self.db.overall_level()
        en_status = f"Nivel general: {overall} ({lv.LEVEL_NAMES[overall][1]})" if self.db.placement_done else "Evaluación de nivel pendiente"
        en = self._card(
            "en",
            badge="EN",
            title="Inglés",
            subtitle="Business English para gerentes",
            body="Reading de noticias de negocios, Listening de reuniones, Speaking con coach de IA y Writing profesional.",
            status=en_status,
            selected=current == "en",
        )
        cn = self._card(
            "zh",
            badge="中文",
            title="Chino mandarín",
            subtitle="Desde cero · caracteres simplificados",
            body="Pinyin y tonos, trazos, radicales y los 300 caracteres del HSK 1, con escritura en pantalla, audio y repaso. Gratis, sin usar tokens.",
            status=f"{prog['n_chars']}/{len(zh.chars())} caracteres · {prog['n_words']}/{len(zh.words())} palabras",
            selected=current == "zh",
        )
        self.voice = ft.Dropdown(
            label="Voz para el chino",
            value=self.settings.zh_voice or zh.DEFAULT_VOICE,
            options=[ft.DropdownOption(key=k, text=v) for k, v in zh.VOICES.items()],
            on_select=self._on_voice,
            expand=True,
        )
        self.set(
            [
                zw.header("Idioma", "Elige qué idioma quieres estudiar. El avance de cada idioma se guarda por separado.", ft.Icons.LANGUAGE_ROUNDED),
                ft.ResponsiveRow([ft.Container(col={"xs": 12, "md": 6}, content=en), ft.Container(col={"xs": 12, "md": 6}, content=cn)], spacing=12, run_spacing=12),
                w.card(
                    ft.Column(
                        [
                            w.section_title("Audio del chino", ft.Icons.VOLUME_UP_ROUNDED),
                            ft.Text("Las voces son gratuitas (Microsoft Edge) y necesitan conexión a internet.", size=13, color=w.MUTED),
                            ft.Row([self.voice, ft.OutlinedButton("Probar", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self.play_zh, "你好！我是你的中文老师。"))], spacing=10),
                        ],
                        spacing=10,
                    ),
                    padding=20,
                ),
            ]
        )

    def _card(self, key: str, badge: str, title: str, subtitle: str, body: str, status: str, selected: bool) -> ft.Control:
        action = (
            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=th.SUCCESS, size=18), ft.Text("Estás estudiando este idioma", color=th.SUCCESS, weight=ft.FontWeight.W_600)], spacing=6)
            if selected
            else ft.FilledButton(f"Estudiar {title.split()[0].lower()}", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda _: self.page.run_task(self.app.set_language, key))
        )
        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Text(badge, size=20 if key == "en" else 22, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
                                bgcolor=th.NAVY if key == "en" else zw.RED,
                                border_radius=10,
                                width=64,
                                height=56,
                                alignment=ft.Alignment.CENTER,
                            ),
                            ft.Column([ft.Text(title, size=20, weight=ft.FontWeight.W_700), ft.Text(subtitle, size=13, color=w.MUTED)], spacing=2, tight=True, expand=True),
                        ],
                        spacing=14,
                    ),
                    ft.Text(body, size=14),
                    ft.Row([ft.Icon(ft.Icons.INSIGHTS_ROUNDED, size=16, color=w.MUTED), ft.Text(status, size=13, color=w.MUTED, expand=True)], spacing=6),
                    action,
                ],
                spacing=12,
            ),
            padding=20,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            border=ft.Border.all(2 if selected else 1, th.ACCENT if selected else ft.Colors.OUTLINE_VARIANT),
            border_radius=10,
        )

    def _on_voice(self, e) -> None:
        value = e.control.value or zh.DEFAULT_VOICE
        if value != self.settings.zh_voice:
            self.app.save_settings(replace(self.settings, zh_voice=value))
            self.toast("Voz guardada.")
