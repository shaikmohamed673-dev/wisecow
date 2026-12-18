# Problem 2: Linux monitoring and backup scripts

These are standalone implementations of objectives 1 and 2. Both use the Python standard library and require Python 3.10 or newer. The monitor requires Linux `/proc`, and the backup tool requires `rsync` and SSH on the machine running it.

## 1. System health monitor

```sh
python3 system_health_monitor.py --cpu 80 --memory 80 --disk 80 --processes 500 --log-file ./health.log
```

It samples CPU for one second, then reports CPU, memory, disk usage for `/`, and the number of process entries in `/proc`. It writes a warning to the console and optional log when a configured threshold is exceeded. Exit codes: `0` all within limits, `1` one or more thresholds exceeded, `2` monitoring/configuration error.

Thresholds are adjustable with `--cpu`, `--memory`, `--disk`, and `--processes`. Run `python3 system_health_monitor.py --help` for options.

## 2. Remote backup

Make sure the remote host is reachable over SSH and the destination base directory already exists and is writable:

```sh
python3 remote_backup.py /path/to/data \
  --remote user@example.com \
  --remote-dir /srv/backups/my-data \
  --report-file ./backup-report.json
```

Each run creates a UTC timestamped destination beneath the remote base directory and uses `rsync` over SSH. Authentication should use your SSH agent or SSH configuration. The report is printed and optionally saved as JSON. Exit codes: `0` success, `1` backup command failure, `2` invalid arguments or local setup error. Backups are not tested restorations: periodically verify that you can restore a copy.

Do not pass untrusted input as a remote path, and never commit SSH keys or backup credentials.
