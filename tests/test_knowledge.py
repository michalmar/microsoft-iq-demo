"""Offline tests for the #10 knowledge base stage (Search/Graph HTTP faked).

They validate code paths only; live evidence is recorded in docs/knowledge-base.md and issue #10.
"""
import json
import shutil
import unittest

from miq_demo import documents
from miq_demo.config import ConfigError, Settings
from miq_demo.knowledge import (KB_NAME, KS_INDEX, KS_SHAREPOINT, SEARCH_INDEX, SEMANTIC_CONFIG, SearchClient,
                                check_retrieval, chunks, document_stems, fetch_library, index_definition,
                                index_documents, index_source, knowledge_base, sharepoint_source, sync_documents,
                                sync_index, sync_sharepoint_source, upsert)
from unittest.mock import patch
from tests.test_documents import scenario

ENDPOINT = "https://srch.search.windows.net"
SETTINGS = Settings(project_endpoint="https://acct.services.ai.azure.com/api/projects/proj", chat_model="gpt-5.4")
ENV = {"MIQ_TEAM_SITE_URL": "https://t.sharepoint.com/sites/s", "MIQ_KB_READER_APP_ID": "app"}


class FakeSearch:
    """Search data plane: object definitions plus one index's documents."""

    def __init__(self):
        self.objects, self.docs, self.writes, self.keys = {}, {}, [], []

    def __call__(self, method, url, headers, body):
        path = url.removeprefix(ENDPOINT).partition("?")[0]
        payload = json.loads(body) if body else None
        if path.endswith("/docs/search"):
            return 200, {"value": [{"@search.score": 1.0, **d} for d in self.docs.values()]}
        if path.endswith("/docs/index"):
            self.keys.append(headers.get("api-key"))
            for a in payload["value"]:
                action = a.pop("@search.action")
                self.docs.pop(a["id"]) if action == "delete" else self.docs.__setitem__(a["id"], a)
            self.writes.append(("docs", len(payload["value"])))
            return 200, {"value": [{"key": a["id"], "status": True} for a in payload["value"]]}
        if method == "GET":
            obj = self.objects.get(path)
            return (200, {**obj, "@odata.etag": "x"}) if obj else (404, {})
        if method == "PUT":
            self.objects[path] = payload
            self.writes.append(path)
            return 200, payload
        raise AssertionError(f"unexpected {method} {url}")


class FakeSharePointSource:
    """Indexed SharePoint knowledge source: status, its generated indexer and index (chunks per library file)."""

    def __init__(self, indexed, *, last="2026-11-11T13:53:00Z", run_status=202, failed=0, polls_before_done=1):
        self.indexed, self.last, self.run_status, self.failed = list(indexed), last, run_status, failed
        self.library, self.polls, self.runs, self.pending = [], polls_before_done, 0, False

    def __call__(self, method, url, headers, body):
        path = url.removeprefix(ENDPOINT).partition("?")[0]
        if path == f"/knowledgesources/{KS_SHAREPOINT}" and method == "GET":
            return 200, {"name": KS_SHAREPOINT, "indexedSharePointParameters": {"createdResources": {
                "indexer": "ks-i", "index": "ks-x"}}}
        if path == f"/knowledgesources/{KS_SHAREPOINT}/status":
            if self.pending:
                self.polls -= 1
                if self.polls < 0:
                    self.pending, self.indexed, self.last = False, list(self.library), "2026-11-11T17:00:00Z"
                else:
                    return 200, {"currentSynchronizationState": {"startTime": "2026-11-11T17:00:00Z"},
                                 "lastSynchronizationState": {"startTime": self.last, "endTime": "x",
                                                              "itemsUpdatesProcessed": 8}}
            return 200, {"currentSynchronizationState": None, "lastSynchronizationState": {
                "startTime": self.last, "endTime": "x", "itemsUpdatesProcessed": 2, "itemsUpdatesFailed": self.failed}}
        if path == "/indexers/ks-i/run" and method == "POST":
            self.runs += 1
            self.pending = self.run_status in (202, 409)
            return self.run_status, None
        if path == "/indexes/ks-x/docs/search":
            return 200, {"value": [{"doc_url": f"/drives/b!d/root:/{n}"} for n in self.indexed for _ in range(2)]}
        raise AssertionError(f"unexpected {method} {url}")


