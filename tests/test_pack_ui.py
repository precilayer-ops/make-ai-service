"""Tests for the UI-map extractor (scripts/pack_ui.py)."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_knowledge_pack as b  # noqa: E402
import pack_ui  # noqa: E402

H = SimpleNamespace(match_close=b.match_close, extract_functions=b.extract_functions, import_aliases=b.import_aliases)

API = """
export const completeMilestone = async (id, data) => {
  return axiosInstance.patch(`/api/v2/admin/milestone/complete/${id}`, data);
};
"""
SCREEN = """
import { completeMilestone } from "../api/ms";
const handleComplete = async (id) => {
  AntModal.confirm({ title: "Complete Milestone", onOk: async () => {
    await completeMilestone(id);
    message.success("Milestone completed");
  }});
};
export default function S() {
  return <Button text="Complete" onClickFunction={() => handleComplete(ms._id)} />;
}
"""
CTRL = """
const completeMilestone = async (req, res) => {
  const ms = await Milestone.findById(req.params.id);
  if (!ms) return res.status(404).json({ message: "Milestone not found." });
  ms.status = "Completed";
  await ms.save();
};
"""


class TestPackUi(unittest.TestCase):
    def test_url_normalising(self):
        self.assertEqual(pack_ui.norm_url("`${BASE}/a/${id}/b?x=1`"), "/a/:param/b")

    def test_button_to_backend_effects(self):
        idx = pack_ui.build_api_index({"api/ms.js": API}, H)
        self.assertEqual(idx["completeMilestone"][0]["method"], "PATCH")
        routes = [{"method": "PATCH", "path": "/milestone/complete/:id", "full_path": "/api/v2/admin/milestone/complete/:id",
                   "handler": "completeMilestone", "file": "routes/r.js", "permission": ""}]
        funcs = {f["name"]: [f] for f in b.extract_functions("controllers/c.js", CTRL)}
        info = pack_ui.analyse_screen("S.js", SCREEN, idx, routes, funcs, {"controllers/c.js": {"Milestone": "milestone"}}, H)
        btn = info["buttons"][0]
        self.assertEqual(btn["label"], "Complete")
        self.assertEqual(btn["confirm"], ["Complete Milestone"])
        api = btn["apis"][0]
        self.assertEqual(api["route"]["handler"], "completeMilestone")
        self.assertEqual(api["effects"]["status_set"], ["Completed"])
        self.assertIn("milestone", api["effects"]["writes"])
        self.assertIn("Milestone not found.", api["effects"]["rejects"])

    def test_fields_from_columns(self):
        text = "const cols=[{ title: 'Due Date', dataIndex: 'dueDate' },{ header: 'NCR #', key: 'ncr' }];"
        pairs, _ = pack_ui.extract_fields(text)
        self.assertEqual(pairs["dueDate"], "Due Date")
        self.assertEqual(pairs["ncr"], "NCR #")

    def test_metrics_topic_loads(self):
        from core.knowledge_base import load_knowledge_base
        self.assertIn("metrics", load_knowledge_base())


if __name__ == "__main__":
    unittest.main()
