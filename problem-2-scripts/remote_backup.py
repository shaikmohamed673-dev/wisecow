#!/usr/bin/env python3
"""Create a timestamped rsync backup on an SSH-accessible remote host."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Sequence


REMOTE_PATH_PATTERN = re.compile(r"/[A-Za-z0-9._/-]*\Z")


def validate_remote(remote: str) -> str:
    user, separator, host = remote.rpartition("@")
    if separator:
        valid_user = bool(re.fullmatch(r"[A-Za-z0-9._-]+", user)) and not user.startswith("-")
    else:
        host = remote
        valid_user = True
    valid_host = (
        bool(re.fullmatch(r"[A-Za-z0-9.-]+", host))
        or bool(re.fullmatch(r"\[[A-Fa-f0-9:.]+\]", host))
    )
    if not valid_user or not valid_host or host.startswith("-"):
        raise ValueError("remote must be a host or user@host without whitespace or shell characters")
    return remote


def validate_remote_dir(remote_dir: str) -> str:
    if not REMOTE_PATH_PATTERN.fullmatch(remote_dir):
        raise ValueError("remote-dir must be an absolute path using letters, digits, dot, underscore, slash, or hyphen")
    if any(part in {".", ".."} for part in PurePosixPath(remote_dir).parts):
        raise ValueError("remote-dir cannot contain '.' or '..' path segments")
    return remote_dir.rstrip("/") or "/"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="local directory to back up")
    parser.add_argument("--remote", required=True, help="SSH destination, for example user@server.example.com")
    parser.add_argument("--remote-dir", required=True, help="existing absolute directory on the remote host")
    parser.add_argument("--ssh-key", help="private key path (otherwise use ssh-agent or SSH config)")
    parser.add_argument("--report-file", help="write the JSON result to this local file")
    return parser


def write_report(report: dict[str, object], report_file: str | None) -> None:
    encoded = json.dumps(report, indent=2, sort_keys=True)
    print(encoded)
    if report_file:
        path = Path(report_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(encoded + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        remote = validate_remote(args.remote)
        remote_dir = validate_remote_dir(args.remote_dir)
        source = Path(args.source).expanduser().resolve(strict=True)
        if not source.is_dir():
            raise ValueError(f"source is not a directory: {source}")
        if args.ssh_key:
            key_path = Path(args.ssh_key).expanduser().resolve(strict=True)
            if not key_path.is_file():
                raise ValueError(f"SSH key is not a file: {key_path}")
        else:
            key_path = None
        if shutil.which("rsync") is None:
            raise FileNotFoundError("rsync is not installed or is not on PATH")

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        destination_dir = str(PurePosixPath(remote_dir) / timestamp)
        command = ["rsync", "--archive", "--partial", "--human-readable"]
        if key_path is not None:
            command.extend(["-e", f"ssh -i {shlex.quote(str(key_path))}"])
        command.extend(["--", f"{source}/", f"{remote}:{destination_dir}/"])
        result = subprocess.run(command, check=False, capture_output=True, text=True)
        success = result.returncode == 0
        report: dict[str, object] = {
            "timestamp_utc": timestamp,
            "source": str(source),
            "destination": f"{remote}:{destination_dir}/",
            "status": "success" if success else "failure",
            "exit_code": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
        write_report(report, args.report_file)
        return 0 if success else 1
    except (OSError, ValueError) as error:
        print(f"Backup setup failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
