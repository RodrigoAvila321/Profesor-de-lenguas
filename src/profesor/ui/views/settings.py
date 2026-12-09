from __future__ import annotations

from dataclasses import replace

import flet as ft

from ...config import CLAUDE_MODELS, STT_PROVIDERS, TOPICS, TTS_PROVIDERS, VOICES, data_dir
from ... import __version__
from ...services.news import SOURCES
from ...services.updater import RELEASES_PAGE
from .. import theme as th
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
        self.voice = _dropdown("Main voice", s.voice, VOICES)
        self.voice2 = _dropdown("Second voice (meeting simulations)", s.second_voice, VOICES)
        self.mm_email = ft.TextField(label="Email for MyMemory (optional)", value=s.mymemory_email, hint_text="name@example.com", keyboard_type=ft.KeyboardType.EMAIL)
        self.job = ft.TextField(label="Job title", value=s.job_title, hint_text="e.g. Maintenance Manager")
        self.industry = ft.TextField(label="Industry / sector", value=s.industry, hint_text="e.g. Mining")
        chosen_topics = set(s.focus_topics or TOPICS.keys())
        self.topics = {k: ft.Checkbox(label=v[0], value=k in chosen_topics) for k, v in TOPICS.items()}
        self.theme = _dropdown("Theme", s.theme_mode, {"system": "Same as device", "light": "Light", "dark": "Dark"})
        enabled = set(s.enabled_sources or SOURCES.keys())
        self.sources = {sid: ft.Checkbox(label=name, value=sid in enabled) for sid, (name, _url) in SOURCES.items()}

        self.set(
            [
                w.header("Settings", "Your professional profile, AI coach and voice preferences.", "Tu perfil profesional, el coach de IA y tus preferencias de voz.", "grammar"),
                w.card(
                    ft.Column(
                        [
                            w.section_title("Professional profile", ft.Icons.BADGE_OUTLINED),
                            w.bilingual(
                                "The AI coach uses your role, sector and priority topics to tailor news, meeting simulations, role-plays and feedback.",
                                "El coach de IA usa tu cargo, sector y temas prioritarios para adaptar las noticias, simulaciones de reuniones, role-plays y la retroalimentación.",
                                size=13,
                            ),
                            ft.ResponsiveRow([ft.Container(self.job, col={"xs": 12, "md": 6}), ft.Container(self.industry, col={"xs": 12, "md": 6})], spacing=12, run_spacing=10),
                            w.overline("Priority topics"),
                            ft.ResponsiveRow([ft.Container(cb, col={"xs": 12, "md": 6}) for cb in self.topics.values()], spacing=0, run_spacing=0),
                        ],
                        spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
                w.card(
                    ft.Column(
                        [
                            w.section_title("Free translation (MyMemory)", ft.Icons.TRANSLATE_ROUNDED),
                            w.bilingual(
                                "Reading translations use the free MyMemory service: about 5,000 characters a day without an email, about 50,000 with one. No account or payment needed. The email is only sent to MyMemory.",
                                "Las traducciones de Reading usan el servicio gratuito MyMemory: unos 5.000 caracteres al día sin correo y unos 50.000 con uno. No requiere cuenta ni pago. El correo solo se envía a MyMemory.",
                                size=13,
                            ),
                            self.mm_email,
                        ],
                        spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
                w.card(
                    ft.Column(
                        [
                            w.section_title("AI coach (Claude) · optional", ft.Icons.AUTO_AWESOME_OUTLINED),
                            w.bilingual(
                                "Optional. Without a key the app does not use your Anthropic account; Reading works free. With a key, AI features run only when you press their buttons, and each use consumes tokens from your account. Create a key at console.anthropic.com.",
                                "Opcional. Sin clave, la app no usa tu cuenta de Anthropic y Reading funciona gratis. Con clave, las funciones de IA solo se ejecutan cuando presionas sus botones, y cada uso consume tokens de tu cuenta. Crea una clave en console.anthropic.com.",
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
                            _full(self.voice2),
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
                            w.section_title("App updates", ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED),
                            ft.Text(f"Installed version: {__version__}", size=14),
                            w.bilingual(
                                "Updates are only installed when you press the button. Quick updates take a few seconds; if a version needs new components, the app offers the full installer.",
                                "Las actualizaciones solo se instalan cuando presionas el botón. Las rápidas toman unos segundos; si una versión necesita componentes nuevos, la app ofrece el instalador completo.",
                                size=13,
                            ),
                            ft.Row(
                                [
                                    ft.FilledTonalButton("Check for updates", icon=ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, on_click=self.app.check_updates),
                                    ft.TextButton("Release notes", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url=RELEASES_PAGE),
                                ],
                                wrap=True,
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=20,
                ),
                w.card(
                    ft.Column(
                        [
                            w.section_title("Your data", ft.Icons.SHIELD_ROUNDED),
                            w.bilingual(
                                f"Your progress and keys are stored only on this device: {data_dir()}",
                                f"Tu progreso y tus claves se guardan solo en este dispositivo: {data_dir()}",
                                size=13,
                            ),
                            ft.OutlinedButton("Reset my progress", icon=ft.Icons.RESTART_ALT_ROUNDED, on_click=self._confirm_reset, style=ft.ButtonStyle(color=th.DANGER)),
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
            second_voice=self.voice2.value or "en-GB-RyanNeural",
            job_title=(self.job.value or "").strip(),
            mymemory_email=(self.mm_email.value or "").strip(),
            industry=(self.industry.value or "").strip(),
            focus_topics=[k for k, cb in self.topics.items() if cb.value] or list(TOPICS),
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
            await self.play_text("Good morning. Thank you for joining the meeting. Let's start with a quick update on this quarter's results.")
        finally:
            self.app.settings = old

    def _confirm_reset(self, _=None) -> None:
        def do_reset(_):
            self.db.reset()
            self.page.pop_dialog()
            self.app.reset_all_views(keep=("settings",))
            self.toast("Progress reset." + (" Take the placement test again." if self.app.language == "en" else ""))
            self.page.run_task(self.app.go, self.app.home_key())

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Reset progress?"),
                content=w.bilingual("This deletes your levels, history, study plan and your Chinese course progress. Your saved words and settings stay.", "Esto borra tus niveles, historial, plan de estudio y tu avance en chino. Tus palabras guardadas y ajustes se mantienen."),
                actions=[ft.TextButton("Cancel", on_click=lambda _: self.page.pop_dialog()), ft.FilledButton("Reset", on_click=do_reset)],
            )
        )
