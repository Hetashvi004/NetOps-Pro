
import subprocess

from unittest.mock import patch

from agents.service_monitor import check_service


@patch("agents.service_monitor.subprocess.run")
def test_running_service(mock_run):

    mock_run.return_value = subprocess.CompletedProcess(
        args=["systemctl"],
        returncode=0,
        stdout=(
            "LoadState=loaded\n"
            "ActiveState=active\n"
            "SubState=running\n"
        ),
        stderr="",
    )

    result = check_service("ssh")

    assert result["service"] == "ssh"
    assert result["healthy"] is True
    assert result["active_state"] == "active"

    mock_run.assert_called_once()


@patch("agents.service_monitor.subprocess.run")
def test_inactive_service(mock_run):

    mock_run.return_value = subprocess.CompletedProcess(
        args=["systemctl"],
        returncode=0,
        stdout=(
            "LoadState=loaded\n"
            "ActiveState=inactive\n"
            "SubState=dead\n"
        ),
        stderr="",
    )

    result = check_service("ssh")

    assert result["healthy"] is False
    assert result["active_state"] == "inactive"


@patch("agents.service_monitor.subprocess.run")
def test_service_not_found(mock_run):

    mock_run.return_value = subprocess.CompletedProcess(
        args=["systemctl"],
        returncode=1,
        stdout=(
            "LoadState=not-found\n"
            "ActiveState=inactive\n"
            "SubState=dead\n"
        ),
        stderr="Service not found",
    )

    result = check_service("unknown-service")

    assert result["healthy"] is False


@patch("agents.service_monitor.subprocess.run")
def test_service_timeout(mock_run):

    mock_run.side_effect = subprocess.TimeoutExpired(
        cmd=["systemctl"],
        timeout=3,
    )

    result = check_service("ssh")

    assert result["healthy"] is False
    assert result["error"] is not None
