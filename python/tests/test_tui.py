"""Exercise the public dashboard command with one deterministic refresh."""
from contextlib import redirect_stdout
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
