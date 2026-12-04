
import json
import logging
import signal

from unittest.mock import Mock

import pytest

from agents import monitoring_agent as agent


@pytest.fixture(autouse=True)
def reset_stop_event():

    agent.STOP_EVENT.clear()

    yield

    agent.STOP_EVENT.clear()


@pytest.fixture
def sample_snapshot():

    return {
        "schema_version": "1.0",
        "cpu": {"usage_percent": 10},
        "memory": {"usage_percent": 50},
        "disk": {"usage_percent": 25},
        "collection_summary": {
            "total_collectors": 4,
            "successful_collectors": 4,
            "failed_collectors": 0,
            "partial_failure": False,
            "total_duration_seconds": 0.1,
        },
    }


def test_agent_single_snapshot(
    monkeypatch,
    tmp_path,
    sample_snapshot,
):

    output = tmp_path / "single.jsonl"

    monkeypatch.setattr(
        agent,
        "build_snapshot",
        lambda: sample_snapshot.copy(),
    )

    agent.run_agent(
        interval=1,
        count=1,
        output_path=output,
    )

    assert output.exists()

    lines = output.read_text().splitlines()

    assert len(lines) == 1

    snapshot = json.loads(lines[0])

    assert snapshot["cpu"]["usage_percent"] == 10

    assert snapshot["agent"]["collection_attempt"] == 1


def test_agent_multiple_snapshots(
    monkeypatch,
    tmp_path,
    sample_snapshot,
):

    output = tmp_path / "multiple.jsonl"

    monkeypatch.setattr(
        agent,
        "build_snapshot",
        lambda: sample_snapshot.copy(),
    )

    monkeypatch.setattr(
        agent.STOP_EVENT,
        "wait",
        lambda timeout: False,
    )

    agent.run_agent(
        interval=1,
        count=3,
        output_path=output,
    )

    snapshots = [
        json.loads(line)
        for line in output.read_text().splitlines()
    ]

    assert len(snapshots) == 3

    attempts = [
        snapshot["agent"]["collection_attempt"]
        for snapshot in snapshots
    ]

    assert attempts == [1, 2, 3]


def test_agent_collection_failure(
    monkeypatch,
    tmp_path,
    caplog,
):

    output = tmp_path / "failure.jsonl"

    collector = Mock(
        side_effect=RuntimeError(
            "Simulated collector failure"
        )
    )

    monkeypatch.setattr(
        agent,
        "build_snapshot",
        collector,
    )

    with caplog.at_level(logging.ERROR):

        agent.run_agent(
            interval=1,
            count=1,
            output_path=output,
        )

    assert collector.call_count == 1

    assert not output.exists()

    assert any(
        record.exc_info is not None
        for record in caplog.records
    )


def test_agent_storage_failure(
    monkeypatch,
    tmp_path,
    sample_snapshot,
    caplog,
):

    monkeypatch.setattr(
        agent,
        "build_snapshot",
        lambda: sample_snapshot.copy(),
    )

    writer = Mock(
        side_effect=OSError(
            "Simulated disk write failure"
        )
    )

    monkeypatch.setattr(
        agent,
        "save_snapshot",
        writer,
    )

    with caplog.at_level(logging.ERROR):

        agent.run_agent(
            interval=1,
            count=1,
            output_path=tmp_path / "metrics.jsonl",
        )

    writer.assert_called_once()

    assert any(
        record.exc_info is not None
        for record in caplog.records
    )


def test_shutdown_signal():

    assert not agent.STOP_EVENT.is_set()

    agent.handle_shutdown(
        signal.SIGTERM,
        None,
    )

    assert agent.STOP_EVENT.is_set()


def test_agent_stops_when_requested(
    monkeypatch,
    tmp_path,
):

    collector = Mock()

    monkeypatch.setattr(
        agent,
        "build_snapshot",
        collector,
    )

    agent.STOP_EVENT.set()

    agent.run_agent(
        interval=1,
        count=3,
        output_path=tmp_path / "stopped.jsonl",
    )

    collector.assert_not_called()
