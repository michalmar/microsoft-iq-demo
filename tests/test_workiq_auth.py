import base64
import json
import unittest

from miq_demo.workiq_seed import AuthRequired, DelegatedAuth, ScopeViolation

LUKAS = "lukas.novak@mngenvmcap372348.onmicrosoft.com"


def jwt(upn):
    payload = base64.urlsafe_b64encode(json.dumps({"upn": upn}).encode()).decode().rstrip("=")
    return f"h.{payload}.s"


class FakeLogin:
    """Entra token endpoint: ROPC can be blocked by MFA policy; device code needs N polls."""

    def __init__(self, ropc_blocked=True, pending_polls=2, signs_in_as=LUKAS):
        self.ropc_blocked, self.pending, self.signs_in_as = ropc_blocked, pending_polls, signs_in_as
        self.grants = []

    def __call__(self, url, form):
        grant = form.get("grant_type", "devicecode")
        self.grants.append(grant)
        if url.endswith("/devicecode"):
            return 200, {"device_code": "dc", "user_code": "ABCD-EFGH", "interval": 5, "expires_in": 900,
                         "message": "To sign in, open https://microsoft.com/devicelogin and enter ABCD-EFGH."}
        if grant == "password":
            if self.ropc_blocked:
                return 400, {"error": "invalid_grant", "error_codes": [50079]}
            return 200, {"access_token": jwt(form["username"]), "refresh_token": "rt-ropc"}
        if grant == "refresh_token":
            return 200, {"access_token": jwt(LUKAS), "refresh_token": "rt-2"}
        if self.pending:
            self.pending -= 1
            return 400, {"error": "authorization_pending"}
        return 200, {"access_token": jwt(self.signs_in_as), "refresh_token": "rt-dc"}


def auth(login, cache=None, **kw):
    return DelegatedAuth("tenant", "client", {"MIQ_LUKAS_PASSWORD": "pw"}, {} if cache is None else cache,
                         post=login, sleep=lambda s: None, clock=lambda: 0, **kw)


class DelegatedAuthTest(unittest.TestCase):
    def test_ropc_is_tried_first_and_refresh_token_cached(self):
        cache, login = {}, FakeLogin(ropc_blocked=False)
        token = auth(login, cache).token(LUKAS)
        self.assertEqual(login.grants, ["password"])
        self.assertTrue(token)
        self.assertEqual(cache["MIQ_LUKAS_SEED_REFRESH_TOKEN"], "rt-ropc")

    def test_blocked_ropc_falls_back_to_device_code_and_tells_operator_what_to_do(self):
        told, cache, login = [], {}, FakeLogin()
        auth(login, cache, notify=told.append).token(LUKAS)
        self.assertEqual(login.grants[0], "password")
        self.assertIn("urn:ietf:params:oauth:grant-type:device_code", login.grants)
        self.assertIn("https://microsoft.com/devicelogin", told[0])
        self.assertIn("ABCD-EFGH", told[0])
        self.assertIn(f"AS {LUKAS}", told[0])
        self.assertIn("AADSTS50079", told[0])
        self.assertEqual(cache["MIQ_LUKAS_SEED_REFRESH_TOKEN"], "rt-dc")

    def test_cached_refresh_token_avoids_any_prompt(self):
        login = FakeLogin()
        auth(login, {"MIQ_LUKAS_SEED_REFRESH_TOKEN": "rt"}).token(LUKAS)
        self.assertEqual(login.grants, ["refresh_token"])

    def test_signing_in_as_the_wrong_person_is_refused(self):
        cache = {}
        with self.assertRaises(ScopeViolation):
            auth(FakeLogin(signs_in_as="admin@mngenvmcap372348.onmicrosoft.com"), cache).token(LUKAS)
        self.assertEqual(cache, {})

    def test_non_interactive_run_reports_exact_operator_action_without_waiting(self):
        login = FakeLogin()
        with self.assertRaises(AuthRequired) as ctx:
            auth(login, interactive=False).token(LUKAS)
        self.assertEqual(login.grants, ["password"])
        msg = str(ctx.exception)
        self.assertIn("python3 -m miq_demo.workiq_seed auth lukas", msg)
        self.assertIn(LUKAS, msg)


if __name__ == "__main__":
    unittest.main()
