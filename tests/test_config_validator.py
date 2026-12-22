"""Tests for advanced configuration validation."""

import pytest

from agents.config_loader import (
    ConfigError,
    load_config,
)


@pytest.mark.parametrize(
    "content",
    [
        "unknown_section: 123",

        "collectors:\n  max_workers: 0",

        "collectors:\n  max_workers: true",

        "retry:\n  max_attempts: -1",

        "retry:\n  base_delay: -1",

        "retry:\n  base_delay: 5\n  max_delay: 2",

        'retry:\n  jitter: "yes"',

        "services:\n  targets: ssh",

        "network:\n  tcp_targets:\n"
        "    - host: localhost\n"
        "      port: 70000",

        "http:\n  endpoints:\n"
        "    - ftp://example.com",

        "network:\n  unknown_setting: 10",

        "http:\n  timeout: .inf",

        "http:\n  timeout: .nan",

        "services: true",

        "services:\n  targets:\n"
        "    - --help",

        "services:\n  targets:\n"
        '    - ""',

        "services:\n  timeout: true",

        "network:\n  tcp_targets:\n"
        "    - localhost",

        "network:\n  tcp_targets:\n"
        "    - host: localhost\n"
        "      port: 22\n"
        "      unknown: true",

        "http:\n  endpoints:\n"
        "    - https://example.com:99999",

        "http:\n  endpoints:\n"
        "    - https://",

        "agent:\n  output: ''",
    ],
)
def test_invalid_extended_configuration(
    tmp_path,
    content,
):
    """Reject invalid configuration values."""

    config_file = tmp_path / "invalid.yaml"

    config_file.write_text(
        content,
        encoding="utf-8",
    )

    with pytest.raises(ConfigError):

        load_config(config_file)


def test_recursive_configuration_merge(tmp_path):
    """Preserve defaults for omitted settings."""

    config_file = tmp_path / "partial.yaml"

    config_file.write_text(
        """
version: "1.0"

agent:
  interval: 20

collectors:
  max_workers: 2

retry:
  max_attempts: 5
""",
        encoding="utf-8",
    )

    config = load_config(config_file)

    assert config["agent"]["interval"] == 20

    assert config["collectors"]["max_workers"] == 2

    assert config["retry"]["max_attempts"] == 5

    assert config["retry"]["base_delay"] == 0.5

    assert config["services"]["timeout"] == 3

    assert len(config["http"]["endpoints"]) == 3


def test_configuration_isolation(tmp_path):
    """Prevent configuration changes from mutating defaults."""

    config_file = tmp_path / "config.yaml"

    config_file.write_text(
        'version: "1.0"\n',
        encoding="utf-8",
    )

    first = load_config(config_file)

    first["services"]["targets"].append(
        "temporary-service"
    )

    first["network"]["tcp_targets"][0]["port"] = 9999

    second = load_config(config_file)

    assert (
        "temporary-service"
        not in second["services"]["targets"]
    )

    assert (
        second["network"]["tcp_targets"][0]["port"]
        == 22
    )


def test_empty_target_configuration(tmp_path):
    """Allow users to disable individual monitoring checks."""

    config_file = tmp_path / "empty-targets.yaml"

    config_file.write_text(
        """
services:
  targets: []

network:
  tcp_targets: []
  dns_targets: []

http:
  endpoints: []
""",
        encoding="utf-8",
    )

    config = load_config(config_file)

    assert config["services"]["targets"] == []

    assert config["network"]["tcp_targets"] == []

    assert config["network"]["dns_targets"] == []

    assert config["http"]["endpoints"] == []
