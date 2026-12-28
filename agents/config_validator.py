"""Reusable configuration validation utilities."""

import math

from urllib.parse import urlsplit


class ConfigError(Exception):
    """Raised when monitoring configuration is invalid."""


def validate_mapping(value, field):
    """Ensure a configuration section is a mapping."""

    if not isinstance(value, dict):
        raise ConfigError(
            f"{field} must be a mapping"
        )

    return value


def validate_unknown_keys(mapping, allowed_keys, field):
    """Reject unsupported configuration keys."""

    unknown = set(mapping) - set(allowed_keys)

    if unknown:
        names = ", ".join(
            sorted(str(key) for key in unknown)
        )

        raise ConfigError(
            f"Unknown settings in {field}: {names}"
        )


def validate_positive_integer(value, field):
    """Validate a strictly positive integer."""

    if type(value) is not int or value <= 0:
        raise ConfigError(
            f"{field} must be a positive integer"
        )

    return value


def validate_number(value, field, minimum=0,
                    allow_equal=False):
    """Validate a finite numeric configuration value."""

    if type(value) not in (int, float):
        raise ConfigError(
            f"{field} must be a number"
        )

    if isinstance(value, float) and not math.isfinite(value):
        raise ConfigError(
            f"{field} must be finite"
        )

    if value < minimum or (
        value == minimum and not allow_equal
    ):
        operator = ">=" if allow_equal else ">"

        raise ConfigError(
            f"{field} must be {operator} {minimum}"
        )

    return value


def validate_boolean(value, field):
    """Validate a boolean setting."""

    if type(value) is not bool:
        raise ConfigError(
            f"{field} must be a boolean"
        )

    return value


def validate_string(value, field):
    """Validate a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise ConfigError(
            f"{field} must be a non-empty string"
        )

    return value


def validate_list(value, field):
    """Validate a configuration list."""

    if not isinstance(value, list):
        raise ConfigError(
            f"{field} must be a list"
        )

    return value


def validate_string_list(value, field):
    """Validate a list containing non-empty strings."""

    validate_list(value, field)

    for index, item in enumerate(value):
        validate_string(
            item,
            f"{field}[{index}]",
        )

    return value


def validate_port(value, field):
    """Validate a TCP port number."""

    if type(value) is not int or not 1 <= value <= 65535:
        raise ConfigError(
            f"{field} must be an integer "
            "between 1 and 65535"
        )

    return value


def validate_url(value, field):
    """Validate an HTTP or HTTPS endpoint."""

    validate_string(value, field)

    try:
        parsed = urlsplit(value)

        # Accessing port also validates its format and range.
        port = parsed.port

        valid = (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and not any(char.isspace() for char in value)
            and parsed.username is None
            and parsed.password is None
            and (port is None or port > 0)
        )

    except ValueError as error:
        raise ConfigError(
            f"{field} contains an invalid URL"
        ) from error

    if not valid:
        raise ConfigError(
            f"{field} must be a valid HTTP or HTTPS URL"
        )

    return value


def validate_tcp_targets(value, field):
    """Validate a list of TCP monitoring targets."""

    validate_list(value, field)

    for index, target in enumerate(value):

        target_field = f"{field}[{index}]"

        validate_mapping(target, target_field)

        validate_unknown_keys(
            target,
            {"host", "port"},
            target_field,
        )

        validate_string(
            target.get("host"),
            f"{target_field}.host",
        )

        validate_port(
            target.get("port"),
            f"{target_field}.port",
        )

    return value

def validate_choice(value, choices, field):
    """Validate a value against supported choices."""

    validate_string(value, field)

    if value not in choices:
        allowed = ", ".join(sorted(choices))

        raise ConfigError(
            f"{field} must be one of: {allowed}"
        )

    return value

def validate_percentage(value, field):
    """Validate a percentage between 0 and 100."""

    if type(value) not in (int, float):
        raise ConfigError(
            f"{field} must be a number"
        )

    if not 0 <= value <= 100:
        raise ConfigError(
            f"{field} must be between 0 and 100"
        )

    return value
