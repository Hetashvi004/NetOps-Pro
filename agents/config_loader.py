"""Load, merge and validate NetOps-Pro configuration."""

import argparse

from copy import deepcopy
from pathlib import Path

import yaml

from agents.config_validator import (
    ConfigError,
    validate_mapping,
    validate_unknown_keys,
    validate_positive_integer,
    validate_number,
    validate_boolean,
    validate_string,
    validate_string_list,
    validate_tcp_targets,
    validate_url,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent

DEFAULT_CONFIG_PATH = (
    PROJECT_DIR / "config" / "monitoring.yaml"
)


DEFAULT_CONFIG = {
    "version": "1.0",

    "agent": {
        "interval": 5,
        "count": None,
        "output": str(
            PROJECT_DIR / "reports" / "metrics_history.jsonl"
        ),
    },

    "collectors": {
        "max_workers": 4,
    },

    "retry": {
        "max_attempts": 3,
        "base_delay": 0.5,
        "max_delay": 3.0,
        "jitter": True,
    },

    "services": {
        "timeout": 3,
        "targets": [
            "ssh",
            "docker",
            "cron",
            "NetworkManager",
        ],
    },

    "network": {
        "tcp_timeout": 3.0,
        "throughput_interval": 1.0,

        "tcp_targets": [
            {
                "host": "127.0.0.1",
                "port": 22,
            },
            {
                "host": "127.0.0.1",
                "port": 8080,
            },
        ],

        "dns_targets": [
            "google.com",
            "github.com",
        ],
    },

    "http": {
        "timeout": 5.0,

        "endpoints": [
            "http://127.0.0.1:8080",
            "https://www.google.com",
            "https://github.com",
        ],
    },
}


def merge_configuration(defaults, overrides, field="config"):
    """Recursively merge configuration with defaults."""

    validate_mapping(overrides, field)

    validate_unknown_keys(
        overrides,
        defaults.keys(),
        field,
    )

    merged = deepcopy(defaults)

    for key, value in overrides.items():

        current_field = f"{field}.{key}"

        if isinstance(defaults[key], dict):

            merged[key] = merge_configuration(
                defaults[key],
                value,
                current_field,
            )

        else:

            merged[key] = deepcopy(value)

    return merged


def validate_agent_config(agent):
    """Validate monitoring agent settings."""

    validate_positive_integer(
        agent["interval"],
        "agent.interval",
    )

    if agent["count"] is not None:

        validate_positive_integer(
            agent["count"],
            "agent.count",
        )

    validate_string(
        agent["output"],
        "agent.output",
    )

    output_path = Path(agent["output"])

    if not output_path.is_absolute():
        output_path = PROJECT_DIR / output_path

    agent["output"] = output_path


def validate_collectors_config(collectors):
    """Validate concurrent collector settings."""

    validate_positive_integer(
        collectors["max_workers"],
        "collectors.max_workers",
    )


def validate_retry_config(retry_config):
    """Validate retry policy settings."""

    validate_positive_integer(
        retry_config["max_attempts"],
        "retry.max_attempts",
    )

    validate_number(
        retry_config["base_delay"],
        "retry.base_delay",
        minimum=0,
        allow_equal=True,
    )

    validate_number(
        retry_config["max_delay"],
        "retry.max_delay",
        minimum=0,
        allow_equal=True,
    )

    if (
        retry_config["max_delay"]
        < retry_config["base_delay"]
    ):
        raise ConfigError(
            "retry.max_delay must be greater than "
            "or equal to retry.base_delay"
        )

    validate_boolean(
        retry_config["jitter"],
        "retry.jitter",
    )


def validate_services_config(services):
    """Validate Linux service monitoring settings."""

    validate_number(
        services["timeout"],
        "services.timeout",
    )

    validate_string_list(
        services["targets"],
        "services.targets",
    )

    for service in services["targets"]:

        if service.startswith("-"):
            raise ConfigError(
                "Service names cannot start with '-'"
            )


def validate_network_config(network):
    """Validate network monitoring settings."""

    validate_number(
        network["tcp_timeout"],
        "network.tcp_timeout",
    )

    validate_number(
        network["throughput_interval"],
        "network.throughput_interval",
    )

    validate_tcp_targets(
        network["tcp_targets"],
        "network.tcp_targets",
    )

    validate_string_list(
        network["dns_targets"],
        "network.dns_targets",
    )


def validate_http_config(http):
    """Validate HTTP monitoring settings."""

    validate_number(
        http["timeout"],
        "http.timeout",
    )

    validate_string_list(
        http["endpoints"],
        "http.endpoints",
    )

    for index, endpoint in enumerate(http["endpoints"]):

        validate_url(
            endpoint,
            f"http.endpoints[{index}]",
        )


def validate_configuration(config):
    """Validate the complete monitoring configuration."""

    if config["version"] != "1.0":

        raise ConfigError(
            "Unsupported configuration version"
        )

    validate_agent_config(config["agent"])

    validate_collectors_config(config["collectors"])

    validate_retry_config(config["retry"])

    validate_services_config(config["services"])

    validate_network_config(config["network"])

    validate_http_config(config["http"])

    return config


def load_config(config_path: Path) -> dict:
    """Load YAML, merge defaults and validate settings."""

    config_path = Path(config_path)

    try:

        with config_path.open(
            "r",
            encoding="utf-8",
        ) as file:

            config = yaml.safe_load(file)

    except (OSError, yaml.YAMLError) as error:

        raise ConfigError(
            f"Unable to load configuration: {error}"
        ) from error

    validate_mapping(
        config,
        "Configuration",
    )

    merged = merge_configuration(
        DEFAULT_CONFIG,
        config,
    )

    return validate_configuration(merged)


def resolve_agent_settings(
    config: dict,
    args: argparse.Namespace,
) -> dict:
    """Apply command-line overrides to YAML settings."""

    settings = config["agent"].copy()

    for key in ("interval", "count", "output"):

        value = getattr(args, key, None)

        if value is not None:

            settings[key] = value

    return settings
