
import socket

from unittest.mock import patch

import pytest

from agents.network_monitor import (
    check_tcp_port,
    check_dns,
    calculate_network_throughput,
)


@patch("agents.network_monitor.socket.create_connection")
def test_tcp_port_reachable(mock_connection):

    result = check_tcp_port("127.0.0.1", 22)

    assert result["reachable"] is True
    assert result["latency_ms"] >= 0
    assert result["error"] is None

    mock_connection.assert_called_once()


@patch("agents.network_monitor.socket.create_connection")
def test_tcp_connection_refused(mock_connection):

    mock_connection.side_effect = ConnectionRefusedError(
        "Connection refused"
    )

    result = check_tcp_port("127.0.0.1", 8080)

    assert result["reachable"] is False
    assert result["latency_ms"] is None
    assert result["error_type"] == "ConnectionRefusedError"


@patch("agents.network_monitor.socket.create_connection")
def test_tcp_timeout(mock_connection):

    mock_connection.side_effect = TimeoutError(
        "Connection timed out"
    )

    result = check_tcp_port("127.0.0.1", 8080)

    assert result["reachable"] is False
    assert result["error"] is not None


@patch("agents.network_monitor.socket.getaddrinfo")
def test_dns_resolution_success(mock_dns):

    mock_dns.return_value = [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            6,
            "",
            ("192.0.2.10", 0),
        )
    ]

    result = check_dns("example.com")

    assert result["resolved"] is True
    assert "192.0.2.10" in result["addresses"]


@patch("agents.network_monitor.socket.getaddrinfo")
def test_dns_resolution_failure(mock_dns):

    mock_dns.side_effect = socket.gaierror(
        "DNS resolution failed"
    )

    result = check_dns("invalid.example")

    assert result["resolved"] is False
    assert result["error"] is not None


@pytest.mark.parametrize("interval", [0, -1, -5])
def test_invalid_throughput_interval(interval):

    with pytest.raises(ValueError):

        calculate_network_throughput(
            interval=interval
        )


from types import SimpleNamespace


@patch("agents.network_monitor.time.sleep")
@patch("agents.network_monitor.time.monotonic")
@patch("agents.network_monitor.psutil.net_io_counters")
def test_network_throughput(
    mock_counters,
    mock_monotonic,
    mock_sleep,
):

    mock_counters.side_effect = [
        SimpleNamespace(
            bytes_sent=1000000,
            bytes_recv=2000000,
        ),
        SimpleNamespace(
            bytes_sent=1500000,
            bytes_recv=4000000,
        ),
    ]

    mock_monotonic.side_effect = [10.0, 11.0]

    result = calculate_network_throughput(
        interval=1.0
    )

    assert result["available"] is True

    assert result["upload_mbps"] == pytest.approx(4.0)

    assert result["download_mbps"] == pytest.approx(16.0)

    mock_sleep.assert_called_once_with(1.0)


@patch("agents.network_monitor.time.sleep")
@patch("agents.network_monitor.time.monotonic")
@patch("agents.network_monitor.psutil.net_io_counters")
def test_zero_network_traffic(
    mock_counters,
    mock_monotonic,
    mock_sleep,
):

    counters = SimpleNamespace(
        bytes_sent=1000,
        bytes_recv=2000,
    )

    mock_counters.side_effect = [
        counters,
        counters,
    ]

    mock_monotonic.side_effect = [10.0, 11.0]

    result = calculate_network_throughput(
        interval=1.0
    )

    assert result["available"] is True

    assert result["upload_mbps"] == 0

    assert result["download_mbps"] == 0


@patch("agents.network_monitor.time.sleep")
@patch("agents.network_monitor.psutil.net_io_counters")
def test_network_counters_unavailable(
    mock_counters,
    mock_sleep,
):

    mock_counters.return_value = None

    result = calculate_network_throughput(
        interval=1.0
    )

    assert result["available"] is False


@patch("agents.network_monitor.time.sleep")
@patch("agents.network_monitor.time.monotonic")
@patch("agents.network_monitor.psutil.net_io_counters")
def test_network_counter_reset(
    mock_counters,
    mock_monotonic,
    mock_sleep,
):

    mock_counters.side_effect = [
        SimpleNamespace(
            bytes_sent=5000,
            bytes_recv=10000,
        ),
        SimpleNamespace(
            bytes_sent=100,
            bytes_recv=200,
        ),
    ]

    mock_monotonic.side_effect = [10.0, 11.0]

    result = calculate_network_throughput(
        interval=1.0
    )

    assert result["available"] is False

from agents.network_monitor import collect_network_health


@patch("agents.network_monitor.calculate_network_throughput")
@patch("agents.network_monitor.check_dns")
@patch("agents.network_monitor.check_tcp_port")
def test_network_health_aggregation(
    mock_tcp,
    mock_dns,
    mock_throughput,
):

    mock_tcp.return_value = {
        "reachable": True,
    }

    mock_dns.return_value = {
        "resolved": True,
    }

    mock_throughput.return_value = {
        "available": True,
        "upload_mbps": 4.0,
        "download_mbps": 16.0,
    }

    result = collect_network_health()

    assert len(result["tcp_checks"]) == 2

    assert len(result["dns_checks"]) == 2

    assert result["throughput"]["available"] is True

    assert mock_tcp.call_count == 2

    assert mock_dns.call_count == 2

    mock_throughput.assert_called_once()
