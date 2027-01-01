import pytest

from agents.config_validator import ConfigError
from agents.env_config import (
    parse_integer,
    parse_float,
    parse_boolean,
    parse_string,
    parse_optional_integer,
    load_environment_overrides,
)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("5", 5),
        ("10", 10),
        ("100", 100),
    ],
)
def test_parse_integer(value, expected):
    assert parse_integer(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2.5", 2.5),
        ("0.5", 0.5),
        ("10", 10.0),
    ],
)
def test_parse_float(value, expected):
    assert parse_float(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("true", True),
        ("TRUE", True),
        ("yes", True),
        ("1", True),
        ("on", True),
        ("false", False),
        ("FALSE", False),
        ("no", False),
        ("0", False),
        ("off", False),
    ],
)
def test_parse_boolean(value, expected):
    assert parse_boolean(value) is expected


@pytest.mark.parametrize(
    "value",
    ["invalid", "", "maybe", "2"],
)
def test_invalid_boolean(value):
    with pytest.raises(ValueError):
        parse_boolean(value)


@pytest.mark.parametrize(
    "value",
    ["nan", "inf", "-inf"],
)
def test_non_finite_float(value):
    with pytest.raises(ValueError):
        parse_float(value)


def test_parse_string():
    assert parse_string(" DEBUG ") == "DEBUG"


def test_empty_string_rejected():
    with pytest.raises(ValueError):
        parse_string("   ")


def test_optional_integer_null():
    assert parse_optional_integer("null") is None
    assert parse_optional_integer("none") is None


def test_optional_integer_value():
    assert parse_optional_integer("5") == 5


def test_nested_environment_overrides():
    result = load_environment_overrides({
        "NETOPS_AGENT_INTERVAL": "5",
        "NETOPS_LOG_LEVEL": "DEBUG",
        "NETOPS_ALERTING_ENABLED": "false",
        "NETOPS_ALERT_CPU_WARNING": "65",
        "NETOPS_ALERT_CPU_CRITICAL": "85",
    })

    assert result["agent"]["interval"] == 5
    assert result["logging"]["level"] == "DEBUG"
    assert result["alerting"]["enabled"] is False

    assert result["alerting"]["thresholds"]["cpu"] == {
        "warning": 65.0,
        "critical": 85.0,
    }


def test_empty_environment():
    assert load_environment_overrides({}) == {}


def test_unrelated_environment_ignored():
    assert load_environment_overrides({
        "HOME": "/tmp",
        "PATH": "/usr/bin",
    }) == {}


def test_invalid_environment_variable():
    with pytest.raises(ConfigError):
        load_environment_overrides({
            "NETOPS_AGENT_INTERVAL": "invalid",
        })


def test_environment_calls_are_isolated():
    first = load_environment_overrides({
        "NETOPS_AGENT_INTERVAL": "5",
    })

    second = load_environment_overrides({
        "NETOPS_AGENT_INTERVAL": "10",
    })

    assert first["agent"]["interval"] == 5
    assert second["agent"]["interval"] == 10
