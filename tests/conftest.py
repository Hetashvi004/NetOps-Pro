
import pytest

from agents.metrics_collector import collect_all_metrics


@pytest.fixture(scope="module")
def system_snapshot():
    """Provide a reusable system metrics snapshot."""

    return collect_all_metrics()

import logging
import pytest

from agents.logging_config import LOGGER_NAMES


@pytest.fixture(autouse=True)
def isolate_netops_logging():
    """Restore NetOps-Pro logger state after each test."""

    states = {}

    for name in LOGGER_NAMES:
        logger = logging.getLogger(name)

        states[name] = {
            "level": logger.level,
            "propagate": logger.propagate,
            "handlers": logger.handlers[:],
        }

    yield

    new_handlers = set()

    for name, state in states.items():
        logger = logging.getLogger(name)

        for handler in logger.handlers[:]:
            if handler not in state["handlers"]:
                logger.removeHandler(handler)

                if getattr(handler, "_netops_owned", False):
                    new_handlers.add(handler)

        for handler in state["handlers"]:
            if handler not in logger.handlers:
                logger.addHandler(handler)

        logger.setLevel(state["level"])
        logger.propagate = state["propagate"]

    for handler in new_handlers:
        handler.close()
