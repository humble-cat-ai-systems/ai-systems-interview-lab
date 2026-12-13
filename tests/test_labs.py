"""Verification tests for all 6 AI Systems & OpenAI API production labs."""

from __future__ import annotations

import importlib
import time
import unittest


class TestProductionLabs(unittest.TestCase):
    def test_01_prompt_caching_trap(self) -> None:
        res = importlib.import_module("labs.01_prompt_caching_trap").run()
        self.assertEqual(res["broken"]["cached_tokens"], 0)
        self.assertGreater(res["fixed"]["cache_hit_pct"], 60.0)
        self.assertLess(res["fixed"]["cost_usd"], res["broken"]["cost_usd"])

    def test_02_429_retry_storm(self) -> None:
        res = importlib.import_module("labs.02_429_retry_storm").run()
        self.assertFalse(res["broken"]["quota_exhausted_ok"])
        self.assertGreater(res["broken"]["quota_exhausted_attempts"], 1)
        self.assertTrue(res["fixed"]["quota_exhausted_ok"])
        self.assertEqual(res["fixed"]["quota_exhausted_attempts"], 1)
        self.assertTrue(res["fixed"]["transient_honored_retry_after"])
        self.assertGreater(res["fixed"]["transient_backoff_s"], 3.0)

    def test_03_bounded_tool_loop(self) -> None:
        mod = importlib.import_module("labs.03_bounded_tool_loop")
        res = mod.run()
        self.assertFalse(res["broken"]["terminated_cleanly"])
        self.assertGreater(res["broken"]["side_effects_count"], 1)
        self.assertTrue(res["fixed"]["terminated_cleanly"])
        self.assertEqual(res["fixed"]["side_effects_count"], 2)  # ord_42 (deduped) + ord_99
        self.assertEqual(res["fixed"]["timed_out_tools_caught"], 1)
        self.assertEqual(res["fixed"]["final_status"], "stopped_max_steps")

        refusal_res = mod._fixed_agent_loop(
            model_responses=[{"status": "completed", "refusal": "Policy refusal", "tool_calls": []}]
        )
        self.assertEqual(refusal_res["final_status"], "handled_refusal")

    def test_04_preflight_token_budget(self) -> None:
        res = importlib.import_module("labs.04_preflight_token_budget").run()
        self.assertLess(res["broken"]["naive_estimated_tokens"], res["context_window"])
        self.assertTrue(res["broken"]["context_overflow_error"])
        self.assertGreater(res["broken"]["overflow_tokens"], 1000)
        self.assertFalse(res["fixed"]["context_overflow_error"])
        self.assertGreaterEqual(res["fixed"]["headroom_remaining"], 256)

    def test_05_stream_drop_and_truncation(self) -> None:
        res = importlib.import_module("labs.05_stream_drop_and_truncation").run()
        self.assertTrue(res["broken"]["stream"]["duplicated_output"])
        self.assertTrue(res["broken"]["responses_truncation"]["unhandled_json_crash"])
        self.assertTrue(res["broken"]["chat_truncation"]["unhandled_json_crash"])
        self.assertFalse(res["fixed"]["stream"]["duplicated_output"])
        self.assertTrue(res["fixed"]["stream"]["preserved_partial"])
        self.assertTrue(res["fixed"]["responses_truncation"]["handled_truncation_cleanly"])
        self.assertTrue(res["fixed"]["chat_truncation"]["handled_truncation_cleanly"])

    def test_06_concurrent_budget_reservation(self) -> None:
        mod = importlib.import_module("labs.06_concurrent_budget_reservation")
        res = mod.run()
        self.assertTrue(res["broken"]["overspent"])
        self.assertFalse(res["fixed"]["overspent"])
        self.assertEqual(res["fixed"]["workers_dispatched"], 4)
        self.assertEqual(res["fixed"]["workers_rejected_safely"], 4)
        self.assertLessEqual(res["fixed"]["actual_spent_usd"], res["fixed"]["budget_usd"])
        self.assertEqual(res["fixed"]["reserved_remaining_usd"], 0.0)

        # Verify short-TTL lease reclamation when a worker crashes without settling
        ttl_ledger = mod._ReservationLedger(budget_usd=0.25, default_ttl_s=0.03)
        rid = ttl_ledger.try_reserve(0.25)
        self.assertIsNotNone(rid)
        self.assertIsNone(ttl_ledger.try_reserve(0.25))
        time.sleep(0.04)
        self.assertIsNotNone(ttl_ledger.try_reserve(0.25))


if __name__ == "__main__":
    unittest.main()
