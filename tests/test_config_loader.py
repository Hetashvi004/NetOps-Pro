import argparse

import pytest

from agents.config_loader import (
    ConfigError,
    DEFAULT_CONFIG_PATH,
    PROJECT_DIR,
    load_config,
    resolve_agent_settings,
)


def test_load_default_config():
    config = load_config(DEFAULT_CONFIG_PATH)

    assert config["version"] == "1.0"
    assert config["agent"]["interval"] == 10
    assert config["agent"]["count"] is None


def test_custom_configuration(tmp_path):
    path = tmp_path / "monitoring.yaml"

    path.write_text(
        """
version: "1.0"
agent:
  interval: 20
  count: 5
  output: reports/custom.jsonl
"""
    )

    config = load_config(path)

    assert config["agent"]["interval"] == 20
    assert config["agent"]["count"] == 5
    assert config["agent"]["output"] == (
        PROJECT_DIR / "reports" / "custom.jsonl"
    )


def test_missing_values_use_defaults(tmp_path):
    path = tmp_path / "monitoring.yaml"

    path.write_text(
        """
agent:
  interval: 15
"""
    )

    config = load_config(path)

    assert config["agent"]["interval"] == 15
    assert config["agent"]["count"] is None


def test_missing_configuration_file(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "missing.yaml")


def test_invalid_yaml(tmp_path):
    path = tmp_path / "invalid.yaml"

    path.write_text("agent: [invalid")

    with pytest.raises(ConfigError):
        load_config(path)


def test_empty_configuration(tmp_path):
    path = tmp_path / "empty.yaml"

    path.write_text("")

    with pytest.raises(ConfigError):
        load_config(path)


@pytest.mark.parametrize(
    "value",
    ["0", "-5", "true", "2.5", '"invalid"'],
)
def test_invalid_interval(tmp_path, value):
    path = tmp_path / "monitoring.yaml"

    path.write_text(
        f"agent:\n  interval: {value}\n"
    )

    with pytest.raises(ConfigError):
        load_config(path)


@pytest.mark.parametrize(
    "value",
    ["0", "-1", "false", "1.5"],
)
def test_invalid_count(tmp_path, value):
    path = tmp_path / "monitoring.yaml"

    path.write_text(
        f"agent:\n  count: {value}\n"
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_cli_overrides_yaml():
    config = load_config(DEFAULT_CONFIG_PATH)

    args = argparse.Namespace(
        interval=30,
        count=5,
        output=None,
    )

    settings = resolve_agent_settings(
        config,
        args,
    )

    assert settings["interval"] == 30
    assert settings["count"] == 5


def test_yaml_used_without_cli_overrides():
    config = load_config(DEFAULT_CONFIG_PATH)

    args = argparse.Namespace(
        interval=None,
        count=None,
        output=None,
    )

    settings = resolve_agent_settings(
        config,
        args,
    )

    assert settings == config["agent"]


def test_unknown_agent_setting(tmp_path):
    path = tmp_path / "monitoring.yaml"

    path.write_text(
        "agent:\n  unknown_setting: 123\n"
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_unsupported_version(tmp_path):
    path = tmp_path / "monitoring.yaml"

    path.write_text('version: "99.0"\n')

    with pytest.raises(ConfigError):
        load_config(path)
