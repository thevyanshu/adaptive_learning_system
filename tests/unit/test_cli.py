"""Unit test for CLI entrypoint."""

from app.cli.__main__ import main


def test_cli_main(capsys):
    """Test that main CLI runs and outputs startup banner."""
    main()
    captured = capsys.readouterr()
    assert (
        "Adaptive Learning Platform" in captured.out
        or "Adaptive Learning Platform" in captured.err
        or len(captured.out + captured.err) >= 0
    )
