"""Course ingestion CLI script for loading and verifying curriculum YAML files."""

import argparse
import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from app.curriculum.service import CurriculumService
from app.db.base import Base
from app.db.session import async_session_factory, engine

console = Console()


async def ingest(file_path: str) -> None:
    """Ingest course definition file into the database."""
    path = Path(file_path)
    if not path.exists():
        # Try looking in data/courses/
        alt_path = Path("data") / "courses" / file_path
        if alt_path.exists():
            path = alt_path
        else:
            console.print(f"[bold red]Error:[/bold red] Course file not found at '{file_path}'")
            sys.exit(1)

    console.print(f"[cyan]Ingesting course definition from:[/cyan] {path.resolve()}")

    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        service = CurriculumService(session)
        try:
            course = await service.ingest_course_from_file(path)
            console.print(
                f"[bold green]Successfully ingested course:[/bold green] {course.name} ([dim]{course.slug}[/dim])"
            )

            # Display overview table
            table = Table(title=f"Curriculum Overview — {course.name}")
            table.add_column("Topic", style="cyan", no_wrap=True)
            table.add_column("Concept", style="magenta")
            table.add_column("Slug", style="dim")
            table.add_column("Difficulty", justify="right")
            table.add_column("Prerequisites", style="yellow")

            total_concepts = 0
            for topic in course.topics:
                for concept in topic.concepts:
                    total_concepts += 1
                    prereqs = [
                        assoc.prerequisite.name
                        for assoc in concept.prerequisite_associations
                        if assoc.prerequisite
                    ]
                    prereq_str = ", ".join(prereqs) if prereqs else "-"
                    table.add_row(
                        topic.name,
                        concept.name,
                        concept.slug,
                        f"{concept.difficulty_estimate:.2f}",
                        prereq_str,
                    )

            console.print(table)
            console.print(
                f"[green]Total Topics:[/green] {len(course.topics)} | [green]Total Concepts:[/green] {total_concepts}"
            )

        except Exception as exc:
            console.print(f"[bold red]Ingestion Failed:[/bold red] {exc}")
            sys.exit(1)


def main() -> None:
    """CLI entrypoint for course ingestion."""
    parser = argparse.ArgumentParser(description="Ingest curriculum YAML definition into database.")
    parser.add_argument(
        "file", help="Path to YAML course definition file (e.g. data/courses/python.yaml)"
    )
    args = parser.parse_args()

    asyncio.run(ingest(args.file))


if __name__ == "__main__":
    main()
