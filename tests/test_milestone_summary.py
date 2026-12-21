"""ERP Milestone Analytics: the tool's figures must equal a recount from the raw milestone and order records using the
dashboard's rules (a milestone counts only if its order exists; overdue = Active and past its end date)."""
import re
import unittest
from datetime import datetime, timedelta

from services.analytics_tools import get_analytics_db, get_milestone_summary


def _joined(window=True):
    """Milestones whose order exists; by default only those created in the dashboard's default window (the last 180 days)."""
    db = get_analytics_db()
    orders = {o["_id"]: o for o in db["checkouts"].find({}, {"RefId": 1, "purchaseOrderNumber": 1})}
    ms = [{**m, "order": orders[m["salesOrderId"]]} for m in db["milestones"].find({}) if m.get("salesOrderId") in orders]
    if window:
        now = datetime.utcnow()
        lo = (now - timedelta(days=180)).replace(hour=0, minute=0, second=0, microsecond=0)
        hi = now.replace(hour=23, minute=59, second=59, microsecond=999000)
        ms = [m for m in ms if lo <= m["createdAt"] <= hi]
    return ms


def _summary(ms, now):
    return {"total": len(ms), "completed": sum(m.get("status") == "Completed" for m in ms), "active": sum(m.get("status") == "Active" for m in ms),
            "cancelled": sum(m.get("status") == "Cancelled" for m in ms), "critical": sum(m.get("criticality") == "Critical" for m in ms),
            "overdue": sum(m.get("status") == "Active" and m["endDate"] < now for m in ms)}


class MilestoneSummary(unittest.TestCase):
    def test_cards_match_a_recount(self):
        ms = _joined()
        if not ms:
            self.skipTest("no milestones here")
        got = get_milestone_summary()
        self.assertEqual(got["summary"], _summary(ms, datetime.utcnow()))

    def test_filters(self):
        ms = _joined()
        if not ms:
            self.skipTest("no milestones here")
        now = datetime.utcnow()
        self.assertEqual(get_milestone_summary(status="Active")["summary"]["total"], sum(m["status"] == "Active" for m in ms))
        self.assertEqual(get_milestone_summary(criticality="Critical")["summary"]["total"], sum(m["criticality"] == "Critical" for m in ms))
        ref = ms[0]["order"]["RefId"]
        want = [m for m in ms if re.search(re.escape(ref), m["order"]["RefId"], re.I)]
        self.assertEqual(get_milestone_summary(order_ref=ref)["summary"], _summary(want, now))
        mail = next((m["assignedEmail"] for m in ms if m.get("assignedEmail")), None)
        if mail:
            self.assertEqual(get_milestone_summary(assigned_email=mail.upper())["summary"]["total"], sum((m.get("assignedEmail") or "") == mail.lower() for m in ms))
        self.assertEqual(get_milestone_summary(start_date="2999-01-01")["summary"]["total"], 0)

    def test_lists_and_buckets(self):
        ms = _joined()
        if not ms:
            self.skipTest("no milestones here")
        now = datetime.utcnow()
        got = get_milestone_summary()
        od = sorted((m for m in ms if m["status"] == "Active" and m["endDate"] < now), key=lambda m: m["endDate"])[:10]
        self.assertEqual([x["due"] for x in got["overdue"]], [m["endDate"].isoformat() for m in od])
        nd = sorted((m for m in ms if m["status"] == "Active" and m["endDate"] >= now), key=lambda m: m["endDate"])[:10]
        self.assertEqual(len(got["next_due"]), len(nd))
        for name, pred in (("overdue", lambda m: m["status"] == "Active" and m["endDate"] < now), ("completed", lambda m: m["status"] == "Completed"),
                           ("critical", lambda m: m["criticality"] == "Critical"), ("cancelled", lambda m: m["status"] == "Cancelled"), ("active", lambda m: m["status"] == "Active")):
            self.assertEqual(get_milestone_summary(bucket=name)["total"], sum(1 for m in ms if pred(m)), name)
        per_month = {}
        for m in ms:
            if m["status"] == "Completed" and m.get("completionDate"):
                per_month[m["completionDate"].strftime("%Y-%m")] = per_month.get(m["completionDate"].strftime("%Y-%m"), 0) + 1
        self.assertEqual({t["month"]: t["completed"] for t in got["completed_per_month"]}, dict(sorted(per_month.items())[:12]))

    def test_milestones_without_an_order_are_not_counted(self):
        db = get_analytics_db()
        all_ms = db["milestones"].count_documents({})
        self.assertEqual(get_milestone_summary(start_date="2000-01-01")["summary"]["total"], len(_joined(window=False)))
        self.assertLessEqual(len(_joined(window=False)), all_ms)

    def test_the_default_window_is_the_dashboards_last_180_days_and_is_stated(self):
        """On dev the chat gave all-time figures (12 milestones) while the dashboard showed 8 for its default 180 days."""
        r = get_milestone_summary()
        self.assertIn("last 180 days", r["created_between"])
        self.assertEqual(r["summary"]["total"], len(_joined()))
        self.assertNotIn("last 180 days", get_milestone_summary(start_date="2000-01-01")["created_between"])


if __name__ == "__main__":
    unittest.main()