class SharePointSyncTest(unittest.TestCase):
    FILES = [n for stem in document_stems() for n in (f"{stem}.docx", f"{stem}.pdf")]

    def sync(self, fake, **kw):
        return sync_sharepoint_source(SearchClient(ENDPOINT, lambda: "t", fake), KS_SHAREPOINT, self.FILES,
                                      sleep=lambda _: None, **kw)

    def test_new_library_file_is_ingested_by_a_triggered_incremental_sync(self):
        fake = FakeSharePointSource(self.FILES[:8])
        fake.library = self.FILES
        r = self.sync(fake)
        self.assertEqual(fake.runs, 1)
        self.assertEqual((r["indexedFiles"], r["missing"], r["synchronizationStart"]),
                         (len(self.FILES), [], "2026-11-11T17:00:00Z"))

    def test_sync_already_running_is_refused_as_possibly_stale(self):
        # It may have started before the upload, so overwritten content with matching names could be old.
        fake = FakeSharePointSource(self.FILES, run_status=409)
        fake.library = self.FILES
        with self.assertRaisesRegex(ConfigError, "already running"):
            self.sync(fake)

    def test_stale_synchronization_is_not_accepted(self):
        fake = FakeSharePointSource(self.FILES[:8], polls_before_done=10**6)
        clock = iter(range(0, 10**6, 100))
        with self.assertRaisesRegex(ConfigError, "still ingesting"):
            self.sync(fake, timeout=500, clock=lambda: next(clock))

    def test_file_missing_from_the_index_is_named(self):
        fake = FakeSharePointSource(self.FILES[:8])
        fake.library = self.FILES[:9]
        with self.assertRaisesRegex(ConfigError, self.FILES[9]):
            self.sync(fake)

    def test_failed_items_are_refused(self):
        fake = FakeSharePointSource(self.FILES, failed=1)
        fake.library = self.FILES
        with self.assertRaisesRegex(ConfigError, "failed to ingest"):
            self.sync(fake)


class IndexSyncLibraryTest(unittest.TestCase):
    ENV = {"MIQ_TEAM_DRIVE_ID": "d", "MIQ_KB_READER_APP_ID": "a", "MIQ_KB_READER_CLIENT_SECRET": "s",
           "AZURE_AI_SEARCH_NAME": "srch"}
    FILES = [n for stem in document_stems() for n in (f"{stem}.docx", f"{stem}.pdf")]

    def sync(self, names):
        lib = [{"name": n, "url": f"https://t/{n}", "data": b""} for n in names]
        with patch("miq_demo.knowledge.fetch_library", return_value=lib), \
                patch("miq_demo.knowledge.app_token", return_value="t"), \
                patch("miq_demo.knowledge.admin_key", return_value=lambda: "k"), \
                patch("miq_demo.knowledge.index_documents", return_value=[]), \
                patch("miq_demo.knowledge.sync_documents", return_value={"result": "unchanged"}):
            return sync_index(SETTINGS, self.ENV, SearchClient(ENDPOINT, lambda: "t", FakeSearch()), lambda: "t",
                              expected=self.FILES)

    def test_exact_expected_files_are_synced(self):
        self.assertEqual(self.sync(self.FILES)["indexDocuments"], {"result": "unchanged"})

    def test_unrelated_files_with_the_same_count_are_refused(self):
        names = [n.replace("05-nakupni-pozadavek-k200", "unrelated-document") for n in self.FILES]
        with self.assertRaisesRegex(ConfigError, "05-nakupni-pozadavek-k200.docx"):
            self.sync(names)

    def test_extra_or_duplicate_files_are_refused(self):
        for names in (self.FILES + ["extra.docx"], self.FILES[:-1] + self.FILES[:1]):
            with self.assertRaises(ConfigError):
                self.sync(names)


def library():
    files = documents.build_all(scenario())
    return [{"name": n, "url": f"https://t.sharepoint.com/sites/s/Shared%20Documents/{n}", "data": b}
            for n, b in files.items()]


