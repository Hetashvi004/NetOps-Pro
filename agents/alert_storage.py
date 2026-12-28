"""Persistent JSON Lines storage for alert events."""

import json

from pathlib import Path


def save_alert_events(events, output_path):
    """Append alert events to the configured history file."""

    if not events:
        return

    output_path = Path(output_path)

    payload = "".join(
        json.dumps(
            event,
            ensure_ascii=False,
            allow_nan=False,
        ) + "\n"
        for event in events
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "a",
        encoding="utf-8",
    ) as file:

        file.write(payload)
