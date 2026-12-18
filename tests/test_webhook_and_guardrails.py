"""Unit tests for webhook payload handling, root-cause diagnosis, and tool guardrails."""

import unittest
from unittest.mock import patch

from src.agent.monitor_agent import diagnose_cluster
from src.llm.tool_calling_demo import _normalize_tail, execute_tool_call
from src.webhook.app import handle_webhook_event


class TestWebhookAndGuardrails(unittest.TestCase):
    def test_webhook_extracts_event_without_diagnosis_when_disabled(self) -> None:
        payload = {
            "status": "firing",
            "labels": {"alertname": "HighRTT", "severity": "warning"},
        }
        res = handle_webhook_event(payload, include_diagnosis=False)
        self.assertTrue(res["received"])
        self.assertEqual(res["event"]["alertname"], "HighRTT")
        self.assertEqual(res["event"]["severity"], "warning")
        self.assertNotIn("diagnosis", res)

    def test_webhook_handles_diagnosis_exception_gracefully(self) -> None:
        with patch("src.webhook.app.diagnose_cluster", side_effect=RuntimeError("docker unavailable")):
            res = handle_webhook_event({"status": "firing"}, include_diagnosis=True)
        self.assertTrue(res["received"])
        self.assertIsNone(res["diagnosis"])
        self.assertEqual(res["diagnosis_error"], "docker unavailable")

    @patch("src.agent.monitor_agent.get_container_logs")
    @patch("src.agent.monitor_agent.list_containers")
    def test_diagnose_cluster_correlates_shared_root_cause(
        self, mock_list, mock_logs
    ) -> None:
        mock_list.return_value = [
            {"name": "pcf", "status": "Restarting (0) 10s ago"},
            {"name": "udr", "status": "Restarting (0) 10s ago"},
        ]
        mock_logs.return_value = {
            "logs": [
                "12/18 18:00:01.000: [dbi] WARNING: Failed to connect to server [mongodb://db.open5gs.org/open5gs] (../lib/dbi/ogs-mongoc.c:120)"
            ]
        }
        diag = diagnose_cluster(tail=5)
        self.assertEqual(diag["restarting_count"], 2)
        self.assertEqual(len(diag["shared_root_causes"]), 1)
        self.assertEqual(
            diag["shared_root_causes"][0]["root_cause"],
            "Database connection failed (mongodb://db.open5gs.org/open5gs)",
        )

    def test_normalize_tail_bounds_and_rejects_bool(self) -> None:
        self.assertEqual(_normalize_tail(None, default=10, max_tail=100), 10)
        self.assertEqual(_normalize_tail(-5, default=10, max_tail=100), 1)
        self.assertEqual(_normalize_tail(500, default=10, max_tail=100), 100)
        with self.assertRaises(ValueError):
            _normalize_tail(True)

    def test_execute_tool_call_blocks_unknown_tool(self) -> None:
        out = execute_tool_call({"name": "stop_container", "arguments": {}})
        self.assertEqual(out["error"], "unsupported_tool")
        self.assertIn("get_container_status", out["available_tools"])



    def test_attach_cluster_diagnosis_respects_flag_and_clamps_tail(self) -> None:
        from src.anomaly_monitor import attach_cluster_diagnosis

        self.assertIsNone(attach_cluster_diagnosis(False))
        with patch("src.agent.monitor_agent.diagnose_cluster", return_value={"restarting_count": 0}) as mock_diag:
            res = attach_cluster_diagnosis(True, tail=-10)
        self.assertEqual(res, {"restarting_count": 0})
        mock_diag.assert_called_once_with(tail=1)


if __name__ == "__main__":
    unittest.main()
