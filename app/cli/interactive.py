"""Interactive Terminal Learning Experience using Rich and LangGraph."""

import time
from pathlib import Path

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from app.agents.workflow import LearningWorkflowRunner
from app.assessment.service import AssessmentService, QuestionService
from app.curriculum.models import Course
from app.curriculum.repository import CourseRepository
from app.curriculum.service import CurriculumService
from app.db.session import async_session_factory
from app.learner.diagnostic import DiagnosticService
from app.learner.models import User
from app.learner.schemas import LearnerCourseProgressSchema
from app.learner.service import LearnerService

console = Console(force_terminal=True, legacy_windows=False)


def render_progress_bar(val: float, length: int = 10) -> str:
    """Render a visual ASCII progress bar."""
    filled = int(round(val * length))
    return f"[{'█' * filled}{'░' * (length - filled)}] {int(val * 100)}%"


def get_status_color(status: str) -> str:
    """Color mapping for concept learning statuses."""
    mapping = {
        "mastered": "bold green",
        "practicing": "bold cyan",
        "learning": "bold yellow",
        "needs_review": "bold red",
        "unlearned": "dim white",
    }
    return mapping.get(status.lower(), "white")


class InteractiveLearningSession:
    """Manages the full interactive CLI experience for a learner."""

    def __init__(self, console_instance: Console | None = None) -> None:
        self.console = console_instance or console
        self.session_factory = async_session_factory
        self.runner = LearningWorkflowRunner(session_factory=self.session_factory)

    async def ensure_seed_data(self) -> None:
        """Seed default course and questions if database is currently empty."""
        async with self.session_factory() as session:
            course_repo = CourseRepository(session)
            courses = await course_repo.list_all()
            if not courses:
                self.console.print(
                    "[dim]Seeding default Python Fundamentals course & question bank...[/dim]"
                )
                curr_service = CurriculumService(session)
                q_service = QuestionService(session)

                course_path = Path("data") / "courses" / "python.yaml"
                questions_path = Path("data") / "questions" / "python_questions.yaml"

                if course_path.exists():
                    await curr_service.ingest_course_from_file(course_path)
                if questions_path.exists():
                    await q_service.ingest_questions_from_file(questions_path)

    async def select_or_create_user(self, username_override: str | None = None) -> User:
        """Prompt for or retrieve learner user account."""
        async with self.session_factory() as session:
            learner_service = LearnerService(session)
            users = await learner_service.user_repo.list_all(limit=10)

            if username_override:
                return await learner_service.get_or_create_user(
                    username=username_override,
                    display_name=username_override.capitalize(),
                )

            if users:
                self.console.print("\n[bold]Select an existing learner or create a new one:[/bold]")
                for idx, u in enumerate(users, 1):
                    self.console.print(f"  [cyan]{idx}[/cyan]. {u.username} ({u.display_name})")
                self.console.print(
                    f"  [cyan]{len(users) + 1}[/cyan]. [italic]Create new learner profile[/italic]"
                )

                choice = Prompt.ask("Choose learner", default="1")
                if choice.isdigit() and 1 <= int(choice) <= len(users):
                    return users[int(choice) - 1]

            # Create new user
            new_username = Prompt.ask("Enter unique username", default="learner_1")
            new_display = Prompt.ask("Enter display name", default=new_username.capitalize())
            return await learner_service.get_or_create_user(
                username=new_username, display_name=new_display
            )

    async def select_course(self, course_slug_override: str | None = None) -> Course:
        """Select course to study."""
        async with self.session_factory() as session:
            course_repo = CourseRepository(session)
            courses = await course_repo.list_all()

            if not courses:
                raise RuntimeError("No courses found in database. Ingestion failed.")

            if course_slug_override:
                for c in courses:
                    if c.slug == course_slug_override or c.id == course_slug_override:
                        return c

            if len(courses) == 1:
                return courses[0]

            self.console.print("\n[bold]Available Courses:[/bold]")
            for idx, c in enumerate(courses, 1):
                self.console.print(f"  [cyan]{idx}[/cyan]. {c.name} ({c.slug})")

            choice = Prompt.ask("Choose course", default="1")
            idx = int(choice) - 1 if choice.isdigit() and 1 <= int(choice) <= len(courses) else 0
            return courses[idx]

    def render_knowledge_dashboard(
        self, progress: LearnerCourseProgressSchema, user: User, course: Course
    ) -> None:
        """Display knowledge status dashboard."""
        self.console.print()
        header_text = Text()
        header_text.append(f"Learner: {user.display_name} (@{user.username})\n", style="bold cyan")
        header_text.append(f"Course:  {course.name}\n", style="bold white")
        header_text.append(
            f"Overall Progress: {progress.mastered_concepts}/{progress.total_concepts} Concepts Mastered "
            f"({int(progress.overall_progress * 100)}%)",
            style="bold green" if progress.overall_progress >= 0.8 else "bold yellow",
        )
        self.console.print(Panel(header_text, title="🎓 Knowledge Dashboard", border_style="cyan"))

        table = Table(title="Concept Mastery Matrix", show_header=True, header_style="bold magenta")
        table.add_column("Concept", style="white", min_width=20)
        table.add_column("Status", justify="center", min_width=12)
        table.add_column("Mastery", justify="center", min_width=16)
        table.add_column("Confidence", justify="center", min_width=10)
        table.add_column("Attempts", justify="center", min_width=8)

        for cs in progress.concept_states:
            status_style = get_status_color(cs.status)
            bar = render_progress_bar(cs.mastery)
            conf_str = f"{int(cs.confidence * 100)}%"
            attempts_str = f"{cs.correct_count}/{cs.attempt_count}"
            table.add_row(
                cs.concept_name,
                f"[{status_style}]{cs.status.upper()}[/{status_style}]",
                bar,
                conf_str,
                attempts_str,
            )

        self.console.print(table)
        self.console.print()

    def render_objective_banner(
        self,
        concept_name: str,
        selection_reason: str,
        recommendation_reasons: list[str] | None = None,
        score: float | None = None,
    ) -> None:
        """Display today's learning objective and explainable structured reasons."""
        content = (
            f"[bold green]Today's Objective:[/bold green] [bold white]{concept_name}[/bold white]\n"
        )
        if score is not None:
            content += f"[dim]Recommendation Priority Score: {score:.2f}[/dim]\n"
        content += f"\n[bold cyan]Why this concept?[/bold cyan]\n{selection_reason}\n"

        if recommendation_reasons:
            content += "\n[bold]Decision Factors:[/bold]\n"
            for r in recommendation_reasons:
                content += f"  • [italic yellow]{r}[/italic yellow]\n"

        self.console.print(Panel(content, title="🎯 Active Objective", border_style="green"))

    def render_lesson(self, lesson_markdown: str) -> None:
        """Render formatted pedagogical lesson."""
        md = Markdown(lesson_markdown)
        self.console.print(
            Panel(md, title="📖 Lesson Content", border_style="blue", padding=(1, 2))
        )

    def render_question_and_collect_answer(
        self,
        prompt: str,
        q_type: str,
        options: list[str],
        difficulty: float,
    ) -> tuple[str, float]:
        """Present question to learner and collect response."""
        q_text = f"[bold white]{prompt}[/bold white]\n[dim]Difficulty: {difficulty:.2f} | Type: {q_type.upper()}[/dim]\n"

        if q_type == "mcq" and options:
            q_text += "\n[bold]Options:[/bold]\n"
            for idx, opt in enumerate(options):
                choice_letter = chr(65 + idx)
                q_text += f"  [bold cyan]{choice_letter}[/bold cyan]) {opt}\n"
        elif q_type == "true_false":
            q_text += "\n[dim]Enter 'True' / 'T' or 'False' / 'F'[/dim]\n"

        self.console.print(Panel(q_text, title="❓ Assessment Question", border_style="yellow"))

        start_time = time.time()
        user_answer = Prompt.ask("\n[bold green]Your Answer[/bold green]")
        response_time_ms = round((time.time() - start_time) * 1000, 1)

        return user_answer, response_time_ms

    def render_grading_feedback(
        self,
        is_correct: bool,
        feedback: str,
        mastery_before: float,
        new_mastery: float,
        delta_mastery: float,
        new_status: str,
    ) -> None:
        """Render evaluation feedback and updated mastery delta."""
        result_title = "✅ Correct!" if is_correct else "❌ Needs Review"
        border_col = "green" if is_correct else "red"

        sign = "+" if delta_mastery >= 0 else ""
        delta_str = f"({sign}{delta_mastery * 100:.1f}%)"
        status_col = get_status_color(new_status)

        content = (
            f"[bold {border_col}]{feedback}[/bold {border_col}]\n\n"
            f"[bold]Mastery Progression:[/bold] "
            f"{int(mastery_before * 100)}% ➔ [bold {border_col}]{int(new_mastery * 100)}%[/bold {border_col}] "
            f"[dim]{delta_str}[/dim] | "
            f"Status: [{status_col}]{new_status.upper()}[/{status_col}]"
        )

        self.console.print(Panel(content, title=result_title, border_style=border_col))

    async def run_diagnostic_flow(self, user: User, course: Course) -> None:
        """Execute diagnostic assessment for returning learners."""
        async with self.session_factory() as session:
            diag_service = DiagnosticService(session)
            attempt, questions = await diag_service.build_diagnostic_assessment(
                user_id=user.id,
                course_id=course.id,
                question_count=3,
            )

        self.console.print(
            f"\n[bold yellow]📋 Starting Diagnostic Assessment ({len(questions)} Questions)[/bold yellow]"
        )

        for idx, q in enumerate(questions, 1):
            self.console.print(
                f"\n[bold magenta]Diagnostic Question {idx}/{len(questions)}[/bold magenta]"
            )
            ans, resp_time = self.render_question_and_collect_answer(
                prompt=q.prompt,
                q_type=q.type,
                options=q.options,
                difficulty=q.difficulty,
            )

            async with self.session_factory() as session:
                assess_service = AssessmentService(session)
                _, eval_res, mastery_res = await assess_service.submit_question_answer(
                    assessment_attempt_id=attempt.id,
                    question_id=q.id,
                    user_answer=ans,
                    response_time_ms=resp_time,
                )

            self.render_grading_feedback(
                is_correct=eval_res.is_correct,
                feedback=eval_res.feedback,
                mastery_before=mastery_res.previous_mastery,
                new_mastery=mastery_res.new_mastery,
                delta_mastery=mastery_res.delta_mastery,
                new_status=mastery_res.new_status,
            )

        # Calibrate state
        async with self.session_factory() as session:
            diag_service = DiagnosticService(session)
            cal_summary = await diag_service.calibrate_knowledge_state(attempt.id)
            self.console.print(
                f"\n[bold green]✓ Diagnostic Complete! Calibrated score: {cal_summary.score_percentage:.1f}%[/bold green]\n"
            )

    async def run(
        self,
        username: str | None = None,
        course_slug: str | None = None,
        max_steps: int = 10,
    ) -> None:
        """Execute the interactive CLI learning journey."""
        self.console.print(
            "\n[bold cyan]🧠 Adaptive Learning Platform[/bold cyan] [dim]v1.0 (MVP)[/dim]\n"
        )

        await self.ensure_seed_data()
        user = await self.select_or_create_user(username)
        course = await self.select_course(course_slug)

        # Check for returning learner diagnostic
        async with self.session_factory() as session:
            diag_service = DiagnosticService(session)
            profile = await diag_service.detect_returning_learner(user.id, course.id)

            if profile.is_returning and profile.is_diagnostic_recommended:
                self.console.print(
                    Panel(
                        f"Welcome back, [bold cyan]{user.display_name}[/bold cyan]!\n"
                        f"It has been [bold]{profile.days_since_active:.1f} days[/bold] since your last activity.\n"
                        f"Status: [yellow]{profile.diagnostic_reason}[/yellow]",
                        title="👋 Returning Learner Detected",
                        border_style="yellow",
                    )
                )
                take_diag = Confirm.ask(
                    "Would you like to take a quick 3-question diagnostic quiz to calibrate your knowledge?",
                    default=True,
                )
                if take_diag:
                    await self.run_diagnostic_flow(user, course)

        async with self.session_factory() as session:
            learner_service = LearnerService(session)
            progress = await learner_service.get_learner_course_progress(user.id, course.id)
            self.render_knowledge_dashboard(progress, user, course)

        # Main Interactive Learning Loop
        step = 0
        while step < max_steps:
            step += 1
            self.console.print(f"\n[bold magenta]─── STEP {step}/{max_steps} ───[/bold magenta]")

            # 1. Prepare Lesson & Question
            with self.console.status(
                "[bold green]Analyzing knowledge graph & generating lesson...[/bold green]"
            ):
                state = await self.runner.prepare_lesson_and_question(
                    user_id=user.id,
                    course_id=course.id,
                    max_steps=max_steps,
                )

            if state.get("is_finished"):
                self.console.print(f"\n[bold green]🎉 {state.get('finish_reason')}[/bold green]\n")
                break

            # 2. Render Objective & Pedagogical Lesson
            self.render_objective_banner(
                concept_name=state.get("current_concept_name", "Concept"),
                selection_reason=state.get(
                    "selection_reason", "Recommended step in learning path."
                ),
                recommendation_reasons=state.get("recommendation_reasons", []),
                score=state.get("recommendation_score"),
            )

            self.render_lesson(state.get("lesson_full_markdown", ""))

            # 3. Present Question & Collect Answer
            user_answer, response_time_ms = self.render_question_and_collect_answer(
                prompt=state.get("question_prompt", ""),
                q_type=state.get("question_type", "short_answer"),
                options=state.get("question_options", []),
                difficulty=state.get("question_difficulty", 0.5),
            )

            # 4. Grade Answer & Update Mastery
            with self.console.status(
                "[bold cyan]Evaluating response & updating mastery...[/bold cyan]"
            ):
                updated_state = await self.runner.submit_answer_and_update(
                    state=state,
                    learner_answer=user_answer,
                    response_time_ms=response_time_ms,
                )

            # 5. Render Feedback
            self.render_grading_feedback(
                is_correct=updated_state.get("is_correct", False),
                feedback=updated_state.get("eval_feedback", ""),
                mastery_before=updated_state.get("mastery_before", 0.0),
                new_mastery=updated_state.get("new_mastery", 0.0),
                delta_mastery=updated_state.get("delta_mastery", 0.0),
                new_status=updated_state.get("new_status", "learning"),
            )

            # 6. Check Continuation
            if step < max_steps:
                self.console.print()
                cont = Confirm.ask("Ready for the next concept?", default=True)
                if not cont:
                    self.console.print(
                        "\n[bold cyan]Session saved. Great learning today![/bold cyan]\n"
                    )
                    break

        # Final Dashboard Summary
        async with self.session_factory() as session:
            learner_service = LearnerService(session)
            final_progress = await learner_service.get_learner_course_progress(user.id, course.id)
            self.render_knowledge_dashboard(final_progress, user, course)
