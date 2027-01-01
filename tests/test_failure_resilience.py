"""Integration tests for monitoring failure resilience."""

from unittest.mock import patch

from agents.concurrent_collector import (
    collect_concurrent_metrics,
)


def test_concurrent_collection_recovers_and_isolates_failures():
    """Verify retry recovery and failure isolation together."""

    attempts = {
        "recovered": 0,
        "permanent": 0,
    }

    def recovered_collector():
        attempts["recovered"] += 1

        if attempts["recovered"] == 1:
            raise TimeoutError("Temporary network timeout")

        return {
            "status": "recovered",
        }

    def permanent_failure_collector():
        attempts["permanent"] += 1

        raise RuntimeError("Permanent collector failure")

    def healthy_collector():
        return {
            "status": "healthy",
        }

    collectors = {
        "recovered": recovered_collector,
        "permanent": permanent_failure_collector,
        "healthy": healthy_collector,
    }

    retry_policy = {
        "max_attempts": 3,
        "base_delay": 0,
        "max_delay": 0,
        "jitter": False,
    }

    with patch("agents.retry_utils.time.sleep") as mock_sleep:

        result = collect_concurrent_metrics(
            collectors=collectors,
            max_workers=3,
            retry_policy=retry_policy,
        )

    summary = result["collection_summary"]

    # Verify overall collection results.
    assert summary["total_collectors"] == 3
    assert summary["successful_collectors"] == 2
    assert summary["failed_collectors"] == 1
    assert summary["partial_failure"] is True

    # Verify temporary failure recovery.
    assert attempts["recovered"] == 2

    assert (
        result["collectors"]["recovered"]["success"]
        is True
    )

    assert (
        result["collectors"]["recovered"]["data"]["status"]
        == "recovered"
    )

    # Verify permanent failure isolation.
    assert attempts["permanent"] == 1

    assert (
        result["collectors"]["permanent"]["success"]
        is False
    )

    assert (
        result["collectors"]["permanent"]["error_type"]
        == "RuntimeError"
    )

    # Verify healthy collector was not affected.
    assert (
        result["collectors"]["healthy"]["success"]
        is True
    )

    # Only the temporary timeout should trigger a retry.
    assert mock_sleep.call_count == 1
