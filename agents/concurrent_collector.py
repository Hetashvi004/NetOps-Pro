
import json
import logging
import time

from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed,
)

from agents.metrics_collector import collect_all_metrics
from agents.service_monitor import collect_service_metrics
from agents.network_monitor import collect_network_health
from agents.http_monitor import collect_http_metrics
from agents.retry_utils import retry

logger = logging.getLogger("netops-collector")


DEFAULT_COLLECTORS = {
    "system_metrics": collect_all_metrics,
    "service_health": collect_service_metrics,
    "network_health": collect_network_health,
    "http_health": collect_http_metrics,
}

@retry(
    max_attempts=3,
    base_delay=0.5,
    max_delay=3.0,
    jitter=True,
)
def run_with_retry(collector):
    """Retry transient collector exceptions."""

    return collector()


def execute_collector(name, collector):
    """Execute one collector and isolate its failures."""

    start = time.perf_counter()

    try:
        data = run_with_retry(collector)

        return {
            "name": name,
            "success": True,
            "data": data,
            "error": None,
            "duration_seconds": round(
                time.perf_counter() - start, 3
            ),
        }

    except Exception as error:

        logger.exception(
            "Collector %s failed", name
        )

        return {
            "name": name,
            "success": False,
            "data": None,
            "error": str(error),
            "error_type": type(error).__name__,
            "duration_seconds": round(
                time.perf_counter() - start, 3
            ),
        }


def collect_concurrent_metrics(
    collectors=None,
    max_workers=4,
):
    """Execute independent collectors concurrently."""

    if collectors is None:
        collectors = DEFAULT_COLLECTORS

    start = time.perf_counter()

    results = {}

    with ThreadPoolExecutor(
        max_workers=max_workers,
        thread_name_prefix="netops",
    ) as executor:

        futures = {
            executor.submit(
                execute_collector,
                name,
                collector,
            ): name
            for name, collector in collectors.items()
        }

        for future in as_completed(futures):

            name = futures[future]

            results[name] = future.result()

    successful = sum(
        result["success"]
        for result in results.values()
    )

    failed = len(results) - successful

    return {
        "collection_summary": {
            "total_collectors": len(results),
            "successful_collectors": successful,
            "failed_collectors": failed,
            "partial_failure": (
                successful > 0 and failed > 0
            ),
            "total_duration_seconds": round(
                time.perf_counter() - start, 3
            ),
        },
        "collectors": results,
    }


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO
    )

    print(
        json.dumps(
            collect_concurrent_metrics(),
            indent=4,
        )
    )
