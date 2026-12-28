"""Integration tests for monitoring agent alerting."""

import json

from argparse import Namespace
from unittest.mock import Mock

import pytest

from agents import monitoring_agent
from agents.alert_manager import AlertManager
from agents.config_loader import load_config


def make_config(tmp_path, enabled=True):

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        f"""
alerting:
  enabled: {str(enabled).lower()}
  output: "{tmp_path / 'alerts.jsonl'}"
"""
    )

    return load_config(path)


def make_snapshot(cpu=95):

    return {
        "system": {"hostname": "test-server"},
        "cpu": {"usage_percent": cpu},
        "memory": {"usage_percent": 30},
        "disk": {
            "usage_percent": 20,
            "mount_path": "/",
        },
        "swap": {"usage_percent": 10},
        "collector_status": {
            "system_metrics": {"success": True},
            "service_health": {"success": True},
            "network_health": {"success": True},
            "http_health": {"success": True},
        },
        "collection_summary": {
            "total_collectors": 4,
            "successful_collectors": 4,
            "failed_collectors": 0,
            "partial_failure": False,
            "total_duration_seconds": 0.01,
        },
    }


def read_events(path):

    return [
        json.loads(line)
        for line in path.read_text().splitlines()
    ]


def test_snapshot_alert_generation(tmp_path):

    config = make_config(tmp_path)

    manager = AlertManager()

    events = monitoring_agent.process_snapshot_alerts(
        make_snapshot(),
        config["alerting"],
        manager,
    )

    assert len(events) == 1

    assert events[0]["severity"] == "CRITICAL"

    assert events[0]["event_type"] == "FIRING"

    assert read_events(
        config["alerting"]["output"]
    ) == events


def test_snapshot_duplicate_suppression(tmp_path):

    config = make_config(tmp_path)

    manager = AlertManager()

    for _ in range(5):

        monitoring_agent.process_snapshot_alerts(
            make_snapshot(),
            config["alerting"],
            manager,
        )

    events = read_events(
        config["alerting"]["output"]
    )

    assert len(events) == 1


def test_snapshot_recovery_lifecycle(tmp_path):

    config = make_config(tmp_path)

    manager = AlertManager()

    for cpu in [95, 95, 20, 95]:

        monitoring_agent.process_snapshot_alerts(
            make_snapshot(cpu),
            config["alerting"],
            manager,
        )

    events = read_events(
        config["alerting"]["output"]
    )

    assert [
        event["event_type"]
        for event in events
    ] == [
        "FIRING",
        "RESOLVED",
        "FIRING",
    ]


def test_collector_failure_recovery(tmp_path):

    config = make_config(tmp_path)

    manager = AlertManager()

    snapshot = make_snapshot(cpu=20)

    snapshot["collector_status"][
        "service_health"
    ]["success"] = False

    events = monitoring_agent.process_snapshot_alerts(
        snapshot,
        config["alerting"],
        manager,
    )

    assert len(events) == 1
    assert events[0]["category"] == "collector"
    assert events[0]["severity"] == "CRITICAL"

    assert monitoring_agent.process_snapshot_alerts(
        snapshot,
        config["alerting"],
        manager,
    ) == []

    snapshot["collector_status"][
        "service_health"
    ]["success"] = True

    events = monitoring_agent.process_snapshot_alerts(
        snapshot,
        config["alerting"],
        manager,
    )

    assert len(events) == 1
    assert events[0]["event_type"] == "RESOLVED"

    assert manager.get_active_alerts() == []


def test_agent_alerting_enabled(tmp_path, monkeypatch):

    config = make_config(tmp_path)

    monkeypatch.setattr(
        monitoring_agent,
        "build_snapshot",
        lambda config: make_snapshot(),
    )

    monitoring_agent.STOP_EVENT.clear()

    monitoring_agent.run_agent(
        interval=1,
        output_path=tmp_path / "metrics.jsonl",
        count=1,
        config=config,
    )

    assert config["alerting"]["output"].exists()

    assert (tmp_path / "metrics.jsonl").exists()


def test_agent_alerting_disabled(tmp_path, monkeypatch):

    config = make_config(tmp_path, enabled=False)

    monkeypatch.setattr(
        monitoring_agent,
        "build_snapshot",
        lambda config: make_snapshot(),
    )

    monitoring_agent.STOP_EVENT.clear()

    monitoring_agent.run_agent(
        interval=1,
        output_path=tmp_path / "metrics.jsonl",
        count=1,
        config=config,
    )

    assert not config["alerting"]["output"].exists()

    assert (tmp_path / "metrics.jsonl").exists()


def test_alert_storage_failure_isolated(
    tmp_path,
    monkeypatch,
):

    config = make_config(tmp_path)

    blocker = tmp_path / "blocked"

    blocker.write_text("Not a directory")

    config["alerting"]["output"] = (
        blocker / "alerts.jsonl"
    )

    monkeypatch.setattr(
        monitoring_agent,
        "build_snapshot",
        lambda config: make_snapshot(),
    )

    monitoring_agent.STOP_EVENT.clear()

    output = tmp_path / "metrics.jsonl"

    monitoring_agent.run_agent(
        interval=1,
        output_path=output,
        count=1,
        config=config,
    )

    assert output.exists()

    assert len(output.read_text().splitlines()) == 1

    assert not config["alerting"]["output"].exists()


def test_alert_metrics_path_conflict(
    tmp_path,
    monkeypatch,
):

    output = tmp_path / "metrics.jsonl"

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        f"""
alerting:
  enabled: true
  output: "{output}"
"""
    )

    monkeypatch.setattr(
        monitoring_agent,
        "parse_arguments",
        lambda: Namespace(
            config=path,
            interval=1,
            count=1,
            output=output,
        ),
    )

    run_mock = Mock()

    monkeypatch.setattr(
        monitoring_agent,
        "run_agent",
        run_mock,
    )

    with pytest.raises(SystemExit) as error:

        monitoring_agent.main()

    assert error.value.code == 2

    run_mock.assert_not_called()

    assert not output.exists()


@pytest.mark.parametrize(
    "suffix",
    ["", ".1", ".2", ".3"],
)
def test_alert_log_path_conflict(
    tmp_path,
    monkeypatch,
    suffix,
):

    log_path = tmp_path / "agent.log"

    alert_path = tmp_path / f"agent.log{suffix}"

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        f"""
logging:
  file:
    enabled: true
    path: "{log_path}"
    backup_count: 3

alerting:
  enabled: true
  output: "{alert_path}"
"""
    )

    monkeypatch.setattr(
        monitoring_agent,
        "parse_arguments",
        lambda: Namespace(
            config=path,
            interval=1,
            count=1,
            output=tmp_path / "metrics.jsonl",
        ),
    )

    run_mock = Mock()

    monkeypatch.setattr(
        monitoring_agent,
        "run_agent",
        run_mock,
    )

    with pytest.raises(SystemExit) as error:

        monitoring_agent.main()

    assert error.value.code == 2

    run_mock.assert_not_called()

    assert not log_path.exists()
