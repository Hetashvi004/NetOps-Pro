"""NetOps-Pro continuous monitoring agent."""

import argparse
import json
import logging
import signal
import threading
import time
from agents.secrets_manager import SecretsManager

from datetime import datetime, timezone
from pathlib import Path

from agents.config_loader import (
    ConfigError,
    DEFAULT_CONFIG_PATH,
    load_config,
    resolve_agent_settings,
)

from agents.logging_config import configure_logging
from agents.alert_engine import evaluate_snapshot
from agents.alert_manager import AlertManager
from agents.alert_storage import save_alert_events

from agents.concurrent_collector import (
    collect_concurrent_metrics,
    collect_configured_metrics,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent

DEFAULT_OUTPUT = (
    PROJECT_DIR / "reports" / "metrics_history.jsonl"
)

STOP_EVENT = threading.Event()

logger = logging.getLogger("netops-agent")



def handle_shutdown(signum, frame) -> None:
    """Request graceful agent shutdown."""

    STOP_EVENT.set()


def register_signals() -> None:
    """Register operating system shutdown signals."""

    signal.signal(
        signal.SIGINT,
        handle_shutdown,
    )

    signal.signal(
        signal.SIGTERM,
        handle_shutdown,
    )


def positive_integer(value: str) -> int:
    """Validate positive command-line integer values."""

    number = int(value)

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "Value must be greater than zero"
        )

    return number


def parse_arguments():
    """Read monitoring agent command-line settings."""

    parser = argparse.ArgumentParser(
        description=(
            "NetOps-Pro continuous monitoring agent"
        )
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="Path to YAML configuration file",
    )

    parser.add_argument(
        "--interval",
        type=positive_integer,
        default=None,
        help="Override configured collection interval",
    )

    parser.add_argument(
        "--count",
        type=positive_integer,
        default=None,
        help="Override maximum collection attempts",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Override JSON Lines output path",
    )

    return parser.parse_args()


