"""Tests for logging configuration validation."""

import pytest

from agents.config_loader import load_config
from agents.config_validator import ConfigError


@pytest.mark.parametrize(
    "content",
    [
        "logging:\n  level: INVALID",

        "logging:\n  format: xml",

        'logging:\n  console: "true"',

        "logging:\n  file:\n    max_bytes: -100",

        "logging:\n  file:\n    backup_count: 0",

        'logging:\n  file:\n    path: ""',

        "logging:\n  console: false\n"
        "  file:\n    enabled: false",

        "logging:\n  unknown_setting: true",

        'logging:\n  file:\n    enabled: "yes"',

        "logging:\n  file:\n    max_bytes: true",

        "logging:\n  file:\n    backup_count: 1.5",

        "logging:\n  level: 123",

        "logging:\n  file:\n    unknown: true",
    ],
)
def test_invalid_logging_configuration(
    tmp_path,
    content,
):
    """Reject invalid logging settings."""

    path = tmp_path / "invalid.yaml"

    path.write_text(content)

    with pytest.raises(ConfigError):
        load_config(path)


def test_default_logging_configuration(tmp_path):
    """Verify compatibility with older YAML files."""

    path = tmp_path / "legacy.yaml"

    path.write_text('version: "1.0"')

    config = load_config(path)["logging"]

    assert config["level"] == "INFO"
    assert config["format"] == "text"
    assert config["console"] is True
    assert config["file"]["enabled"] is False


def test_custom_logging_configuration(tmp_path):
    """Verify valid custom logging settings."""

    path = tmp_path / "custom.yaml"

    log_path = tmp_path / "agent.log"

    path.write_text(
        f"""
logging:
  level: DEBUG
  format: json
  console: false
  file:
    enabled: true
    path: "{log_path}"
    max_bytes: 2048
    backup_count: 2
"""
    )

    config = load_config(path)["logging"]

    assert config["level"] == "DEBUG"
    assert config["format"] == "json"
    assert config["console"] is False
    assert config["file"]["enabled"] is True
    assert config["file"]["path"] == log_path
    assert config["file"]["max_bytes"] == 2048
    assert config["file"]["backup_count"] == 2
