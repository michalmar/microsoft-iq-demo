import unittest
from datetime import date

from miq_demo.m365_content import generate_m365
from miq_demo.scenario import load_scenario
from miq_demo.workiq_seed import ScopeViolation, reset, scoped, seed, verify
from tests.fake_m365 import AuthRequired, FakeM365

DOMAIN = "MngEnvMCAP372348.onmicrosoft.com"
JANA = f"jana.kralova@{DOMAIN}".lower()
LUKAS = f"lukas.novak@{DOMAIN}".lower()
MARTINA = f"martina.horakova@{DOMAIN}".lower()
PAVEL = f"pavel.dvorak@{DOMAIN}".lower()
OUTSIDER = f"admin@{DOMAIN}".lower()


def content(d=date(2026, 11, 26)):
    return generate_m365(load_scenario(d), DOMAIN)


def tenant(**kw):
    return FakeM365([JANA, LUKAS, MARTINA, PAVEL, OUTSIDER], **kw)


def failed(report):
    return {f["fact"] for f in report if not f["ok"]}


class SeedTest(unittest.TestCase):
    def test_seed_makes_every_story_item_visible_with_correct_timestamps(self):
        t, c = tenant(), content()
        seed(scoped(t, c), c)
        self.assertEqual(failed(verify(scoped(t, c), c)), set())
        nw = next(m for m in t.inbox(JANA) if m["subject"].startswith("Oznámení"))
        self.assertFalse(nw["isDraft"])
        self.assertEqual(nw["receivedDateTime"], "2026-11-25T21:14:00Z")
        self.assertEqual(t.settings[MARTINA]["automaticRepliesSetting"]["status"], "alwaysEnabled")

    def test_teams_messages_are_posted_by_the_sender_not_by_jana_or_admin(self):
        t, c = tenant(), content()
        seed(scoped(t, c), c)
        [lukas_msg] = t.live_chat_messages(LUKAS, JANA)
        self.assertEqual(lukas_msg["upn"], LUKAS)
        self.assertIn("Tailwind max 6 000 ks v prosinci", lukas_msg["body"]["content"])
        [martina_msg] = t.live_chat_messages(MARTINA, JANA)
        self.assertEqual(martina_msg["upn"], MARTINA)

    def test_reseeding_same_date_writes_nothing(self):
        t, c = tenant(), content()
        seed(scoped(t, c), c)
        # POST /chats for a 1:1 is Graph's get-or-create, so it is not a content write
        writes = lambda: [x for x in t.calls if x[0] != "GET" and x[1] != "/chats"]
        before = writes()
        report = seed(scoped(t, c), c)
        self.assertEqual(writes(), before)
        self.assertEqual({r["status"] for r in report}, {"unchanged"})

    def test_reseeding_new_demo_date_shifts_timestamps_without_duplicates(self):
        t = tenant()
        seed(scoped(t, content()), content())
        c2 = content(date(2026, 12, 3))
        seed(scoped(t, c2), c2)
        self.assertEqual(failed(verify(scoped(t, c2), c2)), set())
        self.assertEqual(sorted(m["receivedDateTime"] for m in t.inbox(JANA)),
                         ["2026-12-02T15:35:00Z", "2026-12-02T21:14:00Z"])
        self.assertEqual(len(t.events), 1)
        self.assertEqual(len(t.live_chat_messages(LUKAS, JANA)), 1)

    def test_seed_replaces_a_superseded_seeded_chat_text_by_its_sender(self):
        t, c = tenant(), content()
        [old] = c.chat("martina").superseded
        chat = t.chat_between(MARTINA, JANA) or t("POST", "https://graph.microsoft.com/v1.0/chats", {
            "chatType": "oneOnOne", "members": [{"user@odata.bind": f"https://graph.microsoft.com/v1.0/users('{u}')"}
                                                for u in (MARTINA, JANA)]}, f"user:{MARTINA}")
        t("POST", f"https://graph.microsoft.com/v1.0/chats/{chat['id']}/messages",
          {"body": {"contentType": "text", "content": old}}, f"user:{MARTINA}")
        t("POST", f"https://graph.microsoft.com/v1.0/chats/{chat['id']}/messages",
          {"body": {"contentType": "text", "content": "Díky!"}}, f"user:{JANA}")
        t("POST", f"https://graph.microsoft.com/v1.0/chats/{chat['id']}/messages",
          {"body": {"contentType": "text", "content": "Ahoj Jano, tento týden jsem na dovolené."}}, f"user:{MARTINA}")
        report = seed(scoped(t, c), c)
        self.assertEqual([m["body"]["content"] for m in t.live_chat_messages(MARTINA, JANA)],
                         ["Díky!", "Ahoj Jano, tento týden jsem na dovolené.", c.chat("martina").text])
        self.assertIn({"item": "chat:martina", "status": "created", "superseded": 1},
                      [{k: r[k] for k in ("item", "status", "superseded") if k in r} for r in report])
        self.assertEqual(failed(verify(scoped(t, c), c)), set())

    def test_seed_only_one_chat_writes_nothing_else(self):
        t, c = tenant(), content()
        report = seed(scoped(t, c), c, only="chat:martina")
        self.assertEqual([r["item"] for r in report], ["chat:martina"])
        writes = [x[:2] for x in t.calls if x[0] != "GET" and x[1] != "/chats"]
        self.assertTrue(writes and all(path.startswith("/chats/") and path.endswith("/messages") for _, path in writes),
                        writes)
        self.assertEqual(t.inbox(JANA), [])
        self.assertEqual(t.events, {} if isinstance(t.events, dict) else [])
        self.assertEqual(t.live_chat_messages(LUKAS, JANA), [])
        self.assertEqual([m["body"]["content"] for m in t.live_chat_messages(MARTINA, JANA)], [c.chat("martina").text])
        with self.assertRaises(ValueError):
            seed(scoped(t, c), c, only="meeting:porada")

    def test_reset_also_removes_a_superseded_seeded_chat_text(self):
        t, c = tenant(), content()
        seed(scoped(t, c), c)
        chat = t.chat_between(MARTINA, JANA)
        t("POST", f"https://graph.microsoft.com/v1.0/chats/{chat['id']}/messages",
          {"body": {"contentType": "text", "content": c.chat("martina").superseded[0]}}, f"user:{MARTINA}")
        reset(scoped(t, c), c)
        self.assertEqual(t.live_chat_messages(MARTINA, JANA), [])

    def test_missing_delegated_auth_still_seeds_mail_and_reports_chats_pending(self):
        t, c = tenant(chat_tokens=False), content()
        report = seed(scoped(t, c), c)
        status = {r["item"]: r["status"] for r in report}
        self.assertEqual(status["chat:lukas"], "auth-required")
        self.assertEqual(status["email:northwind"], "created")
        self.assertEqual(status["meeting:porada"], "created")


