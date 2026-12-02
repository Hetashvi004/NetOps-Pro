
import pytest

from agents.metrics_collector import collect_all_metrics


@pytest.fixture(scope="module")
def system_snapshot():
    """Provide a reusable system metrics snapshot."""

    return collect_all_metrics()
