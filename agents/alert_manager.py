"""Manage infrastructure alert lifecycle and deduplication."""

from agents.alert_engine import (
    NORMAL,
    WARNING,
    CRITICAL,
    UNKNOWN,
)


class AlertManager:
    """Track active alerts across monitoring cycles."""

    def __init__(self):
        """Initialize in-memory alert state."""

        self.active_alerts = {}

    def process_observations(
        self,
        observations,
        event_sink=None,
    ):
        """Generate and optionally persist alert transitions."""

        events = []

        next_state = self.active_alerts.copy()

        for observation in observations:

            alert_id = observation["alert_id"]
            severity = observation["severity"]

            previous = next_state.get(alert_id)

            previous_severity = (
                previous["severity"]
                if previous is not None
                else NORMAL
            )

            event_type = None

            if severity == UNKNOWN:
                continue

            if severity == NORMAL:

                if previous is not None:
                    event_type = "RESOLVED"
                    del next_state[alert_id]

            elif severity in (WARNING, CRITICAL):

                if previous is None:
                    event_type = "FIRING"

                elif previous_severity == severity:
                    event_type = None

                elif severity == CRITICAL:
                    event_type = "ESCALATED"

                else:
                    event_type = "DEESCALATED"

                next_state[alert_id] = (
                    observation.copy()
                )

            if event_type is not None:

                event = observation.copy()

                event["event_type"] = event_type

                event["previous_severity"] = (
                    previous_severity
                )

                events.append(event)

        # Persist events before committing alert state.
        if events and event_sink is not None:
            event_sink(events)

        self.active_alerts = next_state

        return events


    def get_active_alerts(self):
        """Return currently active alert observations."""

        return [
            alert.copy()
            for alert in self.active_alerts.values()
        ]
