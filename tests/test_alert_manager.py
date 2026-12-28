"""Automated tests for alert lifecycle management."""

import pytest

from agents.alert_manager import AlertManager


def observation(severity, value=95):

    return {
        "alert_id": "test-server:resource:cpu",
        "hostname": "test-server",
        "category": "resource",
        "metric": "cpu",
        "target": "cpu",
        "severity": severity,
        "value": value,
    }


def test_initial_normal_state():

    manager = AlertManager()

    assert manager.process_observations(
        [observation("NORMAL", 20)]
    ) == []

    assert manager.get_active_alerts() == []


@pytest.mark.parametrize(
    "severity",
    ["WARNING", "CRITICAL"],
)
def test_firing_alert(severity):

    manager = AlertManager()

    events = manager.process_observations(
        [observation(severity)]
    )

    assert len(events) == 1
    assert events[0]["event_type"] == "FIRING"
    assert events[0]["previous_severity"] == "NORMAL"
    assert len(manager.get_active_alerts()) == 1


def test_duplicate_suppression():

    manager = AlertManager()

    for cycle in range(5):

        events = manager.process_observations(
            [observation("CRITICAL")]
        )

        assert len(events) == (1 if cycle == 0 else 0)


def test_alert_escalation():

    manager = AlertManager()

    manager.process_observations(
        [observation("WARNING", 80)]
    )

    events = manager.process_observations(
        [observation("CRITICAL", 95)]
    )

    assert events[0]["event_type"] == "ESCALATED"
    assert events[0]["previous_severity"] == "WARNING"


def test_alert_deescalation():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL", 95)]
    )

    events = manager.process_observations(
        [observation("WARNING", 80)]
    )

    assert events[0]["event_type"] == "DEESCALATED"
    assert events[0]["previous_severity"] == "CRITICAL"


def test_alert_recovery():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL")]
    )

    events = manager.process_observations(
        [observation("NORMAL", 20)]
    )

    assert events[0]["event_type"] == "RESOLVED"
    assert manager.get_active_alerts() == []


def test_unknown_does_not_resolve_alert():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL")]
    )

    events = manager.process_observations(
        [observation("UNKNOWN", None)]
    )

    assert events == []
    assert len(manager.get_active_alerts()) == 1


def test_missing_observation_preserves_state():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL")]
    )

    assert manager.process_observations([]) == []

    assert len(manager.get_active_alerts()) == 1


def test_complete_alert_lifecycle():

    manager = AlertManager()

    transitions = []

    for severity in [
        "CRITICAL",
        "CRITICAL",
        "NORMAL",
        "CRITICAL",
    ]:

        events = manager.process_observations(
            [observation(severity)]
        )

        transitions.extend(
            event["event_type"]
            for event in events
        )

    assert transitions == [
        "FIRING",
        "RESOLVED",
        "FIRING",
    ]


def test_successful_event_sink():

    manager = AlertManager()

    stored_events = []

    events = manager.process_observations(
        [observation("CRITICAL")],
        event_sink=stored_events.extend,
    )

    assert stored_events == events
    assert len(manager.get_active_alerts()) == 1


def test_failed_event_sink():

    manager = AlertManager()

    def failing_sink(events):
        raise OSError("Simulated storage failure")

    with pytest.raises(OSError):

        manager.process_observations(
            [observation("CRITICAL")],
            event_sink=failing_sink,
        )

    assert manager.get_active_alerts() == []

    events = manager.process_observations(
        [observation("CRITICAL")]
    )

    assert events[0]["event_type"] == "FIRING"


def test_failed_recovery_storage():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL")]
    )

    def failing_sink(events):
        raise OSError("Simulated storage failure")

    with pytest.raises(OSError):

        manager.process_observations(
            [observation("NORMAL", 20)],
            event_sink=failing_sink,
        )

    assert len(manager.get_active_alerts()) == 1

    events = manager.process_observations(
        [observation("NORMAL", 20)]
    )

    assert events[0]["event_type"] == "RESOLVED"


def test_duplicate_does_not_call_sink():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL")]
    )

    def unexpected_sink(events):
        pytest.fail("Duplicate event was sent to storage")

    assert manager.process_observations(
        [observation("CRITICAL")],
        event_sink=unexpected_sink,
    ) == []


def test_active_state_isolation():

    manager = AlertManager()

    manager.process_observations(
        [observation("CRITICAL")]
    )

    active = manager.get_active_alerts()

    active[0]["severity"] = "NORMAL"

    assert manager.get_active_alerts()[0][
        "severity"
    ] == "CRITICAL"
