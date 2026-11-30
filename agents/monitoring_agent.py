
import argparse
import json
import logging
import signal
import threading
import time
from pathlib import Path

from agents.metrics_collector import collect_all_metrics
from agents.service_monitor import collect_service_metrics
from agents.network_monitor import collect_network_health
from agents.http_monitor import collect_http_metrics

PROJECT_DIR = Path(__file__).resolve().parent.parent

DEFAULT_OUTPUT = PROJECT_DIR / "reports" / "metrics_history.jsonl"

STOP_EVENT = threading.Event()

logger = logging.getLogger("netops-agent")


def configure_logging() -> None:
    """Configure structured agent logging."""

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
    )


def handle_shutdown(signum, frame) -> None:
    """Request graceful agent shutdown."""

    STOP_EVENT.set()


def register_signals() -> None:
    """Register operating system shutdown signals."""

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)


def positive_integer(value: str) -> int:
    """Validate positive command-line integer values."""

    number = int(value)

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "Value must be greater than zero"
        )

    return number


def parse_arguments():
    """Read monitoring agent configuration."""

    parser = argparse.ArgumentParser(
        description="NetOps-Pro continuous monitoring agent"
    )

    parser.add_argument(
        "--interval",
        type=positive_integer,
        default=5,
        help="Collection interval in seconds (default: 5)",
    )

    parser.add_argument(
        "--count",
        type=positive_integer,
        default=None,
        help="Maximum collection attempts",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path to the JSON Lines output file",
    )

    return parser.parse_args()


def save_snapshot(metrics: dict, output_path: Path) -> None:
    """Append one metrics snapshot to the history file."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "a",
        encoding="utf-8",
    ) as file:
        file.write(json.dumps(metrics) + "\n")


def run_agent(
    interval: int,
    output_path: Path,
    count: int | None = None,
) -> None:
    """Continuously collect and store system metrics."""

    attempts = 0
    successful = 0
    failed = 0

    logger.info("NetOps-Pro monitoring agent started")
    logger.info("Collection interval: %s seconds", interval)
    logger.info("Output file: %s", output_path)

    try:
        while not STOP_EVENT.is_set():

            cycle_start = time.monotonic()

            attempts += 1

            try:
                metrics = collect_all_metrics()

                metrics["service_health"] = collect_service_metrics()

                metrics["network_health"] = collect_network_health()

                metrics["http_health"] = collect_http_metrics()

                metrics["agent"] = {
                    "collection_attempt": attempts,
                    "interval_seconds": interval,
                }

                save_snapshot(metrics, output_path)

                successful += 1

                logger.info(
                    "Snapshot %s | CPU: %.1f%% | "
                    "Memory: %.1f%% | Disk: %.1f%%",
                    attempts,
                    metrics["cpu"]["usage_percent"],
                    metrics["memory"]["usage_percent"],
                    metrics["disk"]["usage_percent"],
                )

            except Exception:
                failed += 1

                logger.exception(
                    "Collection attempt %s failed",
                    attempts,
                )

            if count is not None and attempts >= count:
                break

            elapsed = time.monotonic() - cycle_start

            wait_time = max(0, interval - elapsed)

            STOP_EVENT.wait(wait_time)

    finally:
        logger.info("Monitoring agent stopped")
        logger.info("Total attempts: %s", attempts)
        logger.info("Successful snapshots: %s", successful)
        logger.info("Failed snapshots: %s", failed)


def main() -> None:
    configure_logging()
    register_signals()

    args = parse_arguments()

    run_agent(
        interval=args.interval,
        output_path=args.output,
        count=args.count,
    )


if __name__ == "__main__":
    main()
