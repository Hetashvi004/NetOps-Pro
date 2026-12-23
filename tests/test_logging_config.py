"""Automated tests for centralized logging."""

import json
import logging

from datetime import datetime
from logging.handlers import RotatingFileHandler

import pytest

from agents.logging_config import (
    JSONFormatter,
    LOGGER_NAMES,
    configure_logging,
)


def make_config(
    tmp_path,
    level="INFO",
    log_format="json",
    console=False,
    enabled=True,
    max_bytes=5242880,
    backup_count=3,
):
    """Create an isolated logging configuration."""

    return {
        "level": level,
        "format": log_format,
        "console": console,
        "file": {
            "enabled": enabled,
            "path": tmp_path / "netops-test.log",
            "max_bytes": max_bytes,
            "backup_count": backup_count,
        },
    }


def test_json_formatter():
    """Verify structured JSON fields."""

    record = logging.LogRecord(
        name="netops-agent",
        level=logging.INFO,
        pathname="monitoring_agent.py",
        lineno=100,
        msg="Snapshot %s completed",
        args=(1,),
        exc_info=None,
        func="run_agent",
    )

    result = json.loads(
        JSONFormatter().format(record)
    )

    assert result["level"] == "INFO"
    assert result["logger"] == "netops-agent"
    assert result["message"] == "Snapshot 1 completed"
    assert result["function"] == "run_agent"
    assert result["line"] == 100
    assert "thread" in result

    timestamp = datetime.fromisoformat(
        result["timestamp"]
    )

    assert timestamp.utcoffset().total_seconds() == 0


def test_default_logging(capsys):
    """Verify backward-compatible text logging."""

    configure_logging()

    logger = logging.getLogger("netops-agent")

    logger.debug("Hidden debug message")
    logger.info("Agent started")

    output = capsys.readouterr().err

    assert "Agent started" in output
    assert "INFO" in output
    assert "Hidden debug message" not in output


def test_json_console_logging(tmp_path, capsys):
    """Verify JSON output in the console."""

    config = make_config(
        tmp_path,
        console=True,
        enabled=False,
    )

    configure_logging(config)

    logging.getLogger("netops-agent").info(
        "JSON console test"
    )

    output = capsys.readouterr().err

    record = json.loads(output)

    assert record["message"] == "JSON console test"
    assert record["level"] == "INFO"


def test_debug_logging(tmp_path):
    """Verify configurable DEBUG logging."""

    config = make_config(
        tmp_path,
        level="DEBUG",
    )

    configure_logging(config)

    logging.getLogger("netops-agent").debug(
        "Debug message"
    )

    record = json.loads(
        config["file"]["path"].read_text()
    )

    assert record["level"] == "DEBUG"


def test_warning_level_filtering(tmp_path):
    """Verify severity-based filtering."""

    config = make_config(
        tmp_path,
        level="WARNING",
    )

    configure_logging(config)

    logger = logging.getLogger("netops-agent")

    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")

    records = [
        json.loads(line)
        for line in config["file"]["path"]
        .read_text().splitlines()
    ]

    assert len(records) == 2

    assert [
        record["level"] for record in records
    ] == ["WARNING", "ERROR"]


def test_file_logging(tmp_path):
    """Verify persistent JSON logging."""

    config = make_config(tmp_path)

    configure_logging(config)

    logging.getLogger("netops-agent").info(
        "Persistent logging test"
    )

    path = config["file"]["path"]

    assert path.exists()

    record = json.loads(path.read_text())

    assert record["message"] == (
        "Persistent logging test"
    )


def test_text_file_logging(tmp_path):
    """Verify plain-text file logging."""

    config = make_config(
        tmp_path,
        log_format="text",
    )

    configure_logging(config)

    logging.getLogger("netops-agent").info(
        "Text file test"
    )

    content = config["file"]["path"].read_text()

    assert "INFO" in content
    assert "Text file test" in content


def test_multiple_named_loggers(tmp_path):
    """Verify shared logging destinations."""

    config = make_config(tmp_path)

    configure_logging(config)

    for name in LOGGER_NAMES:
        logging.getLogger(name).info(
            "Message from %s",
            name,
        )

    records = [
        json.loads(line)
        for line in config["file"]["path"]
        .read_text().splitlines()
    ]

    assert len(records) == len(LOGGER_NAMES)

    assert {
        record["logger"] for record in records
    } == set(LOGGER_NAMES)


def test_exception_logging(tmp_path):
    """Verify exception stack trace capture."""

    config = make_config(tmp_path)

    configure_logging(config)

    logger = logging.getLogger("netops-collector")

    try:
        raise RuntimeError("Collector failed")
    except RuntimeError:
        logger.exception("Execution failure")

    record = json.loads(
        config["file"]["path"].read_text()
    )

    assert record["level"] == "ERROR"
    assert "exception" in record
    assert "RuntimeError" in record["exception"]
    assert "Collector failed" in record["exception"]


def test_log_rotation(tmp_path):
    """Verify rotation and backup retention."""

    config = make_config(
        tmp_path,
        max_bytes=1024,
        backup_count=3,
    )

    configure_logging(config)

    logger = logging.getLogger("netops-agent")

    for index in range(100):
        logger.info(
            "Rotation test message %s",
            index,
        )

    files = sorted(
        tmp_path.glob("netops-test.log*")
    )

    assert len(files) == 4

    assert {file.name for file in files} == {
        "netops-test.log",
        "netops-test.log.1",
        "netops-test.log.2",
        "netops-test.log.3",
    }

    for file in files:
        assert file.stat().st_size <= 1024

        for line in file.read_text().splitlines():
            json.loads(line)


def test_duplicate_handler_prevention(tmp_path):
    """Verify repeated configuration is safe."""

    config = make_config(tmp_path)

    for _ in range(5):
        configure_logging(config)

    for name in LOGGER_NAMES:
        logger = logging.getLogger(name)

        handlers = [
            handler
            for handler in logger.handlers
            if getattr(handler, "_netops_owned", False)
        ]

        assert len(handlers) == 1

        assert isinstance(
            handlers[0],
            RotatingFileHandler,
        )

    logging.getLogger("netops-agent").info(
        "Single message"
    )

    records = config["file"]["path"].read_text().splitlines()

    assert len(records) == 1


def test_console_and_file_logging(tmp_path, capsys):
    """Verify simultaneous logging destinations."""

    config = make_config(
        tmp_path,
        console=True,
    )

    configure_logging(config)

    logging.getLogger("netops-agent").info(
        "Dual destination test"
    )

    console_record = json.loads(
        capsys.readouterr().err
    )

    file_record = json.loads(
        config["file"]["path"].read_text()
    )

    assert console_record == file_record


def test_log_directory_creation(tmp_path):
    """Verify automatic directory creation."""

    config = make_config(tmp_path)

    path = tmp_path / "nested" / "logs" / "agent.log"

    config["file"]["path"] = path

    configure_logging(config)

    assert path.exists()


def test_logging_initialization_failure(tmp_path):
    """Verify invalid destinations raise an error."""

    blocker = tmp_path / "blocked"
    blocker.write_text("Not a directory")

    config = make_config(
        tmp_path,
        console=True,
    )

    config["file"]["path"] = blocker / "agent.log"

    with pytest.raises(OSError):
        configure_logging(config)


def test_unmanaged_handler_preserved():
    """Verify external handlers are not removed."""

    logger = logging.getLogger("netops-agent")

    external_handler = logging.NullHandler()

    logger.addHandler(external_handler)

    try:
        configure_logging()

        assert external_handler in logger.handlers

    finally:
        logger.removeHandler(external_handler)
        external_handler.close()
