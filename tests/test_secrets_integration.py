import json
import logging

from agents.logging_config import configure_logging
from agents.secrets_manager import SecretsManager


def test_secret_redaction_with_json_file_logging(tmp_path):

    secret = "integration-secret-123"

    manager = SecretsManager({
        "NETOPS_API_TOKEN": secret,
    })

    path = tmp_path / "secure.log"

    config = {
        "level": "INFO",
        "format": "json",
        "console": False,
        "file": {
            "enabled": True,
            "path": path,
            "max_bytes": 5242880,
            "backup_count": 3,
        },
    }

    configure_logging(
        config,
        secrets_manager=manager,
    )

    logger = logging.getLogger("netops-agent")

    logger.info(
        "Authentication token: %s",
        secret,
    )

    logging.shutdown()

    content = path.read_text()

    assert secret not in content

    record = json.loads(content)

    assert record["message"] == (
        "Authentication token: [REDACTED]"
    )


def test_secret_redaction_with_text_logging(tmp_path):

    secret = "text-secret-456"

    manager = SecretsManager({
        "NETOPS_API_TOKEN": secret,
    })

    path = tmp_path / "secure-text.log"

    config = {
        "level": "INFO",
        "format": "text",
        "console": False,
        "file": {
            "enabled": True,
            "path": path,
            "max_bytes": 5242880,
            "backup_count": 3,
        },
    }

    configure_logging(
        config,
        secrets_manager=manager,
    )

    logger = logging.getLogger("netops-agent")

    logger.info("Credential: %s", secret)

    logging.shutdown()

    content = path.read_text()

    assert secret not in content
    assert "[REDACTED]" in content
