"""What is holding a job up: the rules MES applies when a job is moved, and the order's late supplier POs."""
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from services.analytics_tools import get_analytics_db, get_job_blockers, get_order_blockers
from services import blockers

NOW = datetime(2026, 12, 28, 10)

try:
    from services.mes_tools import get_mes_db
    get_mes_db()["pl_projects"].estimated_document_count()
    _LIVE = True
except Exception:  # noqa: BLE001
    _LIVE = False


def check(job, lots=(), held=(), ncrs=(), inspections=(), approval=None, setup_sheet_released=True):
    job = {"_id": "j", "projectId": "1051BA-1691", "manufacturingMode": "Inhouse", "rmStatus": "Available", "operations": [{}], **job}
    got = blockers.job_blockers(job, now=NOW, lots=list(lots), held=set(held), ncrs=list(ncrs), inspections=list(inspections),
                                approval=approval, setup_sheet_released=setup_sheet_released)
    return got, [b["what"] for b in got["blocking_now"]], [b["what"] for b in got["to_clear_before_dispatch"]]


def lot(status, **more):
    return {"_id": more.get("stockId", "RM-1"), "stockId": "RM-1", "status": status, "linkedJobIds": ["1051BA-1691"], **more}


class JobRules(unittest.TestCase):
    def test_a_job_with_nothing_recorded_has_no_blocker(self):
        got, now, later = check({"stage": "In Production", "dueDate": NOW - timedelta(days=4), "operations": [{"plannedEndDate": NOW}]})
        self.assertEqual((now, later, got["days_past_due"], got["machining_planned_until"]), ([], [], 4, "2026-12-28"))
        self.assertNotIn("days_past_due", check({"stage": "Planned", "dueDate": NOW + timedelta(days=4)})[0])

    def test_a_hold_says_who_when_and_from_where_but_no_reason(self):
        got, now, _ = check({"stage": "On Hold", "changelog": [{"at": datetime(2026, 12, 3), "by": "supervisor", "note": "Status: Planned → On Hold"}]})
        self.assertEqual(now, ["on hold"])
        self.assertEqual(got["blocking_now"][0]["detail"], "put on hold on 2026-12-03 by supervisor while Planned; MES records no reason")

    def test_approval_classification_and_planning(self):
        _, now, _ = check({"stage": "Unplanned", "manufacturingMode": None, "operations": []}, approval="not submitted yet", setup_sheet_released=False)
        self.assertEqual(now, ["feasibility approval", "not classified", "not planned"])
        self.assertEqual(check({"stage": "Unplanned", "operations": []})[1], [])  # a released setup sheet is enough to plan it

    def test_material_as_the_board_shows_it(self):
        self.assertEqual(check({"stage": "Planned", "rmStatus": ""})[1], ["material"])
        self.assertEqual(check({"stage": "Planned", "rmStatus": ""}, [lot("In Stock")])[1], [])
        self.assertEqual(check({"stage": "Planned"}, [lot("In Stock")], held={"RM-1"})[1], ["material"])  # held stock beats the typed status
        got, now, _ = check({"stage": "Planned"}, [lot("Ordered", supplier="We Next")])
        self.assertEqual((now, got["blocking_now"][0]["detail"]), (["material"], "RM-1 is Ordered (from We Next)"))
        used = lot("Fully Used", linkedJobIds=[], withdrawals=[{"jobIds": ["1051BA-1691"]}])
        self.assertEqual(check({"stage": "Planned", "rmStatus": ""}, [used])[1], [])  # used up by this job
        self.assertEqual(check({"stage": "Planned", "rmStatus": ""}, [lot("Fully Used")])[1], ["material"])  # used up by others
        self.assertEqual(check({"stage": "In Production", "rmStatus": ""})[1], [])

    def test_open_ncrs_stop_the_dispatch_not_the_machining(self):
        ncr = {"ncrNumber": "NCR-1", "status": "open", "defect": "Bore oversize"}
        self.assertEqual(check({"stage": "In Production"}, ncrs=[ncr])[1:], ([], ["open NCR"]))
        self.assertEqual(check({"stage": "In QC", "pdiDeferred": True}, ncrs=[ncr])[1], ["open NCR"])

    def test_qc_holds_and_reviews(self):
        held = {"qcBoardStage": "on_hold", "qcHold": {"reason": "Waiting for the customer"}}
        got, now, _ = check({"stage": "In Production"}, inspections=[held])
        self.assertEqual((now, got["blocking_now"][0]["detail"]), (["QC"], "an inspection is on hold in QC: Waiting for the customer"))
        self.assertEqual(check({"stage": "In Production"}, inspections=[{"qcBoardStage": "waiting"}])[1:], ([], ["QC"]))
        for done in ({"qcBoardStage": "dispatched"}, {**held, "qcSupersededBy": "x"}, {**held, "isExternal": True},
                     {**held, "qcPurpose": "intermediate", "qcRequestState": "done"}):
            self.assertEqual(check({"stage": "In Production"}, inspections=[done])[1:], ([], []), done)

    def test_the_pdi_and_the_rework_check_before_dispatch(self):
        def pdi(result, day, note=""):
            return {"result": result, "createdAt": datetime(2026, 12, day), "concessionNote": note, "pdiNumber": day}
        self.assertEqual(check({"stage": "Ready to Dispatch", "pdiDeferred": True})[1], ["PDI"])
        self.assertEqual(check({"stage": "In QC"})[1:], ([], ["PDI"]))
        for records, wanted in (([pdi("Fail", 1), pdi("Pass", 2)], []), ([pdi("Pass", 1), pdi("Fail", 2)], ["PDI"]),
                                ([pdi("Conditional", 1)], ["PDI"]), ([pdi("Conditional", 1, "agreed")], [])):
            self.assertEqual(check({"stage": "Ready to Dispatch", "pdiRecords": records})[1], wanted)
        remake = {"stage": "Ready to Dispatch", "pdiRecords": [pdi("Pass", 1)], "repeatType": "Remake", "totalQty": 5,
                  "qcpItems": [{"_id": "q", "isPostReworkVerification": True}]}
        passed = {"qcpItemRef": "q", "status": "passed", "quantityPassed": 3}
        self.assertEqual(check(remake, inspections=[passed])[1], ["rework check"])
        self.assertEqual(check(remake, inspections=[passed, {**passed, "quantityPassed": 2}])[1], [])
        self.assertEqual(check({**remake, "repeatType": "Rework"}, inspections=[passed])[1], [])

    def test_an_outsourced_job_waits_for_its_supplier(self):
        job = {"stage": "In Production", "manufacturingMode": "Outsourced", "rmStatus": ""}
        self.assertEqual(check(job)[1], ["supplier"])
        got, now, _ = check({**job, "supplierName": "We Next", "supplierEtd": NOW - timedelta(days=3)})
        self.assertEqual((now, got["blocking_now"][0]["detail"]), (["supplier"], "We Next promised it for 2026-12-25, 3 days ago"))
        self.assertEqual(check({**job, "supplierName": "We Next", "supplierEtd": NOW + timedelta(days=3)})[1], [])


