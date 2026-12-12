"""Verification tests for all 6 AI Systems & OpenAI API production labs."""

from __future__ import annotations

import importlib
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

    def test_03_bounded_tool_loop(self) -> None:
        res = importlib.import_module("labs.03_bounded_tool_loop").run()
        self.assertFalse(res["broken"]["terminated_cleanly"])
        self.assertGreater(res["broken"]["side_effects_count"], 1)
        self.assertTrue(res["fixed"]["terminated_cleanly"])
        self.assertEqual(res["fixed"]["side_effects_count"], 1)

    def test_04_preflight_token_budget(self) -> None:
        res = importlib.import_module("labs.04_preflight_token_budget").run()
        self.assertTrue(res["broken"]["context_overflow_error"])
        self.assertFalse(res["fixed"]["context_overflow_error"])
        self.assertGreaterEqual(res["fixed"]["headroom_remaining"], 256)

    def test_05_stream_drop_and_truncation(self) -> None:
        res = importlib.import_module("labs.05_stream_drop_and_truncation").run()
        self.assertTrue(res["broken"]["stream"]["duplicated_output"])
        self.assertTrue(res["broken"]["truncation"]["unhandled_json_crash"])
        self.assertFalse(res["fixed"]["stream"]["duplicated_output"])
        self.assertTrue(res["fixed"]["stream"]["preserved_partial"])
        self.assertTrue(res["fixed"]["truncation"]["handled_truncation_cleanly"])

    def test_06_concurrent_budget_reservation(self) -> None:
        res = importlib.import_module("labs.06_concurrent_budget_reservation").run()
        self.assertTrue(res["broken"]["overspent"])
        self.assertFalse(res["fixed"]["overspent"])
        self.assertLessEqual(res["fixed"]["actual_spent_usd"], res["fixed"]["budget_usd"])
        self.assertEqual(res["fixed"]["reserved_remaining_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
