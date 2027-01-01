"""Centralized logging configuration for NetOps-Pro."""

import json
import logging

from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from agents.log_redaction import RedactingFormatter
from agents.secrets_manager import SecretsManager


LOGGER_NAMES = (
    "netops-agent",
    "netops-collector",
    "netops-retry",
)


class JSONFormatter(logging.Formatter):
    """Convert log records into structured JSON."""

    def format(self, record):

        log_entry = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "thread": record.threadName,
        }

        if record.exc_text:

            log_entry["exception"] = record.exc_text

        elif record.exc_info:

            log_entry["exception"] = self.formatException(
                record.exc_info
            )

        if record.stack_info:

            log_entry["stack"] = record.stack_info

        return json.dumps(
            log_entry,
            ensure_ascii=False,
        )


def configure_logging(config=None, secrets_manager=None):
    """Configure logging for all NetOps-Pro components."""

    if config is None:
        config = {
            "level": "INFO",
            "format": "text",
            "console": True,
            "file": {
                "enabled": False,
            },
        }

    level = getattr(logging, config["level"])

    if config["format"] == "json":
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        )

    if secrets_manager is None:

        secrets_manager = SecretsManager({})

    formatter = RedactingFormatter(
        formatter,
        secrets_manager,
    )

    handlers = []

    try:
        if config["console"]:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            console_handler.setLevel(level)

            handlers.append(console_handler)

        file_config = config["file"]

        if file_config["enabled"]:
            log_path = Path(file_config["path"])

            log_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            file_handler = RotatingFileHandler(
                filename=log_path,
                maxBytes=file_config["max_bytes"],
                backupCount=file_config["backup_count"],
                encoding="utf-8",
            )

            file_handler.setFormatter(formatter)
            file_handler.setLevel(level)

            handlers.append(file_handler)

    except Exception:
        for handler in handlers:
            handler.close()
        raise

    # Remove previously configured NetOps-Pro handlers.
    old_handlers = set()

    for name in LOGGER_NAMES:
        logger = logging.getLogger(name)

        for handler in logger.handlers[:]:
            if getattr(handler, "_netops_owned", False):
                logger.removeHandler(handler)
                old_handlers.add(handler)

    for handler in old_handlers:
        handler.close()

    # Share handlers across all NetOps-Pro loggers.
    for handler in handlers:
        handler._netops_owned = True

    for name in LOGGER_NAMES:
        logger = logging.getLogger(name)

        logger.setLevel(level)
        logger.propagate = False

        for handler in handlers:
            logger.addHandler(handler)
