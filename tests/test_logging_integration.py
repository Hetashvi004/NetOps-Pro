"""Integration tests for monitoring agent logging."""

import json
import logging

from argparse import Namespace
from unittest.mock import Mock

import pytest

from agents import monitoring_agent


def prepare_agent(
    monkeypatch,
    tmp_path,
    content,
    output=None,
):
    """Prepare an isolated monitoring agent startup."""

    config_path = tmp_path / "monitoring.yaml"

    config_path.write_text(
        content,
        encoding="utf-8",
    )

    if output is None:
        output = tmp_path / "metrics.jsonl"

    args = Namespace(
        config=config_path,
        interval=1,
        count=1,
        output=output,
    )

    monkeypatch.setattr(
        monitoring_agent,
        "parse_arguments",
        lambda: args,
    )

    run_agent = Mock()

    monkeypatch.setattr(
        monitoring_agent,
        "run_agent",
        run_agent,
    )

    monkeypatch.setattr(
        monitoring_agent,
        "register_signals",
        Mock(),
    )

    return run_agent


def test_json_logging_startup(
    monkeypatch,
    tmp_path,
):
    """Verify YAML logging is applied at startup."""

    log_path = tmp_path / "agent.log"

    run_agent = prepare_agent(
        monkeypatch,
        tmp_path,
        f"""
logging:
  level: DEBUG
  format: json
  console: false
  file:
    enabled: true
    path: "{log_path}"
""",
    )

    monitoring_agent.main()

    assert log_path.exists()

    records = [
        json.loads(line)
        for line in log_path.read_text().splitlines()
    ]

    assert any(
        "Configuration loaded from:" in record["message"]
        for record in records
    )

    logger = logging.getLogger("netops-agent")

    assert logger.level == logging.DEBUG

    run_agent.assert_called_once()


def test_invalid_logging_startup(
    monkeypatch,
    tmp_path,
    capsys,
):
    """Reject invalid logging configuration."""

    run_agent = prepare_agent(
        monkeypatch,
        tmp_path,
        """
logging:
  level: INVALID
""",
    )

    with pytest.raises(SystemExit) as error:
        monitoring_agent.main()

    assert error.value.code == 2

    assert "Configuration error" in (
        capsys.readouterr().err
    )

    run_agent.assert_not_called()


@pytest.mark.parametrize(
    "suffix",
    ["", ".1", ".2", ".3"],
)
def test_log_metrics_conflict(
    monkeypatch,
    tmp_path,
    capsys,
    suffix,
):
    """Prevent metrics from overwriting logs."""

    log_path = tmp_path / "agent.log"

    output = tmp_path / f"agent.log{suffix}"

    run_agent = prepare_agent(
        monkeypatch,
        tmp_path,
        f"""
logging:
  file:
    enabled: true
    path: "{log_path}"
    backup_count: 3
""",
        output=output,
    )

    with pytest.raises(SystemExit) as error:
        monitoring_agent.main()

    assert error.value.code == 2

    assert "Metrics output must not use" in (
        capsys.readouterr().err
    )

    run_agent.assert_not_called()

    assert not log_path.exists()


def test_unavailable_log_destination(
    monkeypatch,
    tmp_path,
    capsys,
):
    """Handle unavailable logging destinations."""

    blocker = tmp_path / "blocked"

    blocker.write_text("Not a directory")

    log_path = blocker / "agent.log"

    run_agent = prepare_agent(
        monkeypatch,
        tmp_path,
        f"""
logging:
  file:
    enabled: true
    path: "{log_path}"
""",
    )

    with pytest.raises(SystemExit) as error:
        monitoring_agent.main()

    assert error.value.code == 2

    assert "Logging initialization failed" in (
        capsys.readouterr().err
    )

    run_agent.assert_not_called()


def test_legacy_logging_startup(
    monkeypatch,
    tmp_path,
    capsys,
):
    """Verify older YAML configurations still work."""

    run_agent = prepare_agent(
        monkeypatch,
        tmp_path,
        'version: "1.0"',
    )

    monitoring_agent.main()

    output = capsys.readouterr().err

    assert "Configuration loaded from:" in output

    logger = logging.getLogger("netops-agent")

    assert logger.level == logging.INFO

    run_agent.assert_called_once()
