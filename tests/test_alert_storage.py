"""Automated tests for persistent alert storage."""

import json

import pytest

from agents.alert_storage import save_alert_events


def sample_event():

    return {
        "alert_id": "test-server:resource:cpu",
        "severity": "CRITICAL",
        "event_type": "FIRING",
        "value": 95,
    }


def test_empty_event_batch(tmp_path):

    path = tmp_path / "alerts.jsonl"

    save_alert_events([], path)

    assert not path.exists()


def test_alert_file_creation(tmp_path):

    path = tmp_path / "alerts.jsonl"

    save_alert_events([sample_event()], path)

    assert path.exists()


def test_valid_jsonl_storage(tmp_path):

    path = tmp_path / "alerts.jsonl"

    event = sample_event()

    save_alert_events([event], path)

    records = [
        json.loads(line)
        for line in path.read_text().splitlines()
    ]

    assert records == [event]


def test_nested_directory_creation(tmp_path):

    path = (
        tmp_path / "reports" / "alerts" / "events.jsonl"
    )

    save_alert_events([sample_event()], path)

    assert path.exists()


def test_multiple_event_storage(tmp_path):

    path = tmp_path / "alerts.jsonl"

    events = [
        sample_event(),
        {
            **sample_event(),
            "severity": "NORMAL",
            "event_type": "RESOLVED",
            "value": 20,
        },
    ]

    save_alert_events(events, path)

    records = [
        json.loads(line)
        for line in path.read_text().splitlines()
    ]

    assert records == events


def test_append_preserves_history(tmp_path):

    path = tmp_path / "alerts.jsonl"

    event = sample_event()

    save_alert_events([event], path)
    save_alert_events([event], path)

    assert len(path.read_text().splitlines()) == 2


def test_invalid_storage_destination(tmp_path):

    blocker = tmp_path / "blocked"

    blocker.write_text("Not a directory")

    path = blocker / "alerts.jsonl"

    with pytest.raises(OSError):

        save_alert_events([sample_event()], path)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_json_values(tmp_path, value):

    path = tmp_path / "alerts.jsonl"

    event = {
        **sample_event(),
        "value": value,
    }

    with pytest.raises(ValueError):

        save_alert_events([event], path)

    assert not path.exists()


def test_serialization_failure_preserves_history(tmp_path):

    path = tmp_path / "alerts.jsonl"

    event = sample_event()

    save_alert_events([event], path)

    original_content = path.read_text()

    invalid_event = {
        **event,
        "value": float("nan"),
    }

    with pytest.raises(ValueError):

        save_alert_events(
            [event, invalid_event],
            path,
        )

    assert path.read_text() == original_content
