"""Automated tests for infrastructure alert evaluation."""

import socket

import pytest

from agents.alert_engine import (
    NORMAL,
    WARNING,
    CRITICAL,
    UNKNOWN,
    evaluate_threshold,
    evaluate_availability,
    evaluate_snapshot,
    evaluate_resource_metrics,
    evaluate_collector_status,
    resolve_hostname,
)


THRESHOLDS = {
    "cpu": {"warning": 70, "critical": 90},
    "memory": {"warning": 75, "critical": 90},
    "disk": {"warning": 80, "critical": 95},
    "swap": {"warning": 70, "critical": 90},
}


@pytest.mark.parametrize(
    "value, expected",
    [
        (0, NORMAL),
        (50, NORMAL),
        (69.9, NORMAL),
        (70, WARNING),
        (89.9, WARNING),
        (90, CRITICAL),
        (95, CRITICAL),
        (100, CRITICAL),
        (None, UNKNOWN),
        (-1, UNKNOWN),
        (101, UNKNOWN),
        ("80", UNKNOWN),
        (True, UNKNOWN),
        (float("nan"), UNKNOWN),
        (float("inf"), UNKNOWN),
        (float("-inf"), UNKNOWN),
    ],
)
def test_threshold_evaluation(value, expected):

    assert evaluate_threshold(
        value, 70, 90
    ) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (True, NORMAL),
        (False, CRITICAL),
        (None, UNKNOWN),
        (1, UNKNOWN),
        (0, UNKNOWN),
        ("true", UNKNOWN),
        ("false", UNKNOWN),
    ],
)
def test_availability_evaluation(value, expected):

    assert evaluate_availability(value) == expected


def test_existing_hostname():

    snapshot = {
        "system": {"hostname": "test-server"}
    }

    assert resolve_hostname(snapshot) == "test-server"


@pytest.mark.parametrize(
    "snapshot",
    [
        {},
        {"system": None},
        {"system": {}},
        {"system": {"hostname": ""}},
    ],
)
def test_hostname_fallback(snapshot):

    assert resolve_hostname(
        snapshot
    ) == socket.gethostname()


def test_resource_alerts():

    snapshot = {
        "system": {"hostname": "test-server"},
        "cpu": {"usage_percent": 95},
        "memory": {"usage_percent": 80},
        "disk": {
            "usage_percent": 30,
            "mount_path": "/",
        },
        "swap": {"usage_percent": 20},
    }

    observations = evaluate_resource_metrics(
        snapshot, THRESHOLDS
    )

    results = {
        item["metric"]: item["severity"]
        for item in observations
    }

    assert results == {
        "cpu": CRITICAL,
        "memory": WARNING,
        "disk": NORMAL,
        "swap": NORMAL,
    }


def test_missing_resource_metrics():

    observations = evaluate_resource_metrics(
        {}, THRESHOLDS
    )

    assert len(observations) == 4

    assert all(
        item["severity"] == UNKNOWN
        for item in observations
    )


def test_collector_health():

    snapshot = {
        "system": {"hostname": "test-server"},
        "collector_status": {
            "system_metrics": {"success": True},
            "service_health": {"success": False},
            "network_health": {"success": True},
            "http_health": {"success": None},
        },
    }

    observations = evaluate_collector_status(snapshot)

    results = {
        item["target"]: item["severity"]
        for item in observations
    }

    assert results == {
        "system_metrics": NORMAL,
        "service_health": CRITICAL,
        "network_health": NORMAL,
        "http_health": UNKNOWN,
    }


def test_missing_collector_status():

    assert evaluate_collector_status({}) == []


def test_complete_snapshot_evaluation():

    snapshot = {
        "system": {"hostname": "test-server"},
        "cpu": {"usage_percent": 20},
        "memory": {"usage_percent": 80},
        "disk": {
            "usage_percent": 30,
            "mount_path": "/",
        },
        "swap": {"usage_percent": 20},
        "service_health": {
            "services": [
                {"service": "ssh", "healthy": True},
                {"service": "docker", "healthy": False},
            ],
        },
        "network_health": {
            "tcp_checks": [
                {
                    "host": "127.0.0.1",
                    "port": 8080,
                    "reachable": False,
                },
            ],
            "dns_checks": [
                {
                    "hostname": "google.com",
                    "resolved": True,
                },
            ],
        },
        "http_health": {
            "endpoints": [
                {
                    "url": "http://127.0.0.1:8080",
                    "healthy": False,
                },
            ],
        },
        "collector_status": {
            "system_metrics": {"success": True},
            "service_health": {"success": True},
            "network_health": {"success": True},
            "http_health": {"success": True},
        },
    }

    observations = evaluate_snapshot(
        snapshot, THRESHOLDS
    )

    assert len(observations) == 13

    assert sum(
        item["severity"] == CRITICAL
        for item in observations
    ) == 3

    assert sum(
        item["severity"] == WARNING
        for item in observations
    ) == 1

    assert sum(
        item["severity"] == NORMAL
        for item in observations
    ) == 9

    alert_ids = {
        item["alert_id"]
        for item in observations
    }

    assert len(alert_ids) == 13
