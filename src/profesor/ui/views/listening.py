from __future__ import annotations

import random

import flet as ft

from ... import content
from ... import levels as lv
from ...config import TOPICS, cache_dir
from ...services import news, speech
from .. import theme as th
from .. import widgets as w
from .base import BaseView


class ListeningView(BaseView):
    skill = "listening"

    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.mode = "meetings"
            self.topic = (self.settings.focus_topics or list(TOPICS))[0]
            self.lesson: dict | None = None
            self.list_area = ft.Container()
        super().prepare(**kwargs)

    # ---------------------------------------------------------------- picker
    def render(self) -> None:
        if self.lesson is not None:
            self._render_lesson()
            return
        selector = ft.SegmentedButton(
            selected=[self.mode],
            segments=[
                ft.Segment(value="meetings", label=ft.Text("Meetings")),
                ft.Segment(value="news", label=ft.Text("News")),
                ft.Segment(value="library", label=ft.Text("Library")),
                ft.Segment(value="radio", label=ft.Text("Radio")),
            ],
            on_change=self._on_mode,
            show_selected_icon=False,
        )
        self.set(
            [
                w.header("Listening", f"Business reports and meeting simulations. Assess your comprehension after each one. Current level: {self.level}.", f"Reportajes de negocios y simulaciones de reuniones. Evalúa tu comprensión después de cada uno. Nivel actual: {self.level}.", "listening"),
                selector,
                self.list_area,
            ]
        )
        self._fill_list()

    def _on_mode(self, e) -> None:
        self.mode = next(iter(e.control.selected), "meetings")
        self._fill_list()
        self.update()

    def _fill_list(self) -> None:
        if self.mode == "library":
            rows = [w.bilingual("Business recordings for each level, with transcript and translation. Available offline.", "Grabaciones de negocios para cada nivel, con transcripción y traducción. Disponibles sin conexión.", size=13, color=w.MUTED)]
            for t in content.library(self.level):
                rows.append(
                    w.card(
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.HEADSET_OUTLINED, color=w.SKILL_COLORS["listening"]),
                                ft.Column([ft.Text(t["title"], weight=ft.FontWeight.W_600), w.tag(TOPICS.get(t.get("topic", ""), ("Business",))[0], w.SKILL_COLORS["listening"])], spacing=4, expand=True),
                                w.level_chip(t["level"], small=True),
                            ],
                            spacing=12,
                        ),
                        on_click=lambda _, t=t: self.page.run_task(self._open_library, t),
                    )
                )
            self.list_area.content = ft.Column(rows, spacing=8)
        elif self.mode == "meetings":
            chips = [
                ft.Chip(
                    label=ft.Text(TOPICS[k][0]),
                    selected=self.topic == k,
                    on_select=lambda _, k=k: self._pick_topic(k),
                    show_checkmark=False,
                    selected_color=ft.Colors.PRIMARY_CONTAINER,
                )
                for k in TOPICS
            ]
            body: list[ft.Control] = [
                w.section_title("Meeting simulations", ft.Icons.GROUPS_OUTLINED),
                w.bilingual(
                    "A realistic workplace conversation between two colleagues, generated for your role and level and read by two different voices. Typical meeting language: agreeing, disagreeing politely, clarifying and agreeing next steps.",
                    "Una conversación laboral realista entre dos colegas, generada para tu cargo y nivel, leída por dos voces distintas. Lenguaje típico de reuniones: acordar, discrepar con cortesía, aclarar y acordar próximos pasos.",
                    size=14,
                    color=w.MUTED,
                ),
                w.overline("Topic"),
                ft.Row(chips, wrap=True, spacing=8, run_spacing=8),
            ]
            if self.tutor.available:
                body.append(ft.Row([ft.FilledButton("Generate meeting", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self._open_meeting))]))
            else:
                body.append(self.need_ai_notice())
            self.list_area.content = w.card(ft.Column(body, spacing=12), padding=20)
        elif self.mode == "radio":
            self.list_area.content = w.card(
                ft.Column(
                    [
                        w.section_title("NPR News Now", ft.Icons.RADIO_ROUNDED),
                        w.bilingual(
                            "The latest 5-minute news bulletin from US public radio, at real speed. Recommended for B2 and above.",
                            "El último boletín de noticias de 5 minutos de la radio pública de EE. UU., a velocidad real. Recomendado desde B2.",
                            size=14,
                        ),
                        ft.FilledButton("Load the latest bulletin", icon=ft.Icons.DOWNLOAD_ROUNDED, on_click=self._open_radio),
                    ],
                    spacing=10,
                )
            )
        else:
            rows: list[ft.Control] = [
                w.bilingual(
                    "Select a business headline and the AI coach turns it into a short news report at your level, read by a natural voice.",
                    "Selecciona un titular de negocios y el coach de IA lo convierte en un breve reportaje a tu nivel, leído por una voz natural.",
                    size=13,
                    color=w.MUTED,
                )
            ]
            if not self.tutor.available:
                rows.append(self.need_ai_notice())
            elif not self.app.news_cache:
                rows.append(ft.FilledTonalButton("Load today's headlines", icon=ft.Icons.REFRESH_ROUNDED, on_click=self._load_news))
            else:
                rows.append(ft.OutlinedButton("Random headline", icon=ft.Icons.SHUFFLE_ROUNDED, on_click=lambda _: self.page.run_task(self._open_news, random.choice(self.app.news_cache[:20]))))
                for item in self.app.news_cache[:15]:
                    rows.append(
                        w.card(
                            ft.Column([ft.Text(item.title, weight=ft.FontWeight.W_600), ft.Text(item.source, size=12, color=w.MUTED)], spacing=2),
                            padding=12,
                            on_click=lambda _, it=item: self.page.run_task(self._open_news, it),
                        )
                    )
            self.list_area.content = ft.Column(rows, spacing=8)

    async def _load_news(self, _=None) -> None:
        self.list_area.content = w.loading("Downloading headlines...")
        self.update()
        try:
            items, _errors = await self.run_blocking(news.fetch_headlines, self.settings.enabled_sources or None)
            self.app.news_cache = items
        except Exception:  # noqa: BLE001
            self.toast("Could not download the news. Check your connection.", error=True)
        self._fill_list()
        self.update()

    # ---------------------------------------------------------------- open
    async def _open_library(self, t: dict) -> None:
        self.lesson = {
            "title": t["title"],
            "source": "Profesor Library",
            "level": t["level"],
            "script": " ".join(t["paragraphs"]),
            "translation_es": " ".join(t["translation_es"]),
            "questions": t["questions"],
            "radio": False,
        }
        self._new_lesson_state()
        self.refresh()

    async def _open_news(self, item: news.NewsItem) -> None:
        self.list_area.content = w.loading(f"Writing a {self.level} news report about: {item.title}")
        self.update()
        try:
            script = await self.run_blocking(self.tutor.listening_script, self.level, item.title, item.summary or item.title, item.source)
        except Exception as e:  # noqa: BLE001
            self._fill_list()
            self.update()
            self.toast(str(e), error=True)
            return
        self.lesson = {
            "title": script.get("title") or item.title,
            "source": f"Based on {item.source}",
            "link": item.link,
            "level": self.level,
            "script": script.get("script", ""),
            "translation_es": script.get("translation_es", ""),
            "questions": script.get("questions", []),
            "radio": False,
        }
        self._new_lesson_state()
        self.refresh()

    def _pick_topic(self, key: str) -> None:
        self.topic = key
        self._fill_list()
        self.update()

    async def _open_meeting(self) -> None:
        topic = TOPICS[self.topic][0]
        self.list_area.content = w.card(w.loading(f"Preparing a {self.level} meeting simulation: {topic}..."))
        self.update()
        try:
            d = await self.run_blocking(self.tutor.meeting_dialogue, self.level, topic)
        except Exception as e:  # noqa: BLE001
            self._fill_list()
            self.update()
            self.toast(str(e), error=True)
            return
        names = {sp.get("id"): sp for sp in d.get("speakers", [])}
        lines = [ln for ln in d.get("lines", []) if ln.get("text")]
        self.lesson = {
            "title": d.get("title") or topic,
            "source": f"Meeting simulation · {topic}",
            "level": self.level,
            "context": d.get("context", ""),
            "context_es": d.get("context_es", ""),
            "speakers": names,
            "lines": lines,
            "script": " ".join(f"{names.get(ln['speaker'], {}).get('name', ln['speaker'])}: {ln['text']}" for ln in lines),
            "translation_es": "",
            "key_phrases": d.get("key_phrases", []),
            "questions": d.get("questions", []),
            "radio": False,
        }
        self._new_lesson_state()
        self.refresh()

    async def _open_radio(self, _=None) -> None:
        self.list_area.content = w.loading("Downloading the latest bulletin (about 5 MB)...")
        self.update()
        try:
            item = await self.run_blocking(news.fetch_radio_bulletin)
            data = await self.run_blocking(news.download_audio, item.audio_url)
        except Exception as e:  # noqa: BLE001
            self._fill_list()
            self.update()
            self.toast(str(e) or "Could not load the radio bulletin.", error=True)
            return
        self.lesson = {
            "title": item.title,
            "source": item.source + (f" · {item.published}" if item.published else ""),
            "level": "C1",
            "script": "",
            "translation_es": "",
            "questions": [],
            "radio": True,
            "audio": data,
        }
        self._new_lesson_state()
        self.refresh()

    def _new_lesson_state(self) -> None:
        self.answer: str | None = None
        self.show_script = False
        self.explanation: dict | None = None
        self.played = False

    def _back(self, _=None) -> None:
        self.page.run_task(self.app.player.stop)
        self.lesson = None
        self.refresh()

    # ---------------------------------------------------------------- lesson
    def _render_lesson(self) -> None:
        L = self.lesson
        self.help_area = ft.Container(visible=False)
        play_row = [ft.FilledButton("Play", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self._play, False))]
        if not L["radio"]:
            play_row.append(ft.FilledTonalButton("Play slowly", icon=ft.Icons.SLOW_MOTION_VIDEO_ROUNDED, on_click=lambda _: self.page.run_task(self._play, True)))
        play_row.append(ft.OutlinedButton("Stop", icon=ft.Icons.STOP_ROUNDED, on_click=lambda _: self.page.run_task(self.app.player.stop)))

        player = w.card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(ft.Icon(ft.Icons.GROUPS_OUTLINED if L.get("lines") else ft.Icons.GRAPHIC_EQ_ROUNDED, color=w.SKILL_COLORS["listening"], size=26), bgcolor=ft.Colors.with_opacity(0.10, w.SKILL_COLORS["listening"]), border_radius=10, padding=10),
                            ft.Column([ft.Text(L["title"], size=18, weight=ft.FontWeight.W_700), ft.Text(L["source"], size=12, color=w.MUTED)], expand=True, spacing=2),
                            w.level_chip(L["level"], small=True),
                        ],
                        spacing=12,
                    ),
                    *(
                        [
                            w.bilingual(L["context"], L.get("context_es", ""), size=14, color=w.MUTED),
                            ft.Row(
                                [
                                    ft.Row([ft.Container(width=10, height=10, bgcolor=th.NAVY if sid == "A" else w.SKILL_COLORS["listening"], border_radius=2), ft.Text(f"{sp.get('name', sid)}, {sp.get('role', '')}".strip(", "), size=13)], spacing=6, tight=True)
                                    for sid, sp in L["speakers"].items()
                                ],
                                wrap=True,
                                spacing=18,
                            ),
                        ]
                        if L.get("lines")
                        else []
                    ),
                    ft.Row(play_row, wrap=True),
                    w.bilingual("Listen at least twice before reviewing the transcript.", "Escucha al menos dos veces antes de revisar la transcripción.", size=13, color=w.MUTED),
                ],
                spacing=12,
            ),
            padding=20,
        )
        controls: list[ft.Control] = [ft.Row([ft.TextButton("Back", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=self._back)]), player]

        if self.answer is None:
            controls.append(
                w.card(
                    ft.Column(
                        [
                            w.bilingual("How much of the audio did you understand?", "¿Cuánto del audio entendiste?", size=16, weight=ft.FontWeight.W_500),
                            ft.Row(
                                [
                                    ft.OutlinedButton("Fully", icon=ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED, color=th.SUCCESS), on_click=lambda _: self.page.run_task(self._assess, "understood")),
                                    ft.OutlinedButton("Partially", icon=ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINE_ROUNDED, color=th.WARNING), on_click=lambda _: self.page.run_task(self._assess, "partly")),
                                    ft.OutlinedButton("Not really", icon=ft.Icon(ft.Icons.HIGHLIGHT_OFF_ROUNDED, color=th.DANGER), on_click=lambda _: self.page.run_task(self._assess, "not_understood")),
                                ],
                                wrap=True,
                            ),
                        ],
                        spacing=8,
                    )
                )
            )
        controls.append(self.help_area)

        if self.explanation:
            controls.append(self._explanation_card())

        if self.answer is not None or self.show_script:
            controls.append(self._transcript_card())
        elif L["script"]:
            controls.append(ft.Row([ft.TextButton("Show transcript", icon=ft.Icons.SUBJECT_ROUNDED, on_click=self._reveal)]))

        if self.answer is not None and L["questions"]:
            controls.append(w.card(ft.Column([w.section_title("Check your understanding", ft.Icons.QUIZ_ROUNDED), w.Quiz(L["questions"], on_done=self._quiz_done)], spacing=10)))
        self.set(controls)

    def _transcript_card(self) -> ft.Control:
        L = self.lesson
        if not L["script"]:
            if L["radio"]:
                if self.settings.has_stt:
                    return w.card(ft.Column([w.bilingual("Need the transcript? The app can transcribe the bulletin for you.", "¿Necesitas la transcripción? La app puede transcribir el boletín por ti.", size=14), ft.FilledTonalButton("Transcribe and explain", icon=ft.Icons.SUBTITLES_ROUNDED, on_click=lambda _: self.page.run_task(self._transcribe_radio))], spacing=8))
                return self.need_stt_notice()
            return ft.Container()
        if L.get("lines"):
            rows: list[ft.Control] = [w.section_title("Transcript", ft.Icons.SUBJECT_ROUNDED)]
            for ln in L["lines"]:
                sp = L["speakers"].get(ln["speaker"], {})
                color = th.NAVY if ln["speaker"] == "A" else w.SKILL_COLORS["listening"]
                rows.append(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Text(f"{sp.get('name', ln['speaker'])} · {sp.get('role', '')}".strip(" ·"), size=12, weight=ft.FontWeight.W_700, color=color),
                                w.bilingual(ln["text"], ln.get("translation_es", ""), size=15),
                            ],
                            spacing=2,
                        ),
                        padding=ft.Padding.only(left=12, top=4, bottom=4),
                        border=ft.Border.only(left=ft.BorderSide(3, color)),
                    )
                )
            return w.card(ft.Column(rows, spacing=10))
        return w.card(
            ft.Column(
                [w.section_title("Transcript", ft.Icons.SUBJECT_ROUNDED), w.bilingual(L["script"], L.get("translation_es") or None, size=16)],
                spacing=8,
            )
        )

    def _explanation_card(self) -> ft.Control:
        ex = self.explanation
        if ex.get("simple_explanation"):
            parts: list[ft.Control] = [w.section_title("What it meant", ft.Icons.LIGHTBULB_OUTLINE_ROUNDED), w.bilingual(ex["simple_explanation"], ex.get("simple_explanation_es", ""), size=16)]
        else:
            parts = [w.section_title("Key meeting language", ft.Icons.LIGHTBULB_OUTLINE_ROUNDED)]
        if ex.get("key_phrases"):
            if ex.get("simple_explanation"):
                parts.append(ft.Text("Key phrases", weight=ft.FontWeight.W_600))
            for k in ex["key_phrases"]:
                parts.append(
                    ft.Row(
                        [
                            ft.Column([ft.Text(k.get("phrase", ""), weight=ft.FontWeight.BOLD, color=w.SKILL_COLORS["listening"]), w.bilingual(k.get("meaning", ""), k.get("meaning_es", ""), size=14)], spacing=2, expand=True),
                            ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, tooltip="Listen", on_click=lambda _, t=k.get("phrase", ""): self.page.run_task(self.play_text, t, True)),
                            ft.IconButton(ft.Icons.BOOKMARK_ADD_ROUNDED, tooltip="Save to my words", on_click=lambda _, k=k: self._save_phrase(k)),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
        if ex.get("sentences"):
            tiles = []
            for s in ex["sentences"]:
                tiles.append(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Row([ft.Text(s.get("sentence", ""), weight=ft.FontWeight.W_500, expand=True, selectable=True), ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, icon_size=18, on_click=lambda _, t=s.get("sentence", ""): self.page.run_task(self.play_text, t, True))]),
                                w.bilingual("= " + s.get("paraphrase", ""), s.get("translation_es", ""), size=14, italic=True),
                            ],
                            spacing=2,
                        ),
                        padding=ft.Padding.symmetric(vertical=6),
                    )
                )
            parts.append(ft.ExpansionTile(title=ft.Text("Sentence by sentence"), leading=ft.Icon(ft.Icons.FORMAT_LIST_NUMBERED_ROUNDED), controls=tiles))
        return w.card(ft.Column(parts, spacing=10))

    # ---------------------------------------------------------------- actions
    async def _play(self, slow: bool) -> None:
        L = self.lesson
        self.played = True
        if L["radio"]:
            try:
                await self.app.player.play(L["audio"])
            except Exception as e:  # noqa: BLE001
                self.toast(f"Audio error: {e}", error=True)
        elif L.get("lines"):
            try:
                genders = (L["speakers"].get("A", {}).get("gender"), L["speakers"].get("B", {}).get("gender"))
                data = await speech.synthesize_dialogue(self.settings, [(ln["speaker"], ln["text"]) for ln in L["lines"]], slow=slow, genders=genders)
                await self.app.player.play(data)
            except speech.SpeechError as e:
                self.toast(str(e), error=True)
            except Exception as e:  # noqa: BLE001
                self.toast(f"Audio error: {e}", error=True)
        else:
            await self.play_text(L["script"], slow=slow)

    def _reveal(self, _=None) -> None:
        self.show_script = True
        self.refresh()

    async def _assess(self, answer: str) -> None:
        L = self.lesson
        self.answer = answer
        self.record("radio" if L["radio"] else "audio", L["title"], lv.FEEDBACK_POINTS[answer], {"self_assessment": answer})
        self.refresh()
        if answer != "understood":
            await self._explain()

    async def _explain(self) -> None:
        L = self.lesson
        if L.get("lines"):
            self.explanation = {
                "simple_explanation": "",
                "simple_explanation_es": "",
                "key_phrases": L.get("key_phrases", []),
                "sentences": [],
            }
            self.refresh()
            return
        if not L["script"]:
            return  # radio without transcript: the transcript card offers transcription
        if not self.tutor.available:
            self.help_area.content = w.notice(
                "Review the transcript and translation below. With the AI coach (Settings) you also receive a plain-English explanation of each sentence.",
                "Revisa la transcripción y la traducción a continuación. Con el coach de IA (Ajustes) también recibes una explicación simple de cada oración.",
                "info",
            )
            self.help_area.visible = True
            self.update()
            return

        async def go():
            return await self.run_blocking(self.tutor.explain_listening, self.level, L["script"], self.answer or "partly")

        result = await self.guarded(self.help_area, "Your coach is preparing an explanation...", go)
        if result:
            self.explanation = result
            self.refresh()

    async def _transcribe_radio(self) -> None:
        L = self.lesson
        path = cache_dir() / "radio_bulletin.mp3"
        path.write_bytes(L["audio"])

        async def go():
            return await self.run_blocking(speech.transcribe, self.settings, str(path))

        text = await self.guarded(self.help_area, "Transcribing the bulletin (this can take a minute)...", go)
        if text:
            L["script"] = text
            self.help_area.visible = False
            self.refresh()
            if self.answer != "understood":
                await self._explain()

    def _save_phrase(self, k: dict) -> None:
        added = self.db.add_word(k.get("phrase", ""), k.get("meaning_es", ""), k.get("meaning", ""), "", self.lesson["title"])
        self.toast("Saved to your words." if added else "Already in your words.")

    def _quiz_done(self, correct: int, total: int) -> None:
        self.record("quiz", f"Quiz: {self.lesson['title']}", lv.points_for_quiz(correct, total), {"correct": correct, "total": total})
