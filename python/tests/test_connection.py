"""Tests for the SDK's ownership of a socket while it connects."""

import unittest
from unittest.mock import Mock, patch

from plinth.connection import Connection, ConnectionError


class ConnectionFailureTests(unittest.TestCase):
    def test_failed_socket_is_closed_and_retry_uses_a_new_one(self):
        failed = Mock()
        failed.connect.side_effect = OSError("unavailable")
        ready = Mock()

        with patch("plinth.connection.socket.socket", side_effect=[failed, ready]) as factory:
            connection = Connection()
            with self.assertRaisesRegex(ConnectionError, "unavailable"):
                connection.connect()
            failed.close.assert_called_once_with()
            with connection:
                connection.connect()
                ready.close.assert_not_called()
            ready.close.assert_called_once_with()
            self.assertEqual(factory.call_count, 2)

    def test_socket_factory_error_is_wrapped(self):
        with patch("plinth.connection.socket.socket", side_effect=OSError("unavailable")):
            with self.assertRaisesRegex(ConnectionError, "unavailable"):
                Connection().connect()
