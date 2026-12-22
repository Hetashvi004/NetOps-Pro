
import json
import subprocess
import time


DEFAULT_SERVICES = (
    "ssh",
    "docker",
    "cron",
    "NetworkManager",
)


def check_service(
    service: str,
    timeout: float = 3.0,
) -> dict:
    """Check the current state of a systemd service."""

    start_time = time.perf_counter()

    try:
        result = subprocess.run(
            [
                "systemctl",
                "show",
                service,
                "--property=LoadState",
                "--property=ActiveState",
                "--property=SubState",
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        properties = {}

        for line in result.stdout.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                properties[key] = value

        load_state = properties.get(
            "LoadState", "unknown"
        )

        active_state = properties.get(
            "ActiveState", "unknown"
        )

        sub_state = properties.get(
            "SubState", "unknown"
        )

        return {
            "service": service,
            "load_state": load_state,
            "active_state": active_state,
            "sub_state": sub_state,
            "healthy": (
                result.returncode == 0
                and load_state == "loaded"
                and active_state == "active"
            ),
            "error": result.stderr.strip() or None,
            "check_duration_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2,
            ),
        }

    except (OSError, subprocess.TimeoutExpired) as error:
        return {
            "service": service,
            "active_state": "unknown",
            "healthy": False,
            "error": str(error),
            "check_duration_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2,
            ),
        }


def collect_service_metrics(
    services=DEFAULT_SERVICES,
    timeout: float = 3.0,
) -> dict:
    """Collect health information for configured services."""

    results = [
        check_service(
            service,
            timeout=timeout,
        )
        for service in services
    ]

    healthy_count = sum(
        item["healthy"] for item in results
    )

    return {
        "total_services": len(results),
        "healthy_services": healthy_count,
        "unhealthy_services": (
            len(results) - healthy_count
        ),
        "services": results,
    }



if __name__ == "__main__":
    print(
        json.dumps(
            collect_service_metrics(),
            indent=4,
        )
    )
