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



    def test_get_container_logs_strips_ansi_and_clamps_tail(self) -> None:
        from types import SimpleNamespace
        from src.tools.docker_inspector import get_container_logs

        fake_proc = SimpleNamespace(
            returncode=0,
            stdout="\x1b[31mERROR line 1\x1b[0m\n\nNORMAL line 2\n",
            stderr="",
        )
        with patch("src.tools.docker_inspector.subprocess.run", return_value=fake_proc) as mock_run:
            res = get_container_logs("pcf", tail=9999)

        self.assertTrue(res["ok"])
        self.assertEqual(res["tail"], 500)
        self.assertEqual(res["logs"], ["ERROR line 1", "NORMAL line 2"])
        mock_run.assert_called_once()
        self.assertEqual(mock_run.call_args[0][0], ["docker", "logs", "--tail", "500", "pcf"])

    def test_get_container_logs_rejects_empty_name_and_list_handles_timeout(self) -> None:
        import subprocess
        from src.tools.docker_inspector import get_container_logs, list_containers

        bad = get_container_logs("   ", tail=10)
        self.assertFalse(bad["ok"])
        self.assertIn("error", bad)

        with patch("src.tools.docker_inspector.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="docker", timeout=1)):
            listed = list_containers(timeout_sec=1.0)
        self.assertEqual(len(listed), 1)
        self.assertIn("timed out", listed[0]["error"])



    def test_execute_tool_calls_handles_malformed_and_valid_calls(self) -> None:
        from src.llm.tool_calling_demo import execute_tool_call, execute_tool_calls

        malformed = execute_tool_call("not-a-dict")
        self.assertEqual(malformed["error"], "invalid_tool_call")

        bad_tail = execute_tool_call(
            {"name": "get_container_status", "arguments": {"container_name": "pcf", "tail": True}}
        )
        self.assertEqual(bad_tail["error"], "invalid_tool_arguments")

        with patch("src.llm.tool_calling_demo.diagnose_cluster", return_value={"restarting_count": 1}):
            batch = execute_tool_calls(
                [
                    {"name": "diagnose_5g_cluster", "arguments": {"tail": 5}},
                    {"name": "unknown_tool", "arguments": {}},
                ]
            )
        self.assertEqual(len(batch), 2)
        self.assertEqual(batch[0]["restarting_count"], 1)
        self.assertEqual(batch[1]["error"], "unsupported_tool")



    def test_webhook_normalizes_alertmanager_batch_payload(self) -> None:
        from src.webhook.app import handle_webhook_event

        payload = {
            "alerts": [
                {
                    "status": "firing",
                    "labels": {"alertname": "HighUpfLatency", "severity": "critical"},
                },
                {"status": "firing", "labels": {"alertname": "HighUpfLatency"}},
            ]
        }
        res = handle_webhook_event(payload, include_diagnosis=False)
        self.assertTrue(res["received"])
        self.assertEqual(res["event"]["alertname"], "HighUpfLatency")
        self.assertEqual(res["event"]["severity"], "critical")
        self.assertEqual(res["event"]["status"], "firing")
        self.assertEqual(res["event"]["alerts_count"], 2)


if __name__ == "__main__":
    unittest.main()