class ResetTest(unittest.TestCase):
    def test_reset_removes_seeded_items_and_demo_drafts_only(self):
        t, c = tenant(), content()
        seed(scoped(t, c), c)
        karel_draft = t.add_draft(JANA, ["klaus.weber@fabrikam.example"], "Re: #4711")
        karel_invite = t.add_event(JANA, "Návrh: Eskalace K-200", [PAVEL], is_draft=True)
        janas_own = t.add_draft(JANA, ["someone@contoso.com"], "Soukromé")
        janas_event = t.add_event(JANA, "Oběd", [PAVEL], is_draft=False)
        admin_mail = t.add_draft(OUTSIDER, [PAVEL])

        report = reset(scoped(t, c), c)

        self.assertEqual(set(t.messages), {janas_own, admin_mail})
        self.assertEqual(set(t.events), {janas_event})
        self.assertNotIn(karel_draft, t.messages)
        self.assertNotIn(karel_invite, t.events)
        self.assertEqual(t.live_chat_messages(LUKAS, JANA), [])
        self.assertEqual(t.live_chat_messages(MARTINA, JANA), [])
        self.assertEqual(t.settings[MARTINA]["automaticRepliesSetting"]["status"], "disabled")
        self.assertTrue(all(r["status"] in ("deleted", "disabled", "absent") for r in report), report)

    def test_reset_leaves_a_foreign_auto_reply_alone(self):
        t, c = tenant(), content()
        t.settings[MARTINA]["automaticRepliesSetting"] = {"status": "alwaysEnabled",
                                                         "internalReplyMessage": "Jsem u lékaře."}
        reset(scoped(t, c), c)
        self.assertEqual(t.settings[MARTINA]["automaticRepliesSetting"]["status"], "alwaysEnabled")

    def test_reset_keeps_non_seeded_chat_messages(self):
        t, c = tenant(), content()
        seed(scoped(t, c), c)
        chat = t.chat_between(LUKAS, JANA)
        t("POST", f"https://graph.microsoft.com/v1.0/chats/{chat['id']}/messages",
          {"body": {"contentType": "text", "content": "Díky!"}}, f"user:{LUKAS}")
        reset(scoped(t, c), c)
        self.assertEqual([m["body"]["content"] for m in t.live_chat_messages(LUKAS, JANA)], ["Díky!"])

    def test_reset_then_reseed_with_new_date_restores_story(self):
        t = tenant()
        seed(scoped(t, content()), content())
        reset(scoped(t, content()), content())
        self.assertGreaterEqual(failed(verify(scoped(t, content()), content())),
                                {"email:northwind", "email:klaus", "meeting:porada", "chat:lukas", "ooo:martina"})
        c2 = content(date(2026, 12, 3))
        seed(scoped(t, c2), c2)
        self.assertEqual(failed(verify(scoped(t, c2), c2)), set())


