import itertools
import re
import unittest
import urllib.parse
from datetime import date

from miq_demo import documents as docs
from miq_demo.identities import PERSONAS, ApiError
from miq_demo.scenario import load_scenario
from miq_demo.sharepoint import run_stage

DOMAIN = "MngEnvMCAP372348.onmicrosoft.com"


class FakeSharePoint:
    def __init__(self, team_delay=0, jana_blocked=False):
        self.ids = (f"id-{n}" for n in itertools.count(1))
        self.users = {f"{p.alias}@{DOMAIN}".lower(): next(self.ids) for p in PERSONAS}
        self.users["admin@" + DOMAIN.lower()] = next(self.ids)
        self.groups, self.items, self.writes = {}, {}, []
        self.team_delay, self.team_calls, self.jana_blocked = team_delay, 0, jana_blocked

    def sleep(self, _):
        pass

    def __call__(self, method, url, body=None, token="graph"):
        url = urllib.parse.unquote(url)
        if method != "GET":
            self.writes.append((method, url.split("?")[0]))
        path = url.removeprefix("https://graph.microsoft.com/v1.0")
        if m := re.fullmatch(r"/users/([^?]+)\?\$select=id", path):
            return {"id": self.users[m[1].lower()]}
        if path.startswith("/groups?$filter="):
            name = re.search(r"eq '(.*)'", path)[1]
            return {"value": [g for g in self.groups.values() if g["displayName"] == name]}
        if (method, path) == ("POST", "/groups"):
            g = dict(body, id=next(self.ids), resourceProvisioningOptions=[],
                     members={b.rsplit("/", 1)[1] for b in body["members@odata.bind"]})
            self.groups[g["id"]] = g
            return dict(g)
        if m := re.fullmatch(r"/groups/([^/]+)/members\?\$select=(id|userPrincipalName)", path):
            g = self.groups[m[1]]
            by_id = {v: k for k, v in self.users.items()}
            return {"value": [{"id": i, "userPrincipalName": by_id[i]} for i in g["members"]]}
        if m := re.fullmatch(r"/groups/([^/]+)/members/\$ref", path):
            self.groups[m[1]]["members"].add(body["@odata.id"].rsplit("/", 1)[1])
            return {}
        if m := re.fullmatch(r"/groups/([^/]+)\?\$select=resourceProvisioningOptions", path):
            return {"resourceProvisioningOptions": self.groups[m[1]]["resourceProvisioningOptions"]}
        if m := re.fullmatch(r"/groups/([^/]+)/team", path):
            self.team_calls += 1
            if self.team_calls <= self.team_delay:
                raise ApiError(404, "NotFound", "group not replicated")
            self.groups[m[1]]["resourceProvisioningOptions"] = ["Team"]
            return {}
        if re.fullmatch(r"/groups/[^/]+/sites/root\?.*", path):
            return {"id": "site-1", "webUrl": "https://x.sharepoint.com/sites/p"}
        if re.fullmatch(r"/groups/[^/]+/drive\?.*", path):
            return {"id": "drive-1", "webUrl": "https://x.sharepoint.com/sites/p/Shared Documents"}
        if m := re.fullmatch(r"/drives/drive-1/root:/([^:?]+)\?\$select=id,size", path):
            if m[1] not in self.items:
                raise ApiError(404, "itemNotFound", "")
            return dict(self.items[m[1]])
        if path.startswith("/drives/drive-1/root/children"):
            if token == "jana" and self.jana_blocked:
                raise ApiError(403, "accessDenied", "")
            return {"value": [dict(i, name=n) for n, i in self.items.items()]}
        if path == "/me?$select=userPrincipalName":
            return {"userPrincipalName": f"jana.kralova@{DOMAIN}".lower()}
        raise AssertionError(f"unrouted {method} {path}")

    def put(self, url, data, token):
        url = urllib.parse.unquote(url)
        self.writes.append(("PUT", url.split("?")[0]))
        assert "conflictBehavior=replace" in url
        name = re.search(r"root:/([^:]+):/content", url)[1]
        item = self.items.setdefault(name, {"id": next(self.ids)})
        item["size"] = len(data)
        return dict(item)


def run(fake, **kw):
    s = load_scenario(date(2026, 11, 26))
    kw.setdefault("files", docs.build_documents(s))
    return run_stage(fake, fake.put, s, fake.users["admin@" + DOMAIN.lower()], DOMAIN, sleep=fake.sleep, **kw)


class SharePointStageTest(unittest.TestCase):
    def test_creates_team_with_four_members_and_uploads_four_documents(self):
        fake = FakeSharePoint()
        r = run(fake)
        self.assertEqual(r["team"], "Contoso Moravia – Provoz")
        self.assertEqual(r["group"], "created")
        self.assertEqual(r["teamStatus"], "created")
        self.assertEqual(r["members"], sorted(f"{p.alias}@{DOMAIN}".lower() for p in PERSONAS))
        self.assertEqual(sorted(u["name"] for u in r["uploads"]), sorted(docs.FILENAMES))
        self.assertEqual(r["janaView"]["missing"], [])

    def test_rerun_creates_nothing_and_overwrites_files_in_place(self):
        fake = FakeSharePoint()
        first = run(fake)
        fake.writes.clear()
        second = run(fake)
        self.assertEqual((second["group"], second["teamStatus"]), ("exists", "exists"))
        self.assertEqual(len(fake.groups), 1)
        self.assertEqual({m for m, _ in fake.writes}, {"PUT"})
        self.assertTrue(all(u["action"] == "overwritten" and u["sameItem"] for u in second["uploads"]))
        self.assertEqual(sorted(u["itemId"] for u in first["uploads"]), sorted(u["itemId"] for u in second["uploads"]))
        self.assertEqual(second["library"]["duplicates"], [])
        self.assertEqual(len(fake.items), len(docs.FILENAMES))

    def test_pdfs_are_uploaded_alongside_docx_without_duplicates(self):
        fake = FakeSharePoint()
        files = {n: b"x" for n in docs.FILENAMES + docs.PDF_FILENAMES}
        run(fake, files=files)
        r = run(fake, files=files)
        self.assertEqual(len(fake.items), 2 * len(docs.FILENAMES))
        self.assertEqual(r["library"]["duplicates"], [])
        self.assertEqual(r["library"]["missing"], [])

    def test_missing_member_is_added_on_rerun(self):
        fake = FakeSharePoint()
        run(fake)
        group = next(iter(fake.groups.values()))
        group["members"].discard(fake.users[f"pavel.dvorak@{DOMAIN}".lower()])
        r = run(fake)
        self.assertEqual(r["membersAdded"], [f"pavel.dvorak@{DOMAIN}".lower()])
        self.assertEqual(len(r["members"]), 4)

    def test_teamify_retries_until_group_is_replicated(self):
        fake = FakeSharePoint(team_delay=3)
        self.assertEqual(run(fake)["teamStatus"], "created")
        self.assertEqual(fake.team_calls, 4)

    def test_jana_access_failure_is_reported_not_hidden(self):
        r = run(FakeSharePoint(jana_blocked=True))
        self.assertEqual(r["janaView"], {"error": "403 accessDenied"})

    def test_duplicate_groups_are_refused(self):
        fake = FakeSharePoint()
        run(fake)
        g = dict(next(iter(fake.groups.values())), id="dup")
        fake.groups["dup"] = g
        with self.assertRaises(ApiError):
            run(fake)


if __name__ == "__main__":
    unittest.main()
