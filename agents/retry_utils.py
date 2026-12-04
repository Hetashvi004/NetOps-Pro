
import logging
import random
import time

from functools import wraps


logger = logging.getLogger("netops-retry")


def retry(
    max_attempts=3,
    base_delay=0.5,
    max_delay=5.0,
    jitter=True,
    exceptions=(TimeoutError, ConnectionError),
):
    """Retry selected transient exceptions."""

    if max_attempts < 1:
        raise ValueError(
            "max_attempts must be at least 1"
        )

    if base_delay < 0 or max_delay < 0:
        raise ValueError(
            "Retry delays cannot be negative"
        )

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            for attempt in range(
                1, max_attempts + 1
            ):

                try:
                    return function(
                        *args, **kwargs
                    )

                except exceptions as error:

                    if attempt == max_attempts:

                        logger.error(
                            "%s failed after %s attempts",
                            function.__name__,
                            attempt,
                        )

                        raise

                    delay = min(
                        max_delay,
                        base_delay * (
                            2 ** (attempt - 1)
                        ),
                    )

                    if jitter:
                        delay = random.uniform(
                            0, delay
                        )

                    logger.warning(
                        "%s failed on attempt %s: %s. "
                        "Retrying in %.2f seconds",
                        function.__name__,
                        attempt,
                        error,
                        delay,
                    )

                    time.sleep(delay)

        return wrapper

    return decorator
