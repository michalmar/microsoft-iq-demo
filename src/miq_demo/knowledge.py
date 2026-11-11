"""Foundry IQ knowledge base stage (#10): contract documents for karel-v2.

One knowledge base (``kb-contoso-moravia``) over one of two knowledge sources built from the *same* #9 documents:

* ``sharepoint`` (primary): an indexed SharePoint knowledge source over the team-site library, read by the
  ``miq-demo-kb-reader`` app (application permissions from #4; its secret is read from ``.env.apps``).
* ``index`` (fallback): a search-index knowledge source over ``idx-contoso-dokumenty``, a plain-text index on the
  same (Basic) Search service into which this stage pushes the text of the very same files, downloaded from the
  library with ``miq-demo-kb-reader``. Each indexed document keeps its original file name and SharePoint URL, so
  citations point at the real documents.

The fallback was originally specified as Azure Blob (#10); the user replaced it with this pushed index because a
blob source cannot reach the policy-locked storage account (public network access forced to Disabled) without an
S2 Search tier plus private networking.

The knowledge base synthesizes answers with ``gpt-4.1`` (``KB_MODEL_DEPLOYMENT``). Switching the source re-PUTs
the knowledge base under the same name, so its MCP endpoint, the ``foundry-iq-kb`` project connection and the
agents stay untouched. Search REST ``2026-08-01-preview`` (answer synthesis is preview-only).

    python -m miq_demo.knowledge [--source sharepoint|index] [--skip-wait] [--check]

Idempotent: role assignments, the index, its documents, knowledge sources and the knowledge base are only written
when they differ. Pushing documents needs index write access; to avoid a new role grant the push uses the Search
admin key read through ARM at run time (kept in memory, never written or printed).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import quote

from miq_demo.config import ConfigError, Settings, current_account, load_environment, load_settings, verify_target
from miq_demo.documents import FILENAMES
from miq_demo.docx_writer import extract_text
from miq_demo.foundry import (ARM_RESOURCE, FoundryError, Transport, az_cli_token, project_arm_id,
                              urllib_transport)

SEARCH_API = "2026-08-01-preview"
SEARCH_RESOURCE = "https://search.azure.com"
SEARCH_AUDIENCE = "https://search.azure.com/"
ROLE_API = "2022-04-01"
ARM_SEARCH_API = "2025-05-01"

KB_NAME = "kb-contoso-moravia"
KS_SHAREPOINT = "ks-contoso-sharepoint"
KS_INDEX = "ks-contoso-index"
SEARCH_INDEX = "idx-contoso-dokumenty"
SEMANTIC_CONFIG = "dokumenty"
SOURCES = {"sharepoint": KS_SHAREPOINT, "index": KS_INDEX}
SOURCE_KINDS = {KS_SHAREPOINT: "indexedSharePoint", KS_INDEX: "searchIndex"}
GRAPH = "https://graph.microsoft.com/v1.0"
MAX_CHUNK = 4000  # characters per indexed chunk; the #9 documents are far smaller, so one chunk per file

# Built-in role definition ids.
COGNITIVE_SERVICES_USER = "a97b65f3-24c7-4388-baec-2e87135dc908"
SEARCH_INDEX_DATA_READER = "1407120a-92aa-4202-b7e9-c0e197c71c8f"

# Generic retrieval behaviour only: no scenario facts (they must come from the documents).
ANSWER_INSTRUCTIONS = (
    "Odpovídej česky, stručně a jen z načtených dokumentů. U každého tvrzení uveď název dokumentu a článek "
    "nebo oddíl, ze kterého pochází. Uváděj jen dokumenty, které byly skutečně načteny; nikdy si nevymýšlej název "
    "dokumentu ani článku. Když nebyl načten žádný dokument nebo dokumenty odpověď neobsahují, řekni jen to."
)
# Describes document types only (source selection uses it); the facts themselves stay in the documents.
SOURCE_CONTENTS = ("Firemní dokumenty Contoso Moravia: rámcové kupní smlouvy s odběrateli a dodavateli (lhůty, smluvní "
                   "pokuty, vyšší moc, poddodavatelé), interní směrnice (nouzové nákupy, schvalovací limity a "
                   "oprávnění), registr kvalifikovaných dodavatelů a nákupní požadavky oddělení nákupu "
                   "(požadované komponenty a množství)")
# Without this the planner sometimes answers short questions without querying any source (observed live).
RETRIEVAL_INSTRUCTIONS = ("Na každý dotaz vždy prohledej znalostní zdroj se smlouvami, směrnicemi, registrem dodavatelů "
                          "a nákupními požadavky; neodpovídej bez vyhledání v dokumentech.")
CHECK_QUESTION = ("Jaká je lhůta pro písemné oznámení odběrateli při zpoždění dodávky, jaká je smluvní pokuta "
                  "a její strop, kdo schvaluje nouzový nákup a do kdy musí dodavatel doložit vyšší moc?")

Token = Callable[[], str]


class SearchClient:
    """Azure AI Search data plane (knowledge sources/bases, indexers) with an Entra token."""

    def __init__(self, endpoint: str, token: Token, transport: Transport = urllib_transport):
        self.endpoint = endpoint.rstrip("/")
        self._token = token
        self._transport = transport

    def call(self, method: str, path: str, body: dict | None = None, ok_404: bool = False) -> Any:
        headers = {"Authorization": f"Bearer {self._token()}", "Content-Type": "application/json"}
        data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
        status, payload = self._transport(method, f"{self.endpoint}{path}?api-version={SEARCH_API}", headers, data)
        if ok_404 and status == 404:
            return None
        if status >= 300:
            raise FoundryError(status, payload, f"{method} {path}")
        return payload

    def get(self, kind: str, name: str) -> dict | None:
        return self.call("GET", f"/{kind}/{quote(name)}", ok_404=True)

    def put(self, kind: str, name: str, body: dict) -> Any:
        return self.call("PUT", f"/{kind}/{quote(name)}", body)

    def status(self, source: str) -> dict:
        return self.call("GET", f"/knowledgesources/{quote(source)}/status")

    def retrieve(self, kb: str, question: str, sources: list[str] = ()) -> dict:
        """``sources`` (active knowledge source names) get ``includeReferenceSourceData`` so references carry the
        returned source snippet that inline citations can be verified against."""
        body: dict[str, Any] = {
            "messages": [{"role": "user", "content": [{"type": "text", "text": question}]}],
            "includeActivity": True,
        }
        params = [{"knowledgeSourceName": s, "kind": SOURCE_KINDS[s], "includeReferenceSourceData": True}
                  for s in sources if s in SOURCE_KINDS]
        if params:
            body["knowledgeSourceParams"] = params
        return self.call("POST", f"/knowledgebases/{quote(kb)}/retrieve", body)

    def documents(self, index: str) -> list[dict]:
        found = self.call("POST", f"/indexes/{quote(index)}/docs/search", {"search": "*", "top": 1000})
        return [{k: v for k, v in d.items() if not k.startswith("@")} for d in found.get("value", [])]

    def push(self, index: str, actions: list[dict], api_key: str) -> Any:
        """Document writes with the admin key (``call`` uses the Entra token, which has read-only data roles)."""
        headers = {"api-key": api_key, "Content-Type": "application/json"}
        status, payload = self._transport("POST", f"{self.endpoint}/indexes/{quote(index)}/docs/index"
                                                  f"?api-version={SEARCH_API}", headers,
                                          json.dumps({"value": actions}, ensure_ascii=False).encode())
        if status >= 300 or any(not r.get("status") for r in (payload or {}).get("value", [])):
            raise FoundryError(status, payload, f"index documents into {index}")
        return payload


def openai_endpoint(settings: Settings) -> str:
    account = settings.project_endpoint.split("//", 1)[1].split(".", 1)[0]
    return f"https://{account}.openai.azure.com"


def _model(settings: Settings, deployment: str) -> dict[str, Any]:
    return {"kind": "azureOpenAI", "azureOpenAIParameters": {
        "resourceUri": openai_endpoint(settings), "deploymentId": deployment, "modelName": deployment}}


def _ingestion(settings: Settings, env: Mapping[str, str]) -> dict[str, Any]:
    return {"embeddingModel": _model(settings, env.get("EMBEDDING_MODEL_DEPLOYMENT", "text-embedding-3-large")),
            "contentExtractionMode": "minimal", "disableImageVerbalization": True,
            "ingestionPermissionOptions": []}


def kb_model(env: Mapping[str, str]) -> str:
    model = env.get("KB_MODEL_DEPLOYMENT", "gpt-4.1")
    if model != "gpt-4.1":
        raise ConfigError(f"KB_MODEL_DEPLOYMENT={model!r}: the knowledge base must synthesize answers with gpt-4.1 (#10)")
    return model


def sharepoint_source(settings: Settings, env: Mapping[str, str], secret: str) -> dict[str, Any]:
    """Indexed SharePoint knowledge source over the team-site library, app-only via miq-demo-kb-reader."""
    site, app = env.get("MIQ_TEAM_SITE_URL"), env.get("MIQ_KB_READER_APP_ID")
    if not (site and app):
        raise ConfigError("MIQ_TEAM_SITE_URL / MIQ_KB_READER_APP_ID missing: run identities (#4) and sharepoint (#9)")
    if not secret:
        raise ConfigError("MIQ_KB_READER_CLIENT_SECRET missing from .env.apps (written by #4)")
    conn = (f"SharePointOnlineEndpoint={site};ApplicationId={app};ApplicationSecret={secret};"
            f"TenantId={settings.tenant_id}")
    return {"name": KS_SHAREPOINT, "kind": "indexedSharePoint",
            "description": f"{SOURCE_CONTENTS} (SharePoint knihovna týmu Provoz).",
            "indexedSharePointParameters": {"connectionString": conn, "containerName": "defaultSiteLibrary",
                                            "ingestionParameters": _ingestion(settings, env)}}


def index_definition() -> dict[str, Any]:
    """Plain-text index with a semantic configuration (what a search-index knowledge source requires)."""
    def field(name: str, **kw: Any) -> dict[str, Any]:
        return {"name": name, "type": "Edm.String", "searchable": False, "filterable": False, "retrievable": True,
                "sortable": False, "facetable": False, "key": False} | kw
    return {"name": SEARCH_INDEX,
            "fields": [field("id", key=True, filterable=True),
                       field("title", searchable=True, analyzer="cs.microsoft"),
                       field("url"),
                       field("content", searchable=True, analyzer="cs.microsoft")],
            "semantic": {"defaultConfiguration": SEMANTIC_CONFIG, "configurations": [{
                "name": SEMANTIC_CONFIG, "prioritizedFields": {
                    "titleField": {"fieldName": "title"},
                    "prioritizedContentFields": [{"fieldName": "content"}]}}]}}


def index_source() -> dict[str, Any]:
    return {"name": KS_INDEX, "kind": "searchIndex",
            "description": f"{SOURCE_CONTENTS} (záložní kopie týchž dokumentů v indexu Azure AI Search).",
            "searchIndexParameters": {"searchIndexName": SEARCH_INDEX, "semanticConfigurationName": SEMANTIC_CONFIG,
                                      "searchFields": [{"name": "content"}, {"name": "title"}],
                                      "sourceDataFields": [{"name": "title"}, {"name": "url"}, {"name": "content"}]}}


# -- fallback content: the same SharePoint files, as text -----------------------------------------

def docx_text(data: bytes) -> str:
    return "\n".join(line.strip() for line in extract_text(data).splitlines() if line.strip())


def pdf_text(data: bytes) -> str:
    if not shutil.which("pdftotext"):
        raise ConfigError("pdftotext (poppler) is required to index the PDF documents")
    out = subprocess.run(["pdftotext", "-layout", "-", "-"], input=data, capture_output=True, check=True).stdout
    lines = [re.sub(r"\s{2,}", " | ", line.strip()) for line in out.decode("utf-8").replace("\u00a0", " ").splitlines()]
    return "\n".join(line for line in lines if line)


def document_text(name: str, data: bytes) -> str:
    if name.lower().endswith(".docx"):
        return docx_text(data)
    if name.lower().endswith(".pdf"):
        return pdf_text(data)
    raise ConfigError(f"unsupported document type: {name}")


def chunks(text: str, limit: int = MAX_CHUNK) -> list[str]:
    """Split on line boundaries into pieces of at most ``limit`` characters (lines are never cut)."""
    out: list[str] = []
    for line in text.splitlines():
        if out and len(out[-1]) + 1 + len(line) <= limit:
            out[-1] += "\n" + line
        else:
            out.append(line)
    return out


def index_documents(files: list[dict[str, Any]]) -> list[dict[str, str]]:
    """``files``: ``{"name", "url", "data"}`` as downloaded; one search document per chunk."""
    docs = []
    for f in sorted(files, key=lambda f: f["name"]):
        for i, part in enumerate(chunks(document_text(f["name"], f["data"]))):
            docs.append({"id": f"{re.sub(r'[^A-Za-z0-9_-]', '_', f['name'])}-{i}", "title": f["name"],
                         "url": f["url"], "content": part})
    return docs


def fetch_library(token: Token, drive_id: str, transport: Transport = urllib_transport,
                  download: Callable[[str, dict[str, str]], bytes] | None = None) -> list[dict[str, Any]]:
    """The files in the team-site library (name, SharePoint web URL, bytes), read as ``miq-demo-kb-reader``."""
    def fetch(url: str, headers: dict[str, str]) -> bytes:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
            return r.read()
    download = download or fetch
    headers = {"Authorization": "Bearer " + token()}
    status, listing = transport("GET", f"{GRAPH}/drives/{drive_id}/root/children?$select=id,name,webUrl,file&$top=200",
                                headers, None)
    if status >= 300:
        raise FoundryError(status, listing, "list the team-site library")
    return [{"name": i["name"], "url": i["webUrl"],
             "data": download(f"{GRAPH}/drives/{drive_id}/items/{i['id']}/content", headers)}
            for i in listing.get("value", []) if "file" in i]


def app_token(tenant: str, client_id: str, secret: str, scope: str = "https://graph.microsoft.com/.default",
              transport: Transport = urllib_transport) -> Token:
    def get() -> str:
        body = urllib.parse.urlencode({"client_id": client_id, "client_secret": secret, "scope": scope,
                                       "grant_type": "client_credentials"}).encode()
        status, payload = transport("POST", f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
                                    {"Content-Type": "application/x-www-form-urlencoded"}, body)
        if status >= 300:
            raise FoundryError(status, {"error": (payload or {}).get("error")}, "miq-demo-kb-reader token")
        return payload["access_token"]
    return get


def sync_documents(search: SearchClient, docs: list[dict[str, str]], api_key: Callable[[], str]) -> dict[str, Any]:
    """Make the index hold exactly ``docs``: upload new/changed ones, delete stale ones, else touch nothing."""
    current = {d["id"]: d for d in search.documents(SEARCH_INDEX)}
    wanted = {d["id"]: d for d in docs}
    upload = [{"@search.action": "mergeOrUpload", **d} for k, d in wanted.items() if current.get(k) != d]
    delete = [{"@search.action": "delete", "id": k} for k in current if k not in wanted]
    if upload or delete:
        search.push(SEARCH_INDEX, upload + delete, api_key())
    return {"documents": len(wanted), "uploaded": len(upload), "deleted": len(delete),
            "result": "unchanged" if not (upload or delete) else "updated"}


def admin_key(transport: Transport, token: Token, search_id: str) -> Callable[[], str]:
    def get() -> str:
        status, payload = transport("POST", f"{ARM_RESOURCE}{search_id}/listAdminKeys?api-version={ARM_SEARCH_API}",
                                    {"Authorization": "Bearer " + token()}, None)
        if status >= 300:
            raise FoundryError(status, {"error": (payload or {}).get("error")}, "list Search admin keys")
        return payload["primaryKey"]
    return get


def knowledge_base(settings: Settings, env: Mapping[str, str], source: str) -> dict[str, Any]:
    return {"name": KB_NAME,
            "description": f"{SOURCE_CONTENTS}. Zdroj pro všechny dotazy agenta Karel na smlouvy a firemní pravidla.",
            "knowledgeSources": [{"name": source}],
            "models": [_model(settings, kb_model(env))],
            "outputMode": "answerSynthesis",
            # "low" still skipped the search for some short questions and answered from nothing (observed live).
            "retrievalReasoningEffort": {"kind": "medium"},
            "retrievalInstructions": RETRIEVAL_INSTRUCTIONS,
            "answerInstructions": ANSWER_INSTRUCTIONS}


def mcp_endpoint(search_endpoint: str, kb: str = KB_NAME) -> str:
    return f"{search_endpoint.rstrip('/')}/knowledgebases/{kb}/mcp?api-version={SEARCH_API}"


# -- idempotent writes -----------------------------------------------------------------------------

_SECRET_KEYS = {"connectionString"}


def _subset(wanted: Any, current: Any) -> bool:
    """Every non-secret value we set is present (the service adds defaults and redacts secrets)."""
    if isinstance(wanted, dict):
        return isinstance(current, dict) and all(
            k in _SECRET_KEYS or _subset(v, current.get(k)) for k, v in wanted.items())
    if isinstance(wanted, list):
        return isinstance(current, list) and len(wanted) == len(current) and all(
            _subset(w, c) for w, c in zip(wanted, current))
    return wanted == current


def upsert(search: SearchClient, kind: str, body: dict[str, Any]) -> str:
    current = search.get(kind, body["name"])
    if current is not None and _subset(body, current):
        return "unchanged"
    search.put(kind, body["name"], body)
    return "created" if current is None else "updated"


def ensure_source(search: SearchClient, body: dict[str, Any]) -> str:
    """Create, or re-PUT only when a non-secret setting drifted (a re-PUT re-sends the secret and may re-ingest)."""
    return upsert(search, "knowledgesources", body)


def sync_sharepoint_source(search: SearchClient, source: str, files: list[str], *, timeout: float = 1800,
                           sleep: Callable[[float], None] = time.sleep,
                           clock: Callable[[], float] = time.monotonic) -> dict:
    """Run the source's generated indexer, wait for a synchronization newer than the one seen before the trigger,
    then require every library file in the generated index.

    Synchronizations are incremental (``itemsUpdatesProcessed`` counts only changed items) and the schedule is
    daily, so a newly uploaded file is ingested only by a triggered run and completeness is read from the index.
    """
    created = ((search.get("knowledgesources", source) or {}).get("indexedSharePointParameters") or {}).get(
        "createdResources") or {}
    if not (created.get("indexer") and created.get("index")):
        raise ConfigError(f"knowledge source {source} reports no generated indexer/index yet")
    before = (search.status(source).get("lastSynchronizationState") or {}).get("startTime")
    try:
        search.call("POST", f"/indexers/{quote(created['indexer'])}/run")
    except FoundryError as e:
        if e.status == 409:  # it may have started before the upload: overwritten content could be stale
            raise ConfigError(f"knowledge source {source}: a synchronization is already running and may predate the "
                              "upload; freshness cannot be confirmed, re-run when it has finished") from e
        raise
    deadline = clock() + timeout
    while True:
        status = search.status(source)
        last = status.get("lastSynchronizationState") or {}
        if last.get("endTime") and last.get("startTime") != before and not status.get("currentSynchronizationState"):
            break
        if clock() > deadline:
            raise ConfigError(f"knowledge source {source} still ingesting after {timeout}s: {json.dumps(status)[:800]}")
        sleep(30)
    failed = int(last.get("itemsUpdatesFailed") or 0)
    if failed:
        raise ConfigError(f"knowledge source {source}: {failed} item(s) failed to ingest: {json.dumps(status)[:800]}")
    chunks_ = search.call("POST", f"/indexes/{quote(created['index'])}/docs/search",
                          {"search": "*", "select": "doc_url", "top": 1000})["value"]
    indexed = {urllib.parse.unquote(str(c.get("doc_url", "")).rsplit("/", 1)[-1]) for c in chunks_}
    missing = sorted(set(files) - indexed)
    if missing:
        raise ConfigError(f"knowledge source {source} has not indexed {missing}: re-run sharepoint (#9)")
    return {"source": source, "synchronizationStart": last["startTime"], "itemsUpdatesProcessed":
            last.get("itemsUpdatesProcessed"), "itemsFailed": failed, "indexedFiles": len(set(files) & indexed),
            "missing": missing}


# -- direct retrieval check ------------------------------------------------------------------------

_CITATION = re.compile(r"\[([^\]]*\w[^\]]*)\]")
_REF_ID = re.compile(r"ref_id:\s*(\w+)")
# Document numbers such as RS-FAB-2024/017 or SM-NAK-07, as printed in the generated #9 documents.
_DOC_NUMBER = re.compile(r"\b[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]{2,}(?:-[A-Z0-9]+)+(?:/\d+)?\b")


def _linked(ref: dict[str, Any], documents: list[str]) -> list[str]:
    text = json.dumps(ref, ensure_ascii=False)
    return [d for d in documents if d in text]


def check_retrieval(response: dict[str, Any], documents: list[str]) -> dict[str, Any]:
    """The KB answered with inline citations that each resolve to a returned reference of a real #9 document.

    ``[document, article]`` must name a document that a returned reference links to; ``[ref_id:n]`` must name a
    returned reference that links to a document. Any unresolved citation fails, even beside a valid one.
    """
    answer = "\n".join(c.get("text", "") for m in response.get("response") or [] for c in m.get("content") or [])
    refs = response.get("references") or []
    cited = sorted({d for r in refs for d in _linked(r, documents)})
    by_id = {str(r.get("id")): r for r in refs if r.get("id") is not None}
    failures, resolved = [], []
    if not answer.strip():
        failures.append("knowledge base returned no synthesized answer")
    if not refs:
        failures.append("knowledge base returned no references")
    elif not cited:
        failures.append("no reference points to a generated contract/directive document")
    for inner in _CITATION.findall(answer):
        ids = _REF_ID.findall(inner)
        if ids:
            for n in ids:
                linked = _linked(by_id[n], documents) if n in by_id else []
                if linked:
                    resolved.extend(linked)
                else:
                    failures.append(f"citation [ref_id:{n}] does not resolve to a returned document reference")
            continue
        named = [d for d in documents if d in inner]
        numbers = [] if named else _DOC_NUMBER.findall(inner)
        # A document number resolves only via a returned reference that is itself a #9 document and whose
        # returned content (source snippet, title, URL) carries that number.
        by_number = [_linked(r, documents) for n in numbers for r in refs
                     if n in json.dumps(r, ensure_ascii=False) and _linked(r, documents)]
        if named and all(d in cited for d in named):
            resolved.extend(named)
        elif numbers and all(any(n in json.dumps(r, ensure_ascii=False) and _linked(r, documents) for r in refs)
                             for n in numbers):
            resolved.extend(d for linked in by_number for d in linked)
        else:
            failures.append(f"citation [{inner}] does not name a document among the returned references")
    if not resolved and not any("citation [" in f for f in failures):
        failures.append("synthesized answer carries no inline [document, article] citation")
    return {"ok": not failures, "failures": failures, "references": len(refs), "cited_documents": cited,
            "answer": answer}


# -- role assignments ------------------------------------------------------------------------------

def ensure_role(transport: Transport, token: Token, scope: str, role: str, principal: str,
                principal_type: str = "ServicePrincipal") -> str:
    base = f"{ARM_RESOURCE}{scope}/providers/Microsoft.Authorization/roleAssignments"
    headers = {"Authorization": f"Bearer {token()}", "Content-Type": "application/json"}
    flt = quote(f"principalId eq '{principal}'")
    status, payload = transport("GET", f"{base}?api-version={ROLE_API}&$filter={flt}", headers, None)
    if status >= 300:
        raise FoundryError(status, payload, f"list role assignments on {scope}")
    if any(a["properties"]["roleDefinitionId"].lower().endswith(role)
           and a["properties"].get("scope", "").lower() == scope.lower() for a in payload.get("value", [])):
        return "exists"
    name = uuid.uuid5(uuid.NAMESPACE_URL, f"{scope}|{principal}|{role}".lower())
    sub = scope.split("/resourceGroups/")[0]
    body = {"properties": {"principalId": principal, "principalType": principal_type,
                           "roleDefinitionId": f"{sub}/providers/Microsoft.Authorization/roleDefinitions/{role}"}}
    status, payload = transport("PUT", f"{base}/{name}?api-version={ROLE_API}", headers, json.dumps(body).encode())
    if status == 409 and "RoleAssignmentExists" in json.dumps(payload):
        return "exists"
    if status >= 300:
        raise FoundryError(status, payload, f"assign role {role} on {scope}")
    return "created"


def _arm_get(transport: Transport, token: Token, rid: str, api: str) -> dict:
    status, payload = transport("GET", f"{ARM_RESOURCE}{rid}?api-version={api}",
                                {"Authorization": f"Bearer {token()}"}, None)
    if status >= 300:
        raise FoundryError(status, payload, f"GET {rid}")
    return payload


def ensure_roles(settings: Settings, env: Mapping[str, str], source: str, operator_id: str, token: Token,
                 transport: Transport = urllib_transport) -> list[dict]:
    """Least-privilege roles for the KB path (ids resolved from the live resources)."""
    rg = f"/subscriptions/{settings.subscription_id}/resourceGroups/{settings.resource_group}"
    search_id = f"{rg}/providers/Microsoft.Search/searchServices/{env['AZURE_AI_SEARCH_NAME']}"
    project_id = project_arm_id(settings).removeprefix(ARM_RESOURCE)
    account_id = project_id.split("/projects/")[0]
    search_mi = _arm_get(transport, token, search_id, ARM_SEARCH_API)["identity"]["principalId"]
    project_mi = _arm_get(transport, token, project_id, "2025-06-01")["identity"]["principalId"]
    wanted = [
        ("Search MI -> Cognitive Services User (embeddings, gpt-4.1)", account_id, COGNITIVE_SERVICES_USER, search_mi,
         "ServicePrincipal"),
        ("Foundry project MI -> Search Index Data Reader (KB MCP tool)", search_id, SEARCH_INDEX_DATA_READER,
         project_mi, "ServicePrincipal"),
        ("operator -> Search Index Data Reader (direct retrieval check)", search_id, SEARCH_INDEX_DATA_READER,
         operator_id, "User"),
    ]
    return [{"role": label, "status": ensure_role(transport, token, scope, role, principal, ptype)}
            for label, scope, role, principal, ptype in wanted]


def sync_index(settings: Settings, env: Mapping[str, str], search: SearchClient, arm: Token, *, expected: list[str],
               transport: Transport = urllib_transport) -> dict[str, Any]:
    """Index definition plus the library's files pushed as text (fallback source)."""
    drive, app, secret = (env.get("MIQ_TEAM_DRIVE_ID", "").replace("\\!", "!"), env.get("MIQ_KB_READER_APP_ID"),
                          env.get("MIQ_KB_READER_CLIENT_SECRET"))
    if not (drive and app and secret):
        raise ConfigError("MIQ_TEAM_DRIVE_ID / MIQ_KB_READER_APP_ID / MIQ_KB_READER_CLIENT_SECRET missing: "
                          "run identities (#4) and sharepoint (#9)")
    files = fetch_library(app_token(settings.tenant_id, app, secret, transport=transport), drive, transport)
    names = [f["name"] for f in files]
    missing, extra = sorted(set(expected) - set(names)), sorted(set(names) - set(expected))
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if missing or extra or duplicates:
        raise ConfigError(f"the team-site library does not hold exactly the expected files (missing {missing}, "
                          f"unexpected {extra}, duplicated {duplicates}): re-run sharepoint (#9)")
    search_id = (f"/subscriptions/{settings.subscription_id}/resourceGroups/{settings.resource_group}"
                 f"/providers/Microsoft.Search/searchServices/{env['AZURE_AI_SEARCH_NAME']}")
    return {"indexResult": upsert(search, "indexes", index_definition()),
            "indexDocuments": sync_documents(search, index_documents(files), admin_key(transport, arm, search_id))}