class ScopeGuardTest(unittest.TestCase):
    def setUp(self):
        self.t, self.c = tenant(), content()
        self.http = scoped(self.t, self.c)

    def test_writes_to_non_demo_mailbox_are_refused(self):
        with self.assertRaises(ScopeViolation):
            self.http("POST", f"https://graph.microsoft.com/v1.0/users/{OUTSIDER}/mailFolders/inbox/messages",
                      {}, "app")

    def test_send_actions_are_refused_even_for_demo_users(self):
        for action in ("sendMail", "messages/x/send", "messages/x/reply", "events/x/accept"):
            with self.subTest(action=action), self.assertRaises(ScopeViolation):
                self.http("POST", f"https://graph.microsoft.com/v1.0/users/{JANA}/{action}", {}, "app")

    def test_non_demo_recipients_are_refused(self):
        body = self.c.meeting.graph_body()
        body["attendees"].append({"emailAddress": {"address": "ceo@contoso.com"}, "type": "required"})
        with self.assertRaises(ScopeViolation):
            self.http("POST", f"https://graph.microsoft.com/v1.0/users/{JANA}/events", body, "app")

    def test_reads_are_unrestricted_and_auth_errors_pass_through(self):
        t = tenant(chat_tokens=False)
        with self.assertRaises(AuthRequired):
            scoped(t, self.c)("GET", "https://graph.microsoft.com/v1.0/me", None, f"user:{LUKAS}")


class OnlyCliTest(unittest.TestCase):
    """``--only`` is refused before any config, auth or transport unless it names a seeded chat for ``seed``."""

    def refused(self, argv):
        from unittest import mock

        from miq_demo import workiq_seed
        with mock.patch("miq_demo.config.load_environment", side_effect=AssertionError("config was read")), \
                self.assertRaises(SystemExit) as e:
            workiq_seed.main(argv)
        self.assertEqual(e.exception.code, 2)

    def test_only_with_reset_is_refused_before_any_io(self):
        self.refused(["reset", "--only", "chat:martina"])

    def test_only_with_verify_or_auth_is_refused(self):
        self.refused(["verify", "--only", "chat:martina"])
        self.refused(["auth", "--only", "chat:martina"])

    def test_unknown_only_key_is_refused_before_any_io(self):
        self.refused(["seed", "--only", "chat:nobody"])
        self.refused(["seed", "--only", "meeting:porada"])


if __name__ == "__main__":
    unittest.main()