def save_snapshot(
    metrics: dict,
    output_path: Path,
) -> None:
    """Append one metrics snapshot to the history file."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "a",
        encoding="utf-8",
    ) as file:

        file.write(
            json.dumps(metrics) + "\n"
        )


def build_snapshot(
    config: dict | None = None,
) -> dict:
    """Build a snapshot from concurrent collector results."""

    if config is None:

        result = collect_concurrent_metrics()

    else:

        result = collect_configured_metrics(config)

    collectors = result["collectors"]

    system = collectors["system_metrics"]

    if system["success"]:

        metrics = system["data"].copy()

    else:

        metrics = {
            "schema_version": "1.0",
            "system": None,
            "cpu": None,
            "memory": None,
            "swap": None,
            "disk": None,
            "network": None,

            "collected_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "collection_duration_seconds": None,
        }

    for name in (
        "service_health",
        "network_health",
        "http_health",
    ):

        metrics[name] = collectors[name]["data"]

    metrics["collection_summary"] = (
        result["collection_summary"]
    )

    metrics["collector_status"] = {
        name: {
            key: value
            for key, value in collector.items()
            if key != "data"
        }
        for name, collector in collectors.items()
    }

    return metrics

def process_snapshot_alerts(
    metrics,
    alerting_config,
    alert_manager,
):
    """Evaluate, persist and log alert transitions."""

    observations = evaluate_snapshot(
        metrics,
        alerting_config["thresholds"],
    )

    events = alert_manager.process_observations(
        observations,
        event_sink=lambda batch: save_alert_events(
            batch,
            alerting_config["output"],
        ),
    )

    for event in events:

        if event["severity"] == "CRITICAL":
            level = logging.CRITICAL

        elif event["severity"] == "WARNING":
            level = logging.WARNING

        else:
            level = logging.INFO

        logger.log(
            level,
            "Alert %s | Severity: %s | "
            "Target: %s | %s",
            event["event_type"],
            event["severity"],
            event["target"],
            event["message"],
        )

    return events


def run_agent(
    interval: int,
    output_path: Path,
    count: int | None = None,
    config: dict | None = None,
) -> None:
    """Continuously collect and store configured metrics."""

    attempts = 0
    successful = 0
    failed = 0
    alerting_config = (
        config.get("alerting", {})
        if config is not None
        else {}
    )

    alert_manager = None

    if alerting_config.get("enabled", False):

        alert_manager = AlertManager()

        logger.info(
            "Alerting enabled | Output: %s",
            alerting_config["output"],
        )

    logger.info(
        "NetOps-Pro monitoring agent started"
    )

    logger.info(
        "Collection interval: %s seconds",
        interval,
    )

    logger.info(
        "Output file: %s",
        output_path,
    )

    try:

        while not STOP_EVENT.is_set():

            cycle_start = time.monotonic()

            attempts += 1

            try:

                # Use configured collectors when
                # configuration is available.

                if config is None:

                    metrics = build_snapshot()

                else:

                    metrics = build_snapshot(config)

                metrics["agent"] = {
                    "collection_attempt": attempts,
                    "interval_seconds": interval,
                }

                save_snapshot(
                    metrics,
                    output_path,
                )

                successful += 1
                if alert_manager is not None:

                    try:

                        process_snapshot_alerts(
                            metrics,
                            alerting_config,
                            alert_manager,
                        )

                    except Exception:

                        logger.exception(
                            "Alert processing failed "
                            "for snapshot %s",
                            attempts,
                        )

                summary = metrics["collection_summary"]

                logger.info(
                    "Snapshot %s | Collectors: %s/%s | "
                    "Failed: %s | Duration: %.3fs",
                    attempts,
                    summary["successful_collectors"],
                    summary["total_collectors"],
                    summary["failed_collectors"],
                    summary["total_duration_seconds"],
                )

                if summary["failed_collectors"] > 0:

                    logger.warning(
                        "Snapshot contains collector failures"
                    )

            except Exception:

                failed += 1

                logger.exception(
                    "Collection attempt %s failed",
                    attempts,
                )

            if count is not None and attempts >= count:

                break

            elapsed = (
                time.monotonic() - cycle_start
            )

            wait_time = max(
                0,
                interval - elapsed,
            )

            STOP_EVENT.wait(wait_time)

    finally:

        logger.info(
            "Monitoring agent stopped"
        )

        logger.info(
            "Total attempts: %s",
            attempts,
        )

        logger.info(
            "Successful snapshots: %s",
            successful,
        )

        logger.info(
            "Failed snapshots: %s",
            failed,
        )


def main() -> None:
    """Initialize and run the monitoring agent."""

    try:

        secrets_manager = SecretsManager()

    except ConfigError as error:

        configure_logging()

        logger.error(
            "Secret configuration error: %s",
            error,
        )

        raise SystemExit(2) from error

    # Protect startup logs as well.
    configure_logging(
        secrets_manager=secrets_manager,
    )

    args = parse_arguments()

    try:

        config = load_config(args.config)

        settings = resolve_agent_settings(
            config,
            args,
        )

        file_config = config["logging"]["file"]

        # Prevent metrics and logs from sharing a file.
        if file_config["enabled"]:
            log_path = Path(
                file_config["path"]
            ).resolve()

            output_path = Path(
                settings["output"]
            ).resolve()

            protected_paths = {
                log_path,
                *(
                    Path(f"{log_path}.{index}").resolve()
                    for index in range(
                        1,
                        file_config["backup_count"] + 1,
                    )
                ),
            }

            if output_path in protected_paths:
                raise ConfigError(
                    "Metrics output must not use "
                    "the log file or its backup files"
                )

        alerting_config = config["alerting"]

        if alerting_config["enabled"]:

            alert_path = Path(
                alerting_config["output"]
            ).resolve()

            metrics_path = Path(
                settings["output"]
            ).resolve()

            if alert_path == metrics_path:

                raise ConfigError(
                    "Alert output must not use "
                    "the metrics output file"
                )

            if file_config["enabled"]:

                if alert_path in protected_paths:

                    raise ConfigError(
                        "Alert output must not use "
                        "the log file or its backup files"
                    )

        # Apply validated YAML logging settings.
        configure_logging(
            config["logging"],
            secrets_manager=secrets_manager,
        )

    except ConfigError as error:

        logger.error(
            "Configuration error: %s",
            error,
        )

        raise SystemExit(2) from error

    except (OSError, ValueError) as error:

        logger.error(
            "Logging initialization failed: %s",
            error,
        )

        raise SystemExit(2) from error

    register_signals()

    logger.info(
        "Configured secrets: %s",
        len(secrets_manager.configured_names()),
    )

    logger.info(
        "Configuration loaded from: %s",
        args.config,
    )

    run_agent(
        interval=settings["interval"],
        output_path=settings["output"],
        count=settings["count"],
        config=config,
    )


if __name__ == "__main__":
    main()
