import copy
import tomllib
import unittest
from datetime import date, datetime, timezone

from miq_demo.m365_content import generate_m365
from miq_demo.scenario import SCENARIO_FILE, load_scenario
from miq_demo.validate import validate

DOMAIN = "MngEnvMCAP372348.onmicrosoft.com"


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


def mutated(edit, demo_date=date(2026, 11, 26)):
    with SCENARIO_FILE.open("rb") as f:
        data = tomllib.load(f)
    edit(data)
    return load_scenario(demo_date, data=copy.deepcopy(data))


class EmailDescriptorTest(unittest.TestCase):
    def test_northwind_notice_is_received_by_jana_d_minus_1_22_14_prague(self):
        c = generate_m365(load_scenario(date(2026, 11, 26)), DOMAIN)
        nw = c.email("northwind")
        self.assertEqual(nw.mailbox, "jana.kralova@mngenvmcap372348.onmicrosoft.com")
        self.assertEqual(nw.received_at, utc(2026, 11, 25, 21, 14))  # 22:14 CET
        self.assertTrue(nw.from_address.endswith(".example"))
        self.assertIn("K-200", nw.body)

    def test_klaus_email_says_december_is_critical_and_cites_4711_due_date(self):
        c = generate_m365(load_scenario(date(2026, 11, 26)), DOMAIN)
        k = c.email("klaus")
        self.assertIn("prosinec je kritický", k.body)
        self.assertIn("December is critical", k.body)
        self.assertIn("#4711", k.body)
        self.assertIn("12. 12. 2026", k.body)

    def test_received_mapi_properties_mark_message_as_received_not_draft(self):
        nw = generate_m365(load_scenario(date(2026, 11, 26)), DOMAIN).email("northwind")
        props = {p["id"]: p["value"] for p in nw.graph_body()["singleValueExtendedProperties"]}
        self.assertEqual(props["Integer 0x0E07"], "1")
        self.assertEqual(props["SystemTime 0x0E06"], "2026-11-25T21:14:00Z")
        self.assertEqual(props["SystemTime 0x0039"], "2026-11-25T21:14:00Z")

    def test_every_seeded_mail_and_event_carries_the_seed_marker(self):
        c = generate_m365(load_scenario(date(2026, 11, 26)), DOMAIN)
        for item in (*c.emails, c.meeting):
            props = {p["id"]: p["value"] for p in item.graph_body()["singleValueExtendedProperties"]}
            self.assertEqual(props[c.marker_property], item.marker)

    def test_new_demo_date_shifts_every_timestamp(self):
        a = generate_m365(load_scenario(date(2026, 11, 26)), DOMAIN)
        b = generate_m365(load_scenario(date(2026, 12, 3)), DOMAIN)
        self.assertEqual(b.email("northwind").received_at, utc(2026, 12, 2, 21, 14))
        self.assertEqual(b.email("klaus").received_at, utc(2026, 12, 2, 15, 35))
        self.assertEqual(b.meeting.start_local, datetime(2026, 12, 3, 14, 0))
        self.assertNotEqual(a.out_of_office.message, b.out_of_office.message)

    def test_summer_demo_date_uses_cest(self):
        nw = generate_m365(load_scenario(date(2027, 6, 10)), DOMAIN).email("northwind")
        self.assertEqual(nw.received_at, utc(2027, 6, 9, 20, 14))


