import json
import logging

import pytest

from agents.log_redaction import RedactingFormatter
from agents.logging_config import JSONFormatter
from agents.secrets_manager import SecretsManager


def make_formatter():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token-123",
    })

    return RedactingFormatter(
        JSONFormatter(),
        manager,
    )


def make_record(message):
    return logging.LogRecord(
        name="netops-agent",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg=message,
        args=(),
        exc_info=None,
    )


def test_message_redaction():
    formatter = make_formatter()

    output = formatter.format(
        make_record("Token: demo-token-123")
    )

    assert "demo-token-123" not in output

    record = json.loads(output)

    assert record["message"] == "Token: [REDACTED]"


def test_normal_message_preserved():
    formatter = make_formatter()

    output = formatter.format(
        make_record("Monitoring started")
    )

    record = json.loads(output)

    assert record["message"] == "Monitoring started"


def test_exception_redaction():
    formatter = make_formatter()

    try:
        raise RuntimeError(
            "Authentication failed: demo-token-123"
        )

    except RuntimeError:
        record = logging.LogRecord(
            name="netops-agent",
            level=logging.ERROR,
            pathname=__file__,
            lineno=30,
            msg="Authentication failed",
            args=(),
            exc_info=__import__("sys").exc_info(),
        )

    output = formatter.format(record)

    assert "demo-token-123" not in output

    data = json.loads(output)

    assert "exception" in data
    assert "[REDACTED]" in data["exception"]
    assert "RuntimeError" in data["exception"]


def test_original_record_not_modified():
    formatter = make_formatter()

    record = make_record("Token: demo-token-123")

    formatter.format(record)

    assert record.msg == "Token: demo-token-123"


def test_stack_information_redaction():
    formatter = make_formatter()

    record = make_record("Stack test")

    record.stack_info = (
        "Stack contains demo-token-123"
    )

    output = formatter.format(record)

    assert "demo-token-123" not in output

    data = json.loads(output)

    assert "[REDACTED]" in data["stack"]
