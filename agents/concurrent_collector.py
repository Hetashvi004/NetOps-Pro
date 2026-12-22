
import json
import logging
import time
from functools import partial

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

DEFAULT_RETRY_POLICY = {
    "max_attempts": 3,
    "base_delay": 0.5,
    "max_delay": 3.0,
    "jitter": True,
}

def run_with_retry(
    collector,
    retry_policy=None,
):
    """Execute a collector using a configurable retry policy."""

    policy = (
        DEFAULT_RETRY_POLICY
        if retry_policy is None
        else retry_policy
    )

    def invoke_collector():
        return collector()

    original_function = getattr(
        collector,
        "func",
        collector,
    )

    invoke_collector.__name__ = getattr(
        original_function,
        "__name__",
        type(original_function).__name__,
    )

    wrapped_collector = retry(
        **policy
    )(invoke_collector)

    return wrapped_collector()


def execute_collector(name, collector,retry_policy=None,):
    """Execute one collector and isolate its failures."""

    start = time.perf_counter()

    try:
        if retry_policy is None:
            data = run_with_retry(collector)
        else:
            data = run_with_retry(
                collector,
                retry_policy=retry_policy,
            )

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
    retry_policy=None,
) -> dict:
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
            (
                executor.submit(
                execute_collector,
                name,
                collector,
            )
            if retry_policy is None
            else executor.submit(
                execute_collector,
                name,
                collector,
                retry_policy,
            )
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

def build_configured_collectors(config: dict) -> dict:
    """Build monitoring collectors from validated configuration."""

    return {
        "system_metrics": collect_all_metrics,

        "service_health": partial(
            collect_service_metrics,
            services=config["services"]["targets"],
            timeout=config["services"]["timeout"],
        ),

        "network_health": partial(
            collect_network_health,
            **config["network"],
        ),

        "http_health": partial(
            collect_http_metrics,
            **config["http"],
        ),
    }


def collect_configured_metrics(config: dict) -> dict:
    """Execute collectors using validated configuration."""

    collectors = build_configured_collectors(config)

    return collect_concurrent_metrics(
        collectors=collectors,
        max_workers=config["collectors"]["max_workers"],
        retry_policy=config["retry"],
    )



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