class OrderSide(unittest.TestCase):
    def test_only_purchase_orders_not_yet_shipped_are_waiting(self):
        def po(number, card, **more):
            return {"purchase_order": number, "supplier": "S", "status": card, "on_page_cards": [card], "sales_order": "S9GN V-0", **more}
        got = blockers._order_side({"orders": [{"order": "S9GN V-0", "status_on_page": "In Progress"}], "supplier_pos": [
            po("late", "Order processing", due_to_ship="2026-12-20"), po("due", "Order processing", due_to_ship="2027-01-05"), po("undated", "Draft"),
            po("part", "Order processing", due_to_ship="2026-12-20", part_shipped="2026-12-21"), po("done", "Completed"), po("cancelled", "Cancelled")]}, "2026-12-28")
        self.assertEqual([(p["purchase_order"], p.get("days_late")) for p in got["supplier_pos_waiting"]], [("late", 8), ("due", None), ("undated", None), ("part", 8)])
        self.assertEqual([p.get("part_shipped") for p in got["supplier_pos_waiting"]], [None, None, None, "2026-12-21"])

    def test_a_purchase_order_counts_for_the_order_the_erp_links_it_to(self):
        """On dev, S888GN was said to wait for two POs of its quotation that the ERP links to no order."""
        def po(number, linked):
            return {"purchase_order": number, "supplier": "S", "status": "Draft", "on_page_cards": ["Draft"], "sales_order": linked}
        got = blockers._order_side({"orders": [{"order": "S888GN V-0"}], "supplier_pos": [
            po("linked", "S888GN V-0"), po("unlinked", None), po("another order's", "S910GN V-0")]}, "2026-12-28")
        self.assertEqual([p["purchase_order"] for p in got["supplier_pos_waiting"]], ["linked"])
        self.assertEqual([p["purchase_order"] for p in got["supplier_pos_not_linked_to_the_order"]], ["unlinked"])

    def test_an_unfinished_order_past_its_expected_delivery_is_late(self):
        def late(expected, *cards):
            order = {"order": "S888GN V-0", "status_on_page": cards[0], "on_page_cards": list(cards), "customer_expected_delivery": expected}
            return blockers._order_side({"orders": [order]}, "2026-12-28")["orders"][0].get("days_past_due")
        self.assertEqual(late("2026-09-18", "In Progress"), 101)
        self.assertEqual(late("2026-12-20", "In Progress", "Invoiced"), 8)  # part of it is still to ship
        self.assertEqual(late("2026-12-20", "Hold"), 8)
        for expected, card in (("2026-12-28", "In Progress"), ("2027-01-02", "In Progress"), (None, "In Progress"), ("2026-12-20", "Completed"),
                               ("2026-12-20", "Shipped"), ("2026-12-20", "Invoiced"), ("2026-12-20", "Cancelled")):
            self.assertIsNone(late(expected, card), (expected, card))


