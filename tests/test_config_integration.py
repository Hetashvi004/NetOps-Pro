"""Integration tests for configured monitoring."""

import argparse
import json

from functools import partial
from unittest.mock import Mock

import pytest

from agents import concurrent_collector
from agents import monitoring_agent

from agents.config_loader import load_config


@pytest.fixture
def custom_config(tmp_path):
    """Create a validated custom configuration."""

    config_file = tmp_path / "monitoring.yaml"

    config_file.write_text(
        """
version: "1.0"

agent:
  interval: 5
  count: 1

collectors:
  max_workers: 2

retry:
  max_attempts: 2
  base_delay: 0
  max_delay: 0
  jitter: false

services:
  timeout: 2
  targets:
    - ssh
    - cron

network:
  tcp_timeout: 2
  throughput_interval: 0.5
  tcp_targets:
    - host: 127.0.0.1
      port: 22
  dns_targets:
    - github.com

http:
  timeout: 3
  endpoints:
    - https://github.com
""",
        encoding="utf-8",
    )

    return load_config(config_file)


def test_configured_collector_arguments(
    monkeypatch,
    custom_config,
):
    """Verify configured targets reach each collector."""

    service_mock = Mock(return_value={})

    network_mock = Mock(return_value={})

    http_mock = Mock(return_value={})

    monkeypatch.setattr(
        concurrent_collector,
        "collect_service_metrics",
        service_mock,
    )

    monkeypatch.setattr(
        concurrent_collector,
        "collect_network_health",
        network_mock,
    )

    monkeypatch.setattr(
        concurrent_collector,
        "collect_http_metrics",
        http_mock,
    )

    collectors = (
        concurrent_collector
        .build_configured_collectors(custom_config)
    )

    collectors["service_health"]()

    collectors["network_health"]()

    collectors["http_health"]()

    service_mock.assert_called_once_with(
        services=["ssh", "cron"],
        timeout=2,
    )

    network_mock.assert_called_once_with(
        **custom_config["network"]
    )

    http_mock.assert_called_once_with(
        **custom_config["http"]
    )


def test_configured_concurrency(
    monkeypatch,
    custom_config,
):
    """Verify worker count and retry policy propagation."""

    collectors = {
        "test": lambda: {"healthy": True}
    }

    build_mock = Mock(return_value=collectors)

    collection_mock = Mock(
        return_value={"status": "success"}
    )

    monkeypatch.setattr(
        concurrent_collector,
        "build_configured_collectors",
        build_mock,
    )

    monkeypatch.setattr(
        concurrent_collector,
        "collect_concurrent_metrics",
        collection_mock,
    )

    result = (
        concurrent_collector
        .collect_configured_metrics(custom_config)
    )

    build_mock.assert_called_once_with(
        custom_config
    )

    collection_mock.assert_called_once_with(
        collectors=collectors,
        max_workers=2,
        retry_policy=custom_config["retry"],
    )

    assert result["status"] == "success"


def test_configured_retry_recovery(custom_config):
    """Recover from a transient collector timeout."""

    collector = Mock(
        side_effect=[
            TimeoutError("Temporary timeout"),
            {"healthy": True},
        ]
    )

    result = concurrent_collector.run_with_retry(
        collector,
        retry_policy=custom_config["retry"],
    )

    assert collector.call_count == 2

    assert result["healthy"] is True


def test_configured_retry_exhaustion(custom_config):
    """Stop after the configured maximum attempts."""

    collector = Mock(
        side_effect=TimeoutError("Persistent timeout")
    )

    with pytest.raises(TimeoutError):

        concurrent_collector.run_with_retry(
            collector,
            retry_policy=custom_config["retry"],
        )

    assert collector.call_count == 2


def test_non_retryable_error(custom_config):
    """Do not retry permanent input errors."""

    collector = Mock(
        side_effect=ValueError("Invalid input")
    )

    with pytest.raises(ValueError):

        concurrent_collector.run_with_retry(
            collector,
            retry_policy=custom_config["retry"],
        )

    assert collector.call_count == 1


def test_partial_collector_retry(custom_config):
    """Verify retry support for functools.partial."""

    state = {"attempts": 0}

    def check_target(target):

        state["attempts"] += 1

        if state["attempts"] == 1:
            raise TimeoutError("Temporary timeout")

        return {"target": target}

    collector = partial(
        check_target,
        target="localhost",
    )

    result = concurrent_collector.run_with_retry(
        collector,
        retry_policy=custom_config["retry"],
    )

    assert state["attempts"] == 2

    assert result["target"] == "localhost"


