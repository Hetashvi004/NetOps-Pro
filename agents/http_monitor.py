
import json
import time

from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

DEFAULT_HTTP_ENDPOINTS = (
    "http://127.0.0.1:8080",
    "https://www.google.com",
    "https://github.com",
)

def check_http(
    url: str,
    timeout: float = 5.0,
) -> dict:
    """Check HTTP availability and response latency."""

    start_time = time.perf_counter()

    try:
        request = Request(
            url,
            headers={
                "User-Agent": "NetOps-Pro/1.0"
            },
            method="GET",
        )

        with urlopen(
            request,
            timeout=timeout,
        ) as response:

            status = response.status

            return {
                "url": url,
                "final_url": response.geturl(),
                "status_code": status,
                "healthy": 200 <= status < 300,
                "latency_ms": round(
                    (time.perf_counter() - start_time)
                    * 1000,
                    2,
                ),
                "error": None,
            }

    except HTTPError as error:
        status = error.code
        message = str(error)
        error.close()

        return {
            "url": url,
            "status_code": status,
            "healthy": False,
            "latency_ms": round(
                (time.perf_counter() - start_time)
                * 1000,
                2,
            ),
            "error": message,
        }

    except (URLError, OSError) as error:
        return {
            "url": url,
            "status_code": None,
            "healthy": False,
            "latency_ms": None,
            "error": str(error),
        }


def collect_http_metrics(
    endpoints=None,
    timeout: float = 5.0,
) -> dict:
    """Check configured HTTP endpoints."""

    if endpoints is None:

        endpoints = DEFAULT_HTTP_ENDPOINTS

    results = [
        check_http(
            url,
            timeout=timeout,
        )
        for url in endpoints
    ]

    healthy_count = sum(
        item["healthy"] for item in results
    )

    return {
        "total_endpoints": len(results),

        "healthy_endpoints": healthy_count,

        "unhealthy_endpoints": (
            len(results) - healthy_count
        ),

        "endpoints": results,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            collect_http_metrics(),
            indent=4,
        )
    )
