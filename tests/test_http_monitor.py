
from unittest.mock import patch

from urllib.error import HTTPError, URLError

from agents.http_monitor import check_http


@patch("agents.http_monitor.urlopen")
def test_http_success(mock_urlopen):

    response = mock_urlopen.return_value.__enter__.return_value

    response.status = 200
    response.getcode.return_value = 200
    response.geturl.return_value = "https://example.com"
    response.url = "https://example.com"

    result = check_http("https://example.com")

    assert result["healthy"] is True
    assert result["status_code"] == 200
    assert result["latency_ms"] >= 0


@patch("agents.http_monitor.urlopen")
def test_http_server_error(mock_urlopen):

    mock_urlopen.side_effect = HTTPError(
        url="https://example.com",
        code=503,
        msg="Service Unavailable",
        hdrs=None,
        fp=None,
    )

    result = check_http("https://example.com")

    assert result["healthy"] is False
    assert result["status_code"] == 503


@patch("agents.http_monitor.urlopen")
def test_http_not_found(mock_urlopen):

    mock_urlopen.side_effect = HTTPError(
        url="https://example.com",
        code=404,
        msg="Not Found",
        hdrs=None,
        fp=None,
    )

    result = check_http("https://example.com")

    assert result["healthy"] is False
    assert result["status_code"] == 404


@patch("agents.http_monitor.urlopen")
def test_http_connection_failure(mock_urlopen):

    mock_urlopen.side_effect = URLError(
        "Connection refused"
    )

    result = check_http("http://127.0.0.1:8080")

    assert result["healthy"] is False
    assert result["status_code"] is None
    assert result["error"] is not None


from agents.http_monitor import collect_http_metrics


@patch("agents.http_monitor.check_http")
def test_http_metrics_aggregation(mock_http):

    mock_http.side_effect = [
        {"healthy": True, "status_code": 200},
        {"healthy": False, "status_code": 503},
        {"healthy": True, "status_code": 200},
    ]

    result = collect_http_metrics()

    assert result["total_endpoints"] == 3

    assert result["healthy_endpoints"] == 2

    assert result["unhealthy_endpoints"] == 1

    assert len(result["endpoints"]) == 3
