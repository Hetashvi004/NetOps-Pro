
from datetime import datetime


def test_snapshot_structure(system_snapshot):

    required_keys = {
        "schema_version",
        "system",
        "cpu",
        "memory",
        "swap",
        "disk",
        "network",
        "collected_at",
        "collection_duration_seconds",
    }

    assert required_keys.issubset(system_snapshot)


def test_schema_version(system_snapshot):

    assert system_snapshot["schema_version"] == "1.0"


def test_hostname(system_snapshot):

    hostname = system_snapshot["system"]["hostname"]

    assert isinstance(hostname, str)
    assert len(hostname) > 0


def test_uptime(system_snapshot):

    uptime = system_snapshot["system"]["uptime_seconds"]

    assert uptime >= 0


def test_cpu_usage_range(system_snapshot):

    usage = system_snapshot["cpu"]["usage_percent"]

    assert 0 <= usage <= 100


def test_cpu_core_count(system_snapshot):

    cores = system_snapshot["cpu"]["logical_cores"]

    assert cores >= 1


def test_memory_metrics(system_snapshot):

    memory = system_snapshot["memory"]

    assert memory["total_bytes"] > 0

    assert 0 <= memory["available_bytes"] <= memory["total_bytes"]

    assert 0 <= memory["usage_percent"] <= 100


def test_swap_usage(system_snapshot):

    swap = system_snapshot["swap"]

    assert swap["total_bytes"] >= 0
    assert 0 <= swap["usage_percent"] <= 100


def test_disk_usage(system_snapshot):

    disk = system_snapshot["disk"]

    assert disk["total_bytes"] > 0
    assert 0 <= disk["usage_percent"] <= 100


def test_timestamp(system_snapshot):

    timestamp = datetime.fromisoformat(
        system_snapshot["collected_at"]
    )

    assert timestamp.tzinfo is not None


def test_collection_duration(system_snapshot):

    duration = system_snapshot["collection_duration_seconds"]

    assert duration >= 0
