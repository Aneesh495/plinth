"""Exercise the public dashboard command with one deterministic refresh."""
from contextlib import redirect_stderr, redirect_stdout
import io
import unittest
from unittest.mock import patch

from plinth import tui


class DashboardTests(unittest.TestCase):
    def test_dashboard_identifies_sample_data_and_never_claims_online(self):
        out = io.StringIO()
        args = ["plinth-tui", "--host", "example.test", "--port", "9042"]
        with patch("sys.argv", args), redirect_stdout(out):
            with patch("plinth.tui.time.sleep", side_effect=KeyboardInterrupt):
                tui.main()

        screen = out.getvalue()
        self.assertIn("example.test:9042", screen)
        self.assertIn("SIMULATED", screen)
        self.assertIn("not connected", screen)
        self.assertNotIn("ONLINE", screen)
        self.assertIn("trade_aggregates", screen)
        self.assertIn("Dashboard closed.", screen)


    def test_cli_rejects_invalid_refresh_intervals_before_drawing(self):
        for interval in ("0", "-0.2", "nan", "inf", "-inf"):
            with self.subTest(interval=interval):
                out, err = io.StringIO(), io.StringIO()
                args = ["plinth-tui", f"--interval={interval}"]
                with patch("sys.argv", args), redirect_stdout(out), redirect_stderr(err):
                    with patch("plinth.tui.time.sleep", side_effect=AssertionError("started refresh loop")):
                        with self.assertRaises(SystemExit) as raised:
                            tui.main()
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("--interval must be a finite positive number", err.getvalue())
                self.assertEqual(out.getvalue(), "")