@unittest.skipUnless(shutil.which("pdftotext"), "poppler pdftotext required")
class IndexFallbackTest(unittest.TestCase):
    def test_each_original_file_becomes_a_document_with_its_own_name_and_url(self):
        docs = index_documents(library())
        self.assertEqual(sorted({d["title"] for d in docs}), sorted(f["name"] for f in library()))
        self.assertEqual(len({d["title"] for d in docs}), 2 * len(documents.FILENAMES))
        self.assertTrue(all(d["url"].endswith(d["title"]) for d in docs))
        fabrikam = " ".join(d["content"] for d in docs if d["title"] == "01-ramcova-smlouva-fabrikam.pdf")
        self.assertIn("Čl. III – Smluvní pokuta", fabrikam)  # text taken from the file, not a summary

    def test_sync_pushes_once_then_is_unchanged_and_removes_stale_documents(self):
        fake, keys = FakeSearch(), []
        search = SearchClient(ENDPOINT, lambda: "t", fake)
        docs = index_documents(library())
        first = sync_documents(search, docs, lambda: keys.append(1) or "k")
        self.assertEqual((first["uploaded"], first["deleted"], first["result"]), (len(docs), 0, "updated"))
        again = sync_documents(search, docs, lambda: keys.append(1) or "k")
        self.assertEqual(again["result"], "unchanged")
        self.assertEqual(len(keys), 1, "the admin key is only read when documents must be written")
        stale = sync_documents(search, docs[1:], lambda: "k")
        self.assertEqual((stale["uploaded"], stale["deleted"]), (0, 1))
        self.assertEqual(set(fake.docs), {d["id"] for d in docs[1:]})


class DefinitionsTest(unittest.TestCase):
    def test_chunks_never_cut_lines_and_respect_the_limit(self):
        text = "\n".join(f"řádek {i} " + "x" * 30 for i in range(20))
        parts = chunks(text, limit=100)
        self.assertTrue(all(len(p) <= 100 for p in parts))
        self.assertEqual("\n".join(parts), text)

    def test_index_source_points_at_the_index_and_its_semantic_configuration(self):
        idx, ks = index_definition(), index_source()
        self.assertEqual(idx["semantic"]["configurations"][0]["name"], SEMANTIC_CONFIG)
        self.assertEqual([f["name"] for f in idx["fields"] if f["key"]], ["id"])
        p = ks["searchIndexParameters"]
        self.assertEqual((ks["kind"], p["searchIndexName"], p["semanticConfigurationName"]),
                         ("searchIndex", SEARCH_INDEX, SEMANTIC_CONFIG))
        self.assertEqual({f["name"] for f in p["sourceDataFields"]}, {"title", "url", "content"})

    def test_switching_source_keeps_kb_name_and_gpt41(self):
        a, b = knowledge_base(SETTINGS, ENV, KS_SHAREPOINT), knowledge_base(SETTINGS, ENV, KS_INDEX)
        self.assertEqual((a["name"], b["name"]), (KB_NAME, KB_NAME))
        self.assertEqual([s["name"] for s in b["knowledgeSources"]], [KS_INDEX])
        self.assertEqual({k: v for k, v in a.items() if k != "knowledgeSources"},
                         {k: v for k, v in b.items() if k != "knowledgeSources"})
        self.assertEqual(b["models"][0]["azureOpenAIParameters"]["deploymentId"], "gpt-4.1")

    def test_other_synthesis_model_is_refused(self):
        with self.assertRaises(ConfigError):
            knowledge_base(SETTINGS, ENV | {"KB_MODEL_DEPLOYMENT": "gpt-5-mini"}, KS_INDEX)

    def test_upsert_ignores_service_defaults_and_redacted_secret(self):
        fake = FakeSearch()
        search = SearchClient(ENDPOINT, lambda: "t", fake)
        body = sharepoint_source(SETTINGS, ENV, "secret")
        self.assertEqual(upsert(search, "knowledgesources", body), "created")
        stored = fake.objects[f"/knowledgesources/{KS_SHAREPOINT}"]
        stored["indexedSharePointParameters"]["connectionString"] = "<redacted>"
        self.assertEqual(upsert(search, "knowledgesources", body), "unchanged")
        self.assertEqual(upsert(search, "indexes", index_definition()), "created")
        self.assertEqual(upsert(search, "indexes", index_definition()), "unchanged")

    def test_fetch_library_lists_files_only(self):
        def transport(method, url, headers, body):
            self.assertTrue(headers["Authorization"].endswith("tok"))
            return 200, {"value": [{"id": "1", "name": "a.pdf", "webUrl": "https://t/a.pdf", "file": {}},
                                   {"id": "2", "name": "Forms", "webUrl": "https://t/Forms", "folder": {}}]}
        files = fetch_library(lambda: "tok", "drv", transport, download=lambda url, h: b"%PDF-" + url.encode())
        self.assertEqual([(f["name"], f["url"]) for f in files], [("a.pdf", "https://t/a.pdf")])
        self.assertTrue(files[0]["data"].endswith(b"/drives/drv/items/1/content"))


