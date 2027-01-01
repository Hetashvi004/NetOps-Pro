import pytest

from agents.config_validator import ConfigError
from agents.secrets_manager import SecretsManager


def test_secret_loading():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token",
    })

    assert manager.get("NETOPS_API_TOKEN") == "demo-token"


def test_optional_secret_missing():
    manager = SecretsManager({})

    assert manager.get("NETOPS_API_TOKEN") is None


def test_required_secret_missing():
    manager = SecretsManager({})

    with pytest.raises(ConfigError):
        manager.get("NETOPS_API_TOKEN", required=True)


def test_unsupported_secret():
    manager = SecretsManager({})

    with pytest.raises(ConfigError):
        manager.get("UNKNOWN_SECRET")


@pytest.mark.parametrize(
    "value",
    ["", "   ", 123, True],
)
def test_invalid_secret(value):
    with pytest.raises(ConfigError):
        SecretsManager({
            "NETOPS_API_TOKEN": value,
        })


def test_configured_names():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token",
        "NETOPS_SMTP_PASSWORD": "demo-password",
    })

    assert manager.configured_names() == [
        "NETOPS_API_TOKEN",
        "NETOPS_SMTP_PASSWORD",
    ]


def test_secret_redaction():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token",
    })

    assert manager.redact(
        "Token: demo-token"
    ) == "Token: [REDACTED]"


def test_overlapping_secrets():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token",
        "NETOPS_SMTP_PASSWORD": "demo-token-long",
    })

    assert manager.redact(
        "demo-token-long"
    ) == "[REDACTED]"


def test_special_character_secret():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo.p@ss+$[123]*",
    })

    result = manager.redact(
        "Credential: demo.p@ss+$[123]*"
    )

    assert result == "Credential: [REDACTED]"


def test_repeated_secret():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token",
    })

    assert manager.redact(
        "demo-token demo-token"
    ) == "[REDACTED] [REDACTED]"


def test_normal_message_unchanged():
    manager = SecretsManager({})

    assert manager.redact(
        "Monitoring agent started"
    ) == "Monitoring agent started"


def test_safe_representation():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "private-token",
    })

    assert "private-token" not in repr(manager)
    assert "NETOPS_API_TOKEN" in repr(manager)


def test_is_configured():
    manager = SecretsManager({
        "NETOPS_API_TOKEN": "demo-token",
    })

    assert manager.is_configured("NETOPS_API_TOKEN")
    assert not manager.is_configured("NETOPS_WEBHOOK_TOKEN")
