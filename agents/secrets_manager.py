"""Runtime secrets management for NetOps-Pro."""

import os
import re

from agents.config_validator import ConfigError


SUPPORTED_SECRETS = (
    "NETOPS_API_TOKEN",
    "NETOPS_SMTP_PASSWORD",
    "NETOPS_WEBHOOK_TOKEN",
)

REDACTED = "[REDACTED]"


class SecretsManager:
    """Load and protect application secrets."""

    def __init__(self, environ=None):

        if environ is None:

            environ = os.environ

        self._secrets = {}

        for name in SUPPORTED_SECRETS:

            value = environ.get(name)

            if value is None:

                continue

            if not isinstance(value, str) or not value.strip():

                raise ConfigError(
                    f"Invalid secret configuration: {name}"
                )

            self._secrets[name] = value

    def get(self, name, required=False):
        """Retrieve a configured secret."""

        if name not in SUPPORTED_SECRETS:

            raise ConfigError("Unsupported secret name")

        value = self._secrets.get(name)

        if required and value is None:

            raise ConfigError(
                f"Required secret is missing: {name}"
            )

        return value

    def is_configured(self, name):
        """Check whether a secret is available."""

        return self.get(name) is not None

    def configured_names(self):
        """Return secret names without exposing values."""

        return sorted(self._secrets)

    def redact(self, message):
        """Mask configured secret values in a message."""

        result = str(message)

        values = sorted(
            set(self._secrets.values()),
            key=len,
            reverse=True,
        )

        if not values:
            return result

        pattern = re.compile(
            "|".join(
                re.escape(value)
                for value in values
            )
        )

        return pattern.sub(
            lambda match: REDACTED,
            result,
        )

    def __repr__(self):
        """Return a representation without secret values."""

        return (
            "SecretsManager("
            f"configured={self.configured_names()!r}"
            ")"
        )
