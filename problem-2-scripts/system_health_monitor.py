#!/usr/bin/env python3
"""Report Linux CPU, memory, disk, and process-count health."""

from __future__ import annotations

import argparse
import logging
import shutil
import sys
import time
from pathlib import Path
from typing import Sequence


def parse_cpu_times(proc_root: Path) -> tuple[int, int]:
    """Return total and idle CPU ticks from the aggregate /proc/stat line."""
    stat_path = proc_root / "stat"
    with stat_path.open(encoding="ascii") as stat_file:
        cpu_line = stat_file.readline().split()
    if not cpu_line or cpu_line[0] != "cpu" or len(cpu_line) < 5:
        raise ValueError(f"Could not parse aggregate CPU counters in {stat_path}")

    counters = [int(value) for value in cpu_line[1:]]
    idle = counters[3] + (counters[4] if len(counters) > 4 else 0)
    return sum(counters), idle


def cpu_percent_from_samples(
    before: tuple[int, int], after: tuple[int, int]
) -> float:
    total_delta = after[0] - before[0]
    idle_delta = after[1] - before[1]
    if total_delta <= 0 or idle_delta < 0:
        raise ValueError("CPU counters did not advance as expected")
    return max(0.0, min(100.0, (total_delta - idle_delta) * 100.0 / total_delta))


def cpu_usage_percent(proc_root: Path, interval: float) -> float:
    before = parse_cpu_times(proc_root)
    time.sleep(interval)
    after = parse_cpu_times(proc_root)
    return cpu_percent_from_samples(before, after)


def memory_usage_percent(proc_root: Path) -> float:
    meminfo_path = proc_root / "meminfo"
    values: dict[str, int] = {}
    with meminfo_path.open(encoding="ascii") as meminfo_file:
        for line in meminfo_file:
            name, separator, value = line.partition(":")
            if separator:
                fields = value.split()
                if fields:
                    values[name] = int(fields[0])

    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if total is None or total <= 0 or available is None:
        raise ValueError(f"MemTotal or MemAvailable is missing in {meminfo_path}")
    return (total - available) * 100.0 / total


def process_count(proc_root: Path) -> int:
    return sum(1 for entry in proc_root.iterdir() if entry.name.isdecimal())


def percent_threshold(value: str) -> float:
    try:
        threshold = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a number from 0 to 100") from error
    if not 0 <= threshold <= 100:
        raise argparse.ArgumentTypeError("must be between 0 and 100")
    return threshold


def configure_logging(log_file: str | None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(path, encoding="utf-8"))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
        force=True,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=percent_threshold, default=80.0, help="CPU alert threshold percent (default: 80)")
    parser.add_argument("--memory", type=percent_threshold, default=80.0, help="memory alert threshold percent (default: 80)")
    parser.add_argument("--disk", type=percent_threshold, default=80.0, help="disk alert threshold percent (default: 80)")
    parser.add_argument("--processes", type=int, default=500, help="maximum process count before alert (default: 500)")
    parser.add_argument("--cpu-interval", type=float, default=1.0, help="CPU sample interval in seconds (default: 1)")
    parser.add_argument("--disk-path", default="/", help="filesystem mount/path to check (default: /)")
    parser.add_argument("--log-file", help="also append output to this log file")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.processes < 0:
        parser.error("--processes must be zero or greater")
    if args.cpu_interval <= 0:
        parser.error("--cpu-interval must be greater than zero")

    try:
        configure_logging(args.log_file)
        proc_root = Path("/proc")
        cpu = cpu_usage_percent(proc_root, args.cpu_interval)
        memory = memory_usage_percent(proc_root)
        disk = shutil.disk_usage(args.disk_path)
        disk_percent = disk.used * 100.0 / disk.total
        processes = process_count(proc_root)

        logging.info(
            "Health metrics: CPU %.1f%%, memory %.1f%%, disk %s %.1f%%, processes %d",
            cpu,
            memory,
            args.disk_path,
            disk_percent,
            processes,
        )
        alerts = []
        if cpu > args.cpu:
            alerts.append(f"CPU {cpu:.1f}% exceeds {args.cpu:.1f}%")
        if memory > args.memory:
            alerts.append(f"memory {memory:.1f}% exceeds {args.memory:.1f}%")
        if disk_percent > args.disk:
            alerts.append(f"disk {disk_percent:.1f}% exceeds {args.disk:.1f}%")
        if processes > args.processes:
            alerts.append(f"process count {processes} exceeds {args.processes}")
        for alert in alerts:
            logging.warning("ALERT: %s", alert)
        if not alerts:
            logging.info("All metrics are within configured thresholds.")
        return 1 if alerts else 0
    except (OSError, ValueError) as error:
        logging.error("Health check failed: %s", error)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
