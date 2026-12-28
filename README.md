# NetOps-Pro

### Distributed Infrastructure Reliability Platform

![Python](https://img.shields.io/badge/Python-3.14-blue)
![Linux](https://img.shields.io/badge/Platform-Linux-orange)
![Testing](https://img.shields.io/badge/Testing-Pytest-green)
![Version](https://img.shields.io/badge/Version-0.1.0-lightgrey)
![Status](https://img.shields.io/badge/Status-Active%20Development-blue)
![Tests](https://img.shields.io/badge/tests-242%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-96.34%25-brightgreen)

## Overview

NetOps-Pro is an infrastructure monitoring and reliability engineering platform designed to automate system health monitoring, network diagnostics, service availability checks, and application monitoring.

The project applies Site Reliability Engineering (SRE) principles to build a modular, resilient, scalable and testable monitoring platform. The current implementation provides a single-host monitoring agent, forming the foundation for future distributed infrastructure monitoring.

**Current release:** `v0.1.0` (Week 1). **Development:** Week 2 configuration management, targeting `v0.2.0`. The YAML features documented below describe the Day 8 development implementation; regression verification is pending.

## Project Objectives

- Automate infrastructure health monitoring.
- Reduce manual system administration tasks.
- Detect infrastructure and application failures.
- Improve monitoring performance through concurrency.
- Implement fault-tolerant monitoring mechanisms.
- Preserve historical monitoring data.
- Build a foundation for distributed observability.

## Features

### System Monitoring

- CPU utilization
- Memory and swap utilization
- Disk utilization and disk I/O statistics
- System uptime and load averages
- Network interface statistics

### Service Monitoring

- Linux systemd service health
- SSH, Docker, Cron and NetworkManager monitoring

### Network Monitoring

- TCP port connectivity
- DNS resolution
- Network latency
- Upload and download throughput
- Network connectivity diagnostics

### Application Monitoring

- HTTP endpoint availability and response status
- Response latency
- Application failure and recovery detection

### Reliability Engineering

- Concurrent metric collection using ThreadPoolExecutor
- Collector-level failure isolation
- Exponential backoff and randomized retry jitter
- Graceful shutdown and exception handling
- Structured text logging

### Configuration Management (Week 2)

- YAML-based agent configuration
- Configurable collection interval, attempt count and output path
- Configuration schema versioning and default values
- Explicit command-line overrides
- Safe YAML parsing and fail-fast validation
- Project-relative YAML output paths

### Automated Testing

- Unit testing, mocking and fixtures
- Failure simulation and regression testing
- Statement and branch coverage reporting
- Monitoring lifecycle testing
- Configuration validation and precedence tests (Week 2)

## Architecture

```mermaid
flowchart TD
    Y[YAML Configuration] --> L[Configuration Loader]
    CLI[Command-line Arguments] --> L
    DEF[Application Defaults] --> L
    L --> A[Monitoring Agent]
    A --> B[Concurrent Collector]
    B --> R[Retry and Failure Isolation]
    R --> C[System Metrics]
    R --> D[Service Monitoring]
    R --> E[Network Monitoring]
    R --> F[HTTP Monitoring]
    C --> G[Snapshot Aggregation]
    D --> G
    E --> G
    F --> G
    G --> H[JSONL Storage]
    G --> I[Logging]
    J[Automated Tests] -.-> A
    J -.-> B
    J -.-> R
    J -.-> L
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Monitoring and automation |
| Bash | Linux administration |
| Linux | Infrastructure environment |
| psutil | System metrics |
| systemd | Service monitoring |
| Socket Programming | Network diagnostics |
| urllib | HTTP monitoring |
| ThreadPoolExecutor | Concurrent execution |
| YAML / PyYAML | Configuration management and safe parsing |
| argparse | Command-line interface |
| Pytest | Automated testing |
| pytest-cov | Code coverage |
| Git | Version control |
| GitHub | Repository management |

## Project Structure

```text
NetOps-Pro/
├── agents/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── metrics_collector.py
│   ├── service_monitor.py
│   ├── network_monitor.py
│   ├── http_monitor.py
│   ├── concurrent_collector.py
│   ├── retry_utils.py
│   └── monitoring_agent.py
├── benchmarks/
│   ├── __init__.py
│   └── collector_benchmark.py
├── config/
│   └── monitoring.yaml
├── docs/
├── scripts/
├── reports/
├── tests/
│   ├── test_config_loader.py
│   └── ...
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── .gitignore
└── README.md
```

## Installation

### Clone the Repository

```bash
git clone https://github.com/Hetashvi004/NetOps-Pro.git
cd NetOps-Pro
```

For the Week 2 development features, use `git switch feature/config-management` once that branch is available locally or on the remote. The released main branch may not yet include YAML support.

### Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Install Development Dependencies

```bash
python -m pip install -r requirements-dev.txt
```

## Configuration Management

NetOps-Pro supports YAML-based configuration for the continuous monitoring agent in the Week 2 development implementation. The default configuration file is `config/monitoring.yaml`.

```yaml
version: "1.0"

agent:
  interval: 10
  count: null
  output: reports/metrics_history.jsonl
```

### Configuration Parameters

| Parameter | Description | Application fallback |
|---|---|---|
| version | Configuration schema version | `"1.0"` |
| agent.interval | Positive integer collection interval in seconds | `5` |
| agent.count | Positive integer maximum collection attempts; null enables continuous monitoring | `null` |
| agent.output | Non-empty JSON Lines metrics output path | `reports/metrics_history.jsonl` |

### Running with YAML Configuration

```bash
python -m agents.monitoring_agent --config config/monitoring.yaml
```

### Overriding Configuration

```bash
python -m agents.monitoring_agent \
    --interval 5 \
    --count 3 \
    --output reports/custom.jsonl
```

### Configuration Precedence

1. Explicit command-line arguments
2. YAML configuration values
3. Application defaults for omitted settings

For example, a YAML interval of 10 seconds is overridden by `--interval 5`. Relative output paths specified in YAML are resolved from the project root. Explicit command-line output paths retain their normal filesystem behavior.

### Configuration Validation

The loader uses `yaml.safe_load()` and validates the schema version, agent mapping, supported agent keys, positive integer interval and count, and non-empty output path. Invalid or missing configuration files cause the monitoring agent to exit with status 2 before starting collectors. Defaults fill omitted settings in a valid configuration file; they do not replace a missing file.

```bash
python -m agents.monitoring_agent --config /tmp/nonexistent-netops-config.yaml
echo $?
```

Expected exit status: `2`, assuming the file does not exist.

## Usage

### Collect System Metrics

```bash
python -m agents.metrics_collector
```

### Monitor Linux Services

```bash
python -m agents.service_monitor
```

### Monitor Network Health

```bash
python -m agents.network_monitor
```

### Monitor HTTP Endpoints

```bash
python -m agents.http_monitor
```

### Execute Concurrent Collectors

```bash
python -m agents.concurrent_collector
```

### Start Continuous Monitoring

```bash
python -m agents.monitoring_agent --interval 10
```

### Collect Five Monitoring Snapshots

```bash
python -m agents.monitoring_agent \
    --interval 10 \
    --count 5
```

The count limits collection attempts; failed attempts may result in fewer saved snapshots.

### Specify Custom Output

```bash
python -m agents.monitoring_agent \
    --interval 10 \
    --count 5 \
    --output reports/health.jsonl
```

Press Ctrl+C to gracefully stop continuous monitoring. Successful snapshots are appended to the JSONL output file. Keep generated reports containing host-specific information out of version control.

## Performance Benchmark

The monitoring platform uses concurrent execution to reduce the overall time required to collect infrastructure metrics.

| Metric | Result |
|---|---:|
| Sequential average | 2.847 seconds |
| Concurrent average | 1.046 seconds |
| Performance speedup | 2.72x |
| Execution time reduction | 63.26% |
| Time saved per snapshot | 1.801 seconds |

These Week 1 results represent a local single-host benchmark. Performance may vary depending on network conditions and system utilization.

Run the benchmark:

```bash
python -m benchmarks.collector_benchmark
```

## Automated Testing

### Verified Week 1 Baseline

| Metric | Result |
|---|---:|
| Tests passed | 61/61 |
| Statement coverage | 91% |
| Test execution time | 1.17 seconds |

The baseline was verified before the Day 8 changes. New configuration tests and updated coverage are pending verification.

### Run Configuration Tests (Week 2)

```bash
python -m pytest tests/test_config_loader.py -v
```

### Run All Automated Tests

```bash
python -m pytest -v
```

### Generate Statement and Branch Coverage

```bash
python -m pytest \
    --cov=agents \
    --cov-branch \
    --cov-report=term-missing
```

### Generate an HTML Coverage Report

```bash
python -m pytest \
    --cov=agents \
    --cov-branch \
    --cov-report=html
```

## SRE Principles Implemented

- Infrastructure monitoring
- Black-box and white-box monitoring
- Failure isolation and graceful degradation
- Retry policies, exponential backoff and randomized jitter
- Fault injection
- Performance optimization
- Automated regression testing
- Configuration-driven application design and fail-fast validation (Week 2)

## Current Limitations

- Single-host monitoring architecture.
- Collector-specific monitoring targets, worker counts and retry policies are not yet configurable through YAML.
- Local JSONL metric storage.
- No centralized metrics ingestion.
- No strict end-to-end collector deadlines.
- No automated alerting platform.
- Production-scale performance is not yet validated.
- Configuration changes require an agent restart; live reload is not implemented.


## Advanced Configuration Management

NetOps-Pro supports YAML-based configuration management,
allowing monitoring behavior to be customized without
modifying application source code.

### Supported Configuration

| Section | Configurable Parameters |
|---------|-------------------------|
| Agent | Collection interval, count, output path |
| Collectors | Maximum concurrent workers |
| Retry | Attempts, base delay, maximum delay, jitter |
| Services | Linux service targets and timeout |
| Network | TCP targets, DNS targets, TCP timeout, throughput interval |
| HTTP | Endpoint URLs and request timeout |

### Configuration Example

```yaml
version: "1.0"

agent:
  interval: 10
  count: null
  output: reports/metrics_history.jsonl

collectors:
  max_workers: 4

retry:
  max_attempts: 3
  base_delay: 0.5
  max_delay: 3.0
  jitter: true

services:
  timeout: 3
  targets:
    - ssh
    - docker
    - cron
    - NetworkManager

network:
  tcp_timeout: 3.0
  throughput_interval: 1.0

  tcp_targets:
    - host: 127.0.0.1
      port: 22
    - host: 127.0.0.1
      port: 8080

  dns_targets:
    - google.com
    - github.com

http:
  timeout: 5.0
  endpoints:
    - http://127.0.0.1:8080
    - https://www.google.com
    - https://github.com
```

### Configuration Precedence

For agent interval, count and output path:

1. Command-line arguments
2. YAML configuration
3. Application defaults

### Running with Custom Configuration

```bash
python -m agents.monitoring_agent \
    --config config/monitoring.yaml \
    --count 3
```

Override agent settings:

```bash
python -m agents.monitoring_agent \
    --config config/monitoring.yaml \
    --interval 2 \
    --count 5 \
    --output reports/custom_metrics.jsonl
```

### Configuration Validation

The configuration management system provides:

- Recursive merging with application defaults.
- Strict validation of configuration types.
- Detection of unknown configuration settings.
- TCP port range validation.
- HTTP and HTTPS endpoint validation.
- Positive timeout and interval validation.
- Retry policy consistency checks.
- Configuration isolation using deep copies.
- Fail-fast startup for invalid configurations.

Empty target lists can be used to disable individual
service, TCP, DNS and HTTP checks.

### Configurable Retry Mechanism

Collectors support configurable exponential backoff,
maximum retry attempts and optional jitter.

Retries apply to transient exceptions such as
TimeoutError and ConnectionError.

Non-retryable exceptions are propagated immediately.

An unhealthy check returned as a normal result does
not automatically trigger a collector retry.

### Configuration Architecture

```mermaid
flowchart TD
    A[YAML Configuration] --> C[Configuration Loader]
    B[Application Defaults] --> C
    C --> D[Configuration Validator]
    D --> E[Monitoring Agent]
    J[CLI Agent Overrides] --> E
    E --> F[Concurrent Collector]
    F --> G[Configurable Retry Policy]
    G --> H[Monitoring Collectors]
    H --> I[JSONL Metrics Storage]
```

### Automated Testing and Quality Gates

Run the complete test suite:

```bash
python -m pytest -q
```

Run tests with a minimum coverage requirement:

```bash
python -m pytest \
    --cov=agents \
    --cov-report=term-missing \
    --cov-fail-under=90
```

Generate HTML coverage reports:

```bash
python -m pytest \
    --cov=agents \
    --cov-report=html
```

### Day 9 Test Results

| Metric | Result |
|--------|--------|
| Total automated tests | 116 |
| Passed tests | 116 |
| Failed tests | 0 |
| Statement coverage | 95.39% |
| Configuration loader coverage | 100% |
| Configuration validator coverage | 100% |
| Concurrent collector coverage | 94% |
| Monitoring agent coverage | 90% |
| Minimum coverage requirement | 90% |
| Quality gate | Passed |

### Day 9 Accomplishments

- Extended YAML configuration schema.
- Reusable configuration validation utilities.
- Configurable service, network and HTTP monitoring.
- Configurable thread-pool concurrency.
- Runtime retry policy configuration.
- Continuous monitoring agent integration.
- Configuration isolation and backward compatibility.
- 36 additional automated tests.
- Automated coverage quality gate.

## Centralized Structured Logging

NetOps-Pro implements a centralized, configuration-driven
logging architecture for monitoring agents, concurrent
collectors, and retry mechanisms.

### Features

- Structured JSON and human-readable text logging
- Configurable logging severity
- Console and persistent file logging
- Automatic log directory creation
- Size-based log rotation
- Configurable backup retention
- Exception stack trace capture
- UTC timestamps for JSON logs
- Thread identification
- Duplicate handler prevention
- Bootstrap logging for startup failures
- Log and metrics file conflict protection
- Backward compatibility with older configurations

### Logging Architecture

```mermaid
flowchart TD
    A[monitoring.yaml] --> B[Configuration Loader]
    B --> C[Configuration Validator]
    C --> D[Centralized Logging Configuration]

    E[Monitoring Agent] --> F[Named Loggers]
    G[Concurrent Collectors] --> F
    H[Retry Mechanism] --> F

    D --> F
    F --> I[Text or JSON Formatter]
    I --> J[Console Handler]
    I --> K[Rotating File Handler]
    K --> L[Persistent Log Files]
```

### Logging Configuration

Logging settings are defined in config/monitoring.yaml.

```yaml
logging:
  level: INFO
  format: json
  console: true
  file:
    enabled: true
    path: logs/netops-agent.log
    max_bytes: 5242880
    backup_count: 3
```

### Supported Logging Levels

| Level | Purpose |
|-------|---------|
| DEBUG | Detailed diagnostic information |
| INFO | Normal operational events |
| WARNING | Potential operational problems |
| ERROR | Failed operations |
| CRITICAL | Severe application failures |

### Structured Log Format

Each JSON log record contains:

- timestamp
- level
- logger
- message
- module
- function
- line
- thread
- exception (when available)

Example:

```json
{
  "timestamp": "2026-12-23T10:07:52.302958+00:00",
  "level": "INFO",
  "logger": "netops-agent",
  "message": "Failed snapshots: 0",
  "module": "monitoring_agent",
  "function": "run_agent",
  "line": 314,
  "thread": "MainThread"
}
```

### Running the Monitoring Agent

```bash
python -m agents.monitoring_agent \
  --interval 3 \
  --count 3 \
  --output reports/day10_metrics.jsonl
```

### Viewing Logs

View recent log records:

```bash
tail -n 10 logs/netops-agent.log
```

Monitor logs continuously:

```bash
tail -F logs/netops-agent.log
```

Format the latest JSON log:

```bash
tail -n 1 logs/netops-agent.log | python -m json.tool
```

### Log Rotation and Retention

The default configuration rotates log files at
approximately 5 MiB and retains three backup files.

```text
logs/
├── netops-agent.log
├── netops-agent.log.1
├── netops-agent.log.2
└── netops-agent.log.3
```

The nominal retained storage is approximately 20 MiB.
Individual oversized records may exceed the rotation
threshold.

Log rotation currently supports single-process operation.

### Startup Failure Handling

The monitoring agent terminates with exit code 2
when:

- Logging configuration is invalid.
- Metrics output conflicts with the active log file.
- Metrics output conflicts with configured backup files.
- The logging destination cannot be initialized.

Bootstrap logging reports startup failures before
the final logging configuration is applied.

### Automated Testing

The logging implementation includes:

| Test Category | Tests |
|---------------|------:|
| Logging unit tests | 15 |
| Configuration validation tests | 15 |
| Startup integration tests | 8 |
| Total new tests | 38 |

Run the complete test suite:

```bash
python -m pytest \
  --cov=agents \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=90
```

### Current Quality Metrics

| Metric | Result |
|--------|--------|
| Total automated tests | 154 |
| Passed tests | 154 |
| Failed tests | 0 |
| Overall statement coverage | 96.13% |
| Logging module coverage | 100% |
| Configuration loader coverage | 100% |
| Configuration validator coverage | 100% |
| Monitoring agent coverage | 91% |
| Minimum coverage requirement | 90% |
| Test execution time | 1.73 seconds |


## Infrastructure Alerting and Incident Lifecycle

NetOps-Pro provides configurable infrastructure
alerting with automatic incident lifecycle management,
persistent alert history, and duplicate suppression.

### Alerting Features

- Configurable warning and critical thresholds
- CPU, memory, disk, and swap utilization alerts
- System service availability monitoring
- TCP connectivity alerts
- DNS resolution alerts
- HTTP endpoint availability alerts
- Monitoring collector health alerts
- Stable hostname-based alert identification
- Automatic alert escalation and de-escalation
- Automatic recovery detection
- Duplicate alert suppression
- Persistent JSONL alert history
- Structured severity-based alert logging
- Alert state protection during storage failures
- Metrics, alerts, and log output isolation
- Backward-compatible YAML configuration

### Alerting Architecture

```mermaid
flowchart TD
    A[Monitoring Agent] --> B[Concurrent Collectors]
    B --> C[Metrics Snapshot]
    C --> D[Metrics Storage]
    C --> E[Alert Engine]
    F[YAML Thresholds] --> E
    E --> G[Alert Manager]
    G --> H[Prepare State Transitions]
    H --> I[JSONL Alert Storage]
    I -->|Success| J[Commit Alert State]
    I -->|Failure| K[Preserve Previous State]
    J --> L[Structured Logging]
    K --> M[Log Processing Error]
    L --> N[Continue Monitoring]
    M --> N
```

### Alert Severity Levels

| Severity | Description |
|----------|-------------|
| NORMAL | Infrastructure is operating within limits |
| WARNING | Warning threshold has been reached |
| CRITICAL | Critical threshold or availability failure |
| UNKNOWN | Reliable metric data is unavailable |

UNKNOWN observations do not automatically resolve
existing active alerts.

### Alert Lifecycle Events

| Event | Description |
|-------|-------------|
| FIRING | A new warning or critical condition |
| ESCALATED | Warning becomes critical |
| DEESCALATED | Critical becomes warning |
| RESOLVED | Infrastructure returns to normal |

Repeated observations with the same severity do not
generate duplicate lifecycle events.

### Alerting Configuration

Alerting is configured in `config/monitoring.yaml`.

```yaml
alerting:
  enabled: true
  output: reports/alerts.jsonl

  thresholds:
    cpu:
      warning: 70
      critical: 90

    memory:
      warning: 75
      critical: 90

    disk:
      warning: 80
      critical: 95

    swap:
      warning: 70
      critical: 90
```

Thresholds must be numeric values between 0 and 100.
Warning thresholds must be lower than critical
thresholds.

Legacy configurations without an alerting section
remain supported, with alerting disabled by default.

### Running the Monitoring Agent

```bash
python -m agents.monitoring_agent \
  --config config/monitoring.yaml \
  --interval 5 \
  --count 5 \
  --output reports/metrics_history.jsonl
```

### Viewing Alert History

```bash
cat reports/alerts.jsonl
```

Monitor new alert events continuously:

```bash
tail -F reports/alerts.jsonl
```

Display the latest event in readable JSON:

```bash
tail -n 1 reports/alerts.jsonl | python -m json.tool
```

### Example Alert Event

```json
{
  "alert_id": "test-server:resource:cpu",
  "timestamp": "2026-12-28T12:00:00+00:00",
  "hostname": "test-server",
  "category": "resource",
  "metric": "cpu",
  "target": "cpu",
  "severity": "CRITICAL",
  "value": 95,
  "threshold": 90,
  "unit": "percent",
  "message": "cpu utilization is 95%",
  "event_type": "FIRING",
  "previous_severity": "NORMAL"
}
```

### Alert Storage Reliability

Alert state transitions are prepared before events
are written to persistent storage.

The updated alert state is committed only after
the event sink completes successfully.

If alert storage fails:

- The previous active alert state is preserved.
- The failure is recorded in structured logs.
- Successful metrics collection remains unaffected.
- A continuing unhealthy condition can generate
  the alert again during a subsequent cycle.

### Live Verification Results

Initial monitoring experiment:

| Metric | Result |
|--------|--------|
| Monitoring snapshots | 5/5 successful |
| Collector executions | 20/20 successful |
| Warning alerts | 2 |
| Critical alerts | 2 |
| Duplicate firing events | 0 |

Under unchanged alert conditions, duplicate
suppression reduced potential repetitive alert
events from 20 to 4, an 80% reduction.

Recovery experiment:

| Metric | Result |
|--------|--------|
| Monitoring snapshots | 13/13 successful |
| Collector executions | 52/52 successful |
| Connectivity firing events | 4 |
| Connectivity recovery events | 2 |
| Failed snapshots | 0 |

Both TCP and HTTP targets successfully demonstrated:

FIRING -> RESOLVED -> FIRING

### Automated Testing

| Test Module | Tests |
|-------------|-------|
| Alert engine | 33 |
| Alert manager | 15 |
| Alert storage | 11 |
| Alert configuration validation | 17 |
| Alert integration | 12 |
| Total new alerting tests | 88 |

### Test Coverage

| Module | Statement Coverage |
|--------|--------------------|
| Alert engine | 95% |
| Alert manager | 100% |
| Alert storage | 100% |
| Configuration loader | 100% |
| Configuration validator | 100% |
| Monitoring agent | 92% |
| Overall project | 96.34% |

Total automated tests: 242

Passed tests: 242

Failed tests: 0

Coverage quality gate: 90%

Run the complete test suite:

```bash
python -m pytest
```

Run coverage analysis:

```bash
python -m pytest \
  --cov=agents \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=90
```

### Current Limitations

- Active alert state is maintained in memory.
- Active state is not restored after agent restarts.
- JSONL storage is not transactional.
- Partial disk writes may produce incomplete or
  duplicate records.
- Alert thresholds do not yet support hysteresis
  or sustained-duration evaluation.
- Alert notifications are not yet integrated with
  external messaging platforms.
- Alert history does not yet have automatic rotation.

### Future Improvements

- Persistent alert state recovery
- Alert notification integrations
- Alert grouping and correlation
- Alert hysteresis and cooldown policies
- Centralized alert management
- Prometheus and Grafana integration
- Incident management and automated remediation

### Future Logging Enhancements

- Centralized log aggregation using Loki or Elasticsearch
- Distributed agent identification
- Correlation IDs for monitoring cycles
- Sensitive information redaction
- Multi-process-safe logging
- Integration with observability dashboards

## Development Roadmap

### Week 1 — v0.1.0

- [x] Native Python system metrics
- [x] Service monitoring
- [x] Network monitoring
- [x] HTTP monitoring
- [x] Continuous monitoring
- [x] Concurrent metric collection
- [x] Retry policies
- [x] Failure isolation
- [x] Automated testing
- [x] Performance benchmarking

### Week 2 — Target v0.2.0

- [ ] YAML agent configuration and CLI overrides (Day 8; verification pending)
- [ ] Configuration validation and configurable monitoring targets
- [ ] Enhanced structured logging
- [ ] Threshold-based alerting
- [ ] Environment variables and secrets management
- [ ] Integration and failure testing
- [ ] Documentation and release

### Future Development

- [ ] Multi-server monitoring
- [ ] Distributed metrics collection
- [ ] Prometheus integration
- [ ] Grafana dashboards
- [ ] Alertmanager integration
- [ ] SLI and SLO tracking
- [ ] Error budget management
- [ ] Docker deployment
- [ ] Terraform and Ansible automation
- [ ] Kubernetes deployment
- [ ] CI/CD automation
- [ ] Incident response automation
- [ ] Capacity planning

## Documentation

- [Architecture](docs/architecture.md)
- [Performance Benchmark](docs/performance.md)
- [Week 1 Development Summary](docs/week1-summary.md)

## Author

Hetashvi Bhagat

Cloud Infrastructure | DevOps | Site Reliability Engineering

GitHub: https://github.com/Hetashvi004
