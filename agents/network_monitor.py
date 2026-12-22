
import json
import socket
import time

import psutil

DEFAULT_TCP_TARGETS = (
    ("127.0.0.1", 22),
    ("127.0.0.1", 8080),
)

DEFAULT_DNS_TARGETS = (
    "google.com",
    "github.com",
)

def check_tcp_port(
    host: str,
    port: int,
    timeout: float = 3.0,
) -> dict:
    """Check TCP connectivity to a host and port."""

    start_time = time.perf_counter()

    try:
        with socket.create_connection(
            (host, port),
            timeout=timeout,
        ):
            return {
                "host": host,
                "port": port,
                "reachable": True,
                "latency_ms": round(
                    (time.perf_counter() - start_time)
                    * 1000,
                    2,
                ),
                "error": None,
            }

    except OSError as error:
        return {
            "host": host,
            "port": port,
            "reachable": False,
            "latency_ms": None,
            "error": str(error),
            "error_type": type(error).__name__,
        }


def check_dns(hostname: str) -> dict:
    """Resolve a hostname into IP addresses."""

    start_time = time.perf_counter()

    try:
        results = socket.getaddrinfo(
            hostname,
            None,
            type=socket.SOCK_STREAM,
        )

        addresses = sorted({
            result[4][0]
            for result in results
        })

        return {
            "hostname": hostname,
            "resolved": True,
            "addresses": addresses,
            "latency_ms": round(
                (time.perf_counter() - start_time)
                * 1000,
                2,
            ),
            "error": None,
        }

    except OSError as error:
        return {
            "hostname": hostname,
            "resolved": False,
            "addresses": [],
            "latency_ms": None,
            "error": str(error),
        }


def calculate_network_throughput(
    interval: float = 1.0,
) -> dict:
    """Measure network traffic over an interval."""

    if interval <= 0:
        raise ValueError(
            "Interval must be greater than zero"
        )

    before = psutil.net_io_counters()
    start_time = time.monotonic()

    time.sleep(interval)

    after = psutil.net_io_counters()
    elapsed = time.monotonic() - start_time

    if before is None or after is None:
        return {
            "available": False,
            "error": "Network counters unavailable",
        }

    sent = after.bytes_sent - before.bytes_sent
    received = after.bytes_recv - before.bytes_recv

    if sent < 0 or received < 0:
        return {
            "available": False,
            "error": "Network counter reset detected",
        }

    return {
        "available": True,
        "sample_duration_seconds": round(elapsed, 3),
        "upload_bytes_per_second": round(
            sent / elapsed, 2
        ),
        "download_bytes_per_second": round(
            received / elapsed, 2
        ),
        "upload_mbps": round(
            sent * 8 / elapsed / 1_000_000, 4
        ),
        "download_mbps": round(
            received * 8 / elapsed / 1_000_000, 4
        ),
    }


def collect_network_health(
    tcp_targets=None,
    dns_targets=None,
    tcp_timeout: float = 3.0,
    throughput_interval: float = 1.0,
) -> dict:
    """Collect configured network availability and performance."""

    if tcp_targets is None:

        tcp_targets = [
            {"host": host, "port": port}
            for host, port in DEFAULT_TCP_TARGETS
        ]

    if dns_targets is None:

        dns_targets = DEFAULT_DNS_TARGETS

    return {
        "tcp_checks": [
            check_tcp_port(
                host=target["host"],
                port=target["port"],
                timeout=tcp_timeout,
            )
            for target in tcp_targets
        ],

        "dns_checks": [
            check_dns(hostname)
            for hostname in dns_targets
        ],

        "throughput": calculate_network_throughput(
            interval=throughput_interval,
        ),
    }



if __name__ == "__main__":
    print(
        json.dumps(
            collect_network_health(),
            indent=4,
        )
    )
