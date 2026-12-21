"""Exercise cleanup through the installed console entry point."""
from contextlib import redirect_stdout
import io
import unittest
from unittest.mock import patch

from plinth import cli


class InteractiveCleanupTests(unittest.TestCase):
    def check_close(self, *, line=None, error=None):
        args = ["plinth", "--host", "local.test"]
        with patch("sys.argv", args), patch("plinth.cli.PlinthClient") as create:
            client = create.return_value
            output = io.StringIO()
            with redirect_stdout(output), patch("builtins.input", return_value=line, side_effect=error):
                cli.main()
            client.connect.assert_called_once_with()
            client.close.assert_called_once_with()
            self.assertIn("Bye.", output.getvalue())

    def test_explicit_exit_closes_session(self):
        self.check_close(line="exit")

    def test_end_of_input_closes_session(self):
        self.check_close(error=EOFError())

    def test_keyboard_interrupt_closes_session(self):
        self.check_close(error=KeyboardInterrupt())
