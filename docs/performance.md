
# Performance Benchmark

## Objective

Evaluate the performance improvement achieved by concurrent
metric collection compared with sequential execution.

## Benchmark Environment

- Operating System: Ubuntu Linux
- Python Version: 3.14.4
- Logical CPU Cores: 8
- Physical CPU Cores: 6
- Execution Environment: Python virtual environment
- Benchmark Scope: Single-host monitoring

## Methodology

The benchmark executes the same four monitoring collectors
using sequential and concurrent execution.

Collectors:

1. System metrics collector
2. Service monitor
3. Network monitor
4. HTTP monitor

The benchmark implementation performs five rounds and
alternates the execution order to reduce ordering bias.

Execution time is measured using time.perf_counter().

## Benchmark Results

| Metric | Result |
|---|---:|
| Sequential average | 2.847 seconds |
| Concurrent average | 1.046 seconds |
| Speedup | 2.72x |
| Execution time reduction | 63.26% |
| Time saved per snapshot | 1.801 seconds |

## Calculation

Speedup:

2.847 / 1.046 = 2.72x

Execution time reduction:

(1 - 1.046 / 2.847) * 100 = 63.26%

Time saved:

2.847 - 1.046 = 1.801 seconds

## Analysis

Sequential execution requires each collector to finish
before the next collector begins.

Concurrent execution allows independent collectors to
overlap their operations using ThreadPoolExecutor.

This reduces the overall monitoring cycle duration,
particularly when collectors perform I/O-bound operations.

## Benefits

- Reduced metric collection duration.
- Improved monitoring responsiveness.
- More efficient overlap of I/O operations.
- Greater flexibility in collection scheduling.

## Reproduce the Benchmark

```bash
python -m benchmarks.collector_benchmark
```

## Limitations

- Results were measured on a single host.
- External network latency may affect results.
- CPU utilization and background processes may vary.
- Five benchmark rounds provide a preliminary comparison.
- Results do not establish production-scale capacity.
- Distributed scalability requires additional testing.

## Conclusion

Concurrent metric collection reduced average execution
time from 2.847 seconds to 1.046 seconds in the recorded
local benchmark, representing a 63.26% reduction.

