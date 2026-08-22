"""CLI main entrypoint."""

import contextlib
import sys

from rich.console import Console

# Ensure UTF-8 output when possible on Windows consoles
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    with contextlib.suppress(Exception):
        sys.stdout.reconfigure(encoding="utf-8")

console = Console(force_terminal=True, legacy_windows=False)


def main() -> None:
    """Entrypoint function for the adaptive learning platform CLI."""
    console.print(
        "[bold cyan]Adaptive Learning Platform[/bold cyan] [dim]v0.1.0 (Foundation Initialized)[/dim]"
    )
    console.print("[green][OK] Foundation services configured.[/green]")


if __name__ == "__main__":
    main()
