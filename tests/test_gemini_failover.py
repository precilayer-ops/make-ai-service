import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.gemini_client import (  # noqa: E402
    FALLBACK_CHAIN,
    GeminiManager,
    _build_model_candidates,
    _classify_gemini_error,
)


class TestGeminiFailover(unittest.TestCase):
    def test_fallback_chain_excludes_deprecated_models(self):
        candidates = _build_model_candidates("gemini-3.5-flash-lite")
        self.assertGreaterEqual(len(candidates), 3)
        for model in candidates:
            self.assertFalse(model.startswith("gemini-2."), f"Deprecated model in candidates: {model}")
            self.assertFalse(model.startswith("gemini-1."), f"Deprecated model in candidates: {model}")
        for model in FALLBACK_CHAIN:
            self.assertFalse(model.startswith("gemini-2."))

    def test_deprecated_override_remapped_to_current_model(self):
        candidates = _build_model_candidates("gemini-2.5-flash")
        self.assertEqual(candidates[0], "gemini-3.8-flash")
        self.assertNotIn("gemini-2.5-flash", candidates)

    def test_error_classification(self):
        self.assertEqual(_classify_gemini_error(RuntimeError("503 UNAVAILABLE. high demand")), (True, True))
        self.assertEqual(_classify_gemini_error(RuntimeError("429 RESOURCE_EXHAUSTED")), (True, True))
        self.assertEqual(_classify_gemini_error(RuntimeError("404 NOT_FOUND models/gemini-2.5-flash")), (False, True))
        self.assertEqual(_classify_gemini_error(RuntimeError("401 UNAUTHENTICATED invalid api key")), (False, False))

    def test_stream_fails_over_on_404_and_503_before_output(self):
        called_models = []

        class FakeAsyncChats:
            def create(self, model, config, history):
                called_models.append(model)

                class FakeChat:
                    async def send_message_stream(self, query):
                        if len(called_models) == 1:
                            raise RuntimeError("404 NOT_FOUND: legacy model removed")
                        if len(called_models) == 2:
                            raise RuntimeError("503 UNAVAILABLE: high demand")

                        async def _gen():
                            yield SimpleNamespace(text="Lead time is 5-7 days.")

                        return _gen()

                return FakeChat()

        fake_client = SimpleNamespace(aio=SimpleNamespace(chats=FakeAsyncChats()))

        async def _collect():
            mgr = GeminiManager()
            mgr._client = fake_client
            mgr._loop = asyncio.get_running_loop()
            with patch.object(mgr, "is_configured", return_value=True), \
                 patch("core.gemini_client.asyncio.sleep", return_value=None):
                lines = []
                async for item in mgr.generate_chat_stream(prompt="What is lead time?", model="gemini-3.8-flash"):
                    if item.startswith("data: "):
                        lines.append(json.loads(item[6:].strip()))
                return lines

        events = asyncio.run(_collect())
        self.assertTrue(any(ev.get("text") == "Lead time is 5-7 days." for ev in events))
        self.assertTrue(any(ev.get("done") is True and "error" not in ev for ev in events))
        self.assertEqual(called_models[0], "gemini-3.8-flash")
        self.assertEqual(called_models[1], "gemini-3.1-flash-lite")


if __name__ == "__main__":
    unittest.main()
