"""
Unit tests for Plinth Python client and type conversions.
"""

import unittest
from unittest.mock import Mock
from plinth.client import PlinthClient, QueryError
from plinth.protocol import Frame, OpCode
from plinth.types import DataType, Field, Schema, parse_scalar


class TestTypesAndClient(unittest.TestCase):
    def test_mismatched_correlation_never_returns_another_requests_reply(self):
        requests = (
            ("ping", (), OpCode.PONG),
            ("execute_sql", ("SELECT 1",), OpCode.ACK),
            ("ingest", ("ticks", [[1]]), OpCode.ACK),
            ("query_view", ("ticks",), OpCode.ROW_BATCH),
            ("subscribe", ("ticks",), OpCode.ACK),
        )
        for method, args, opcode in requests:
            with self.subTest(method=method):
                client = PlinthClient()
                client.conn = Mock()
                client.conn.next_corr_id.return_value = 10
                client.conn.recv_frame.return_value = Frame(opcode, 0, 9, b"stale")
                with self.assertRaisesRegex(QueryError, "correlation"):
                    getattr(client, method)(*args)
                client.conn.close.assert_called_once_with()
                self.assertEqual(client.conn.send_frame.call_args.args[0].corr_id, 10)

    def test_matching_correlation_returns_normal_response(self):
        client = PlinthClient()
        client.conn = Mock()
        client.conn.next_corr_id.return_value = 10
        client.conn.recv_frame.return_value = Frame(OpCode.PONG, 0, 10, b"")
        self.assertTrue(client.ping())
        client.conn.close.assert_not_called()

    def test_schema_field_indexing(self):
        s = Schema(
            fields=[
                Field("symbol", DataType.STRING),
                Field("price", DataType.FLOAT64),
                Field("volume", DataType.INT64),
            ]
        )
        self.assertEqual(s.field_names, ["symbol", "price", "volume"])
        self.assertEqual(s.find_index("price"), 1)
        self.assertEqual(s.find_index("nonexistent"), None)

    def test_parse_scalar(self):
        self.assertEqual(parse_scalar(DataType.BOOLEAN, "true"), True)
        self.assertEqual(parse_scalar(DataType.BOOLEAN, "false"), False)
        self.assertEqual(parse_scalar(DataType.INT32, "1234"), 1234)
        self.assertEqual(parse_scalar(DataType.INT64, "9876543210"), 9876543210)
        self.assertAlmostEqual(parse_scalar(DataType.FLOAT64, "3.14159"), 3.14159)
        self.assertEqual(parse_scalar(DataType.STRING, "AAPL"), "AAPL")
        self.assertIsNone(parse_scalar(DataType.INT32, "null"))


if __name__ == "__main__":
    unittest.main()
