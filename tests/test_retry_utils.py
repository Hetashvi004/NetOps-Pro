
from unittest.mock import patch, call

import pytest

from agents.retry_utils import retry


def test_success_without_retry():

    @retry(max_attempts=3)
    def healthy_service():
        return "success"

    assert healthy_service() == "success"


@patch("agents.retry_utils.time.sleep")
def test_retry_recovers(mock_sleep):

    attempts = 0

    @retry(
        max_attempts=3,
        base_delay=1,
        jitter=False,
    )
    def unstable_service():

        nonlocal attempts

        attempts += 1

        if attempts < 3:
            raise TimeoutError("Temporary failure")

        return "recovered"

    assert unstable_service() == "recovered"
    assert attempts == 3

    assert mock_sleep.call_args_list == [
        call(1),
        call(2),
    ]


@patch("agents.retry_utils.time.sleep")
def test_retry_exhaustion(mock_sleep):

    attempts = 0

    @retry(
        max_attempts=3,
        base_delay=0.5,
        jitter=False,
    )
    def failed_service():

        nonlocal attempts

        attempts += 1

        raise ConnectionError("Service unavailable")

    with pytest.raises(ConnectionError):

        failed_service()

    assert attempts == 3
    assert mock_sleep.call_count == 2


@patch("agents.retry_utils.time.sleep")
def test_non_retryable_exception(mock_sleep):

    attempts = 0

    @retry(max_attempts=3)
    def invalid_service():

        nonlocal attempts

        attempts += 1

        raise ValueError("Invalid configuration")

    with pytest.raises(ValueError):

        invalid_service()

    assert attempts == 1

    mock_sleep.assert_not_called()


@patch("agents.retry_utils.time.sleep")
def test_maximum_backoff(mock_sleep):

    @retry(
        max_attempts=5,
        base_delay=1,
        max_delay=2,
        jitter=False,
    )
    def failed_service():

        raise TimeoutError("Unavailable")

    with pytest.raises(TimeoutError):

        failed_service()

    assert mock_sleep.call_args_list == [
        call(1),
        call(2),
        call(2),
        call(2),
    ]


@patch("agents.retry_utils.time.sleep")
@patch("agents.retry_utils.random.uniform")
def test_retry_jitter(mock_uniform, mock_sleep):

    mock_uniform.return_value = 0.25

    attempts = 0

    @retry(
        max_attempts=2,
        base_delay=1,
        jitter=True,
    )
    def unstable_service():

        nonlocal attempts

        attempts += 1

        if attempts == 1:
            raise TimeoutError("Temporary failure")

        return "recovered"

    assert unstable_service() == "recovered"

    mock_uniform.assert_called_once_with(0, 1)

    mock_sleep.assert_called_once_with(0.25)


def test_invalid_max_attempts():

    with pytest.raises(ValueError):

        retry(max_attempts=0)