def document_stems() -> list[str]:
    return sorted(Path(name).stem for name in FILENAMES)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Create/switch the Foundry IQ knowledge base (idempotent).")
    p.add_argument("--source", choices=sorted(SOURCES), default="sharepoint",
                   help="knowledge source the KB uses (same KB name, MCP endpoint and connection either way)")
    p.add_argument("--skip-wait", action="store_true", help="do not wait for ingestion to finish")
    p.add_argument("--check", action="store_true", help="only run the direct retrieval check")
    args = p.parse_args(argv)
    try:
        env = load_environment(Path.cwd(), (".env", ".env.apps"))
        settings = load_settings(env)
        account = current_account(settings.azure_config_dir)
        verify_target(account)
        endpoint = env.get("AZURE_AI_SEARCH_ENDPOINT")
        if not (endpoint and settings.project_endpoint and env.get("AZURE_AI_SEARCH_NAME")):
            raise ConfigError("AZURE_AI_SEARCH_ENDPOINT / AZURE_AI_PROJECT_ENDPOINT missing: run `azd provision` first")
        search = SearchClient(endpoint, az_cli_token(settings.azure_config_dir, SEARCH_RESOURCE))
        stems = document_stems()
        expected_files = [f"{stem}{ext}" for stem in stems for ext in (".docx", ".pdf")]
        report: dict[str, Any] = {"knowledgeBase": KB_NAME, "source": SOURCES[args.source],
                                  "mcpEndpoint": mcp_endpoint(endpoint)}
        if not args.check:
            arm = az_cli_token(settings.azure_config_dir, ARM_RESOURCE)
            operator = env.get("AZURE_PRINCIPAL_ID", "")
            if not operator:
                raise ConfigError("AZURE_PRINCIPAL_ID missing from the azd env")
            report["roles"] = ensure_roles(settings, env, args.source, operator, arm)
            if args.source == "sharepoint":
                ks = sharepoint_source(settings, env, env.get("MIQ_KB_READER_CLIENT_SECRET", ""))
                report["knowledgeSourceResult"] = ensure_source(search, ks)
                if not args.skip_wait:
                    report["ingestion"] = sync_sharepoint_source(search, ks["name"], expected_files)
            else:
                ks = index_source()
                report |= sync_index(settings, env, search, arm, expected=expected_files)
                report["knowledgeSourceResult"] = ensure_source(search, ks)
            report["knowledgeBaseResult"] = upsert(search, "knowledgebases", knowledge_base(settings, env, ks["name"]))
        kb = search.get("knowledgebases", KB_NAME) or {}
        report["activeSources"] = [s["name"] for s in kb.get("knowledgeSources") or []]
        report["models"] = [m["azureOpenAIParameters"]["deploymentId"] for m in kb.get("models") or []]
        report["retrieval"] = check_retrieval(search.retrieve(KB_NAME, CHECK_QUESTION, report["activeSources"]),
                                              stems)
    except (ConfigError, FoundryError) as e:
        print(f"knowledge stage refused: {e}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["retrieval"]["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
