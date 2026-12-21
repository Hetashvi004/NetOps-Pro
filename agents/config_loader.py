import argparse
from pathlib import Path

import yaml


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
}


class ConfigError(Exception):
    """Raised when monitoring configuration is invalid."""


def load_config(config_path: Path) -> dict:
    """Load YAML configuration and merge with defaults."""

    config_path = Path(config_path)

    try:
        with config_path.open(
            "r", encoding="utf-8"
        ) as file:
            config = yaml.safe_load(file)

    except (OSError, yaml.YAMLError) as error:
        raise ConfigError(
            f"Unable to load configuration: {error}"
        ) from error

    if not isinstance(config, dict):
        raise ConfigError(
            "Configuration must contain a YAML mapping"
        )

    if config.get("version", "1.0") != "1.0":
        raise ConfigError(
            "Unsupported configuration version"
        )

    agent_config = config.get("agent", {})

    if not isinstance(agent_config, dict):
        raise ConfigError(
            "Agent configuration must be a mapping"
        )

    unknown_keys = (
        set(agent_config) - set(DEFAULT_CONFIG["agent"])
    )

    if unknown_keys:
        raise ConfigError(
            f"Unknown agent settings: {unknown_keys}"
        )

    merged = {
        **DEFAULT_CONFIG["agent"],
        **agent_config,
    }

    interval = merged["interval"]

    if type(interval) is not int or interval <= 0:
        raise ConfigError(
            "Agent interval must be a positive integer"
        )

    count = merged["count"]

    if count is not None and (
        type(count) is not int or count <= 0
    ):
        raise ConfigError(
            "Agent count must be null or a positive integer"
        )

    output = merged["output"]

    if not isinstance(output, str) or not output.strip():
        raise ConfigError(
            "Agent output must be a non-empty path"
        )

    output_path = Path(output)

    if not output_path.is_absolute():
        output_path = PROJECT_DIR / output_path

    merged["output"] = output_path

    return {
        "version": "1.0",
        "agent": merged,
    }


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
