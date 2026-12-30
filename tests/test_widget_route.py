import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.v1.widget import router


class WidgetRoute(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router, prefix="/api/v1/ai")
        self.c = TestClient(app)

    def test_serves_the_widget_files_without_sign_in(self):
        js = self.c.get("/api/v1/ai/widget/widget.js")
        self.assertEqual(js.status_code, 200)
        self.assertIn("PreciAssistant", js.text)
        self.assertEqual(js.headers["cache-control"], "no-cache")  # a UI change reaches every app at once
        self.assertEqual(self.c.get("/api/v1/ai/widget/widget.css").status_code, 200)
        font = self.c.get("/api/v1/ai/widget/vendor/fonts/KaTeX_Main-Regular.woff2")
        self.assertEqual(font.status_code, 200)
        self.assertIn("max-age", font.headers["cache-control"])

    def test_nothing_outside_the_widget_folder_or_of_another_type_is_served(self):
        for path in ("../../config.py", "..%2F..%2Fconfig.py", "%2e%2e/%2e%2e/.env", "nope.js", "vendor", "widget.src.js.map"):
            self.assertEqual(self.c.get("/api/v1/ai/widget/" + path).status_code, 404, path)

    def test_every_library_the_widget_loads_exists(self):
        for f in ("marked.umd.js", "purify.min.js", "katex.min.js", "katex.min.css"):
            self.assertEqual(self.c.get("/api/v1/ai/widget/vendor/" + f).status_code, 200, f)

    def test_every_app_gets_the_same_widget(self):
        """Features, notices and the shortcut are the widget's own: an app passes only sign-in, prompts, enabled, its wording and
        what a card's Save does (each app saves to its own backend, by its own roles)."""
        import re
        js = self.c.get("/api/v1/ai/widget/widget.js").text
        read = set(re.findall(r"\bo\.(\w+)", js))
        self.assertEqual(read, {"serviceUrl", "getToken", "userId", "prompts", "enabled", "texts", "actions"}, read)


if __name__ == "__main__":
    unittest.main()