def test_retry_policy_through_executor(custom_config):
    """Verify retry settings reach concurrent workers."""

    collector = Mock(
        side_effect=TimeoutError("Persistent timeout")
    )

    result = (
        concurrent_collector.collect_concurrent_metrics(
            collectors={"test": collector},
            max_workers=2,
            retry_policy=custom_config["retry"],
        )
    )

    assert collector.call_count == 2

    assert result["collectors"]["test"]["success"] is False

    assert (
        result["collection_summary"]["failed_collectors"]
        == 1
    )


def test_configured_snapshot(
    monkeypatch,
    custom_config,
):
    """Verify configuration reaches snapshot collection."""

    names = [
        "system_metrics",
        "service_health",
        "network_health",
        "http_health",
    ]

    result = {
        "collectors": {
            name: {
                "name": name,
                "success": True,
                "data": {},
                "error": None,
                "duration_seconds": 0.1,
            }
            for name in names
        },
        "collection_summary": {
            "total_collectors": 4,
            "successful_collectors": 4,
            "failed_collectors": 0,
            "partial_failure": False,
            "total_duration_seconds": 0.1,
        },
    }

    collection_mock = Mock(return_value=result)

    monkeypatch.setattr(
        monitoring_agent,
        "collect_configured_metrics",
        collection_mock,
    )

    snapshot = monitoring_agent.build_snapshot(
        custom_config
    )

    collection_mock.assert_called_once_with(
        custom_config
    )

    assert (
        snapshot["collection_summary"]["total_collectors"]
        == 4
    )

    assert "service_health" in snapshot

    assert "network_health" in snapshot

    assert "http_health" in snapshot


def test_configured_agent_lifecycle(
    monkeypatch,
    tmp_path,
    custom_config,
):
    """Verify the agent passes configuration and saves JSONL."""

    snapshot = {
        "collection_summary": {
            "total_collectors": 4,
            "successful_collectors": 4,
            "failed_collectors": 0,
            "total_duration_seconds": 0.1,
        }
    }

    snapshot_mock = Mock(return_value=snapshot)

    monkeypatch.setattr(
        monitoring_agent,
        "build_snapshot",
        snapshot_mock,
    )

    monitoring_agent.STOP_EVENT.clear()

    output = tmp_path / "metrics.jsonl"

    monitoring_agent.run_agent(
        interval=5,
        output_path=output,
        count=1,
        config=custom_config,
    )

    snapshot_mock.assert_called_once_with(
        custom_config
    )

    saved = json.loads(
        output.read_text().splitlines()[0]
    )

    assert saved["agent"]["collection_attempt"] == 1

    assert saved["agent"]["interval_seconds"] == 5


def test_main_configuration_propagation(
    monkeypatch,
    tmp_path,
    custom_config,
):
    """Verify main passes configuration and CLI overrides."""

    output = tmp_path / "override.jsonl"

    args = argparse.Namespace(
        config=tmp_path / "monitoring.yaml",
        interval=2,
        count=3,
        output=output,
    )

    monkeypatch.setattr(
        monitoring_agent,
        "parse_arguments",
        Mock(return_value=args),
    )

    monkeypatch.setattr(
        monitoring_agent,
        "load_config",
        Mock(return_value=custom_config),
    )

    monkeypatch.setattr(
        monitoring_agent,
        "register_signals",
        Mock(),
    )

    run_mock = Mock()

    monkeypatch.setattr(
        monitoring_agent,
        "run_agent",
        run_mock,
    )

    monitoring_agent.main()

    run_mock.assert_called_once_with(
        interval=2,
        output_path=output,
        count=3,
        config=custom_config,
    )


def test_invalid_configuration_startup(
    monkeypatch,
    tmp_path,
):
    """Reject invalid configuration before starting."""

    config_file = tmp_path / "invalid.yaml"

    config_file.write_text(
        "collectors:\n  max_workers: 0\n"
    )

    args = argparse.Namespace(
        config=config_file,
        interval=None,
        count=1,
        output=None,
    )

    monkeypatch.setattr(
        monitoring_agent,
        "parse_arguments",
        Mock(return_value=args),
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