class TeamsAndCalendarDescriptorTest(unittest.TestCase):
    def setUp(self):
        self.c = generate_m365(load_scenario(date(2026, 11, 26)), DOMAIN)

    def test_lukas_tells_jana_tailwind_max_6000_in_december(self):
        m = self.c.chat("lukas")
        self.assertEqual(m.sender_upn, "lukas.novak@mngenvmcap372348.onmicrosoft.com")
        self.assertEqual(m.recipient_upn, "jana.kralova@mngenvmcap372348.onmicrosoft.com")
        self.assertIn("Tailwind max 6 000 ks v prosinci", m.text)

    def test_martina_names_pavel_as_approver_in_chat_and_auto_reply(self):
        self.assertIn("Pavel Dvořák", self.c.chat("martina").text)
        ooo = self.c.out_of_office
        self.assertEqual(ooo.mailbox, "martina.horakova@mngenvmcap372348.onmicrosoft.com")
        self.assertIn("Pavel Dvořák", ooo.message)
        self.assertIn("4. 12. 2026", ooo.message)
        self.assertEqual(ooo.graph_body()["automaticRepliesSetting"]["externalAudience"], "none")

    def test_martina_chat_states_the_absolute_leave_end_because_chats_carry_the_seeding_time(self):
        # Work IQ cannot read another user's auto-reply, and Teams messages are timestamped when seeded, not on
        # the scenario date, so the chat itself must say until when she is away.
        self.assertIn("do 4. 12. 2026", self.c.chat("martina").text)
        self.assertNotIn("příští týden", self.c.chat("martina").text)

    def test_jana_organizes_porada_vedeni_today_14_00_with_pavel_and_lukas(self):
        m = self.c.meeting
        self.assertEqual(m.mailbox, "jana.kralova@mngenvmcap372348.onmicrosoft.com")
        self.assertEqual(m.subject, "Porada vedení")
        self.assertEqual(m.start_local, datetime(2026, 11, 26, 14, 0))
        self.assertEqual(sorted(m.attendee_upns), ["lukas.novak@mngenvmcap372348.onmicrosoft.com",
                                                   "pavel.dvorak@mngenvmcap372348.onmicrosoft.com"])
        body = m.graph_body()
        self.assertEqual(body["start"], {"dateTime": "2026-11-26T14:00:00", "timeZone": "Europe/Prague"})

    def test_all_recipients_are_demo_personas(self):
        personas = {f"{a}@{DOMAIN}".lower() for a in
                    ("jana.kralova", "lukas.novak", "martina.horakova", "pavel.dvorak")}
        self.assertLessEqual(self.c.internal_addresses, personas)


class M365ValidatorTest(unittest.TestCase):
    def test_shipped_m365_content_is_valid_for_several_dates(self):
        for d in (date(2026, 11, 26), date(2026, 11, 30), date(2027, 1, 4), date(2027, 6, 10)):
            with self.subTest(demo_date=d):
                self.assertEqual(validate(load_scenario(d)), [])

    def test_broken_m365_facts_are_each_named(self):
        cases = {
            "m365-lukas-tailwind-6000-december": lambda d: d["workiq"]["chats"]["lukas"].update(
                text="Tailwind zvládne 5 000 ks."),
            "m365-klaus-december-critical": lambda d: d["workiq"]["emails"]["klaus"].update(body="Dobrý den."),
            "m365-martina-deputy-pavel": lambda d: d["workiq"]["out_of_office"].update(message="Jsem pryč."),
            "m365-meeting-porada-today-14:00": lambda d: d["workiq"]["meeting"].update(subject="Porada"),
            "m365-meeting-attendees-pavel-lukas": lambda d: d["workiq"]["meeting"].update(attendees=["pavel"]),
            "m365-external-senders-fictional": lambda d: d["workiq"]["emails"]["klaus"].update(
                from_address="klaus.weber@fabrikam.com"),
            "m365-northwind-notice-delay-3-weeks": lambda d: d["workiq"]["emails"]["northwind"].update(
                body="Zpoždění 2 týdny."),
            "m365-martina-chat-cfo-limit": lambda d: d["workiq"]["chats"]["martina"].update(
                text="Nákupy nad 3 mil. Kč schvaluje {deputy_name}."),
            "m365-martina-chat-leave-covers-demo-date": lambda d: d["workiq"]["chats"]["martina"].update(
                text="Ahoj Jano, tento a příští týden jsem na dovolené. Nákupy nad {cfo_limit_mil} mil. Kč "
                     "schvaluje {deputy_name}."),
        }
        for fact, edit in cases.items():
            with self.subTest(fact=fact):
                self.assertIn(fact, {f.fact for f in validate(mutated(edit))})

    def test_missing_seed_field_is_a_named_failure(self):
        s = mutated(lambda d: d["workiq"]["meeting"].pop("subject"))
        self.assertEqual({f.fact for f in validate(s)}, {"m365-content-generates"})

    def test_capacity_stays_out_of_fabric_even_with_seed_content(self):
        s = load_scenario(date(2026, 11, 26))
        self.assertNotIn("emails", s.fabric_data.get("workiq", {}))


if __name__ == "__main__":
    unittest.main()