class RetrievalCheckTest(unittest.TestCase):
    def test_cited_answer_with_original_document_reference_passes(self):
        resp = {"response": [{"content": [{"text": "Pokuta 0,5 % [01-ramcova-smlouva-fabrikam.pdf, Čl. III]"}]}],
                "references": [{"sourceData": {"title": "01-ramcova-smlouva-fabrikam.pdf"}}]}
        r = check_retrieval(resp, document_stems())
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["cited_documents"], ["01-ramcova-smlouva-fabrikam"])

    def test_fabricated_inline_citation_with_an_unrelated_real_reference_fails(self):
        r = check_retrieval({"response": [{"content": [{"text": "Tvrzení [vymysleny-dokument, článek 99]."}]}],
                             "references": [{"url": "https://example.invalid/01-ramcova-smlouva-fabrikam.docx"}]},
                            document_stems())
        self.assertFalse(r["ok"])
        self.assertTrue(any("vymysleny-dokument" in f for f in r["failures"]), r)

    def test_one_fabricated_citation_beside_a_real_one_fails(self):
        r = check_retrieval({"response": [{"content": [{"text": "A [01-ramcova-smlouva-fabrikam.pdf, čl. II]. "
                                                                 "B [02-smlouva-northwind.pdf, čl. III]."}]}],
                             "references": [{"sourceData": {"title": "01-ramcova-smlouva-fabrikam.pdf"}}]},
                            document_stems())
        self.assertFalse(r["ok"])
        self.assertTrue(any("02-smlouva-northwind" in f for f in r["failures"]), r)

    def test_ref_id_markers_must_resolve_to_a_returned_document_reference(self):
        refs = [{"id": "0", "docUrl": "https://t.sharepoint.com/s/01-ramcova-smlouva-fabrikam.docx"},
                {"id": "1", "docUrl": "https://t.sharepoint.com/s/neznamy.txt"}]
        ok = check_retrieval({"response": [{"content": [{"text": "Lhůta 24 h[ref_id:0]."}]}], "references": refs},
                             document_stems())
        self.assertTrue(ok["ok"], ok)
        for marker in ("[ref_id:1]", "[ref_id:7]"):
            bad = check_retrieval({"response": [{"content": [{"text": f"Lhůta 24 h[ref_id:0]{marker}."}]}],
                                   "references": refs}, document_stems())
            self.assertFalse(bad["ok"], marker)

    SNIPPET_REF = {"id": "2", "docUrl": "/drives/b!x/root:/01-ramcova-smlouva-fabrikam.docx",
                   "sourceData": {"snippet": "Rámcová kupní smlouva č. RS-FAB-2024/017\nČl. II – Dodací lhůty"}}

    def test_document_number_citation_resolves_through_returned_source_snippet(self):
        r = check_retrieval({"response": [{"content": [{"text": "Lhůta 24 h [Rámcová kupní smlouva č. "
                                                                 "RS-FAB-2024/017, Čl. II]."}]}],
                             "references": [self.SNIPPET_REF]}, document_stems())
        self.assertTrue(r["ok"], r)

    def test_document_number_absent_from_returned_sources_fails(self):
        for cite in ("[Rámcová kupní smlouva č. RS-XYZ-2099/001, Čl. II]", "[Smlouva č. RS-FAB-2024/017, Čl. II]"):
            refs = [self.SNIPPET_REF] if "XYZ" in cite else [
                {"id": "0", "docUrl": "/drives/b!x/root:/02-smlouva-northwind.docx",
                 "sourceData": {"snippet": "Rámcová kupní smlouva č. RS-NWC-2023/044"}}]
            r = check_retrieval({"response": [{"content": [{"text": f"Lhůta 24 h {cite}."}]}], "references": refs},
                                document_stems())
            self.assertFalse(r["ok"], cite)

    def test_uncited_or_unreferenced_answer_fails(self):
        r = check_retrieval({"response": [{"content": [{"text": "Pokuta 0,5 %."}]}], "references": []},
                            document_stems())
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["failures"]), 2)

    def test_retrieve_requests_reference_source_data_for_active_sources(self):
        sent = []
        SearchClient(ENDPOINT, lambda: "t", lambda m, u, h, b: (sent.append(json.loads(b)) or (200, {}))) \
            .retrieve("kb", "q", ["ks-contoso-index"])
        self.assertEqual(sent[0]["knowledgeSourceParams"], [{"knowledgeSourceName": "ks-contoso-index",
                                                             "kind": "searchIndex",
                                                             "includeReferenceSourceData": True}])


if __name__ == "__main__":
    unittest.main()
