import os
import sys
import unittest
from unittest.mock import patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import settings
from services.audit_logger import estimate_cost_usd


class TestCostPricing(unittest.TestCase):
    def test_override_beats_builtin_and_unknown_uses_default(self):
        with patch.object(settings, "MODEL_PRICING_JSON", '{"mistral":[0.5,1.5]}'):
            self.assertEqual(estimate_cost_usd("mistral.mistral-large-3-675b-instruct", 1_000_000, 1_000_000), 2.0)
            self.assertEqual(estimate_cost_usd("apac.amazon.nova-pro-v1:0", 1_000_000, 0), 0.94)
        with patch.object(settings, "MODEL_PRICING_JSON", ""):
            self.assertEqual(estimate_cost_usd("mistral.mistral-large-3-675b-instruct", 1_000_000, 1_000_000), 2.35)
            self.assertEqual(estimate_cost_usd("qwen.qwen3-vl-235b-a22b", 1_000_000, 0), 0.62)
            self.assertEqual(estimate_cost_usd("qwen.qwen3-235b-a22b-2507-v1:0", 1_000_000, 0), 0.26)  # specific key wins
            self.assertEqual(estimate_cost_usd("some.unknown-model", 1_000_000, 1_000_000), 0.5)  # default 0.10 + 0.40

    def test_bad_json_is_ignored(self):
        with patch.object(settings, "MODEL_PRICING_JSON", "not json"):
            self.assertEqual(estimate_cost_usd("apac.amazon.nova-pro-v1:0", 1_000_000, 0), 0.94)


if __name__ == "__main__":
    unittest.main()
