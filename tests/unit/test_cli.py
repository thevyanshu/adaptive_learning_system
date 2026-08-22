"""Unit test for CLI entrypoint."""

import pytest

from app.cli.__main__ import main


def test_cli_help(capsys):
    """Test that main CLI runs help output."""
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "Adaptive Learning Platform CLI" in captured.out
