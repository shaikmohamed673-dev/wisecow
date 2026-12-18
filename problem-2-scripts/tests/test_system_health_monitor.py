import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from system_health_monitor import (
    cpu_percent_from_samples,
    main,
    memory_usage_percent,
    process_count,
)


class SystemHealthMonitorTests(unittest.TestCase):
    def test_cpu_percent_uses_busy_and_idle_tick_deltas(self):
        self.assertEqual(cpu_percent_from_samples((100, 80), (200, 100)), 80.0)

    def test_memory_usage_uses_mem_available(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            proc_root = Path(temporary_directory)
            (proc_root / "meminfo").write_text(
                "MemTotal:       1000 kB\nMemAvailable:    250 kB\n",
                encoding="ascii",
            )
            self.assertEqual(memory_usage_percent(proc_root), 75.0)

    def test_process_count_ignores_non_numeric_proc_entries(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            proc_root = Path(temporary_directory)
            (proc_root / "123").mkdir()
            (proc_root / "456").mkdir()
            (proc_root / "cpuinfo").write_text("", encoding="ascii")
            self.assertEqual(process_count(proc_root), 2)

    def test_cpu_counter_regression_is_reported(self):
        with self.assertRaises(ValueError):
            cpu_percent_from_samples((100, 80), (90, 75))

    def test_threshold_breach_logs_alert_and_returns_nonzero(self):
        with (
            patch("system_health_monitor.configure_logging"),
            patch("system_health_monitor.cpu_usage_percent", return_value=85.0),
            patch("system_health_monitor.memory_usage_percent", return_value=50.0),
            patch(
                "system_health_monitor.shutil.disk_usage",
                return_value=SimpleNamespace(total=100, used=20),
            ),
            patch("system_health_monitor.process_count", return_value=10),
            patch("system_health_monitor.logging.warning") as warning,
        ):
            result = main(["--cpu", "80", "--cpu-interval", "0.1"])

        self.assertEqual(result, 1)
        warning.assert_called_once_with("ALERT: %s", "CPU 85.0% exceeds 80.0%")


if __name__ == "__main__":
    unittest.main()
