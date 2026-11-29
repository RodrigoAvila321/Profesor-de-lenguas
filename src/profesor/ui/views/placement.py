from __future__ import annotations

import flet as ft

from ... import content
from ... import levels as lv
from .. import widgets as w
from .base import BaseView


class PlacementView(BaseView):
    skill = "placement"

    def prepare(self, restart: bool = False, **kwargs) -> None:
        if restart or not self._built:
            self._built = True
            self.stage = "intro"
            self.engine: lv.PlacementEngine | None = None
            self.writing_result: dict | None = None
            self.skill_estimates: dict[str, str] = {}
            self.final_levels = None
            self.render()

    # ------------------------------------------------------------------ stages
    def render(self) -> None:
        {"intro": self._intro, "question": self._question, "writing": self._writing, "result": self._result}[self.stage]()

    def _intro(self) -> None:
        steps = [
            (ft.Icons.QUIZ_ROUNDED, "Adaptive questions", "Grammar, vocabulary, reading and listening. Questions get easier or harder depending on your answers.", "Gramática, vocabulario, lectura y audio. Las preguntas se ajustan según tus respuestas."),
            (ft.Icons.EDIT_ROUNDED, "A short text", "Write a few sentences about yourself (AI evaluation, optional).", "Escribe unas oraciones sobre ti (evaluación con IA, opcional)."),
            (ft.Icons.ROUTE_ROUNDED, "Your plan", "You get your level in each skill and a personal study plan.", "Obtienes tu nivel en cada habilidad y un plan de estudio personal."),
        ]
        self.set(
            [
                w.header("Placement test", "Let's find your English level.", "Vamos a descubrir tu nivel de inglés.", "placement"),
                w.card(
                    ft.Column(
                        [
                            *[
                                ft.Row(
                                    [ft.Icon(icon, color=ft.Colors.PRIMARY, size=28), ft.Column([ft.Text(t, weight=ft.FontWeight.BOLD), w.bilingual(en, es, size=14)], spacing=2, expand=True, tight=True)],
                                    vertical_alignment=ft.CrossAxisAlignment.START,
                                    spacing=14,
                                )
                                for icon, t, en, es in steps
                            ],
                            w.bilingual(
                                "Don't guess: if you don't know an answer, press \"I don't know\". It takes about 10 minutes.",
                                "No adivines: si no sabes una respuesta, presiona \"I don't know\". Toma unos 10 minutos.",
                                italic=True,
                            ),
                            ft.FilledButton("Start the test", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=self._start),
                        ],
                        spacing=16,
                    ),
                    padding=20,
                ),
            ]
        )

    def _start(self, _=None) -> None:
        self.engine = lv.PlacementEngine(content.placement_questions())
        self.stage = "question"
        self.refresh()

    def _question(self) -> None:
        eng = self.engine
        q = eng.next_question() if eng else None
        if q is None:
            self._finish_questions()
            return
        n = len(eng.answers) + 1
        body: list[ft.Control] = [
            ft.Row([ft.Text(f"Question {n}", weight=ft.FontWeight.BOLD, expand=True), ft.Text(lv.SKILL_NAMES[q["skill"]][0], color=w.SKILL_COLORS.get(q["skill"]))]),
            ft.ProgressBar(value=eng.progress, bar_height=8, border_radius=8),
        ]
        if q.get("passage"):
            body.append(ft.Container(content=ft.Text(q["passage"], size=16, selectable=True), bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, border_radius=12, padding=14))
        if q.get("audio_text"):
            body.append(
                ft.Row(
                    [
                        ft.FilledTonalButton("Play audio", icon=ft.Icons.PLAY_CIRCLE_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, q["audio_text"])),
                        ft.TextButton("Slower", icon=ft.Icons.SLOW_MOTION_VIDEO_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, q["audio_text"], True)),
                    ],
                    wrap=True,
                )
            )
        body.append(w.bilingual(q["prompt"], q.get("prompt_es"), size=17, weight=ft.FontWeight.W_500))
        for i, opt in enumerate(q["options"]):
            body.append(
                ft.OutlinedButton(
                    content=ft.Container(ft.Text(opt, size=16), padding=ft.Padding.symmetric(vertical=10), alignment=ft.Alignment.CENTER_LEFT),
                    on_click=lambda _, i=i: self._answer(q, i),
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                    width=10_000,
                )
            )
        body.append(ft.Row([ft.TextButton("I don't know", icon=ft.Icons.HELP_OUTLINE_ROUNDED, on_click=lambda _: self._answer(q, None))], alignment=ft.MainAxisAlignment.END))
        self.set([w.header("Placement test", "Choose the best answer.", "Elige la mejor respuesta.", "placement"), w.card(ft.Column(body, spacing=10), padding=20)])

    def _answer(self, q: dict, idx: int | None) -> None:
        self.engine.answer(q, idx)
        self.refresh()
        self.page.run_task(self.app.scroll_top)

    def _finish_questions(self) -> None:
        self.skill_estimates = self.engine.skill_levels()
        if self.tutor.available:
            self.stage = "writing"
            self._writing()
        else:
            self.stage = "result"
            self._result()

    # ------------------------------------------------------------------ writing
    def _writing(self) -> None:
        self.text_field = ft.TextField(
            multiline=True,
            min_lines=6,
            max_lines=14,
            hint_text="Example: My name is ... I work as ... In the future I would like to ...",
            border_radius=12,
        )
        self.status = ft.Container(visible=False)
        self.set(
            [
                w.header("Placement test", "Last step: a short text.", "Último paso: un texto corto.", "placement"),
                w.card(
                    ft.Column(
                        [
                            w.bilingual(
                                "Write 4-8 sentences about yourself, your work or studies, and your plans for the future.",
                                "Escribe 4 a 8 oraciones sobre ti, tu trabajo o estudios y tus planes para el futuro.",
                                size=16,
                            ),
                            self.text_field,
                            self.status,
                            ft.Row(
                                [
                                    ft.FilledButton("Evaluate my text", icon=ft.Icons.AUTO_AWESOME_ROUNDED, on_click=self._evaluate_writing),
                                    ft.TextButton("Skip this step", on_click=self._skip_writing),
                                ],
                                wrap=True,
                            ),
                        ],
                        spacing=12,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
            ]
        )

    async def _evaluate_writing(self, _=None) -> None:
        text = (self.text_field.value or "").strip()
        if len(text.split()) < 12:
            self.toast("Please write at least 2-3 sentences (12+ words).", error=True)
            return

        async def go():
            return await self.run_blocking(self.tutor.placement_writing, text, self.engine.overall_level())

        result = await self.guarded(self.status, "Your teacher is reading your text...", go)
        if result:
            self.writing_result = result
            self.stage = "result"
            self.refresh()

    def _skip_writing(self, _=None) -> None:
        self.stage = "result"
        self.refresh()

    # ------------------------------------------------------------------ results
    def _result(self) -> None:
        overall = self.engine.overall_level()
        writing_level = self.writing_result.get("estimated_level") if self.writing_result else None
        final = lv.combine_placement(self.skill_estimates, writing_level=writing_level)
        first_render = getattr(self, "final_levels", None) is None
        self.final_levels = final
        if first_render:
            self.db.set_levels(final)
            self.db.set("placement_done", True)
            self.db.set("placement_overall", overall)
            self.db.record_activity("reading", "placement", "Placement test", 0, {"overall": overall, "levels": final})

        rows = []
        for skill in lv.SKILLS:
            rows.append(
                ft.Row(
                    [
                        ft.Icon(w.SKILL_ICONS[skill], color=w.SKILL_COLORS[skill]),
                        ft.Text(lv.SKILL_NAMES[skill][0], expand=True, size=16),
                        ft.Text(lv.LEVEL_NAMES[final[skill]][0], color=ft.Colors.ON_SURFACE_VARIANT),
                        w.level_chip(final[skill]),
                    ],
                    spacing=12,
                )
            )
        extra: list[ft.Control] = []
        if self.writing_result:
            extra.append(w.bilingual(self.writing_result.get("overall_comment", ""), self.writing_result.get("overall_comment_es", "")))
        if not self.skill_estimates or "speaking" not in self.skill_estimates:
            extra.append(
                w.bilingual(
                    "Your speaking level is an estimate. It will adjust automatically as you practise.",
                    "Tu nivel de speaking es una estimación. Se ajustará automáticamente a medida que practiques.",
                    size=13,
                    italic=True,
                )
            )
        self.plan_area = ft.Container(visible=False)
        self.set(
            [
                w.header("Your results", "Great job! Here is your starting point.", "¡Buen trabajo! Este es tu punto de partida.", "placement"),
                w.card(
                    ft.Column(
                        [
                            ft.Row(
                                [ft.Text("Overall level", size=18, expand=True), w.level_chip(overall)],
                            ),
                            ft.Text(f"{lv.LEVEL_NAMES[overall][0]} · {lv.LEVEL_NAMES[overall][1]}", color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Divider(),
                            *rows,
                            *extra,
                        ],
                        spacing=10,
                    ),
                    padding=20,
                ),
                self.plan_area,
                ft.FilledButton("Start learning", icon=ft.Icons.ROCKET_LAUNCH_ROUNDED, on_click=lambda _: self.page.run_task(self.app.go, "home")),
            ]
        )
        if first_render and self.tutor.available:
            self.page.run_task(self._make_plan)

    async def _make_plan(self) -> None:
        weak = []
        if self.writing_result:
            weak += [f"{e.get('type')}: {e.get('original')} -> {e.get('correction')}" for e in self.writing_result.get("errors", [])[:6]]
        wrong = [a for a in self.engine.answers if not a.correct]
        weak += sorted({f"{a.skill} questions at {a.level}" for a in wrong})[:6]

        async def go():
            return await self.run_blocking(self.tutor.study_plan, self.final_levels, weak)

        plan = await self.guarded(self.plan_area, "Creating your personal study plan...", go)
        if plan:
            self.db.set("study_plan", plan)
            self.plan_area.content = w.notice(
                "Your personal study plan is ready. You can see it on the Home screen.",
                "Tu plan de estudio personal está listo. Lo puedes ver en la pantalla de inicio.",
                "ok",
            )
            self.update()
