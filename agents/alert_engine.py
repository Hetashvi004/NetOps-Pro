"""Evaluate infrastructure metrics against alerting thresholds."""

import math
import socket

from datetime import datetime, timezone


NORMAL = "NORMAL"
WARNING = "WARNING"
CRITICAL = "CRITICAL"
UNKNOWN = "UNKNOWN"


def evaluate_threshold(value, warning, critical):
    """Classify a numerical utilization measurement."""

    if type(value) not in (int, float):
        return UNKNOWN

    if not math.isfinite(value):
        return UNKNOWN

    if not 0 <= value <= 100:
        return UNKNOWN

    if value >= critical:
        return CRITICAL

    if value >= warning:
        return WARNING

    return NORMAL


def build_alert(
    hostname,
    timestamp,
    category,
    metric,
    target,
    severity,
    value,
    threshold,
    unit,
    message,
):
    """Build a structured alert observation."""

    return {
        "alert_id": f"{hostname}:{category}:{target}",
        "timestamp": timestamp,
        "hostname": hostname,
        "category": category,
        "metric": metric,
        "target": target,
        "severity": severity,
        "value": value,
        "threshold": threshold,
        "unit": unit,
        "message": message,
    }

def resolve_hostname(snapshot):
    """Resolve host identity even during collector failures."""

    system = snapshot.get("system") or {}

    return system.get("hostname") or socket.gethostname()


def evaluate_resource_metrics(snapshot, thresholds):
    """Evaluate CPU, memory, disk and swap utilization."""

    system = snapshot.get("system") or {}

    hostname = resolve_hostname(snapshot)

    timestamp = snapshot.get("collected_at") or (
        datetime.now(timezone.utc).isoformat()
    )

    observations = []

    for metric in ("cpu", "memory", "disk", "swap"):

        metric_data = snapshot.get(metric) or {}

        value = metric_data.get("usage_percent")

        limits = thresholds[metric]

        severity = evaluate_threshold(
            value,
            limits["warning"],
            limits["critical"],
        )

        threshold = None

        if severity == CRITICAL:
            threshold = limits["critical"]

        elif severity == WARNING:
            threshold = limits["warning"]

        if severity == UNKNOWN:
            value = None
            message = f"{metric} utilization is unavailable"

        else:
            message = f"{metric} utilization is {value}%"

        target = metric

        if metric == "disk":
            mount_path = metric_data.get("mount_path", "/")
            target = f"disk:{mount_path}"

        observations.append(
            build_alert(
                hostname=hostname,
                timestamp=timestamp,
                category="resource",
                metric=metric,
                target=target,
                severity=severity,
                value=value,
                threshold=threshold,
                unit="percent",
                message=message,
            )
        )

    return observations

def evaluate_availability(value):
    """Classify a Boolean availability measurement."""

    if value is True:
        return NORMAL

    if value is False:
        return CRITICAL

    return UNKNOWN

def build_availability_alert(
    hostname,
    timestamp,
    metric,
    target,
    value,
):
    """Build a structured availability observation."""

    severity = evaluate_availability(value)

    if severity == NORMAL:
        message = f"{metric} check passed for {target}"

    elif severity == CRITICAL:
        message = f"{metric} check failed for {target}"

    else:
        value = None
        message = f"{metric} status unavailable for {target}"

    return build_alert(
        hostname=hostname,
        timestamp=timestamp,
        category=metric,
        metric=metric,
        target=target,
        severity=severity,
        value=value,
        threshold=True,
        unit="boolean",
        message=message,
    )

def evaluate_availability_metrics(snapshot):
    """Evaluate service, TCP, DNS and HTTP availability."""

    system = snapshot.get("system") or {}
    hostname = resolve_hostname(snapshot)

    timestamp = snapshot.get("collected_at") or (
        datetime.now(timezone.utc).isoformat()
    )

    observations = []

    service_health = snapshot.get("service_health") or {}
    network_health = snapshot.get("network_health") or {}
    http_health = snapshot.get("http_health") or {}

    # Linux service availability
    for record in service_health.get("services") or []:

        target = record.get("service")

        if not target:
            continue

        observations.append(
            build_availability_alert(
                hostname,
                timestamp,
                "service",
                target,
                record.get("healthy"),
            )
        )

    # TCP connectivity
    for record in network_health.get("tcp_checks") or []:

        host = record.get("host")
        port = record.get("port")

        if not host or port is None:
            continue

        target = f"{host}:{port}"

        observations.append(
            build_availability_alert(
                hostname,
                timestamp,
                "tcp",
                target,
                record.get("reachable"),
            )
        )

    # DNS resolution
    for record in network_health.get("dns_checks") or []:

        target = record.get("hostname")

        if not target:
            continue

        observations.append(
            build_availability_alert(
                hostname,
                timestamp,
                "dns",
                target,
                record.get("resolved"),
            )
        )

    # HTTP endpoint availability
    for record in http_health.get("endpoints") or []:

        target = record.get("url")

        if not target:
            continue

        observations.append(
            build_availability_alert(
                hostname,
                timestamp,
                "http",
                target,
                record.get("healthy"),
            )
        )

    return observations

def evaluate_collector_status(snapshot):
    """Generate observations for monitoring collector health."""

    hostname = resolve_hostname(snapshot)

    timestamp = snapshot.get("collected_at") or (
        datetime.now(timezone.utc).isoformat()
    )

    observations = []

    collector_status = snapshot.get("collector_status") or {}

    for name, status in collector_status.items():

        success = status.get("success")

        severity = evaluate_availability(success)

        if severity == NORMAL:
            message = f"Collector {name} completed successfully"

        elif severity == CRITICAL:
            message = f"Collector {name} failed"

        else:
            message = f"Collector {name} status unavailable"
            success = None

        observations.append(
            build_alert(
                hostname=hostname,
                timestamp=timestamp,
                category="collector",
                metric="collector_health",
                target=name,
                severity=severity,
                value=success,
                threshold=True,
                unit="boolean",
                message=message,
            )
        )

    return observations


def evaluate_snapshot(snapshot, thresholds):
    """Evaluate all infrastructure and collector observations."""

    observations = evaluate_resource_metrics(
        snapshot,
        thresholds,
    )

    observations.extend(
        evaluate_availability_metrics(snapshot)
    )

    observations.extend(
        evaluate_collector_status(snapshot)
    )

    return observations
