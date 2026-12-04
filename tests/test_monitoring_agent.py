
import json

from unittest.mock import patch

from agents.monitoring_agent import (
    save_snapshot,
    build_snapshot,
    positive_integer,
)

import argparse
import pytest


def test_save_snapshot(tmp_path):

    output = tmp_path / "metrics.jsonl"

    snapshot = {
        "cpu": {"usage_percent": 10},
        "memory": {"usage_percent": 50},
    }

    save_snapshot(snapshot, output)

    saved = json.loads(output.read_text())

    assert saved == snapshot


def test_append_multiple_snapshots(tmp_path):

    output = tmp_path / "metrics.jsonl"

    first = {"attempt": 1}
    second = {"attempt": 2}

    save_snapshot(first, output)
    save_snapshot(second, output)

    lines = output.read_text().splitlines()

    assert len(lines) == 2

    assert json.loads(lines[0]) == first
    assert json.loads(lines[1]) == second


@pytest.mark.parametrize("value", ["0", "-1", "-10"])
def test_invalid_positive_integer(value):

    with pytest.raises(argparse.ArgumentTypeError):

        positive_integer(value)


def test_valid_positive_integer():

    assert positive_integer("10") == 10


@patch("agents.monitoring_agent.collect_concurrent_metrics")
def test_build_partial_snapshot(mock_collect):

    mock_collect.return_value = {
        "collection_summary": {
            "total_collectors": 4,
            "successful_collectors": 3,
            "failed_collectors": 1,
            "partial_failure": True,
            "total_duration_seconds": 0.5,
        },
        "collectors": {
            "system_metrics": {
                "success": False,
                "data": None,
                "error": "System collector failed",
            },
            "service_health": {
                "success": True,
                "data": {"healthy_services": 4},
                "error": None,
            },
            "network_health": {
                "success": True,
                "data": {"tcp_checks": []},
                "error": None,
            },
            "http_health": {
                "success": True,
                "data": {"healthy_endpoints": 2},
                "error": None,
            },
        },
    }

    snapshot = build_snapshot()

    assert snapshot["cpu"] is None
    assert snapshot["memory"] is None
    assert snapshot["disk"] is None

    assert snapshot["service_health"]["healthy_services"] == 4

    assert snapshot["collection_summary"]["partial_failure"] is True

    assert snapshot["collector_status"]["system_metrics"]["success"] is False

    assert snapshot["collected_at"] is not None
