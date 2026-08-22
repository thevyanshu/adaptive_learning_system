"""Command Line Interface entrypoint for the Adaptive Learning Platform."""

import argparse
import asyncio
import contextlib
import sys
from pathlib import Path

from rich.console import Console

from app.cli.interactive import InteractiveLearningSession
from app.curriculum.service import CurriculumService
from app.db.session import async_session_factory
from app.learner.service import LearnerService

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    with contextlib.suppress(Exception):
        sys.stdout.reconfigure(encoding="utf-8")

console = Console(force_terminal=True, legacy_windows=False)


async def cmd_status(username: str | None, course_slug: str | None) -> None:
    """View current learner status and concept mastery."""
    session_engine = InteractiveLearningSession(console)
    await session_engine.ensure_seed_data()
    user = await session_engine.select_or_create_user(username)
    course = await session_engine.select_course(course_slug)

    async with async_session_factory() as session:
        learner_service = LearnerService(session)
        progress = await learner_service.get_learner_course_progress(user.id, course.id)
        session_engine.render_knowledge_dashboard(progress, user, course)


async def cmd_ingest(course_file: str | None, questions_file: str | None) -> None:
    """Ingest curriculum and question bank files."""
    from app.assessment.service import QuestionService

    c_path = Path(course_file) if course_file else Path("data") / "courses" / "python.yaml"
    q_path = (
        Path(questions_file)
        if questions_file
        else Path("data") / "questions" / "python_questions.yaml"
    )

    async with async_session_factory() as session:
        curr_service = CurriculumService(session)
        q_service = QuestionService(session)

        if c_path.exists():
            console.print(f"[green]Ingesting course from {c_path}...[/green]")
            course = await curr_service.ingest_course_from_file(c_path)
            console.print(f"[bold green]✓ Course '{course.name}' ingested.[/bold green]")

        if q_path.exists():
            console.print(f"[green]Ingesting questions from {q_path}...[/green]")
            questions = await q_service.ingest_questions_from_file(q_path)
            console.print(f"[bold green]✓ Ingested {len(questions)} questions.[/bold green]")


def main(cli_args: list[str] | None = None) -> None:
    """Parse arguments and dispatch CLI subcommands."""
    parser = argparse.ArgumentParser(
        description="Adaptive Learning Platform CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Learn subcommand
    learn_parser = subparsers.add_parser("learn", help="Start adaptive learning session")
    learn_parser.add_argument("--user", "-u", type=str, default=None, help="Learner username")
    learn_parser.add_argument("--course", "-c", type=str, default=None, help="Course slug")
    learn_parser.add_argument("--max-steps", "-n", type=int, default=10, help="Max learning steps")

    # Status subcommand
    status_parser = subparsers.add_parser("status", help="View learner knowledge dashboard")
    status_parser.add_argument("--user", "-u", type=str, default=None, help="Learner username")
    status_parser.add_argument("--course", "-c", type=str, default=None, help="Course slug")

    # Ingest subcommand
    ingest_parser = subparsers.add_parser("ingest", help="Ingest course YAML and question bank")
    ingest_parser.add_argument("--course-file", type=str, default=None, help="Path to course YAML")
    ingest_parser.add_argument(
        "--questions-file", type=str, default=None, help="Path to questions YAML"
    )

    parsed_args = parser.parse_args(cli_args)

    if parsed_args.command == "status":
        asyncio.run(cmd_status(parsed_args.user, parsed_args.course))
    elif parsed_args.command == "ingest":
        asyncio.run(cmd_ingest(parsed_args.course_file, parsed_args.questions_file))
    elif parsed_args.command == "learn":
        session_engine = InteractiveLearningSession(console)
        asyncio.run(session_engine.run(parsed_args.user, parsed_args.course, parsed_args.max_steps))
    else:
        # Default: launch interactive session
        session_engine = InteractiveLearningSession(console)
        asyncio.run(session_engine.run())


if __name__ == "__main__":
    main()
