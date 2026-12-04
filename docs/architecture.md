
# NetOps-Pro Architecture

## 1. Architecture Overview

NetOps-Pro currently implements a modular single-host
infrastructure monitoring architecture.

Independent collectors gather system, service, network
and application metrics. The monitoring agent coordinates
collection, aggregates results and persists monitoring
snapshots.

## 2. Architecture Diagram

```mermaid
flowchart TD
    A[CLI Arguments] --> B[Monitoring Agent]

    B --> C[Collection Scheduler]

    C --> D[ThreadPoolExecutor]

    D --> R[Per-Collector Retry Wrapper]

    R --> E[System Metrics Collector]
    R --> F[Service Monitor]
    R --> G[Network Monitor]
    R --> H[HTTP Monitor]

    E --> I[Result Aggregation]
    F --> I
    G --> I
    H --> I

    I --> J[Collector Status]
    I --> K[Monitoring Snapshot]

    K --> L[JSONL Storage]
    K --> M[Application Logs]

    N[Automated Testing] -.-> B
    N -.-> D
    N -.-> R
```

## 3. Component Responsibilities

### Monitoring Agent

File: agents/monitoring_agent.py

Responsibilities:

- Parse command-line arguments.
- Schedule monitoring cycles.
- Coordinate metric collection.
- Persist monitoring snapshots.
- Handle SIGINT and SIGTERM.
- Report collection failures.
- Support graceful shutdown.

### System Metrics Collector

File: agents/metrics_collector.py

Responsibilities:

- CPU metrics
- Memory and swap metrics
- Disk metrics
- Network counters
- System uptime
- System load averages

### Service Monitor

File: agents/service_monitor.py

Responsibilities:

- Query systemd service states.
- Identify active and inactive services.
- Report service health.
- Handle subprocess failures.

### Network Monitor

File: agents/network_monitor.py

Responsibilities:

- TCP port connectivity checks.
- DNS resolution.
- Network throughput calculation.
- Network error reporting.

### HTTP Monitor

File: agents/http_monitor.py

Responsibilities:

- HTTP endpoint availability.
- Response status validation.
- Response latency measurement.
- Application health reporting.

### Concurrent Collector

File: agents/concurrent_collector.py

Responsibilities:

- Schedule independent collectors.
- Execute collectors using ThreadPoolExecutor.
- Capture collector exceptions.
- Preserve successful collector results.
- Measure collection duration.
- Report partial failures.

### Retry Utilities

File: agents/retry_utils.py

Responsibilities:

- Retry selected transient exceptions.
- Limit retry attempts.
- Apply exponential backoff.
- Apply randomized jitter.
- Report retry exhaustion.

## 4. Data Flow

1. The monitoring agent starts a collection cycle.
2. Four independent collectors are submitted to a thread pool.
3. Each collector executes through its reliability wrapper.
4. Selected transient exceptions may trigger retries.
5. Collector results and failures are aggregated.
6. The monitoring agent builds a structured snapshot.
7. The snapshot is appended to a JSONL file.
8. The agent waits for the next collection interval.

## 5. Design Decisions

| Decision | Reason |
|---|---|
| Python | Modularity, automation and extensibility |
| ThreadPoolExecutor | Overlap independent I/O-bound operations |
| JSONL | Append-only historical metric storage |
| Failure isolation | Preserve available monitoring data |
| Exponential backoff | Reduce repeated dependency pressure |
| Randomized jitter | Avoid synchronized retry attempts |
| Pytest | Automated regression testing |

## 6. Failure Handling

The platform distinguishes between:

### Target Failure

A monitored service or endpoint becomes unavailable.

The collector can still execute successfully and report
the unhealthy target.

### Collector Failure

The collector itself encounters an exception and cannot
complete its monitoring operation.

Other successful collector results are preserved.

## 7. Current Limitations

- Single-host monitoring.
- Primarily static monitoring targets.
- Local file-based storage.
- No centralized metrics ingestion.
- No strict end-to-end collector deadlines.
- No distributed coordination.
- No centralized alerting.

## 8. Future Architecture

```mermaid
flowchart LR
    A[Server 1 Agent] --> D[Prometheus]
    B[Server 2 Agent] --> D
    C[Server N Agent] --> D

    D --> E[Grafana]
    D --> F[Alertmanager]

    F --> G[Notification Channels]
```

The future architecture is a planned design and is not
part of the current implementation.
