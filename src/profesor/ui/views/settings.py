from __future__ import annotations

from dataclasses import replace

import flet as ft

from ...config import CLAUDE_MODELS, STT_PROVIDERS, TTS_PROVIDERS, VOICES, data_dir
from ...services.news import SOURCES
from .. import widgets as w
from .base import BaseView


def _dropdown(label: str, value: str, options: dict[str, str]) -> ft.Dropdown:
    return ft.Dropdown(label=label, value=value, options=[ft.DropdownOption(key=k, text=v) for k, v in options.items()], expand=True)


def _full(control: ft.Control) -> ft.Control:
    """Full-width row (Dropdown sizes itself to its content otherwise)."""
    return ft.Row([control])


class SettingsView(BaseView):
    def prepare(self, **kwargs) -> None:
        self._built = True
        self.render()

    def render(self) -> None:
        s = self.settings
        self.anthropic = ft.TextField(label="Anthropic API key", value=s.anthropic_api_key, password=True, can_reveal_password=True, hint_text="sk-ant-...")
        self.model = _dropdown("Claude model", s.claude_model, CLAUDE_MODELS)
        self.openai = ft.TextField(label="OpenAI API key (optional)", value=s.openai_api_key, password=True, can_reveal_password=True, hint_text="sk-...")
        self.stt = _dropdown("Speech recognition (your voice)", s.stt_provider, STT_PROVIDERS)
        self.stt_model = ft.TextField(label="OpenAI transcription model", value=s.openai_stt_model, dense=True)
        self.tts = _dropdown("Voice engine (audio lessons)", s.tts_provider, TTS_PROVIDERS)
        self.voice = _dropdown("Voice", s.voice, VOICES)
        self.theme = _dropdown("Theme", s.theme_mode, {"system": "Same as device", "light": "Light", "dark": "Dark"})
        enabled = set(s.enabled_sources or SOURCES.keys())
        self.sources = {sid: ft.Checkbox(label=name, value=sid in enabled) for sid, (name, _url) in SOURCES.items()}

        self.set(
            [
                w.header("Settings", "Connect the AI tutor and choose your voices.", "Conecta el tutor de IA y elige tus voces.", "grammar"),
                w.card(
                    ft.Column(
                        [
                            w.section_title("AI tutor (Claude)", ft.Icons.AUTO_AWESOME_ROUNDED),
                            w.bilingual(
                                "Needed for corrections, explanations, news adapted to your level and your study plan. Create a key at console.anthropic.com. Typical cost: a few cents per exercise.",
                                "Necesaria para las correcciones, explicaciones, noticias adaptadas a tu nivel y tu plan de estudio. Crea una clave en console.anthropic.com. Costo típico: unos centavos de dólar por ejercicio.",
                                size=13,
                            ),
                            self.anthropic,
                            _full(self.model),
                            ft.TextButton("Get an Anthropic API key", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url="https://console.anthropic.com/settings/keys"),
                        ],
                        spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
                w.card(
                    ft.Column(
                        [
                            w.section_title("Voice", ft.Icons.MIC_ROUNDED),
                            w.bilingual(
                                "Speaking needs speech recognition. OpenAI works on every device; local Whisper is free but only on Windows/desktop (install faster-whisper). Audio lessons use free Microsoft voices by default.",
                                "Speaking necesita reconocimiento de voz. OpenAI funciona en todos los dispositivos; Whisper local es gratis pero solo en Windows/escritorio (instala faster-whisper). Los audios usan voces gratuitas de Microsoft por defecto.",
                                size=13,
                            ),
                            self.openai,
                            _full(self.stt),
                            self.stt_model,
                            _full(self.tts),
                            _full(self.voice),
                            ft.Row(
                                [
                                    ft.OutlinedButton("Test voice", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=self._test_voice),
                                    ft.TextButton("Get an OpenAI API key", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url="https://platform.openai.com/api-keys"),
                                ],
                                wrap=True,
                            ),
                        ],
                        spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
                w.card(
                    ft.Column(
                        [
                            w.section_title("News sources", ft.Icons.NEWSPAPER_ROUNDED),
                            ft.Column(list(self.sources.values()), spacing=0),
                        ],
                        spacing=6,
                    ),
                    padding=20,
                ),
                w.card(ft.Column([w.section_title("Appearance", ft.Icons.PALETTE_ROUNDED), _full(self.theme)], spacing=10), padding=20),
                ft.Row([ft.FilledButton("Save settings", icon=ft.Icons.SAVE_ROUNDED, on_click=self._save)], alignment=ft.MainAxisAlignment.END),
                w.card(
                    ft.Column(
                        [
                            w.section_title("Your data", ft.Icons.SHIELD_ROUNDED),
                            w.bilingual(
                                f"Your progress and keys are stored only on this device: {data_dir()}",
                                f"Tu progreso y tus claves se guardan solo en este dispositivo: {data_dir()}",
                                size=13,
                            ),
                            ft.OutlinedButton("Reset my progress", icon=ft.Icons.RESTART_ALT_ROUNDED, on_click=self._confirm_reset, style=ft.ButtonStyle(color=ft.Colors.RED)),
                        ],
                        spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
            ]
        )

    def _collect(self):
        chosen = [sid for sid, cb in self.sources.items() if cb.value]
        return replace(
            self.settings,
            anthropic_api_key=(self.anthropic.value or "").strip(),
            claude_model=self.model.value or self.settings.claude_model,
            openai_api_key=(self.openai.value or "").strip(),
            stt_provider=self.stt.value or "openai",
            openai_stt_model=(self.stt_model.value or "gpt-4o-transcribe").strip(),
            tts_provider=self.tts.value or "edge",
            voice=self.voice.value or "en-US-AriaNeural",
            theme_mode=self.theme.value or "system",
            enabled_sources=[] if len(chosen) == len(self.sources) else chosen,
        )

    def _save(self, _=None) -> None:
        new = self._collect()
        sources_changed = new.enabled_sources != self.settings.enabled_sources
        self.app.save_settings(new)
        if sources_changed:
            self.app.news_cache = []
        self.page.update()
        self.toast("Settings saved.")

    async def _test_voice(self, _=None) -> None:
        old = self.app.settings
        self.app.settings = self._collect()
        try:
            await self.play_text("Hello! I'm your English teacher. Let's practise together.")
        finally:
            self.app.settings = old

    def _confirm_reset(self, _=None) -> None:
        def do_reset(_):
            self.db.reset()
            self.page.pop_dialog()
            self.app.reset_view("placement")
            self.app.reset_view("home")
            self.toast("Progress reset. Take the placement test again.")
            self.page.run_task(self.app.go, "placement")

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Reset progress?"),
                content=w.bilingual("This deletes your levels, history and study plan. Your saved words and settings stay.", "Esto borra tus niveles, historial y plan de estudio. Tus palabras guardadas y ajustes se mantienen."),
                actions=[ft.TextButton("Cancel", on_click=lambda _: self.page.pop_dialog()), ft.FilledButton("Reset", on_click=do_reset)],
            )
        )
