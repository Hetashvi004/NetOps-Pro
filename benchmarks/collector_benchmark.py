
import time
import statistics

from agents.concurrent_collector import (
    DEFAULT_COLLECTORS,
    execute_collector,
    collect_concurrent_metrics,
)


def run_sequential():

    start = time.perf_counter()

    for name, collector in DEFAULT_COLLECTORS.items():

        result = execute_collector(name, collector)

        if not result["success"]:
            raise RuntimeError(
                f"Collector {name} failed"
            )

    return time.perf_counter() - start


def run_concurrent():

    start = time.perf_counter()

    result = collect_concurrent_metrics()

    if result["collection_summary"]["failed_collectors"]:
        raise RuntimeError(
            "Concurrent collector failed"
        )

    return time.perf_counter() - start


def run_benchmark(rounds=5):

    sequential_times = []
    concurrent_times = []

    print("=" * 50)
    print("NETOPS-PRO PERFORMANCE BENCHMARK")
    print("=" * 50)

    for i in range(rounds):

        print(f"\nBenchmark round {i + 1}")

        if i % 2 == 0:
            sequential = run_sequential()
            concurrent = run_concurrent()

        else:
            concurrent = run_concurrent()
            sequential = run_sequential()

        sequential_times.append(sequential)
        concurrent_times.append(concurrent)

        print(f"Sequential: {sequential:.3f}s")
        print(f"Concurrent: {concurrent:.3f}s")

    seq_avg = statistics.mean(sequential_times)
    con_avg = statistics.mean(concurrent_times)

    speedup = seq_avg / con_avg

    reduction = (
        1 - con_avg / seq_avg
    ) * 100

    print("\n" + "=" * 50)
    print("FINAL BENCHMARK RESULTS")
    print("=" * 50)

    print(f"Total rounds: {rounds}")

    print(f"Sequential average: {seq_avg:.3f}s")
    print(f"Concurrent average: {con_avg:.3f}s")

    print(
        f"Sequential median: "
        f"{statistics.median(sequential_times):.3f}s"
    )

    print(
        f"Concurrent median: "
        f"{statistics.median(concurrent_times):.3f}s"
    )

    print(f"Speedup: {speedup:.2f}x")

    print(f"Time reduction: {reduction:.2f}%")

    print(
        f"Time saved per snapshot: "
        f"{seq_avg - con_avg:.3f}s"
    )


if __name__ == "__main__":
    run_benchmark()
