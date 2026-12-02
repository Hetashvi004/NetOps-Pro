
from threading import Barrier

from unittest.mock import patch

from agents.concurrent_collector import (
    execute_collector,
    collect_concurrent_metrics,
)


def healthy_collector():

    return {"status": "healthy"}


def failed_collector():

    raise RuntimeError("Collector failed")


def test_successful_collector():

    result = execute_collector(
        "system",
        healthy_collector,
    )

    assert result["success"] is True
    assert result["data"]["status"] == "healthy"
    assert result["error"] is None


def test_failed_collector():

    result = execute_collector(
        "network",
        failed_collector,
    )

    assert result["success"] is False
    assert result["data"] is None
    assert result["error_type"] == "RuntimeError"


def test_all_collectors_successful():

    collectors = {
        "system": healthy_collector,
        "network": healthy_collector,
        "service": healthy_collector,
    }

    result = collect_concurrent_metrics(
        collectors=collectors,
        max_workers=3,
    )

    summary = result["collection_summary"]

    assert summary["total_collectors"] == 3
    assert summary["successful_collectors"] == 3
    assert summary["failed_collectors"] == 0
    assert summary["partial_failure"] is False


def test_partial_failure():

    collectors = {
        "system": healthy_collector,
        "network": failed_collector,
        "service": healthy_collector,
    }

    result = collect_concurrent_metrics(
        collectors=collectors,
        max_workers=3,
    )

    summary = result["collection_summary"]

    assert summary["total_collectors"] == 3
    assert summary["successful_collectors"] == 2
    assert summary["failed_collectors"] == 1
    assert summary["partial_failure"] is True

    assert result["collectors"]["system"]["success"] is True

    assert result["collectors"]["network"]["success"] is False


def test_all_collectors_failed():

    collectors = {
        "system": failed_collector,
        "network": failed_collector,
    }

    result = collect_concurrent_metrics(
        collectors=collectors,
        max_workers=2,
    )

    summary = result["collection_summary"]

    assert summary["successful_collectors"] == 0
    assert summary["failed_collectors"] == 2
    assert summary["partial_failure"] is False


def test_collectors_execute_concurrently():

    barrier = Barrier(3, timeout=5)

    def synchronized_collector():

        barrier.wait()

        return {"status": "healthy"}

    collectors = {
        "first": synchronized_collector,
        "second": synchronized_collector,
        "third": synchronized_collector,
    }

    result = collect_concurrent_metrics(
        collectors=collectors,
        max_workers=3,
    )

    assert (
        result["collection_summary"]["successful_collectors"]
        == 3
    )


@patch("agents.retry_utils.time.sleep")
def test_collector_retry_recovery(mock_sleep):

    attempts = 0

    def unstable_collector():

        nonlocal attempts

        attempts += 1

        if attempts < 3:
            raise TimeoutError("Temporary failure")

        return {"status": "recovered"}

    result = execute_collector(
        "network",
        unstable_collector,
    )

    assert result["success"] is True
    assert attempts == 3
    assert mock_sleep.call_count == 2
    assert result["data"]["status"] == "recovered"
