import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remote_backup import main, validate_remote, validate_remote_dir


class RemoteBackupTests(unittest.TestCase):
    def test_validates_host_and_absolute_remote_path(self):
        self.assertEqual(validate_remote("user@backup.example.com"), "user@backup.example.com")
        self.assertEqual(validate_remote_dir("/srv/backups/data"), "/srv/backups/data")

    def test_rejects_shell_metacharacters_and_parent_segments(self):
        with self.assertRaises(ValueError):
            validate_remote("user@host;touch")
        with self.assertRaises(ValueError):
            validate_remote_dir("/srv/backups/../private")

    @patch("remote_backup.subprocess.run")
    @patch("remote_backup.shutil.which", return_value="rsync")
    def test_success_reports_timestamped_remote_target(self, _which, run):
        run.return_value.returncode = 0
        run.return_value.stdout = "sent files"
        run.return_value.stderr = ""
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "data"
            source.mkdir()
            report_path = Path(temporary_directory) / "report.json"
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main([
                    str(source),
                    "--remote", "user@backup.example.com",
                    "--remote-dir", "/srv/backups",
                    "--report-file", str(report_path),
                ])
            self.assertEqual(result, 0)
            self.assertIn("success", report_path.read_text(encoding="utf-8"))
            self.assertIn("202", output.getvalue())
            command = run.call_args.args[0]
            self.assertEqual(command[0], "rsync")
            self.assertIn("user@backup.example.com:/srv/backups/", command[-1])

    @patch("remote_backup.subprocess.run")
    @patch("remote_backup.shutil.which", return_value="rsync")
    def test_failed_rsync_returns_failure_and_report(self, _which, run):
        run.return_value.returncode = 23
        run.return_value.stdout = ""
        run.return_value.stderr = "partial transfer"
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "data"
            source.mkdir()
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main([
                    str(source),
                    "--remote", "backup.example.com",
                    "--remote-dir", "/srv/backups",
                ])
            self.assertEqual(result, 1)
            self.assertIn('"status": "failure"', output.getvalue())


if __name__ == "__main__":
    unittest.main()
