"""Environment-based configuration overrides for NetOps-Pro."""

import math
import os

from agents.config_validator import ConfigError


def parse_integer(value):
    """Convert an environment value to an integer."""

    return int(value.strip())


def parse_float(value):
    """Convert an environment value to a finite float."""

    result = float(value.strip())

    if not math.isfinite(result):
        raise ValueError("Expected a finite number")

    return result


def parse_boolean(value):
    """Convert supported strings to boolean values."""

    normalized = value.strip().lower()

    if normalized in ("true", "1", "yes", "on"):
        return True

    if normalized in ("false", "0", "no", "off"):
        return False

    raise ValueError("Expected a boolean value")


def parse_string(value):
    """Validate a non-empty environment string."""

    result = value.strip()

    if not result:
        raise ValueError("Expected a non-empty string")

    return result


def parse_optional_integer(value):
    """Parse an integer or an explicitly unlimited value."""

    normalized = value.strip().lower()

    if normalized in ("none", "null"):
        return None

    return parse_integer(value)


ENVIRONMENT_MAPPING = {
    "NETOPS_AGENT_INTERVAL": (
        ("agent", "interval"),
        parse_integer,
    ),
    "NETOPS_AGENT_COUNT": (
        ("agent", "count"),
        parse_optional_integer,
    ),
    "NETOPS_AGENT_OUTPUT": (
        ("agent", "output"),
        parse_string,
    ),
    "NETOPS_COLLECTORS_MAX_WORKERS": (
        ("collectors", "max_workers"),
        parse_integer,
    ),
    "NETOPS_RETRY_MAX_ATTEMPTS": (
        ("retry", "max_attempts"),
        parse_integer,
    ),
    "NETOPS_RETRY_BASE_DELAY": (
        ("retry", "base_delay"),
        parse_float,
    ),
    "NETOPS_RETRY_MAX_DELAY": (
        ("retry", "max_delay"),
        parse_float,
    ),
    "NETOPS_RETRY_JITTER": (
        ("retry", "jitter"),
        parse_boolean,
    ),
    "NETOPS_LOG_LEVEL": (
        ("logging", "level"),
        parse_string,
    ),
    "NETOPS_LOG_FORMAT": (
        ("logging", "format"),
        parse_string,
    ),
    "NETOPS_LOG_CONSOLE": (
        ("logging", "console"),
        parse_boolean,
    ),
    "NETOPS_LOG_FILE_ENABLED": (
        ("logging", "file", "enabled"),
        parse_boolean,
    ),
    "NETOPS_LOG_FILE_PATH": (
        ("logging", "file", "path"),
        parse_string,
    ),
    "NETOPS_LOG_MAX_BYTES": (
        ("logging", "file", "max_bytes"),
        parse_integer,
    ),
    "NETOPS_LOG_BACKUP_COUNT": (
        ("logging", "file", "backup_count"),
        parse_integer,
    ),
    "NETOPS_ALERTING_ENABLED": (
        ("alerting", "enabled"),
        parse_boolean,
    ),
    "NETOPS_ALERTING_OUTPUT": (
        ("alerting", "output"),
        parse_string,
    ),
}


for metric in ("cpu", "memory", "disk", "swap"):

    for severity in ("warning", "critical"):

        variable = (
            f"NETOPS_ALERT_{metric.upper()}_"
            f"{severity.upper()}"
        )

        ENVIRONMENT_MAPPING[variable] = (
            (
                "alerting",
                "thresholds",
                metric,
                severity,
            ),
            parse_float,
        )


def set_nested_value(configuration, path, value):
    """Insert a value into a nested configuration mapping."""

    current = configuration

    for key in path[:-1]:

        current = current.setdefault(key, {})

    current[path[-1]] = value


def load_environment_overrides(environ=None):
    """Build a nested configuration from environment variables."""

    if environ is None:

        environ = os.environ

    overrides = {}

    for variable, mapping in ENVIRONMENT_MAPPING.items():

        if variable not in environ:

            continue

        path, parser = mapping

        try:

            value = parser(environ[variable])

        except (ValueError, TypeError, AttributeError):

            raise ConfigError(
                f"Invalid environment variable: {variable}"
            ) from None

        set_nested_value(
            overrides,
            path,
            value,
        )

    return overrides
