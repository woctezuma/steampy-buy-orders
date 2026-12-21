import sys
from unittest.mock import patch

from apply_workflow import cli


def test_cli_defaults_to_dry_run() -> None:
    with (
        patch("apply_workflow.main") as mock_main,
        patch.object(sys, "argv", ["apply_workflow.py"]),
    ):
        cli()

    mock_main.assert_called_once_with(apply=False)


def test_cli_apply_enables_order_changes() -> None:
    with (
        patch("apply_workflow.main") as mock_main,
        patch.object(sys, "argv", ["apply_workflow.py", "--apply"]),
    ):
        cli()

    mock_main.assert_called_once_with(apply=True)