@unittest.skipUnless(_LIVE, "database not available")
class LiveBlockers(unittest.TestCase):
    def test_every_job_on_hold_is_blocked_and_a_finished_one_is_not_listed(self):
        coll = get_mes_db()["pl_projects"]
        for job in coll.find({"status": "On Hold", "manufacturingMode": "Inhouse"}, {"projectId": 1}).limit(3):
            row = get_job_blockers(job["projectId"])["jobs"][0]
            self.assertEqual((row["job"], row["blocking_now"][0]["what"]), (job["projectId"], "on hold"))
        done = get_job_blockers(coll.find_one({"status": "Dispatched"}, {"projectId": 1})["projectId"])
        self.assertEqual((done["jobs"], done["jobs_dispatched_or_cancelled"]), ([], 1))

    def test_a_job_number_means_that_job_and_an_unknown_one_nothing(self):
        job = get_mes_db()["pl_projects"].find_one({"status": "Planned"}, {"projectId": 1, "baseProjectId": 1}, sort=[("_id", -1)])
        self.assertEqual([r["job"] for r in get_job_blockers(job["projectId"].lower())["jobs"]], [job["projectId"]])
        self.assertIn(job["projectId"], [r["job"] for r in get_job_blockers(job["baseProjectId"], limit=40)["jobs"]])
        self.assertFalse(get_job_blockers(job["baseProjectId"] + "-99999")["found"])

    def test_an_order_lists_its_own_jobs(self):
        order = get_analytics_db()["checkouts"].find_one({"RefId": {"$in": get_mes_db()["pl_projects"].distinct("erpSalesOrderId", {"status": "Planned"})}}, {"RefId": 1})
        if not order:
            self.skipTest("no order on this database has a planned job")
        got = get_order_blockers(order["RefId"], limit=40)
        self.assertIn(order["RefId"], [o["order"] for o in got["orders"]])
        self.assertTrue(got["jobs"])
        self.assertTrue(all(r["job"].split("-")[0] in order["RefId"] for r in got["jobs"]), got["jobs"])
        self.assertFalse(get_order_blockers("999999ZZ")["found"])

    def test_a_project_with_no_jobs_does_not_borrow_another_projects(self):
        base = get_mes_db()["pl_projects"].find_one({"baseProjectId": {"$regex": "^[0-9]{3,}[A-Z]{2}$"}}, {"baseProjectId": 1})["baseProjectId"]
        self.assertTrue(get_job_blockers(base)["found"])
        with patch.object(blockers, "get_mes_db") as db:
            db.return_value.__getitem__.return_value.aggregate.return_value = []
            self.assertFalse(get_job_blockers(base[1:])["found"])
            searched = str(db.return_value.__getitem__.return_value.aggregate.call_args_list)
        self.assertNotIn("partName': {'$regex", searched)


if __name__ == "__main__":
    unittest.main()
