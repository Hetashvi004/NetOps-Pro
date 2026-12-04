
# NetOps-Pro

### Distributed Infrastructure Reliability Platform

![Python](https://img.shields.io/badge/Python-3.14-blue)
![Linux](https://img.shields.io/badge/Platform-Linux-orange)
![Testing](https://img.shields.io/badge/Testing-Pytest-green)
![Version](https://img.shields.io/badge/Version-0.1.0-lightgrey)
![Status](https://img.shields.io/badge/Status-Active%20Development-blue)

## Overview

NetOps-Pro is an infrastructure monitoring and reliability
engineering platform designed to automate system health
monitoring, network diagnostics, service availability checks,
and application monitoring.

The project applies Site Reliability Engineering (SRE)
principles to build a modular, resilient, scalable and
testable monitoring platform.

The current implementation provides a single-host monitoring
agent, forming the foundation for future distributed
infrastructure monitoring.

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
- Disk utilization
- Disk I/O statistics
- System uptime
- System load averages
- Network interface statistics

### Service Monitoring

- Linux systemd service health
- SSH service monitoring
- Docker service monitoring
- Cron service monitoring
- NetworkManager monitoring

### Network Monitoring

- TCP port connectivity
- DNS resolution
- Network latency
- Upload and download throughput
- Network connectivity diagnostics

### Application Monitoring

- HTTP endpoint availability
- HTTP response status
- Response latency
- Application failure detection
- Application recovery detection

### Reliability Engineering

- Concurrent metric collection
- ThreadPoolExecutor
- Collector-level failure isolation
- Exponential backoff
- Randomized retry jitter
- Graceful shutdown
- Exception handling
- Structured logging

### Automated Testing

- Unit testing
- Mocking and fixtures
- Failure simulation
- Regression testing
- Statement and branch coverage
- Monitoring lifecycle testing

## Architecture

```mermaid
flowchart TD
    A[Monitoring Agent] --> B[Concurrent Collector]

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
| Pytest | Automated testing |
| pytest-cov | Code coverage |
| Git | Version control |
| GitHub | Repository management |

## Project Structure

```text
NetOps-Pro/
├── agents/
│   ├── __init__.py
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
├── docs/
├── scripts/
├── reports/
├── tests/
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

### Specify Custom Output

```bash
python -m agents.monitoring_agent \
    --interval 10 \
    --count 5 \
    --output reports/health.jsonl
```

Press Ctrl+C to gracefully stop continuous monitoring.

## Performance Benchmark

The monitoring platform uses concurrent execution to reduce
the overall time required to collect infrastructure metrics.

| Metric | Result |
|---|---:|
| Sequential average | 2.847 seconds |
| Concurrent average | 1.046 seconds |
| Performance speedup | 2.72x |
| Execution time reduction | 63.26% |
| Time saved per snapshot | 1.801 seconds |

These results represent a local single-host benchmark.
Performance may vary depending on network conditions and
system utilization.

Run the benchmark:

```bash
python -m benchmarks.collector_benchmark
```

## Automated Testing

Run all automated tests:

```bash
python -m pytest -v
```

Generate statement and branch coverage:

```bash
python -m pytest \
    --cov=agents \
    --cov-branch \
    --cov-report=term-missing
```

Generate an HTML coverage report:

```bash
python -m pytest \
    --cov=agents \
    --cov-branch \
    --cov-report=html
```

## SRE Principles Implemented

- Infrastructure monitoring
- Black-box monitoring
- White-box monitoring
- Failure isolation
- Graceful degradation
- Retry policies
- Exponential backoff
- Randomized jitter
- Fault injection
- Performance optimization
- Automated regression testing

## Current Limitations

- Single-host monitoring architecture.
- Primarily hardcoded monitoring targets.
- Local JSONL metric storage.
- No centralized metrics ingestion.
- No strict end-to-end collector deadlines.
- No automated alerting platform.
- Production-scale performance is not yet validated.

## Development Roadmap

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
- [ ] Configurable monitoring targets
- [ ] Multi-server monitoring
- [ ] Distributed metrics collection
- [ ] Prometheus integration
- [ ] Grafana dashboards
- [ ] Alertmanager integration
- [ ] SLI and SLO tracking
- [ ] Error budget management
- [ ] Docker deployment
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
