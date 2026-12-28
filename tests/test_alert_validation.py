"""Automated tests for alerting configuration validation."""

import pytest

from agents.config_loader import load_config
from agents.config_validator import ConfigError


@pytest.mark.parametrize(
    "content",
    [
        'alerting:\n  enabled: "yes"',

        "alerting:\n  thresholds:\n"
        "    cpu:\n      warning: -10",

        "alerting:\n  thresholds:\n"
        "    cpu:\n      critical: 110",

        "alerting:\n  thresholds:\n"
        "    cpu:\n      warning: 95",

        "alerting:\n  thresholds:\n"
        "    cpu:\n      warning: 90",

        'alerting:\n  thresholds:\n'
        '    cpu:\n      warning: "70"',

        "alerting:\n  thresholds:\n"
        "    cpu:\n      warning: true",

        "alerting:\n  thresholds:\n"
        "    cpu:\n      warning: .nan",

        "alerting:\n  thresholds:\n"
        "    cpu:\n      critical: .inf",

        'alerting:\n  output: ""',

        "alerting:\n  thresholds:\n"
        "    gpu:\n      warning: 70",

        "alerting:\n  invalid_setting: true",
    ],
)
def test_invalid_alerting_configuration(
    tmp_path,
    content,
):

    path = tmp_path / "monitoring.yaml"

    path.write_text(content)

    with pytest.raises(ConfigError):

        load_config(path)


def test_legacy_alerting_configuration(tmp_path):

    path = tmp_path / "monitoring.yaml"

    path.write_text('version: "1.0"\n')

    config = load_config(path)

    assert config["alerting"]["enabled"] is False


def test_default_alert_thresholds(tmp_path):

    path = tmp_path / "monitoring.yaml"

    path.write_text('version: "1.0"\n')

    config = load_config(path)

    assert config["alerting"]["thresholds"] == {
        "cpu": {"warning": 70, "critical": 90},
        "memory": {"warning": 75, "critical": 90},
        "disk": {"warning": 80, "critical": 95},
        "swap": {"warning": 70, "critical": 90},
    }


def test_custom_alerting_configuration(tmp_path):

    path = tmp_path / "monitoring.yaml"

    alert_path = tmp_path / "alerts.jsonl"

    path.write_text(
        f"""
alerting:
  enabled: true
  output: "{alert_path}"
  thresholds:
    cpu:
      warning: 60
      critical: 85
"""
    )

    config = load_config(path)

    assert config["alerting"]["enabled"] is True

    assert config["alerting"]["output"] == alert_path

    assert config["alerting"]["thresholds"]["cpu"] == {
        "warning": 60,
        "critical": 85,
    }


def test_valid_percentage_boundaries(tmp_path):

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        """
alerting:
  thresholds:
    cpu:
      warning: 0
      critical: 100
"""
    )

    config = load_config(path)

    assert config["alerting"]["thresholds"]["cpu"] == {
        "warning": 0,
        "critical": 100,
    }


def test_partial_threshold_override(tmp_path):

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        """
alerting:
  thresholds:
    memory:
      warning: 80
"""
    )

    config = load_config(path)

    assert config["alerting"]["thresholds"]["memory"] == {
        "warning": 80,
        "critical": 90,
    }

    assert config["alerting"]["thresholds"]["cpu"] == {
        "warning": 70,
        "critical": 90,
    }
