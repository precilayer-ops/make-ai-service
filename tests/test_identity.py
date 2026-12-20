import asyncio
import time
import unittest
from unittest import mock

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from api import deps
from core.identity import current_user, is_me, operator_names, set_current_user

MES_KEY = "m" * 40
MAKE_KEY = "k" * 40


def _token(key, **claims):
    claims.setdefault("exp", int(time.time()) + 600)
    return jwt.encode(claims, key, algorithm="HS256")


def _call(token):
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    return asyncio.run(deps.get_current_user(credentials=creds, user_id_query=None, x_user_id=None))


class FakeUsers:
    def __init__(self, rec):
        self.rec = rec

    def __getitem__(self, name):
        return self

    def find_one(self, *a, **k):
        return self.rec


class MesToken(unittest.TestCase):
    def setUp(self):
        self.p1 = mock.patch.object(deps.settings, "MES_AI_JWT_KEY", MES_KEY)
        self.p2 = mock.patch.object(deps.settings, "JWT_KEY", MAKE_KEY)
        self.p1.start(); self.p2.start()
        set_current_user(None)

    def tearDown(self):
        self.p1.stop(); self.p2.stop()
        set_current_user(None)

    def test_valid_mes_token_gives_a_mes_identity(self):
        u = _call(_token(MES_KEY, source="mes", username="anil_yadav", role="operator", name="Anil Yadav"))
        self.assertEqual((u["source"], u["username"], u["role"]), ("mes", "anil_yadav", "operator"))

    def test_identity_is_visible_to_tools_in_the_same_request(self):
        async def request():
            await deps.get_current_user(
                credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=_token(MES_KEY, source="mes", username="anil_yadav", role="operator")),
                user_id_query=None, x_user_id=None)
            return await asyncio.to_thread(current_user)  # tools run in worker threads
        self.assertEqual(asyncio.run(request())["username"], "anil_yadav")

    def test_mes_token_signed_with_the_wrong_key_is_rejected(self):
        with self.assertRaises(HTTPException) as c:
            _call(_token("x" * 40, source="mes", username="anil_yadav", role="operator"))
        self.assertEqual(c.exception.status_code, 401)

    def test_mes_token_without_expiry_is_rejected(self):
        t = jwt.encode({"source": "mes", "username": "a", "role": "operator"}, MES_KEY, algorithm="HS256")
        with self.assertRaises(HTTPException):
            _call(t)

    def test_make_non_admin_is_still_refused(self):
        with self.assertRaises(HTTPException) as c:
            _call(_token(MAKE_KEY, role="buyer", _id="1"))
        self.assertEqual(c.exception.status_code, 403)

    def test_make_admin_still_works_and_is_marked_make(self):
        u = _call(_token(MAKE_KEY, role="admin", _id="1", name="Boss"))
        self.assertEqual(u["source"], "make")

    def test_mes_tokens_are_ignored_when_no_mes_key_is_configured(self):
        with mock.patch.object(deps.settings, "MES_AI_JWT_KEY", ""):
            with self.assertRaises(HTTPException):
                _call(_token(MES_KEY, source="mes", username="a", role="operator"))


class Names(unittest.TestCase):
    def test_me_words(self):
        for t in ("me", "My", "myself", "I"):
            self.assertTrue(is_me(t))
        self.assertFalse(is_me("Anil"))

    def test_operator_names_cover_username_and_display_name(self):
        db = FakeUsers({"username": "anil_yadav", "firstName": "Anil", "lastName": "Yadav"})
        names = operator_names(db, {"username": "anil_yadav", "name": "Anil Yadav"})
        self.assertEqual(names, ["anil_yadav"])  # same person written two ways is listed once
        names = operator_names(FakeUsers({"username": "anil_yadav", "firstName": "Anil", "lastName": "Kumar"}), {"email": "a@x.com"})
        self.assertEqual(names, ["anil_yadav", "Anil Kumar"])

    def test_nobody_signed_in_has_no_names(self):
        self.assertEqual(operator_names(FakeUsers(None), None), [])


class MyQuestionsWithoutIdentity(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.mes_tools import get_mes_db
            get_mes_db()["timelogs"].estimated_document_count()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        set_current_user(None)

    def test_my_tools_refuse_to_guess_a_person(self):
        from services.shopfloor_reports import get_my_work, get_operator_hours, get_shift_roster
        for r in (get_my_work(), get_operator_hours(operator="me"), get_shift_roster(operator="me")):
            self.assertIn("don't know who is asking", r.get("error", ""))

    def test_my_hours_equal_the_named_persons_hours(self):
        from services.shopfloor_reports import get_operator_hours
        set_current_user({"id": "mes:anil_yadav", "username": "anil_yadav", "source": "mes"})
        try:
            mine = get_operator_hours(operator="me", period="2026-12")
            named = get_operator_hours(operator="Anil Yadav", period="2026-12")
        finally:
            set_current_user(None)
        self.assertGreater(mine["total_hours"], 0)
        self.assertLessEqual(mine["total_hours"], named["total_hours"])  # a name fragment can also match "Anil Yadav (New)"


if __name__ == "__main__":
    unittest.main()


class MisplacedMe(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.mes_tools import get_mes_db
            get_mes_db()["timelogs"].estimated_document_count()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        set_current_user({"id": "mes:anil_yadav", "username": "anil_yadav", "source": "mes"})

    def tearDown(self):
        set_current_user(None)

    def test_me_in_the_project_argument_still_means_the_person(self):
        from services.shopfloor_reports import get_operator_hours
        right = get_operator_hours(operator="me", period="this week")["total_hours"]
        for wrong in ({"project": "me"}, {"machine": "me"}, {"activity": "me"}):
            self.assertEqual(get_operator_hours(period="this week", **wrong)["total_hours"], right, wrong)
