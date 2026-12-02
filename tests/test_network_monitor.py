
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
