import os
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (BASE_DIR, os.path.join(BASE_DIR, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_knowledge_pack as kp
from core.knowledge_base import search_knowledge, get_knowledge_cache

MODEL = """const mongoose = require("mongoose");
const Schema = mongoose.Schema;
const WidgetSchema = new Schema({
  orderId: { type: Schema.Types.ObjectId, ref: "checkout", required: true },
  state: { type: String, enum: ["Open", "Closed"], default: "Open" },
  dims: { x: Number, y: Number },
  tags: [String],
});
module.exports = mongoose.model("widget", WidgetSchema);
"""
CONTROLLER = """const WidgetModel = require("../models/WidgetModel");
// Close a widget and stamp it
exports.closeWidget = async (req, res) => {
  await WidgetModel.updateOne({ _id: req.params.id }, { state: "Closed" });
};
"""
ROUTES = """const router = require("express").Router();
const { closeWidget } = require("../controllers/widgetController");
router.patch("/widget/close/:id", checkPermission("widgets.edit"), closeWidget);
module.exports = router;
"""
APP = """const widgetRoutes = require("./routes/widgetRoutes");
app.use("/api/admin", widgetRoutes);
"""
FRONT_PAGE = """import WidgetPanel from "./WidgetPanel";
export default function OrderPage() { return <WidgetPanel />; }
"""
FRONT_APP = """import OrderPage from "./OrderPage";
<Route path="/orders/details" element={<OrderPage />} />
"""


class TestKnowledgePackGenerator(unittest.TestCase):
    def test_entity_sheet_from_synthetic_repo(self):
        be = {
            "models/WidgetModel.js": MODEL,
            "controllers/widgetController.js": CONTROLLER,
            "routes/widgetRoutes.js": ROUTES,
            "server.js": APP,
        }
        fe = {"WidgetPanel.js": "export default function WidgetPanel(){}", "OrderPage.js": FRONT_PAGE, "App.js": FRONT_APP}
        with tempfile.TemporaryDirectory() as tmp:
            n = kp.build_app("demo", "DEMO", be, fe, Path(tmp))
            self.assertEqual(n, 1)
            sheet = (Path(tmp) / "demo" / "widget.md").read_text(encoding="utf-8")
        self.assertIn("| orderId |  | ObjectId |  | required; links to checkout |", sheet)
        self.assertIn("one of: Open, Closed", sheet)
        self.assertIn("object{x, y}", sheet)
        self.assertIn("| PATCH | /api/admin/widget/close/:id | closeWidget | widgets.edit |", sheet)
        self.assertIn("`closeWidget`", sheet)
        self.assertIn("Close a widget and stamp it", sheet)
        self.assertIn("`WidgetPanel.js` - shown inside: OrderPage.js", sheet)

    def test_generator_does_not_read_secret_named_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "awsCredentials.js").write_text("const k='AKIAABCDEFGHIJKLMNOP'", encoding="utf-8")
            (Path(tmp) / "ok.js").write_text("const a=1", encoding="utf-8")
            self.assertEqual(list(kp.read_files(Path(tmp))), ["ok.js"])


@unittest.skipUnless((Path(BASE_DIR) / "knowledge" / "generated" / "make" / "milestone.md").exists(), "pack not generated")
class TestGeneratedPackRetrieval(unittest.TestCase):
    def test_milestone_question_finds_milestone_sheet_first(self):
        result = search_knowledge("milestone module sales order details page")
        first_topic = result.split("<!-- topic: ")[1].split(" -->")[0]
        self.assertEqual(first_topic, "gen_make_milestone")

    def test_generated_topics_stay_out_of_prompt_index(self):
        from core.knowledge_base import get_knowledge_context
        ctx = get_knowledge_context()
        self.assertNotIn("gen_make_milestone", ctx)
        self.assertIn("Generated code-derived fact sheets", ctx)
        self.assertTrue(any(k.startswith("gen_") for k in get_knowledge_cache()))


if __name__ == "__main__":
    unittest.main()
