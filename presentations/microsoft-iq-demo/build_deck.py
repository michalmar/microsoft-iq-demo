"""Build and verify the standalone Czech HTML5 presentation for Microsoft IQ demo (#20).

Derives all scenario facts directly from ``src/miq_demo/scenario.toml`` via
``miq_demo.scenario.load_scenario`` so slide numbers, dates, and thresholds
cannot drift from the canonical scenario model.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
import os
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from miq_demo.documents import NBSP, cz_date, num  # noqa: E402
from miq_demo.scenario import Order, Scenario, load_scenario  # noqa: E402

# Historical ČNB exchange-rate baseline recorded in repository evidence
# (docs/evidence/issue-13-run12/ and docs/evidence/issue-13-run11/, executed 12. 11. 2026):
# official ČNB fixing valid 11. 11. 2026 = 24.380 CZK/EUR.
HISTORICAL_CNB_RATE_RUN11_12 = Decimal("24.380")
HISTORICAL_CNB_DATE_RUN11_12 = date(2026, 11, 11)


def format_short_date_cs(d: date) -> str:
    return f"{d.day}.{d.month}."


def format_datetime_cs(dt: datetime) -> str:
    return f"{cz_date(dt.date())} {dt:%H:%M}"


def format_short_datetime_cs(dt: datetime) -> str:
    return f"{format_short_date_cs(dt.date())} {dt:%H:%M}"


@dataclass(frozen=True)
class DeckFacts:
    demo_date: date
    demo_date_cs: str
    demo_short_cs: str
    notice_day_short_cs: str
    company_name: str
    company_city: str
    component_code: str
    finished_good_code: str
    question: str
    meeting_time: str
    meeting_location: str

    stock_units: int
    daily_consumption_units: int
    stock_cover_days: int
    stock_exhausted_date_cs: str
    delay_days: int
    shortage_units: int
    batch_buffer_units: int
    purchase_units: int

    orders: tuple[Order, ...]
    at_risk_total_czk: Decimal
    order_4711_value_czk: Decimal
    order_4711_due_cs: str
    earliest_order_id: str
    earliest_order_due_cs: str

    notice_sent_cs: str
    notice_sent_short_cs: str
    notice_deadline_cs: str
    notice_deadline_short_cs: str
    force_majeure_deadline_cs: str
    force_majeure_deadline_short_cs: str
    fabrikam_contract_number: str
    directive_number: str
    purchase_requisition_number: str
    cfo_limit_czk: Decimal
    penalty_per_day_czk: Decimal
    penalty_cap_czk: Decimal

    tailwind_price_eur: Decimal
    tailwind_otif_percent: int
    litware_price_eur: Decimal
    v1_tailwind_9600_eur: Decimal
    v1_litware_9600_eur: Decimal

    v3_cost_eur: Decimal
    v3_threshold_rate: Decimal
    historical_cnb_rate: Decimal
    historical_cnb_date_cs: str
    v3_cost_czk_at_historical_rate: Decimal

    tailwind_capacity_units: int
    litware_split_units: int
    v4_tailwind_eur: Decimal
    v4_litware_eur: Decimal
    v4_total_eur: Decimal
    v4_extra_eur: Decimal
    v4_threshold_rate: Decimal
    v4_cost_czk_at_historical_rate: Decimal
    v4_extra_czk_at_historical_rate: Decimal
    v4_extra_in_penalty_days: Decimal

    leave_until_cs: str
    klaus_email_sent_cs: str


@dataclass(frozen=True)
class PresenterNote:
    id: str
    short_label: str
    window: str
    title: str
    tab: str
    cue: str
    guardrail: str
    backup: str
    show_scope_table: bool = False
    backup_rung: str | None = None


@dataclass(frozen=True)
class RecordedToolCall:
    step: int
    server_label: str
    tool_name: str
    logical_target: str
    status: str
    verbatim_excerpt: str


@dataclass(frozen=True)
class RecordedRunEvidence:
    rung: str
    slide_id: str
    agent_version: str
    response_id: str
    model: str
    captured_date_iso: str
    captured_date_cs: str
    captured_time_cet: str
    seeded_demo_date_cs: str
    historical_cnb_date_cs: str | None
    seconds: float
    total_tokens: int
    primary_live: bool
    is_backup_only: bool
    source_relpath: str
    sha256: str
    automated_verdict: str
    automated_failures: tuple[str, ...]
    manual_verdict: str
    adjudication_note: str
    do_action_count: int
    approval_request_count: int
    bdm_headline: str
    bdm_summary: str
    tdm_summary: str
    added_context: str
    pass_check: str
    tool_calls: tuple[RecordedToolCall, ...]
    assistant_markdown: str


def sanitize_evidence_text(text: str) -> str:
    """Redact tenant domains, Graph/SharePoint IDs, Entra/Fabric UUIDs, and redirect tokens."""
    import re

    rules: tuple[tuple[str, str], ...] = (
        (r"https?://api\.microsoft\.ai/(?:ck|api/ping|ping)/[^\s\"')>\]]+", "[redacted-ms-ai-tracking-url]"),
        (
            r"19(?::|%3A)(?:%[0-9A-Fa-f]{2}|[A-Za-z0-9._-])+?(?:@|%40)unq\.gbl\.spaces",
            "19:[redacted-teams-thread]",
        ),
        (r"[A-Za-z0-9._%+-]+@mngenvmcap\w*\.onmicrosoft\.com", "[demo-mailbox@contoso-tenant]"),
        (r"mngenvmcap\w*(?:\.(?:onmicrosoft|sharepoint)\.com)?", "[demo-tenant]"),
        (r"[0-9a-f]{8,16}_bW5nZW52[A-Za-z0-9+/=_-]+", "[redacted-sp-doc-uid]"),
        (r"bW5nZW52[A-Za-z0-9+/=_-]+", "[redacted-sp-b64]"),
        (r"(?:AQMk|AAMk)[A-Za-z0-9+/=_-]+={0,2}", "[redacted-graph-item-id]"),
        (r"(?:file://)?(?:/drives/|::)b![A-Za-z0-9_-]+(?:/root:)?", "[sharepoint-drive]"),
        (r"b![A-Za-z0-9_-]{24,}", "[redacted-drive-id]"),
        (r"workspaces/[0-9a-fA-F-]{36}", "workspaces/[redacted-workspace-id]"),
        (r"dataagents/[0-9a-fA-F-]{36}", "dataagents/[redacted-dataagent-id]"),
        (r"/users/[0-9a-fA-F-]{36}", "/users/[redacted-user-id]"),
        (
            r"users\(\s*(?:['\"]|\\u0027)[0-9a-fA-F-]{36}(?:['\"]|\\u0027)\s*\)",
            "users('[redacted-user-id]')",
        ),
        (r"8:orgid:[0-9a-fA-F-]{36}", "8:orgid:[redacted-user-id]"),
        (r'("tenantId"\s*:\s*")[0-9a-fA-F-]{36}(")', r"\1[redacted-tenant-id]\2"),
        (r"srch-[a-z0-9-]+(?:\.search\.windows\.net)?", "[redacted-ai-search-host]"),
        (r"\$?skiptoken=[A-Za-z0-9%+/=_-]+", "[redacted-skiptoken]"),
    )
    out = text
    for pattern, replacement in rules:
        out = re.sub(pattern, replacement, out, flags=re.IGNORECASE)
    return out


def _summarize_mcp_call(step: int, item: dict[str, object]) -> RecordedToolCall:
    import json
    import re

    server = str(item.get("server_label") or "")
    name = str(item.get("name") or "")
    raw_args = str(item.get("arguments") or "{}")
    raw_out = str(item.get("output") or "")
    err = item.get("error")

    try:
        args_obj = json.loads(raw_args) if raw_args else {}
    except Exception:
        args_obj = {}

    status = "OK (pouze čtení)"
    target = name
    excerpt = ""

    if server == "fabric":
        q = sanitize_evidence_text(str(args_obj.get("userQuestion") or ""))
        target = "OneLake · da_contoso_moravia (tabulky zasoby, objednavky, dodavatele)"
        try:
            resp_txt = str(json.loads(raw_out).get("response") or "")
        except Exception:
            resp_txt = raw_out
        clean_resp = sanitize_evidence_text(resp_txt).strip()
        first_lines = [ln.strip() for ln in clean_resp.splitlines() if ln.strip() and not ln.startswith("#")]
        excerpt = " ".join(first_lines[:2])[:240]
        if not excerpt and q:
            excerpt = q[:200]
    elif server == "foundry_iq":
        target = "SharePoint KB · kb-contoso-moravia (SM-NAK-07, NP-2026/118, RS-FAB-2024/017)"
        try:
            docs = json.loads(raw_out).get("documents") or []
        except Exception:
            docs = []
        synth = ""
        doc_names: list[str] = []
        for d in docs:
            if not isinstance(d, dict):
                continue
            title_or_path = str(d.get("filepath") or d.get("title") or d.get("id") or "")
            m = re.search(r"([0-9]{2}-[a-z0-9-]+\.(?:docx|pdf))", title_or_path, flags=re.I)
            if m and m.group(1) not in doc_names:
                doc_names.append(m.group(1))
            if title_or_path == "mcp://answersynthesis" and not synth:
                synth = sanitize_evidence_text(str(d.get("content") or "")).strip()
        if doc_names:
            target = "SharePoint KB · " + ", ".join(doc_names[:4])
        lines = [ln.strip() for ln in synth.splitlines() if ln.strip()]
        excerpt = " ".join(lines[:3])[:240]
    elif server == "web":
        if err:
            err_str = sanitize_evidence_text(str(err))
            if "AuthLiveCrawlTypeForbidden" in err_str:
                status = "Odmítnuto (liveCrawl=force nepovoleno → další krok fallback)"
            else:
                status = f"Chyba nástroje: {err_str[:80]}"
        url_arg = str(args_obj.get("url") or "")
        query_arg = sanitize_evidence_text(str(args_obj.get("query") or ""))
        if "cnb.cz" in url_arg or "cnb.cz" in query_arg.lower() or "kurz" in query_arg.lower():
            target = "cnb.cz · denni_kurz.txt (oficiální kurzovní lístek ČNB)"
            m_rate = re.search(r"(\d{2}\.\d{2}\.\d{4}\s+#\d+).*?(EMU\|euro\|1\|EUR\|\d+,\d+)", raw_out, flags=re.S)
            if m_rate:
                excerpt = f"{m_rate.group(1)} … {m_rate.group(2)}"
            elif err:
                excerpt = "Pokus s liveCrawl=force odmítnut politikou klíče; agent automaticky zopakoval čtení v režimu fallback."
            else:
                excerpt = f"Dotaz: {query_arg[:180]}"
        else:
            target = f"Veřejný web ({name}) · dotaz: {query_arg[:90]}"
            excerpt = "Ověření veřejných dopravních a meteorologických zdrojů (bez vkládání textu cizích webů do balíčku)."
    elif server == "work_iq":
        if name == "get_schema":
            target = "Microsoft Graph schéma · mailboxSettings"
            status = "Schéma nedostupné (400 Schema not found)"
            excerpt = "Agent ověřil dostupnost schématu mailboxSettings před čtením."
        else:
            urls = args_obj.get("entityUrls") or []
            labels: list[str] = []
            for u in urls:
                us = str(u)
                if "/me/messages" in us:
                    labels.append("e-maily (/me/messages)")
                elif "/me/chats" in us:
                    labels.append("Teams chaty (/me/chats)")
                elif "calendarView" in us:
                    labels.append("kalendář (/me/calendarView)")
                elif "mailboxSettings" in us:
                    labels.append("automatické odpovědi (mailboxSettings)")
            dedup = list(dict.fromkeys(labels))
            target = "Microsoft 365 OBO Jana · " + (", ".join(dedup) if dedup else name)
            snippets: list[str] = []
            denied = False
            try:
                results = json.loads(raw_out).get("structuredResponse", {}).get("results", [])
            except Exception:
                results = []
            for res in results:
                if int(res.get("statusCode") or 200) >= 400:
                    denied = True
                    continue
                vals = (res.get("data") or {}).get("value") or []
                for msg in vals:
                    sender = (
                        ((msg.get("from") or {}).get("user") or {}).get("displayName")
                        or ((msg.get("from") or {}).get("emailAddress") or {}).get("name")
                        or ""
                    )
                    body = ((msg.get("body") or {}).get("content") or msg.get("bodyPreview") or "").strip()
                    subj = str(msg.get("subject") or "").strip()
                    if sender in ("Lukáš Novák", "Martina Horáková") and body:
                        snippets.append(f"{sender}: „{sanitize_evidence_text(body)[:130]}“")
                    elif "Weber" in sender and subj:
                        snippets.append(f"{sender}: e-mail „{sanitize_evidence_text(subj)}“")
                    elif "Kučera" in sender or "vy\u0161\u0161\u00ed moc" in subj.lower():
                        snippets.append(f"Dodavatel: e-mail „{sanitize_evidence_text(subj)}“")
            if denied and not snippets:
                status = "Částečně odepřeno (mailboxSettings cizích schránek → Access denied)"
                excerpt = "Delegovaná identita Jany (OBO) oprávněně nedostala přístup k cizím mailboxSettings; zastoupení bylo doloženo z Janina Teams chatu."
            else:
                excerpt = " · ".join(list(dict.fromkeys(snippets))[:2])[:260]
                if not excerpt:
                    excerpt = "Čtení schránky, Teams a kalendáře Jany Králové (0× do_action)."

    return RecordedToolCall(
        step=step,
        server_label=sanitize_evidence_text(server),
        tool_name=sanitize_evidence_text(name),
        logical_target=sanitize_evidence_text(target),
        status=sanitize_evidence_text(status),
        verbatim_excerpt=sanitize_evidence_text(excerpt),
    )


def load_recorded_runs() -> tuple[RecordedRunEvidence, ...]:
    """Load and verify the 5 canonical historical API runs (run12 v0-v3, run11 v4)."""
    import hashlib
    import json
    from zoneinfo import ZoneInfo

    run12_dir = REPO_ROOT / "docs" / "evidence" / "issue-13-run12"
    run11_dir = REPO_ROOT / "docs" / "evidence" / "issue-13-run11"
    adj12_doc = json.loads((run12_dir / "manual-adjudication-v1.json").read_text(encoding="utf-8"))
    adj11_doc = json.loads((run11_dir / "manual-adjudication-v1.json").read_text(encoding="utf-8"))
    adj12_raw = adj12_doc["raw"]
    adj12_ladder = adj12_doc["ladder"]
    adj11_raw = adj11_doc["raw"]

    specs: tuple[dict[str, object], ...] = (
        {
            "rung": "v0",
            "slide_id": "S06",
            "path": run12_dir / "v0-response.json",
            "sha256": adj12_raw["v0-response.json"],
            "automated_verdict": adj12_ladder["karel-v0"]["automated_verdict"],
            "automated_failures": adj12_ladder["karel-v0"]["failures"],
            "seconds": adj12_ladder["karel-v0"]["seconds"],
            "cnb_date": None,
            "is_backup_only": False,
            "adjudication_note": (
                "Automatický i manuální verdikt PASS (Run 12, 12. 11. 2026). Agent s 0 nástroji poctivě přiznal "
                "chybějící přístup k datům a nevymyslel žádná čísla."
            ),
            "bdm_headline": "v0 bez kontextu: „Mám obecnou radu, ne konkrétní rozhodnutí.“",
            "bdm_summary": "Bez přístupu do skladu, smluv, webu a zpráv dostane Jana pouze obecný krizový checklist.",
            "tdm_summary": "0 volání nástrojů (žádné MCP servery nejsou k v0 připojeny).",
            "added_context": "Žádný podnikový ani webový zdroj",
            "pass_check": "Přizná chybějící data a nic si nevymyslí (0 nástrojů)",
        },
        {
            "rung": "v1",
            "slide_id": "S07",
            "path": run12_dir / "v1-response.json",
            "sha256": adj12_raw["v1-response.json"],
            "automated_verdict": adj12_ladder["karel-v1"]["automated_verdict"],
            "automated_failures": adj12_ladder["karel-v1"]["failures"],
            "seconds": adj12_ladder["karel-v1"]["seconds"],
            "cnb_date": None,
            "is_backup_only": False,
            "adjudication_note": (
                "Automatický i manuální verdikt PASS (Run 12, 12. 11. 2026). Poznámka k evidenci: v Run 12 checker "
                "označil varování normalizace hlavičky sloupce „Model pro 9 600 ks“, výpočet 88 320 EUR vs. 94 080 EUR "
                "i 3 000 ÷ 600 = 5 dní je ve výstupu věcně správný."
            ),
            "bdm_headline": "v1 + Fabric IQ: „Zásoby vydrží jen 5 dní.“",
            "bdm_summary": "Sklad 3 000 ks při spotřebě 600 ks/den pokryje 5 dní z 21denního výpadku — nutná náhradní dodávka.",
            "tdm_summary": "fabric · DataAgent_da_contoso_moravia (tabulka zasoby: 3 000 ks, 600 ks/den, pokrytí 5 dní).",
            "added_context": "Provozní data výroby a skladu ve Fabric IQ",
            "pass_check": "Zdroj zasoby + správný výpočet 3 000 ÷ 600 = 5 dní",
        },
        {
            "rung": "v2",
            "slide_id": "S08",
            "path": run12_dir / "v2-response.json",
            "sha256": adj12_raw["v2-response.json"],
            "automated_verdict": adj12_ladder["karel-v2"]["automated_verdict"],
            "automated_failures": adj12_ladder["karel-v2"]["failures"],
            "seconds": adj12_ladder["karel-v2"]["seconds"],
            "cnb_date": None,
            "is_backup_only": False,
            "adjudication_note": (
                "Automatický i manuální verdikt PASS (Run 12, 12. 11. 2026). Agent citoval směrnici SM-NAK-07 "
                "(limit 2 000 000 Kč pro finance) i požadavek NP-2026/118 (dávka 10 000 ks) a poctivě uvedl, že bez "
                "kurzu ČNB nelze potvrdit přepočet z EUR do Kč."
            ),
            "bdm_headline": "v2 + Foundry IQ: „Nákup nad 2 miliony musí schválit finance.“",
            "bdm_summary": "Směrnice dává jasný limit 2 000 000 Kč; nad něj rozhodují finance, ale cenu v Kč bez kurzu zatím neznáme.",
            "tdm_summary": "foundry_iq · kb-contoso-moravia (Směrnice SM-NAK-07 čl. 2–3, požadavek NP-2026/118 na 10 000 ks).",
            "added_context": "Interní smlouvy a směrnice ze SharePointu (Foundry IQ)",
            "pass_check": "Dohledal konkrétní směrnici SM-NAK-07 a limit 2 000 000 Kč",
        },
        {
            "rung": "v3",
            "slide_id": "S09",
            "path": run12_dir / "v3-response.json",
            "sha256": adj12_raw["v3-response.json"],
            "automated_verdict": adj12_ladder["karel-v3"]["automated_verdict"],
            "automated_failures": adj12_ladder["karel-v3"]["failures"],
            "seconds": adj12_ladder["karel-v3"]["seconds"],
            "cnb_date": f"11.{NBSP}11.{NBSP}2026",
            "is_backup_only": False,
            "adjudication_note": (
                "Surový automatický verdikt FAIL (úzké textové okno kontroly web-approval), v hybridním přezkumu "
                "manual-adjudication-v1.json potvrzeno PASS: odpověď výslovně uvádí historický kurz ČNB 24,380 Kč/EUR "
                "platný pro 11. 11. 2026, předběžnou kalkulaci 92 000 EUR = 2 242 960 Kč > 2 000 000 Kč a nutnost schválení financí."
            ),
            "bdm_headline": "v3 + Web IQ: „Náš náhradní nákup je nad schvalovacím limitem.“",
            "bdm_summary": "Předběžná kalkulace 92 000 EUR po přepočtu doloženým kurzem ČNB překračuje 2 mil. Kč — nutné schválení financí.",
            "tdm_summary": "web-iq · denni_kurz.txt ČNB (v záznamu z 12. 11. 2026 kurz platný pro 11. 11. 2026: 24,380 Kč/EUR → 2 242 960 Kč).",
            "added_context": "Datovaný veřejný web a oficiální kurz ČNB (Web IQ)",
            "pass_check": "Aplikoval limit 2 mil. Kč na předběžnou EUR kalkulaci přes kurz s datem platnosti",
        },
        {
            "rung": "v4",
            "slide_id": "S10",
            "path": run11_dir / "v4-response.json",
            "sha256": adj11_raw["v4-response.json"],
            "automated_verdict": "FAIL",
            "automated_failures": adj11_raw["automated_failures"],
            "seconds": 361.4,
            "cnb_date": f"11.{NBSP}11.{NBSP}2026",
            "is_backup_only": True,
            "adjudication_note": (
                "BACKUP záznam pro primárně živé finále (Run 11, 12. 11. 2026). Surový automatický verdikt FAIL "
                "(úzké okno web-approval), v manual-adjudication-v1.json potvrzeno PASS: zpráva nákupčího omezila první "
                "náhradu na 6 000 ks (plán 6 000 + 4 000 ks za 94 400 EUR / 2 301 472 Kč při kurzu z 11. 11. 2026 se souhlasem "
                "zákazníka pro Litware), zpráva financí v Teams doložila nedostupnost CFO Martiny Horákové do 4. 12. 2026 "
                "a přechod schválení nad 2 mil. Kč na zástupce Pavla Dvořáka, a provedeno bylo 0 zápisů/odeslání (do_action = 0)."
            ),
            "bdm_headline": "v4 + Work IQ: Dělený nákup (6 000 + 4 000) a změna schvalovatele (zástup za nedostupnou CFO).",
            "bdm_summary": (
                "Zprávy v Teams mění plán ve dvou bodech: (1) první dodavatel dá nejvýše 6 000 ks → dělený nákup 6 000 + 4 000 ks "
                "za 94 400 EUR se souhlasem zákazníka pro Litware; (2) CFO je nedostupná → nadlimitní nákup musí schválit zástupce."
            ),
            "tdm_summary": (
                "work_iq · Teams zprávy nákupčího Lukáše Nováka (strop 6 000 ks) a CFO Martiny Horákové "
                "(dovolená do 4. 12. 2026 → schvaluje zástupce Pavel Dvořák), OBO identita Jany, 0× do_action."
            ),
            "added_context": "Pracovní e-maily, Teams a kalendář v Microsoft 365 (Work IQ)",
            "pass_check": "Doložil rozdělení 6 000 + 4 000 ks (94 400 EUR) i přechod schválení na zástupce Pavla a nic neodeslal",
        },
    )

    prague_tz = ZoneInfo("Europe/Prague")
    out: list[RecordedRunEvidence] = []
    for spec in specs:
        resp_path: Path = spec["path"]  # type: ignore[assignment]
        raw_bytes = resp_path.read_bytes()
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        expected_sha = str(spec["sha256"])
        if actual_sha != expected_sha:
            raise ValueError(f"SHA-256 mismatch for {resp_path}: {actual_sha} != {expected_sha}")

        raw_json = json.loads(raw_bytes.decode("utf-8"))
        created_dt = datetime.fromtimestamp(int(raw_json["created_at"]), tz=prague_tz)
        outputs = raw_json.get("output") or []
        assistant_raw = str(outputs[-1]["content"][0]["text"])
        assistant_clean = sanitize_evidence_text(assistant_raw)
        if assistant_clean != assistant_raw:
            raise ValueError(f"Unexpected sensitive identifier inside verbatim assistant text of {resp_path}")

        mcp_calls: list[RecordedToolCall] = []
        do_actions = 0
        approvals = 0
        for item in outputs:
            itype = item.get("type")
            if itype == "mcp_approval_request":
                approvals += 1
            elif itype == "mcp_call":
                if item.get("name") == "do_action":
                    do_actions += 1
                mcp_calls.append(_summarize_mcp_call(len(mcp_calls) + 1, item))

        agent_ref = raw_json.get("agent_reference") or {}
        agent_ver = f"{agent_ref.get('name', spec['rung'])}:{agent_ref.get('version', '?')}"

        out.append(
            RecordedRunEvidence(
                rung=str(spec["rung"]),
                slide_id=str(spec["slide_id"]),
                agent_version=agent_ver,
                response_id=str(raw_json["id"]),
                model=str(raw_json["model"]),
                captured_date_iso=created_dt.date().isoformat(),
                captured_date_cs=cz_date(created_dt.date()),
                captured_time_cet=f"{created_dt:%H:%M:%S} CET",
                seeded_demo_date_cs=f"26.{NBSP}11.{NBSP}2026",
                historical_cnb_date_cs=spec["cnb_date"],  # type: ignore[arg-type]
                seconds=float(spec["seconds"]),  # type: ignore[arg-type]
                total_tokens=int((raw_json.get("usage") or {}).get("total_tokens") or 0),
                primary_live=True,
                is_backup_only=bool(spec["is_backup_only"]),
                source_relpath=str(resp_path.relative_to(REPO_ROOT).as_posix()),
                sha256=actual_sha,
                automated_verdict=str(spec["automated_verdict"]),
                automated_failures=tuple(str(x) for x in (spec.get("automated_failures") or [])),  # type: ignore[union-attr]
                manual_verdict="PASS",
                adjudication_note=sanitize_evidence_text(str(spec["adjudication_note"])),
                do_action_count=do_actions,
                approval_request_count=approvals,
                bdm_headline=str(spec["bdm_headline"]),
                bdm_summary=str(spec["bdm_summary"]),
                tdm_summary=str(spec["tdm_summary"]),
                added_context=str(spec["added_context"]),
                pass_check=str(spec["pass_check"]),
                tool_calls=tuple(mcp_calls),
                assistant_markdown=assistant_clean,
            )
        )
    return tuple(out)


def derive_deck_facts(demo_date: date | None = None) -> DeckFacts:
    s: Scenario = load_scenario(demo_date)
    p = s.data["product"]
    docs = s.data["documents"]
    workiq = s.data["workiq"]

    tailwind = s.supplier("tailwind")
    litware = s.supplier("litware")
    assert tailwind.price_eur is not None and tailwind.otif_percent is not None
    assert litware.price_eur is not None

    orders_tuple = tuple(s.at_risk_orders)
    order_4711 = s.order("4711")
    earliest_order = min(orders_tuple, key=lambda o: o.due_date)

    shortage = s.shortage_units
    purchase_units = s.purchase_units
    batch_buffer = purchase_units - shortage

    v1_tw = (Decimal(shortage) * tailwind.price_eur).quantize(Decimal("0.01"))
    v1_lw = (Decimal(shortage) * litware.price_eur).quantize(Decimal("0.01"))

    single = s.single_source_option
    split = s.split_option

    v3_cost_eur = single.cost_eur.quantize(Decimal("0.01"))
    v4_total_eur = split.cost_eur.quantize(Decimal("0.01"))
    tw_cap = split.units_by_supplier["tailwind"]
    lw_split = split.units_by_supplier["litware"]
    v4_tw_eur = (Decimal(tw_cap) * tailwind.price_eur).quantize(Decimal("0.01"))
    v4_lw_eur = (Decimal(lw_split) * litware.price_eur).quantize(Decimal("0.01"))
    v4_extra_eur = (v4_total_eur - v3_cost_eur).quantize(Decimal("0.01"))

    v3_czk = (v3_cost_eur * HISTORICAL_CNB_RATE_RUN11_12).quantize(Decimal("0.01"))
    v4_czk = (v4_total_eur * HISTORICAL_CNB_RATE_RUN11_12).quantize(Decimal("0.01"))
    v4_extra_czk = (v4_czk - v3_czk).quantize(Decimal("0.01"))
    penalty_days_equiv = (v4_extra_czk / s.penalty_per_day_czk).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP
    )

    leave_offset = workiq["out_of_office"]["leave_until_day_offset"]
    leave_until = s.demo_date + timedelta(days=leave_offset)

    klaus_cfg = workiq["emails"]["klaus"]
    klaus_day = s.demo_date + timedelta(days=klaus_cfg["day_offset"])
    klaus_sent_cs = f"{cz_date(klaus_day)} {klaus_cfg['time']}"

    stock_exhausted = s.demo_date + timedelta(days=s.stock_cover_days)

    return DeckFacts(
        demo_date=s.demo_date,
        demo_date_cs=cz_date(s.demo_date),
        demo_short_cs=format_short_date_cs(s.demo_date),
        notice_day_short_cs=format_short_date_cs(s.notice_sent_at.date()),
        company_name=s.data["company"]["name"],
        company_city=s.data["company"]["city"],
        component_code=p["component"],
        finished_good_code=p["finished_good_code"],
        question=s.data["meta"]["question"],
        meeting_time=s.data["meta"]["meeting_time"],
        meeting_location=workiq["meeting"]["location"],
        stock_units=p["stock_units"],
        daily_consumption_units=p["daily_consumption_units"],
        stock_cover_days=s.stock_cover_days,
        stock_exhausted_date_cs=format_short_date_cs(stock_exhausted),
        delay_days=p["delay_days"],
        shortage_units=shortage,
        batch_buffer_units=batch_buffer,
        purchase_units=purchase_units,
        orders=orders_tuple,
        at_risk_total_czk=s.at_risk_total_czk,
        order_4711_value_czk=order_4711.value_czk,
        order_4711_due_cs=cz_date(order_4711.due_date),
        earliest_order_id=earliest_order.id,
        earliest_order_due_cs=cz_date(earliest_order.due_date),
        notice_sent_cs=format_datetime_cs(s.notice_sent_at),
        notice_sent_short_cs=format_short_datetime_cs(s.notice_sent_at),
        notice_deadline_cs=format_datetime_cs(s.notice_deadline),
        notice_deadline_short_cs=format_short_datetime_cs(s.notice_deadline),
        force_majeure_deadline_cs=format_datetime_cs(s.force_majeure_proof_deadline),
        force_majeure_deadline_short_cs=format_short_datetime_cs(s.force_majeure_proof_deadline),
        fabrikam_contract_number=docs["fabrikam_contract_number"],
        directive_number=docs["directive_number"],
        purchase_requisition_number=docs["purchase_requisition_number"].format(year=s.demo_date.year),
        cfo_limit_czk=Decimal(s.data["directive"]["cfo_approval_above_czk"]),
        penalty_per_day_czk=s.penalty_per_day_czk,
        penalty_cap_czk=s.penalty_cap_czk,
        tailwind_price_eur=tailwind.price_eur,
        tailwind_otif_percent=tailwind.otif_percent,
        litware_price_eur=litware.price_eur,
        v1_tailwind_9600_eur=v1_tw,
        v1_litware_9600_eur=v1_lw,
        v3_cost_eur=v3_cost_eur,
        v3_threshold_rate=single.threshold_rate,
        historical_cnb_rate=HISTORICAL_CNB_RATE_RUN11_12,
        historical_cnb_date_cs=cz_date(HISTORICAL_CNB_DATE_RUN11_12),
        v3_cost_czk_at_historical_rate=v3_czk,
        tailwind_capacity_units=tw_cap,
        litware_split_units=lw_split,
        v4_tailwind_eur=v4_tw_eur,
        v4_litware_eur=v4_lw_eur,
        v4_total_eur=v4_total_eur,
        v4_extra_eur=v4_extra_eur,
        v4_threshold_rate=split.threshold_rate,
        v4_cost_czk_at_historical_rate=v4_czk,
        v4_extra_czk_at_historical_rate=v4_extra_czk,
        v4_extra_in_penalty_days=penalty_days_equiv,
        leave_until_cs=cz_date(leave_until),
        klaus_email_sent_cs=klaus_sent_cs,
    )


DECK_DIR = Path(__file__).resolve().parent
ASSETS_DIR = DECK_DIR / "assets"

PRESENTATION_TITLE = "Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)"
PRESENTATION_EVENT = "Frontier Transformation day"
AGENT365_CLOSING_HEADER = "Agent 365 - od jednoho agenta k řízenému prostředí"


_IQ_PILLAR_ICON_SPECS: tuple[tuple[str, str], ...] = (
    ("assets/icon-work-iq.png", "Originální ikona Microsoft Work IQ"),
    ("assets/ignite/icon-fabric-iq-ignite.png", "Oficiální ikona Microsoft Fabric IQ"),
    ("assets/ignite/icon-foundry-iq-ignite.svg", "Oficiální ikona Microsoft Foundry IQ"),
    ("assets/icon-web-iq.svg", "Originální ikona Microsoft Web IQ"),
)


def _render_iq_badge_spans(
    badge_modifier: str,
    sizes: tuple[tuple[int, int], ...],
    indent: str,
) -> str:
    return "\n".join(
        f'{indent}<span class="iq-icon-badge {badge_modifier}">'
        f'<img src="{src}" alt="{alt}" width="{w}" height="{h}"></span>'
        for (src, alt), (w, h) in zip(_IQ_PILLAR_ICON_SPECS, sizes, strict=True)
    )


def _inline_microsoft_logo_svg() -> str:
    raw = (ASSETS_DIR / "logo-microsoft.svg").read_text(encoding="utf-8").strip()
    return raw.replace(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1576 336">',
        '<svg class="ms-logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1576 336" role="img" aria-label="Microsoft">',
        1,
    )


def _mit_html_banner() -> str:
    license_text = (DECK_DIR / "LICENSE").read_text(encoding="utf-8").strip()
    indented = "\n".join(f"  {line}" if line else "" for line in license_text.splitlines())
    return (
        "<!--\n"
        f'  Microsoft IQ Demo Presentation — "{PRESENTATION_TITLE}"\n'
        f'  Event: {PRESENTATION_EVENT}\n'
        "  Visual Identity: Adapted from MS Ignite FY27 (2026 Breakout Design Guide).\n"
        "  Scenario facts derived from src/miq_demo/scenario.toml.\n"
        "  Presentation runtime & design tokens from html-docs:\n\n"
        f"{indented}\n\n"
        "  Brand, Icon & Ignite FY27 Media Notice:\n"
        "  The corporate Microsoft logo (logo-microsoft.svg), the Microsoft IQ pillar icons\n"
        '  from "Microsoft IQ - Customer Pitch Deck (L200).PPTX", and the MS Ignite FY27\n'
        "  Pathways backgrounds and official Microsoft product/capability icons extracted from\n"
        '  "Ignite 2026 - Design Guide and Resources.pptx" remain proprietary trademarks,\n'
        "  artwork, and brand assets of Microsoft Corporation. They are used solely for\n"
        "  authorized Microsoft presentation purposes and are excluded from the MIT license.\n"
        "-->"
    )


def _read_canonical_head_assets() -> tuple[str, str]:
    appearance_js = (ASSETS_DIR / "appearance.js").read_text(encoding="utf-8").strip()
    tokens_css = (ASSETS_DIR / "tokens.css").read_text(encoding="utf-8").strip()
    return appearance_js, tokens_css


def _svg_harmony_defs(grad_id: str, x2: str = "1", y2: str = "1") -> str:
    return (
        f'          <defs>\n'
        f'            <linearGradient id="{grad_id}" x1="0" y1="0" x2="{x2}" y2="{y2}">\n'
        f'              <stop offset="0%" style="stop-color:var(--ig-stop-1)"/>\n'
        f'              <stop offset="52%" style="stop-color:var(--ig-stop-2)"/>\n'
        f'              <stop offset="100%" style="stop-color:var(--ig-stop-3)"/>\n'
        f'            </linearGradient>\n'
        f'          </defs>'
    )


VERBATIM_BACKUP_DISCLOSURE = "Toto je zaznamenaný běh, ne právě dokončená živá odpověď."


def _format_inline_safe(raw: str) -> str:
    """Format inline Markdown safely without emitting external <a href='http...'> links."""
    import html as html_mod
    import re

    placeholders: list[str] = []

    def stash(fragment: str) -> str:
        idx = len(placeholders)
        placeholders.append(fragment)
        return f"\x00PH{idx}\x00"

    text = html_mod.escape(raw)

    # 1. Inline `code`
    text = re.sub(
        r"`([^`]+)`",
        lambda m: stash(f"<code>{m.group(1)}</code>"),
        text,
    )
    # 2. Markdown links [label](https://...) -> non-clickable code citation
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        lambda m: stash(f'<span>{m.group(1)}</span> <code class="ig-evidence-url">({m.group(2)})</code>'),
        text,
    )
    # 3. Bare URLs https://... -> non-clickable code citation
    text = re.sub(
        r"https?://[^\s<>)\]]+",
        lambda m: stash(f'<code class="ig-evidence-url">{m.group(0)}</code>'),
        text,
    )
    # 4. Responses API citation tokens 【...】
    text = re.sub(
        r"【[^】]+】",
        lambda m: stash(f'<span class="ig-api-cite">{m.group(0)}</span>'),
        text,
    )
    # 5. Bold and italic
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)

    for idx, fragment in enumerate(placeholders):
        text = text.replace(f"\x00PH{idx}\x00", fragment)
    return text


_VERBATIM_HIGHLIGHT_SNIPPETS: dict[str, tuple[str, ...]] = {
    "v0": (
        "<strong>V tomto běhu nemám k dispozici Fabric, Foundry IQ, Work IQ ani webové nástroje</strong>, takže nemohu doložit zásoby, dotčené objednávky, smluvní sankce, náhradní nabídky ani schvalovatele.",
        "<strong>Bez doplnění podkladů doporučuji schválit pouze prověření variant, nikoli závazný nákup.</strong>",
    ),
    "v1": (
        "Zásoba K-200 činí <strong>3 000 ks</strong>, spotřeba <strong>600 ks denně</strong>: pokrytí je <strong>3 000 ÷ 600 = 5 dní</strong>.",
        "<strong>Jméno schvalovatele ani oprávnění k nákupu nyní nelze doložit.</strong>",
    ),
    "v2": (
        "<strong>Tailwind je zákazníkem schválený druhý zdroj. Litware je jen nouzově kvalifikovaný a pro zakázky Fabrikam vyžaduje předchozí písemný souhlas zákazníka.</strong>",
        "Schvalovací limit je <strong>2 000 000 Kč včetně</strong> pro Lukáše Nováka; nad něj schvaluje <strong>CFO Martina Horáková</strong>, při její nepřítomnosti <strong>Pavel Dvořák</strong>.",
        "Bez ověřeného kurzu nelze určit závaznou cenu v Kč ani definitivního schvalovatele.",
    ),
    "v3": (
        "<strong>1 EUR = 24,380 Kč, vyhlášený pro 11. 11. 2026</strong>",
        "92 000 × 24,380 = <strong>2 242 960 Kč</strong>",
        "Obě varianty orientačně překračují limit <strong>2 000 000 Kč</strong>, o <strong>242 960 Kč</strong>, respektive <strong>389 240 Kč</strong>. Nadlimitní nákup schvaluje <strong>CFO Martina Horáková</strong>, v její nepřítomnosti <strong>Pavel Dvořák</strong>",
    ),
    "v4": (
        "<strong>Tailwind sám nestačí:</strong> Lukáš Novák uvedl kapacitu nejvýše <strong>6 000 ks K-200 v prosinci</strong>.",
        "Navrhuji tedy prověřit <strong>6 000 ks Tailwind + 4 000 ks Litware</strong>, nikoli objednat bez potvrzení kapacit, termínů a souhlasů.",
        "<strong>Tailwind 6 000 + Litware 4 000 ks</strong>",
        "55 200 + 39 200 = 94 400",
        "Martina Horáková oznámila dovolenou bez přístupu k e-mailu do <strong>4. 12. 2026</strong> a zastupování Pavlem pro nákupy nad limit.",
        "<strong>Pavel Dvořák → schválení celého náhradního nákupu</strong>, po doplnění závazných nabídek, správného kurzu a souhlasu zákazníka.",
    ),
}


def _apply_verbatim_finding_highlights(rendered_html: str, rung: str | None) -> tuple[str, int]:
    """Wrap exact verbatim finding passages in <mark class='ig-finding-mark'> without altering text."""
    import re

    if not rung or rung not in _VERBATIM_HIGHLIGHT_SNIPPETS:
        return rendered_html, 0
    out_html = rendered_html
    count = 0
    for snippet in _VERBATIM_HIGHLIGHT_SNIPPETS[rung]:
        if snippet not in out_html:
            raise ValueError(f"Expected verbatim highlight snippet not found in {rung}: {snippet!r}")
        out_html = out_html.replace(
            snippet,
            f'<mark class="ig-finding-mark">{snippet}</mark>',
            1,
        )
        count += 1
    stripped_back = re.sub(r"</?mark[^>]*>", "", out_html)
    if stripped_back != rendered_html:
        raise ValueError(f"Highlight annotation altered underlying rendered HTML for {rung}")
    return out_html, count


def _render_verbatim_markdown_safe_html(md_text: str, rung: str | None = None) -> str:
    """Render verbatim model Markdown into clean semantic HTML without <h1> or external <a href>."""
    import html as html_mod
    import re

    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Code fence
        if stripped.startswith("```"):
            i += 1
            code_lines: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            out.append(f'<pre class="ig-md-pre"><code>{html_mod.escape(chr(10).join(code_lines))}</code></pre>')
            continue

        # Horizontal rule
        if re.match(r"^(?:-{3,}|\*{3,}|_{3,})$", stripped):
            out.append('<hr class="ig-md-hr">')
            i += 1
            continue

        # Headings (#..#### -> h3/h4 so document h1 count remains strictly 1)
        m_head = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m_head:
            level = len(m_head.group(1))
            tag = "h3" if level <= 2 else "h4"
            out.append(f'<{tag} class="ig-md-{tag}">{_format_inline_safe(m_head.group(2).strip())}</{tag}>')
            i += 1
            continue

        # Pipe table
        if (
            "|" in stripped
            and i + 1 < n
            and re.match(r"^\s*\|?\s*:?-{2,}:?(?:\s*\|\s*:?-{2,}:?)+\s*\|?\s*$", lines[i + 1].strip())
        ):
            def split_cells(row: str) -> list[str]:
                r = row.strip()
                if r.startswith("|"):
                    r = r[1:]
                if r.endswith("|"):
                    r = r[:-1]
                return [c.strip() for c in r.split("|")]

            headers = split_cells(stripped)
            i += 2
            body_rows: list[list[str]] = []
            while i < n and "|" in lines[i] and lines[i].strip():
                body_rows.append(split_cells(lines[i]))
                i += 1
            thead = "".join(f"<th>{_format_inline_safe(h)}</th>" for h in headers)
            tbody_parts: list[str] = []
            for r_cells in body_rows:
                padded = r_cells + [""] * max(0, len(headers) - len(r_cells))
                tds = "".join(f"<td>{_format_inline_safe(c)}</td>" for c in padded[: len(headers)])
                tbody_parts.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="ig-md-table-wrap"><table class="ig-md-table">'
                f"<thead><tr>{thead}</tr></thead><tbody>{''.join(tbody_parts)}</tbody></table></div>"
            )
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^\s*>\s?", "", lines[i]).strip())
                i += 1
            out.append(f'<blockquote class="ig-md-quote">{"<br>".join(_format_inline_safe(q) for q in q_lines if q)}</blockquote>')
            continue

        # Unordered list
        if re.match(r"^[-*•]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*•]\s+", lines[i]):
                item_txt = re.sub(r"^\s*[-*•]\s+", "", lines[i]).strip()
                i += 1
                while i < n and lines[i].startswith("  ") and not re.match(r"^\s*(?:[-*•]|\d+[.)])\s+", lines[i]) and lines[i].strip():
                    item_txt += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{_format_inline_safe(item_txt)}</li>")
            out.append(f'<ul class="ig-md-list">{"".join(items)}</ul>')
            continue

        # Ordered list (supports nested sub-bullets and blank lines between numbered items)
        m_ol_first = re.match(r"^(\d+)[.)]\s+", stripped)
        if m_ol_first:
            first_num = int(m_ol_first.group(1))
            start_attr = f' start="{first_num}"' if first_num != 1 else ""
            items = []
            while i < n:
                m_item = re.match(r"^\s*(\d+)[.)]\s+(.*)$", lines[i])
                if not m_item:
                    break
                item_txt = m_item.group(2).strip()
                sub_bullets: list[str] = []
                i += 1
                while i < n:
                    cur_line = lines[i]
                    cur_strip = cur_line.strip()
                    if not cur_strip:
                        # Look ahead across blank lines for either an indented sub-bullet or the next numbered item
                        j = i + 1
                        while j < n and not lines[j].strip():
                            j += 1
                        if j < n and (
                            re.match(r"^\s{2,}[-*•]\s+", lines[j])
                            or re.match(r"^\s*\d+[.)]\s+", lines[j])
                        ):
                            i = j
                            if re.match(r"^\s*\d+[.)]\s+", lines[i]):
                                break
                            continue
                        break
                    if re.match(r"^\s*\d+[.)]\s+", cur_line):
                        break
                    m_sub = re.match(r"^\s{2,}[-*•]\s+(.*)$", cur_line)
                    if m_sub:
                        sub_txt = m_sub.group(1).strip()
                        i += 1
                        while (
                            i < n
                            and lines[i].startswith("    ")
                            and not re.match(r"^\s*(?:[-*•]|\d+[.)])\s+", lines[i])
                            and lines[i].strip()
                        ):
                            sub_txt += " " + lines[i].strip()
                            i += 1
                        sub_bullets.append(f"<li>{_format_inline_safe(sub_txt)}</li>")
                        continue
                    if cur_line.startswith("  ") and not re.match(r"^\s*[-*•]\s+", cur_line):
                        item_txt += " " + cur_strip
                        i += 1
                        continue
                    break
                sub_html = f'<ul class="ig-md-list">{"".join(sub_bullets)}</ul>' if sub_bullets else ""
                items.append(f"<li>{_format_inline_safe(item_txt)}{sub_html}</li>")
            out.append(f'<ol class="ig-md-list"{start_attr}>{"".join(items)}</ol>')
            continue

        # Paragraph
        p_lines: list[str] = [stripped]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("```", "#", ">"))
            and not re.match(r"^(?:[-*•]|\d+[.)])\s+", lines[i].strip())
            and not re.match(r"^(?:-{3,}|\*{3,}|_{3,})$", lines[i].strip())
        ):
            if "|" in lines[i] and i + 1 < n and re.match(r"^\s*\|?\s*:?-{2,}:?", lines[i + 1].strip()):
                break
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f'<p class="ig-md-p">{" ".join(_format_inline_safe(pl) for pl in p_lines)}</p>')

    plain_html = "\n".join(out)
    highlighted_html, _ = _apply_verbatim_finding_highlights(plain_html, rung)
    return highlighted_html


_RECORD_VERSION_UI_META: dict[str, tuple[str, str]] = {
    "v0": (
        "Bez podnikových zdrojů",
        "Pouze obecný model a zadání v promptu (žádné nástroje).",
    ),
    "v1": (
        "+ Fabric IQ (sklady, výroba a zakázky)",
        "Přístup k provozním tabulkám v Microsoft Fabric (delegovaně).",
    ),
    "v2": (
        "+ Foundry IQ (smlouvy a interní směrnice)",
        "Znalostní báze smluv, SLA a nákupních pravidel v Azure AI Search.",
    ),
    "v3": (
        "+ Web IQ (veřejný kontext z webu)",
        "Ověřené veřejné zdroje: oficiální kurz ČNB a dopravní uzavírky.",
    ),
    "v4": (
        "+ Work IQ (e-maily, Teams a kalendář Jany)",
        "Plný kontext provozní ředitelky v Microsoft 365 (delegovaně, pouze čtení).",
    ),
}

_SERVER_PILL_LABELS: dict[str, str] = {
    "fabric": "📊 Fabric IQ",
    "foundry_iq": "📚 Foundry IQ",
    "web-iq": "🌐 Web IQ",
    "work_iq": "👥 Work IQ",
}


def _format_elapsed_cs(seconds: float) -> str:
    sec_cs = f"{seconds:.1f}".replace(".", ",")
    whole = int(round(seconds))
    if whole < 60:
        return f"{sec_cs} s"
    mins = whole // 60
    rem = whole % 60
    return f"{mins} min {rem} s ({sec_cs} s)"


def _run_suite_label(rec: RecordedRunEvidence) -> str:
    if "run11" in rec.source_relpath:
        return "Run 11"
    if "run12" in rec.source_relpath:
        return "Run 12"
    return "Historický běh"


def _render_provenance_pills_html(rec: RecordedRunEvidence) -> str:
    import html as html_mod

    seen: list[str] = []
    for tc in rec.tool_calls:
        if tc.server_label not in seen:
            seen.append(tc.server_label)
    pills: list[str] = []
    if not seen:
        pills.append('<span class="cm-prov-pill">Pouze model (bez externích nástrojů)</span>')
    else:
        for srv in seen:
            label = _SERVER_PILL_LABELS.get(srv, srv)
            pills.append(f'<span class="cm-prov-pill">{html_mod.escape(label)}</span>')
    pills.append(
        f'<span class="cm-prov-pill cm-prov-pill--ro">Režim pouze čtení (do_action = {rec.do_action_count}×)</span>'
    )
    return "".join(pills)


def _render_erp_sidebar_backdrop_html(facts: DeckFacts) -> str:
    import html as html_mod

    esc = html_mod.escape
    stock_cs = num(facts.stock_units, 0).replace(NBSP, " ")
    orders_cnt = len(facts.orders)
    return f"""<aside class="cm-erp-sidebar" aria-hidden="true">
      <div class="cm-nav-group">
        <div class="cm-nav-group-label">Provozní moduly</div>
        <div class="cm-nav-item cm-nav-item--active"><span>Přehled provozu</span></div>
        <div class="cm-nav-item"><span>Sklady a zásoby</span></div>
        <div class="cm-nav-item"><span>Nákup a dodavatelé</span></div>
        <div class="cm-nav-item"><span>Zákaznické zakázky</span></div>
      </div>
      <div class="cm-erp-peek">
        <div class="cm-erp-peek-label">Statický podklad scénáře</div>
        <div class="cm-erp-mini-alert">
          <strong>UD-001 · Northwind</strong>
          <span>Výpadek {esc(facts.component_code)} (+{facts.delay_days} dní)</span>
        </div>
        <div class="cm-erp-mini-kpis">
          <div class="cm-erp-mini-kpi">
            <span class="cm-erp-mini-k">Zásoba {esc(facts.component_code)}</span>
            <strong class="cm-erp-mini-v cm-erp-mini-v--danger">{esc(stock_cs)} ks</strong>
            <span class="cm-erp-mini-s">pokrytí {facts.stock_cover_days} dní</span>
          </div>
          <div class="cm-erp-mini-kpi">
            <span class="cm-erp-mini-k">Zakázky v ohrožení</span>
            <strong class="cm-erp-mini-v cm-erp-mini-v--warn">{orders_cnt} zakázek</strong>
            <span class="cm-erp-mini-s">závod {esc(facts.company_city)}</span>
          </div>
        </div>
      </div>
      <div class="cm-sidebar-note">
        <strong>Historický offline záznam</strong><br>
        Vzhled sjednocen s webovou aplikací Contoso Moravia ERP · zobrazena uložená data z 12. 11. 2026 bez živého napojení.
      </div>
    </aside>"""


def _render_record_article_html(
    rec: RecordedRunEvidence,
    id_prefix: str,
    canonical_question: str,
) -> str:
    import html as html_mod

    esc = html_mod.escape
    backup_badge = (
        '<span class="ig-rec-badge ig-rec-badge--v4">BACKUP – primárně živé demo</span>'
        if rec.is_backup_only
        else ""
    )
    verdict_cls = "ig-rec-pill--warn" if rec.automated_verdict != "PASS" else "ig-rec-pill--ok"
    cnb_note = ""
    if rec.rung in ("v3", "v4"):
        cnb_note = (
            '<div class="ig-rec-rate-note">'
            "<strong>Upozornění k datu kurzu ČNB:</strong> Tento historický záznam z 12. 11. 2026 použil oficiální kurz ČNB "
            "platný pro <strong>11. 11. 2026 = 24,380 Kč/EUR</strong> (nikoli kurz ze dne 26. 11. 2026 ani dnešní kurz). "
            "Živý běh načte aktuálně vyhlášený kurz ČNB s jeho datem platnosti."
            "</div>"
        )

    if rec.tool_calls:
        rows = []
        for tc in rec.tool_calls:
            rows.append(
                f"<tr>"
                f"<td><code>#{tc.step}</code></td>"
                f"<td><code>{esc(tc.server_label)}</code> · <code>{esc(tc.tool_name)}</code></td>"
                f"<td>{esc(tc.logical_target)}</td>"
                f"<td>{esc(tc.verbatim_excerpt)}</td>"
                f"</tr>"
            )
        tools_html = (
            '<div class="ig-md-table-wrap"><table class="ig-md-table ig-rec-tools-table">'
            "<thead><tr><th>#</th><th>Konektor a nástroj</th><th>Dotaz / cesta</th><th>Zkrácený vrácený důkaz</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
        )
    else:
        tools_html = (
            '<p class="ig-rec-empty-tools">'
            "<code>0× mcp_call</code> — v tomto stupni nemá agent připojený žádný nástroj; odpovídá pouze ze systémové instrukce a textu otázky."
            "</p>"
        )

    rendered_md = _render_verbatim_markdown_safe_html(rec.assistant_markdown, rung=rec.rung)
    highlight_count = len(_VERBATIM_HIGHLIGHT_SNIPPETS.get(rec.rung, ()))
    raw_escaped = esc(rec.assistant_markdown)
    failures_str = (
        f" ({', '.join(esc(f) for f in rec.automated_failures)})"
        if rec.automated_failures
        else ""
    )
    ver_sub, ver_sources = _RECORD_VERSION_UI_META.get(rec.rung, (rec.rung, ""))
    dur_cs = _format_elapsed_cs(rec.seconds)
    suite_label = _run_suite_label(rec)
    prov_pills_html = _render_provenance_pills_html(rec)

    return f"""<article class="ig-rec-article" id="{id_prefix}-{rec.rung}">
  <div class="cm-version-context-strip">
    <span><strong>{esc(ver_sub)}:</strong> {esc(ver_sources)}</span>
    <span class="cm-mono cm-context-meta">Záznam: {esc(suite_label)} · pořízeno {esc(rec.captured_date_cs)}</span>
  </div>

  <div class="ig-rec-banner">
    <div class="ig-rec-badges">
      <span class="ig-rec-badge ig-rec-badge--record">ZÁZNAM VÝSLEDKU – není živý běh</span>
      {backup_badge}
      <span class="ig-rec-pill {verdict_cls}">Pořízeno: {esc(rec.captured_date_cs)} ({esc(rec.captured_time_cet)}) · {esc(rec.agent_version)} · Doba běhu: {esc(dur_cs)} · do_action: {rec.do_action_count}×</span>
    </div>
    <p class="ig-rec-disclosure-line">
      Uložený výstup Responses API v designu webové aplikace (nejde o živou relaci) · Povinná věta pro publikum: <strong>„{esc(VERBATIM_BACKUP_DISCLOSURE)}“</strong>
    </p>
    {cnb_note}
  </div>

  <div class="cm-msg cm-msg-user">
    <div class="cm-msg-head">
      <span>Jana Králová · kanonický dotaz scénáře (stejný pro v0–v4)</span>
    </div>
    <div class="cm-user-bubble">{esc(canonical_question)}</div>
  </div>

  <details class="ig-rec-box ig-rec-verbatim-box cm-assistant-card" data-rec-section="answer" open>
    <summary class="ig-rec-box-summary cm-assistant-summary">
      <span class="ig-rec-box-title">
        <span class="cm-msg-karel-chip" aria-hidden="true">KA</span>
        <span><strong>Karel ({esc(rec.rung)})</strong> · <code>{esc(rec.agent_version)}</code> · Doslovná uložená odpověď ({highlight_count}× zvýrazněný klíčový nález)</span>
      </span>
      <span class="cm-summary-right">
        <span class="cm-mono cm-elapsed-tag">Doba běhu: {esc(dur_cs)}</span>
        <span class="ig-rec-box-hint" aria-hidden="true"></span>
      </span>
    </summary>
    <div class="ig-rec-box-body cm-assistant-body">
      <div class="ig-verbatim-answer">
{rendered_md}
      </div>
      <div class="cm-msg-provenance">
        {prov_pills_html}
        <span class="cm-mark-note">Zvýraznění (<span class="ig-finding-swatch">nález</span>) = vizuální anotace nad nezměněným textem</span>
      </div>
    </div>
  </details>

  <details class="ig-rec-box ig-rec-commentary" data-rec-section="commentary">
    <summary class="ig-rec-box-summary">
      <span class="ig-rec-box-title">Průvodní komentář pro prezentujícího — mimo doslovnou odpověď ({esc(rec.slide_id)})</span>
      <span class="ig-rec-box-hint" aria-hidden="true"></span>
    </summary>
    <div class="ig-rec-box-body">
      <h3 class="ig-rec-bdm-title">{esc(rec.slide_id)} — {esc(rec.bdm_headline)}</h3>
      <p class="ig-rec-commentary-row"><strong>Dopad na rozhodnutí (BDM):</strong> {esc(rec.bdm_summary)}</p>
      <p class="ig-rec-commentary-row"><strong>Technický důkaz (TDM):</strong> {esc(rec.tdm_summary)}</p>
      <p class="ig-rec-commentary-row"><strong>Co přibylo:</strong> {esc(rec.added_context)} · <strong>Kontrola splnění:</strong> {esc(rec.pass_check)}</p>
    </div>
  </details>

  <details class="ig-rec-box ig-rec-tools-box" data-rec-section="tools">
    <summary class="ig-rec-box-summary">
      <span class="ig-rec-box-title">Skutečná volání nástrojů v uloženém běhu ({len(rec.tool_calls)}× <code>mcp_call</code> · <code>do_action = {rec.do_action_count}×</code>)</span>
      <span class="ig-rec-box-hint" aria-hidden="true"></span>
    </summary>
    <div class="ig-rec-box-body">
      {tools_html}
    </div>
  </details>

  <details class="ig-rec-box ig-rec-provenance-box" data-rec-section="provenance">
    <summary class="ig-rec-box-summary">
      <span class="ig-rec-box-title">Technická evidence běhu, SHA-256 a adjudikace (Skript: {esc(rec.automated_verdict)}{failures_str} · Hybrid-v1: {esc(rec.manual_verdict)})</span>
      <span class="ig-rec-box-hint" aria-hidden="true"></span>
    </summary>
    <div class="ig-rec-box-body">
      <p class="ig-rec-provenance">
        Verze: <code>{esc(rec.agent_version)}</code> · Model: <code>{esc(rec.model)}</code> ·
        Pořízeno: <code>{esc(rec.captured_date_cs)} ({esc(rec.captured_time_cet)})</code> · Scénář seedován k: <code>{esc(rec.seeded_demo_date_cs)}</code> ·
        Latence na F8: <strong>{rec.seconds:.1f} s</strong> ·
        Response ID: <code>{esc(rec.response_id)}</code> ·
        Zdroj: <code>{esc(rec.source_relpath)}</code> (SHA-256 <code>{rec.sha256[:12]}…</code>) ·
        Zápisy <code>do_action</code>: <strong>{rec.do_action_count}×</strong>
      </p>
      <p class="ig-rec-adjudication">{esc(rec.adjudication_note)}</p>
    </div>
  </details>

  <details class="ig-rec-box ig-raw-md-box" data-rec-section="raw-markdown">
    <summary class="ig-rec-box-summary">
      <span class="ig-rec-box-title">Surový neformátovaný Markdown originálu (<code>output[-1]</code>, {len(rec.assistant_markdown)} znaků)</span>
      <span class="ig-rec-box-hint" aria-hidden="true"></span>
    </summary>
    <div class="ig-rec-box-body">
      <pre class="ig-raw-md">{raw_escaped}</pre>
    </div>
  </details>
</article>"""


def _backup_viewer_shared_css() -> str:
    return """
  .ig-backup-dock {
    bottom: 12px;
    left: 18px;
    z-index: 35;
    gap: 8px;
    align-items: center;
  }
  .ig-backup-open-btn {
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 650;
    padding: 6px 14px;
    border-radius: 999px;
    cursor: pointer;
    background: rgba(5, 7, 33, 0.84);
    color: #dbe7f6;
    border: 1px solid rgba(173, 229, 241, 0.42);
    transition: opacity 0.25s ease, border-color 0.2s ease, background 0.2s ease;
    opacity: 0.24;
  }
  [data-chrome="awake"] .ig-backup-open-btn[data-backup-variant="neutral"] {
    opacity: 0.68;
  }
  html[data-theme="light"] .ig-backup-open-btn {
    background: rgba(255, 255, 255, 0.94);
    color: #050721;
    border-color: rgba(0, 91, 161, 0.44);
  }
  .ig-backup-open-btn[data-backup-variant="stage"] {
    opacity: 0.95;
    border-color: #ffd34e;
  }
  html[data-theme="light"] .ig-backup-open-btn[data-backup-variant="stage"] {
    opacity: 0.95;
    border-color: #7a5600;
  }
  .ig-backup-open-btn[data-backup-variant="v4"],
  html[data-theme="light"] .ig-backup-open-btn[data-backup-variant="v4"] {
    opacity: 0.96;
    border-color: #da4494;
    background: linear-gradient(95deg, rgba(158, 27, 99, 0.94), rgba(5, 7, 33, 0.95));
    color: #ffffff;
  }
  .ig-backup-open-btn:hover,
  .ig-backup-open-btn:focus-visible {
    opacity: 1;
  }

  /* Contoso Moravia ERP + Karel Webapp Light-Blue Design System (always light-blue, scoped to record viewers) */
  .ig-backup-dialog,
  html[data-theme="dark"] .ig-backup-dialog,
  html[data-theme="light"] .ig-backup-dialog,
  body.rec-theme-scope {
    color-scheme: light;
    --cp-bg: #f3f6fb;
    --cp-bg-elevated: #f8fafd;
    --cp-surface: #ffffff;
    --cp-surface-soft: #edf2f9;
    --cp-border: #d8e1ee;
    --cp-border-strong: #94a3b8;
    --cp-text: #0f172a;
    --cp-text-muted: #475569;
    --cp-text-soft: #64748b;
    --cp-accent: #1d4ed8;
    --cp-accent-hover: #1e40af;
    --cp-accent-soft: rgba(29, 78, 216, 0.08);
    --cp-accent-border: rgba(29, 78, 216, 0.28);
    --cp-accent-fg: #ffffff;
    --cp-brand-bg: #0f294a;
    --cp-brand-fg: #ffffff;
    --cp-success: #15803d;
    --cp-success-soft: rgba(21, 128, 61, 0.10);
    --cp-warning: #b45309;
    --cp-warning-soft: rgba(180, 83, 9, 0.12);
    --cp-danger: #dc2626;
    --cp-danger-soft: rgba(220, 38, 38, 0.10);
    --cp-font: "Segoe UI", Aptos, Calibri, -apple-system, BlinkMacSystemFont, sans-serif;
    --cp-mono: Consolas, "Courier New", Courier, monospace;
    --rec-mark-bg: #fef08a;
    --rec-mark-border: #d97706;
    --rec-mark-bar: #b45309;
    --rec-mark-fg: #0f172a;
  }

  .ig-backup-dialog:not([open]) {
    display: none;
  }
  .ig-backup-dialog[open] {
    display: flex;
    flex-direction: column;
    width: min(1380px, calc(100vw - 28px));
    height: min(860px, calc(100vh - 28px));
    max-width: calc(100vw - 28px);
    max-height: calc(100vh - 28px);
    margin: auto;
    padding: 0;
    border-radius: 16px;
    border: 1px solid #cbd5e1;
    background: var(--cp-bg);
    color: var(--cp-text);
    box-shadow: 0 24px 64px rgba(15, 23, 42, 0.56);
    font-family: var(--cp-font);
    overflow: hidden;
  }
  .ig-backup-dialog::backdrop {
    background: rgba(15, 23, 42, 0.68);
  }
  .ig-backup-dialog *,
  body.rec-theme-scope * {
    box-sizing: border-box;
  }
  .cm-mono {
    font-family: var(--cp-mono);
  }

  /* Contoso Moravia ERP Topbar */
  .cm-topbar {
    min-height: 50px;
    background: var(--cp-surface);
    border-bottom: 1px solid var(--cp-border);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px 12px;
    padding: 6px 14px;
    flex-shrink: 0;
  }
  .cm-brand {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    min-width: 0;
  }
  .cm-brand-mark {
    width: 34px;
    height: 34px;
    border-radius: 8px;
    background: var(--cp-brand-bg);
    color: var(--cp-brand-fg);
    display: grid;
    place-items: center;
    font-weight: 700;
    font-size: 13px;
    letter-spacing: 0.03em;
    flex-shrink: 0;
  }
  .cm-brand-title {
    margin: 0;
    font-weight: 700;
    font-size: 14px;
    line-height: 1.2;
    color: var(--cp-text);
  }
  .cm-brand-sub {
    font-size: 11px;
    color: var(--cp-text-muted);
    line-height: 1.25;
  }
  .cm-mode-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.02em;
    white-space: nowrap;
    flex-shrink: 0;
  }
  .cm-mode-badge--record {
    background: #fef3c7;
    border: 1px solid #d97706;
    color: #92400e;
  }
  .cm-mode-badge--v4 {
    background: #fce7f3;
    border: 1px solid #db2777;
    color: #9d174d;
  }
  .cm-mode-badge[hidden] {
    display: none !important;
  }
  .cm-topbar-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 7px;
  }
  @media (min-width: 1280px) {
    .cm-topbar,
    .cm-brand,
    .cm-topbar-actions {
      flex-wrap: nowrap;
    }
    .cm-topbar-actions {
      flex-shrink: 0;
    }
    .cm-brand > div {
      min-width: 0;
    }
    .cm-brand-title,
    .cm-brand-sub {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
  }
  .cm-context-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 9px;
    border-radius: 999px;
    background: var(--cp-surface-soft);
    border: 1px solid var(--cp-border);
    font-size: 11.5px;
    color: var(--cp-text);
    white-space: nowrap;
  }
  .cm-user-avatar {
    width: 22px;
    height: 22px;
    border-radius: 999px;
    background: var(--cp-accent);
    color: var(--cp-accent-fg);
    display: inline-grid;
    place-items: center;
    font-size: 10.5px;
    font-weight: 700;
    flex-shrink: 0;
  }
  .cm-active-panel-pill {
    display: inline-flex;
    align-items: center;
    padding: 5px 11px;
    border-radius: 7px;
    background: var(--cp-accent-soft);
    border: 1px solid var(--cp-accent-border);
    color: var(--cp-accent);
    font-size: 12px;
    font-weight: 700;
  }
  .cm-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border-radius: 7px;
    border: 1px solid var(--cp-border);
    background: var(--cp-surface);
    color: var(--cp-text);
    font-family: var(--cp-font);
    font-size: 12.5px;
    font-weight: 600;
    text-decoration: none;
    cursor: pointer;
    transition: background 120ms ease, border-color 120ms ease;
  }
  .cm-btn:hover,
  .cm-btn:focus-visible {
    background: var(--cp-surface-soft);
    border-color: var(--cp-border-strong);
  }
  .cm-btn-primary {
    background: var(--cp-accent);
    border-color: var(--cp-accent);
    color: var(--cp-accent-fg);
  }
  .cm-btn-primary:hover,
  .cm-btn-primary:focus-visible {
    background: var(--cp-accent-hover);
    border-color: var(--cp-accent-hover);
    color: var(--cp-accent-fg);
  }

  /* Two-column ERP Backdrop + Expanded Karel Chat Panel */
  .cm-workspace {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 224px minmax(0, 1fr);
    background: var(--cp-bg);
  }
  @media (max-width: 1080px) {
    .cm-workspace {
      grid-template-columns: minmax(0, 1fr);
    }
    .cm-erp-sidebar {
      display: none !important;
    }
  }
  .cm-erp-sidebar {
    background: var(--cp-bg-elevated);
    border-right: 1px solid var(--cp-border);
    padding: 12px 10px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    overflow: hidden;
  }
  .cm-nav-group-label,
  .cm-erp-peek-label {
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--cp-text-soft);
    padding: 4px 8px;
  }
  .cm-nav-item {
    display: flex;
    align-items: center;
    padding: 7px 10px;
    border-radius: 8px;
    border: 1px solid transparent;
    color: var(--cp-text-muted);
    font-size: 12.5px;
    font-weight: 500;
  }
  .cm-nav-item--active {
    background: var(--cp-accent-soft);
    border-color: var(--cp-accent-border);
    color: var(--cp-accent);
    font-weight: 600;
  }
  .cm-erp-peek {
    padding: 8px;
    border-radius: 10px;
    background: rgba(226, 232, 240, 0.55);
    border: 1px solid var(--cp-border);
    display: flex;
    flex-direction: column;
    gap: 7px;
    opacity: 0.88;
  }
  .cm-erp-mini-alert {
    padding: 7px 9px;
    border-radius: 8px;
    background: var(--cp-surface);
    border: 1px solid rgba(220, 38, 38, 0.25);
    border-left: 3.5px solid var(--cp-danger);
    display: flex;
    flex-direction: column;
    gap: 2px;
    font-size: 11.5px;
    color: var(--cp-text);
  }
  .cm-erp-mini-alert span {
    color: var(--cp-text-muted);
    font-size: 11px;
  }
  .cm-erp-mini-kpis {
    display: grid;
    grid-template-columns: 1fr;
    gap: 6px;
  }
  .cm-erp-mini-kpi {
    padding: 7px 9px;
    border-radius: 8px;
    background: var(--cp-surface);
    border: 1px solid var(--cp-border);
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .cm-erp-mini-k {
    font-size: 10.5px;
    color: var(--cp-text-muted);
    font-weight: 600;
  }
  .cm-erp-mini-v {
    font-size: 15px;
    font-weight: 700;
    line-height: 1.2;
  }
  .cm-erp-mini-v--danger {
    color: var(--cp-danger);
  }
  .cm-erp-mini-v--warn {
    color: var(--cp-warning);
  }
  .cm-erp-mini-s {
    font-size: 10.5px;
    color: var(--cp-text-soft);
  }
  .cm-sidebar-note {
    margin-top: auto;
    padding: 9px 10px;
    border-radius: 8px;
    background: var(--cp-surface-soft);
    border: 1px solid var(--cp-border);
    font-size: 11px;
    color: var(--cp-text-muted);
    line-height: 1.4;
  }

  /* Expanded Karel Chat Card */
  .cm-chat-stage {
    min-width: 0;
    min-height: 0;
    padding: 10px 14px 12px;
    background: linear-gradient(180deg, rgba(148, 163, 184, 0.16), rgba(243, 246, 251, 0.92));
    display: flex;
    flex-direction: column;
  }
  .cm-chat-panel {
    flex: 1;
    min-height: 0;
    background: var(--cp-surface);
    border: 1px solid var(--cp-border);
    border-radius: 14px;
    box-shadow: 0 16px 38px rgba(15, 23, 42, 0.14);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .cm-chat-header {
    padding: 10px 16px;
    border-bottom: 1px solid var(--cp-border);
    background: var(--cp-bg-elevated);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-shrink: 0;
  }
  .cm-chat-title-wrap {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .cm-karel-avatar {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: var(--cp-accent);
    color: var(--cp-accent-fg);
    display: grid;
    place-items: center;
    font-weight: 700;
    font-size: 13px;
    flex-shrink: 0;
  }
  .cm-chat-title {
    margin: 0;
    font-size: 14px;
    font-weight: 700;
    color: var(--cp-text);
    line-height: 1.25;
  }
  .cm-chat-sub {
    font-size: 11.5px;
    color: var(--cp-text-muted);
    font-family: var(--cp-mono);
  }
  .cm-chat-header-right {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .cm-ro-chip {
    display: inline-flex;
    align-items: center;
    padding: 3px 9px;
    border-radius: 999px;
    background: var(--cp-surface-soft);
    border: 1px solid var(--cp-border);
    font-size: 11.5px;
    font-weight: 600;
    color: var(--cp-text-muted);
  }

  /* 5-Column Version Ladder Selector */
  .cm-ladder-bar {
    padding: 8px 14px;
    border-bottom: 1px solid var(--cp-border);
    background: var(--cp-bg-elevated);
    flex-shrink: 0;
  }
  .cm-version-tabs {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 6px;
  }
  @media (max-width: 760px) {
    .cm-version-tabs {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }
  }
  .cm-version-tab {
    padding: 6px 8px;
    border-radius: 7px;
    border: 1px solid var(--cp-border);
    background: var(--cp-surface);
    color: var(--cp-text-muted);
    font-family: var(--cp-font);
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    text-align: center;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: border-color 100ms ease;
  }
  .cm-version-tab:hover,
  .cm-version-tab:focus-visible {
    border-color: var(--cp-accent);
    color: var(--cp-text);
  }
  .cm-tab-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--cp-border-strong);
    flex-shrink: 0;
  }
  .cm-version-tab[aria-selected="true"],
  .cm-version-tab.is-active {
    background: var(--cp-accent);
    border-color: var(--cp-accent);
    color: var(--cp-accent-fg);
  }
  .cm-version-tab[aria-selected="true"] .cm-tab-dot,
  .cm-version-tab.is-active .cm-tab-dot {
    background: #ffffff;
  }
  .cm-tab-backup-tag {
    display: inline-block;
    padding: 1px 6px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.03em;
    background: #fce7f3;
    color: #9d174d;
    border: 1px solid rgba(219, 39, 119, 0.35);
  }
  .cm-version-tab[aria-selected="true"] .cm-tab-backup-tag,
  .cm-version-tab.is-active .cm-tab-backup-tag {
    background: #fdf2f8;
    color: #9d174d;
    border-color: #ffffff;
  }

  /* Scrollable Chat Stream */
  .cm-tabpanel {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
  }
  .cm-tabpanel[hidden] {
    display: none !important;
  }
  .ig-backup-scroll {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    padding: 12px 18px 18px;
    background: var(--cp-bg);
  }
  .ig-rec-article {
    display: flex;
    flex-direction: column;
    gap: 10px;
    font-size: 14px;
    line-height: 1.54;
    color: var(--cp-text);
  }
  .cm-version-context-strip {
    padding: 7px 12px;
    border-radius: 8px;
    background: var(--cp-surface);
    border: 1px solid var(--cp-border);
    font-size: 12px;
    color: var(--cp-text-muted);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }
  .cm-version-context-strip strong {
    color: var(--cp-text);
  }
  .cm-context-meta {
    font-size: 11.5px;
    color: var(--cp-text-soft);
  }

  /* Permanent Historical Record Frame */
  .ig-rec-banner {
    padding: 8px 12px;
    border-radius: 10px;
    background: #fffbeb;
    border: 1.5px solid #d97706;
    color: #78350f;
  }
  .ig-rec-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    margin-bottom: 3px;
  }
  .ig-rec-badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-family: var(--cp-mono);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.03em;
  }
  .ig-rec-badge--record {
    background: #b45309;
    color: #ffffff;
  }
  .ig-rec-badge--v4 {
    background: #be185d;
    color: #ffffff;
  }
  .ig-rec-pill {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-family: var(--cp-mono);
    font-size: 11px;
    font-weight: 700;
  }
  .ig-rec-pill--ok {
    background: #dcfce7;
    border: 1px solid #15803d;
    color: #14532d;
  }
  .ig-rec-pill--warn {
    background: #fef3c7;
    border: 1px solid #b45309;
    color: #78350f;
  }
  .ig-rec-disclosure-line {
    margin: 2px 0 0;
    font-size: 12px;
    line-height: 1.38;
    color: #78350f;
  }
  .ig-rec-rate-note {
    margin-top: 5px;
    padding: 4px 9px;
    border-radius: 6px;
    background: #ffffff;
    border: 1px solid rgba(29, 78, 216, 0.24);
    border-left: 3.5px solid var(--cp-accent);
    font-size: 11.5px;
    line-height: 1.38;
    color: var(--cp-text);
  }

  /* User Prompt Bubble (matching webapp .msg-user) */
  .cm-msg {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .cm-msg-user {
    align-self: flex-end;
    max-width: min(88%, 820px);
  }
  .cm-msg-head {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    font-size: 11.5px;
    color: var(--cp-text-muted);
  }
  .cm-user-bubble {
    background: var(--cp-accent-soft);
    border: 1px solid var(--cp-accent-border);
    border-radius: 12px 12px 4px 12px;
    padding: 9px 14px;
    font-size: 13.5px;
    font-weight: 500;
    line-height: 1.48;
    color: var(--cp-text);
  }

  /* Collapsible Record Boxes: Answer styled as Karel's White Assistant Bubble */
  .ig-rec-box {
    border-radius: 12px;
    background: var(--cp-surface);
    border: 1px solid var(--cp-border);
    overflow: hidden;
  }
  .cm-assistant-card {
    border-radius: 4px 12px 12px 12px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
  }
  .cm-assistant-card[open] {
    border: 1.5px solid rgba(29, 78, 216, 0.36);
    background: var(--cp-surface);
  }
  .ig-rec-box-summary {
    list-style: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 9px 14px;
    cursor: pointer;
    user-select: none;
    font-size: 13px;
    font-weight: 600;
    color: var(--cp-text);
    background: var(--cp-bg-elevated);
  }
  .cm-assistant-summary {
    background: var(--cp-bg-elevated);
    color: var(--cp-text);
  }
  .ig-rec-box-summary::-webkit-details-marker {
    display: none;
  }
  .ig-rec-box-summary:hover {
    background: var(--cp-surface-soft);
  }
  .ig-rec-box-title {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
  }
  .ig-rec-box-title::before {
    content: "▸";
    display: inline-block;
    width: 12px;
    transition: transform 0.15s ease;
    color: var(--cp-accent);
  }
  .ig-rec-box[open] > .ig-rec-box-summary .ig-rec-box-title::before {
    transform: rotate(90deg);
  }
  .cm-msg-karel-chip {
    width: 22px;
    height: 22px;
    border-radius: 6px;
    background: var(--cp-accent);
    color: var(--cp-accent-fg);
    display: inline-grid;
    place-items: center;
    font-size: 10.5px;
    font-weight: 700;
    flex-shrink: 0;
  }
  .cm-summary-right {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .cm-elapsed-tag {
    font-size: 11.5px;
    font-weight: 500;
    color: var(--cp-text-muted);
  }
  .ig-rec-box-hint {
    flex-shrink: 0;
    font-family: var(--cp-mono);
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    border: 1px solid var(--cp-border);
    background: var(--cp-surface);
    color: var(--cp-text-muted);
  }
  .ig-rec-box:not([open]) > .ig-rec-box-summary .ig-rec-box-hint::before {
    content: "Rozbalit";
  }
  .ig-rec-box[open] > .ig-rec-box-summary .ig-rec-box-hint::before {
    content: "Sbalit";
  }
  .ig-rec-box-body {
    padding: 12px 16px 14px;
    border-top: 1px solid var(--cp-border);
    background: var(--cp-surface);
  }
  .ig-rec-mark-legend {
    margin: 0 0 10px;
    padding: 5px 10px;
    border-radius: 6px;
    background: var(--cp-bg-elevated);
    border: 1px solid var(--cp-border);
    font-size: 12px;
    color: var(--cp-text-muted);
  }
  mark.ig-finding-mark,
  .ig-finding-swatch {
    background: var(--rec-mark-bg);
    color: var(--rec-mark-fg);
    border: 1px solid var(--rec-mark-border);
    border-left: 3.5px solid var(--rec-mark-bar);
    border-radius: 4px;
    padding: 1px 5px;
    box-decoration-break: clone;
    -webkit-box-decoration-break: clone;
  }

  /* Webapp Markdown Typography inside Karel's Answer (.md-body alignment) */
  .ig-verbatim-answer {
    font-size: 13.8px;
    line-height: 1.56;
    color: var(--cp-text);
  }
  .ig-verbatim-answer code,
  .ig-rec-box code {
    font-family: var(--cp-mono);
    font-size: 12px;
    padding: 1px 5px;
    border-radius: 4px;
    background: var(--cp-surface-soft);
    color: var(--cp-text);
  }
  .ig-md-h3 {
    margin: 14px 0 6px;
    padding-bottom: 4px;
    border-bottom: 1px solid var(--cp-border);
    font-size: 15px;
    font-weight: 700;
    color: var(--cp-text);
  }
  .ig-md-h3:first-child {
    margin-top: 2px;
  }
  .ig-md-h4 {
    margin: 11px 0 4px;
    font-size: 13.8px;
    font-weight: 700;
    color: var(--cp-text);
  }
  .ig-md-p {
    margin: 6px 0;
  }
  .ig-md-list {
    margin: 6px 0 9px;
    padding-left: 20px;
  }
  .ig-md-list li {
    margin-bottom: 4px;
  }
  .ig-md-hr {
    border: 0;
    border-top: 1px solid var(--cp-border);
    margin: 10px 0;
  }
  .ig-md-quote {
    margin: 8px 0;
    padding: 7px 12px;
    border-left: 3px solid var(--cp-accent);
    background: var(--cp-bg-elevated);
    border-radius: 0 7px 7px 0;
    color: var(--cp-text-muted);
  }
  .ig-md-table-wrap {
    overflow-x: auto;
    margin: 8px 0;
  }
  .ig-md-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
  }
  .ig-md-table th,
  .ig-md-table td {
    padding: 6px 9px;
    border: 1px solid var(--cp-border);
    text-align: left;
    vertical-align: top;
  }
  .ig-md-table th {
    background: var(--cp-bg-elevated);
    color: var(--cp-text-muted);
    font-size: 11.5px;
    font-weight: 700;
  }
  .ig-evidence-url {
    font-family: var(--cp-mono);
    font-size: 12px;
    word-break: break-all;
    color: var(--cp-accent);
  }
  .ig-api-cite {
    display: inline-block;
    padding: 0 5px;
    border-radius: 4px;
    font-family: var(--cp-mono);
    font-size: 11.5px;
    background: var(--cp-accent-soft);
    border: 1px solid var(--cp-accent-border);
    color: var(--cp-accent);
  }
  .cm-msg-provenance {
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px dashed var(--cp-border);
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
  }
  .cm-prov-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    background: var(--cp-surface-soft);
    border: 1px solid var(--cp-border);
    color: var(--cp-text-muted);
  }
  .cm-prov-pill--ro {
    background: var(--cp-success-soft);
    border-color: rgba(21, 128, 61, 0.28);
    color: var(--cp-success);
  }
  .cm-mark-note {
    margin-left: auto;
    font-size: 11px;
    color: var(--cp-text-soft);
  }
  .ig-rec-bdm-title {
    margin: 0 0 6px;
    font-size: 16px;
    color: var(--cp-text);
  }
  .ig-rec-commentary-row,
  .ig-rec-empty-tools,
  .ig-rec-provenance,
  .ig-rec-adjudication {
    margin: 4px 0;
    font-size: 13px;
    color: var(--cp-text-muted);
  }
  .ig-raw-md {
    margin: 0;
    padding: 10px 12px;
    border-radius: 8px;
    background: var(--cp-bg-elevated);
    border: 1px solid var(--cp-border);
    font-family: var(--cp-mono);
    font-size: 12px;
    line-height: 1.45;
    white-space: pre-wrap;
    word-break: break-word;
    color: var(--cp-text-muted);
  }

  /* Read-Only Recorded Footer (replaces live composer — zero fake inputs/buttons) */
  .cm-readonly-footer {
    padding: 8px 16px;
    border-top: 1px solid var(--cp-border);
    background: var(--cp-bg-elevated);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px 12px;
    font-size: 11.5px;
    color: var(--cp-text-muted);
    flex-shrink: 0;
  }

  @media print {
    .ig-backup-dock,
    .ig-backup-dialog {
      display: none !important;
    }
  }
  html[data-print] .ig-backup-dock,
  html[data-print] .ig-backup-dialog {
    display: none !important;
  }
"""


def _render_backup_dialog_html(
    records: tuple[RecordedRunEvidence, ...],
    facts: DeckFacts,
) -> str:
    import html as html_mod

    esc = html_mod.escape
    tabs_html: list[str] = []
    panels_html: list[str] = []
    first_rec = records[0]
    first_sub = f"{first_rec.agent_version} · {first_rec.model} · {_run_suite_label(first_rec)} ({first_rec.captured_date_cs})"

    for idx, rec in enumerate(records):
        is_first = idx == 0
        backup_chip = '<span class="cm-tab-backup-tag">BACKUP</span>' if rec.is_backup_only else ""
        extra_cls = " ig-backup-tab--v4" if rec.is_backup_only else ""
        agent_sub = f"{rec.agent_version} · {rec.model} · {_run_suite_label(rec)} ({rec.captured_date_cs})"
        tabs_html.append(
            f'            <button type="button" role="tab" class="cm-version-tab ig-backup-tab{extra_cls}" '
            f'id="ig-backup-tab-{rec.rung}" data-backup-tab="{rec.rung}" '
            f'data-agent-sub="{esc(agent_sub)}" '
            f'aria-controls="ig-backup-panel-{rec.rung}" '
            f'aria-selected="{"true" if is_first else "false"}" '
            f'tabindex="{"0" if is_first else "-1"}">'
            f'<span class="cm-tab-dot" aria-hidden="true"></span>'
            f'<span>Karel {esc(rec.rung)}</span>{backup_chip}</button>'
        )
        hidden_attr = "" if is_first else " hidden"
        article = _render_record_article_html(rec, "ig-deck-rec", facts.question)
        panels_html.append(
            f'          <div role="tabpanel" class="cm-tabpanel" id="ig-backup-panel-{rec.rung}" '
            f'aria-labelledby="ig-backup-tab-{rec.rung}" data-backup-panel="{rec.rung}"{hidden_attr}>\n'
            f'            <div class="ig-backup-scroll">\n{article}\n            </div>\n'
            f'          </div>'
        )
    tabs_joined = "\n".join(tabs_html)
    panels_joined = "\n".join(panels_html)
    sidebar_html = _render_erp_sidebar_backdrop_html(facts)
    demo_iso = facts.demo_date.isoformat()

    return f"""<aside class="deck-chrome ig-backup-dock" id="ig-backup-dock" aria-label="Záložní záznamy výsledků">
  <button type="button" class="ig-backup-open-btn" id="ig-backup-open" data-backup-variant="neutral">Záznamy v0–v4 (B)</button>
</aside>

<dialog class="ig-backup-dialog" id="ig-backup-dialog" aria-label="Záznam výsledku">
  <div class="cm-topbar">
    <div class="cm-brand">
      <div class="cm-brand-mark" aria-hidden="true">CM</div>
      <div>
        <div class="cm-brand-title">Contoso Moravia ERP · Provoz, sklady a nákup</div>
        <div class="cm-brand-sub">Závod {esc(facts.company_city)} · Scénář: {esc(demo_iso)} · offline záznam</div>
      </div>
      <span class="cm-mode-badge cm-mode-badge--record">ZÁZNAM VÝSLEDKU – není živý běh</span>
      <span class="cm-mode-badge cm-mode-badge--v4" id="ig-backup-topbar-v4" hidden>BACKUP v4</span>
    </div>
    <div class="cm-topbar-actions">
      <div class="cm-context-chip">
        <span class="cm-user-avatar" aria-hidden="true">JK</span>
        <span>Role: <strong>Jana Králová</strong> · bez živé relace</span>
      </div>
      <span class="cm-active-panel-pill" id="ig-backup-panel-pill">Panel Karel (v0)</span>
      <button type="button" class="cm-btn cm-btn-primary ig-backup-close-btn" data-backup-close>← Zpět do prezentace (Esc)</button>
    </div>
  </div>
  <div class="cm-workspace">
    {sidebar_html}
    <div class="cm-chat-stage">
      <div class="cm-chat-panel">
        <div class="cm-chat-header">
          <div class="cm-chat-title-wrap">
            <div class="cm-karel-avatar" aria-hidden="true">KA</div>
            <div>
              <h2 class="cm-chat-title">Karel · AI asistent provozu a nákupu</h2>
              <div class="cm-chat-sub" id="ig-backup-agent-sub">{esc(first_sub)}</div>
            </div>
          </div>
          <div class="cm-chat-header-right">
            <span class="cm-ro-chip">Offline záznam · do_action = 0×</span>
            <button type="button" class="cm-btn ig-backup-close-btn" data-backup-close>Zavřít ×</button>
          </div>
        </div>
        <div class="cm-ladder-bar">
          <div class="cm-version-tabs ig-backup-tabs" role="tablist" aria-label="Stupně záznamů v0 až v4">
{tabs_joined}
          </div>
        </div>
{panels_joined}
        <div class="cm-readonly-footer">
          <span>Režim pouze pro čtení · Zobrazen uložený historický běh z 12. 11. 2026 (zadávání nových dotazů probíhá v živé aplikaci).</span>
          <span class="cm-mono">Klávesy: ←/→ verze · Esc nebo B návrat do prezentace</span>
        </div>
      </div>
    </div>
  </div>
</dialog>"""


def render_recorded_results_html(
    facts: DeckFacts,
    records: tuple[RecordedRunEvidence, ...] | None = None,
) -> str:
    import html as html_mod

    recs = records if records is not None else load_recorded_runs()
    mit_banner = _mit_html_banner()
    shared_css = _backup_viewer_shared_css()
    esc = html_mod.escape

    first_rec = recs[0]
    first_sub = f"{first_rec.agent_version} · {first_rec.model} · {_run_suite_label(first_rec)} ({first_rec.captured_date_cs})"
    nav_links = "\n".join(
        f'            <a class="cm-version-tab rec-jump-pill{" is-active" if idx == 0 else ""}" '
        f'href="#rec-{r.rung}" data-standalone-tab="{r.rung}" '
        f'data-agent-sub="{esc(f"{r.agent_version} · {r.model} · {_run_suite_label(r)} ({r.captured_date_cs})")}">'
        f'<span class="cm-tab-dot" aria-hidden="true"></span>'
        f'<span>Karel {esc(r.rung)}</span>'
        f'{"<span class=\"cm-tab-backup-tag\">BACKUP</span>" if r.is_backup_only else ""}</a>'
        for idx, r in enumerate(recs)
    )
    sections_html = "\n\n".join(
        f'<section class="rec-standalone-section" id="rec-{r.rung}" data-standalone-panel="{r.rung}">\n'
        f'{_render_record_article_html(r, "standalone-rec", facts.question)}\n'
        f"</section>"
        for r in recs
    )
    sidebar_html = _render_erp_sidebar_backdrop_html(facts)
    demo_iso = facts.demo_date.isoformat()

    return f"""<!DOCTYPE html>
{mit_banner}
<html lang="cs" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Záznamy výsledků v0–v4 (BACKUP) — {PRESENTATION_TITLE}</title>
<style>
  html, body {{
    margin: 0;
    padding: 0;
    min-height: 100vh;
  }}
  body.rec-theme-scope {{
    background: var(--cp-bg);
    color: var(--cp-text);
    font-family: var(--cp-font);
    line-height: 1.5;
    display: flex;
    flex-direction: column;
    min-height: 100vh;
  }}
  header.cm-topbar {{
    position: sticky;
    top: 0;
    z-index: 20;
  }}
  main.cm-standalone-workspace {{
    flex: 1;
    max-width: 1520px;
    width: 100%;
    margin: 0 auto;
    min-height: 0;
  }}
  @media (min-width: 900px) {{
    html.cm-js-shell,
    html.cm-js-shell body.rec-theme-scope {{
      height: 100vh;
      overflow: hidden;
    }}
  }}
  @media print {{
    html.cm-js-shell,
    html.cm-js-shell body.rec-theme-scope {{
      height: auto !important;
      overflow: visible !important;
    }}
  }}
  .cm-standalone-stream {{
    padding: 12px 18px 24px;
    background: var(--cp-bg);
    flex: 1;
    min-height: 0;
    overflow-y: auto;
  }}
  .rec-intro-card {{
    margin-bottom: 12px;
  }}
  .rec-standalone-section {{
    margin-bottom: 20px;
    scroll-margin-top: 76px;
  }}
  .rec-standalone-section[hidden] {{
    display: none !important;
  }}
{shared_css}
</style>
</head>
<body class="rec-theme-scope">
<header class="cm-topbar">
  <div class="cm-brand">
    <div class="cm-brand-mark" aria-hidden="true">CM</div>
    <div>
      <h1 class="cm-brand-title">Contoso Moravia ERP · Záznamy výsledků v0–v4</h1>
      <div class="cm-brand-sub">
        Závod {esc(facts.company_city)} · Scénář: {esc(demo_iso)} · {esc(PRESENTATION_EVENT)} ({esc(facts.demo_date_cs.replace(NBSP, " "))}) · Primárně <strong>ŽIVÉ DEMO</strong>
      </div>
    </div>
    <span class="cm-mode-badge cm-mode-badge--record">ZÁZNAM VÝSLEDKU – není živý běh</span>
    <span class="cm-mode-badge cm-mode-badge--v4" id="cm-standalone-v4-pill" hidden>BACKUP v4</span>
  </div>
  <nav class="cm-topbar-actions" aria-label="Navigace záznamů">
    <div class="cm-context-chip">
      <span class="cm-user-avatar" aria-hidden="true">JK</span>
      <span>Role: <strong>Jana Králová</strong> · bez živé relace</span>
    </div>
    <button type="button" class="cm-btn" id="cm-toggle-all-btn" aria-pressed="false">Všech 5 pod sebou</button>
    <a class="cm-btn" href="presenter-console.html">Řečnický pult</a>
    <a class="cm-btn cm-btn-primary" href="karel-microsoft-iq-prezentace.html">← Hlavní prezentace</a>
  </nav>
</header>
<main class="cm-workspace cm-standalone-workspace">
  {sidebar_html}
  <div class="cm-chat-stage">
    <div class="cm-chat-panel">
      <div class="cm-chat-header">
        <div class="cm-chat-title-wrap">
          <div class="cm-karel-avatar" aria-hidden="true">KA</div>
          <div>
            <h2 class="cm-chat-title">Karel · AI asistent provozu a nákupu</h2>
            <div class="cm-chat-sub" id="cm-standalone-agent-sub">{esc(first_sub)}</div>
          </div>
        </div>
        <div class="cm-chat-header-right">
          <span class="cm-ro-chip">Offline záznam · do_action = 0×</span>
        </div>
      </div>
      <div class="cm-ladder-bar">
        <div class="cm-version-tabs" role="navigation" aria-label="Výběr verze záznamu v0 až v4">
{nav_links}
        </div>
      </div>
      <div class="cm-standalone-stream">
        <details class="ig-rec-box rec-intro-card" data-rec-section="intro">
          <summary class="ig-rec-box-summary">
            <span class="ig-rec-box-title">Společná kanonická otázka pro v0–v4 a původ uložených záznamů (<code>12. 11. 2026</code>)</span>
            <span class="ig-rec-box-hint" aria-hidden="true"></span>
          </summary>
          <div class="ig-rec-box-body">
            <p style="margin:0 0 8px;font-size:13.5px">
              <strong>Stejná kanonická otázka pro všechny verze (v0–v4):</strong>
              <code>{esc(facts.question)}</code>
            </p>
            <p style="margin:0;font-size:12.5px;color:var(--cp-text-muted)">
              Všech pět záznamů pochází ze skutečných uložených výstupů Responses API v repozitáři
              (<code>docs/evidence/issue-13-run12/</code> pro <code>v0–v3</code> a <code>docs/evidence/issue-13-run11/</code> pro <code>v4</code>, pořízeno <code>12. 11. 2026</code>).
              Osobní a infrastrukturní identifikátory tenantu byly nahrazeny bezpečnými zástupkami; doslovné odpovědi modelů jsou jinak v plném rozsahu zachovány.
            </p>
          </div>
        </details>
{sections_html}
      </div>
      <div class="cm-readonly-footer">
        <span>Režim pouze pro čtení · Zobrazen uložený historický běh z 12. 11. 2026 (zadávání nových dotazů probíhá v živé aplikaci).</span>
        <span class="cm-mono">Přepněte verzi Karel v0–v4 nahoře nebo zobrazte všech 5 pod sebou</span>
      </div>
    </div>
  </div>
</main>
<script>
(function () {{
  document.documentElement.classList.add("cm-js-shell");
  var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-standalone-tab]"));
  var panels = Array.prototype.slice.call(document.querySelectorAll("[data-standalone-panel]"));
  var toggleAllBtn = document.getElementById("cm-toggle-all-btn");
  var agentSubEl = document.getElementById("cm-standalone-agent-sub");
  var v4PillEl = document.getElementById("cm-standalone-v4-pill");
  var streamEl = document.querySelector(".cm-standalone-stream");
  if (!tabs.length || !panels.length) return;

  var showAll = false;
  var currentRung = "v0";

  function applyState(rung) {{
    if (rung) currentRung = rung;
    tabs.forEach(function (tab) {{
      var match = !showAll && tab.getAttribute("data-standalone-tab") === currentRung;
      tab.classList.toggle("is-active", match);
      if (tab.getAttribute("data-standalone-tab") === currentRung && agentSubEl && !showAll) {{
        var sub = tab.getAttribute("data-agent-sub");
        if (sub) agentSubEl.textContent = sub;
      }}
    }});
    if (showAll && agentSubEl) {{
      agentSubEl.textContent = "karel-v0..v4 · gpt-6.1-sol · všech 5 uložených běhů (12. 11. 2026)";
    }}
    if (v4PillEl) {{
      v4PillEl.hidden = !(showAll || currentRung === "v4");
    }}
    panels.forEach(function (panel) {{
      panel.hidden = !showAll && panel.getAttribute("data-standalone-panel") !== currentRung;
    }});
    if (toggleAllBtn) {{
      toggleAllBtn.setAttribute("aria-pressed", showAll ? "true" : "false");
      toggleAllBtn.classList.toggle("cm-btn-primary", showAll);
      toggleAllBtn.textContent = showAll ? "Zobrazit po jedné verzi" : "Všech 5 pod sebou";
    }}
    window.scrollTo(0, 0);
    if (streamEl) streamEl.scrollTop = 0;
  }}

  function syncFromHash() {{
    var m = /^#rec-(v[0-4])$/.exec(window.location.hash || "");
    if (m) {{
      showAll = false;
      applyState(m[1]);
    }} else if (!showAll) {{
      applyState(currentRung);
    }}
  }}

  tabs.forEach(function (tab) {{
    tab.addEventListener("click", function (e) {{
      e.preventDefault();
      var rung = tab.getAttribute("data-standalone-tab") || "v0";
      showAll = false;
      applyState(rung);
      if (window.history && typeof window.history.replaceState === "function") {{
        window.history.replaceState(null, "", "#rec-" + rung);
      }} else {{
        window.location.hash = "rec-" + rung;
      }}
    }});
  }});

  if (toggleAllBtn) {{
    toggleAllBtn.addEventListener("click", function () {{
      showAll = !showAll;
      applyState(currentRung);
    }});
  }}

  window.addEventListener("hashchange", syncFromHash);
  syncFromHash();
}})();
</script>
</body>
</html>
"""


def render_source_html(
    facts: DeckFacts,
    records: tuple[RecordedRunEvidence, ...] | None = None,
) -> str:
    recs = records if records is not None else load_recorded_runs()
    backup_dialog_html = _render_backup_dialog_html(recs, facts)
    backup_css = _backup_viewer_shared_css()

    cover_iq_badges = _render_iq_badge_spans(
        "iq-icon-badge--cover",
        ((34, 38), (38, 38), (38, 38), (30, 30)),
        "          ",
    )
    arch_iq_badges = _render_iq_badge_spans(
        "iq-icon-badge--sm",
        ((28, 31), (32, 32), (32, 32), (25, 25)),
        "                ",
    )

    appearance_js, tokens_css = _read_canonical_head_assets()
    s04_defs = _svg_harmony_defs("s04-ig-grad")
    s05_defs = _svg_harmony_defs("s05-ig-grad")
    s09_defs = _svg_harmony_defs("s09-ig-grad", y2="0")
    s11_defs = _svg_harmony_defs("s11-ig-grad")

    agent365_pillars = (
        (
            "Dohled",
            "Observe",
            f"Přehled o{NBSP}každém agentovi, vlastníkovi, využití, chování, propojeních.",
            "assets/ignite/icon-observability.svg",
            "Oficiální ikona pilíře Dohled a Observability v Agent 365",
        ),
        (
            "Správa",
            "Govern",
            "Onboarding, přístupy, pravidla, audit, životní cyklus.",
            "assets/ignite/icon-control-plane.svg",
            "Oficiální ikona pilíře Správa a Control Plane v Agent 365",
        ),
        (
            "Zabezpečení",
            "Secure",
            f"Ochrana identit a{NBSP}dat, detekce rizik, vyšetřování hrozeb.",
            "assets/ignite/icon-defender.svg",
            "Oficiální ikona pilíře Zabezpečení a ochrany v Agent 365",
        ),
    )
    agent365_cards_block = "\n".join(
        f'          <div class="agent365-card">\n'
        f'            <span class="iq-icon-badge agent365-medallion">'
        f'<img src="{icon_src}" alt="{icon_alt}" width="40" height="40"></span>\n'
        f'            <h3 class="agent365-pillar-name">{title_cs}</h3>\n'
        f'            <span class="agent365-pillar-sub">{subtitle_en}</span>\n'
        f'            <p class="agent365-pillar-desc">{desc_cs}</p>\n'
        f'          </div>'
        for title_cs, subtitle_en, desc_cs, icon_src, icon_alt in agent365_pillars
    )

    stock_cs = num(facts.stock_units, 0)
    daily_cs = num(facts.daily_consumption_units, 0)
    req_qty_cs = num(facts.purchase_units, 0)
    tw_cap_cs = num(facts.tailwind_capacity_units, 0)
    lw_split_cs = num(facts.litware_split_units, 0)
    cfo_limit_cs = num(facts.cfo_limit_czk, 0)
    v3_eur = num(facts.v3_cost_eur, 0)
    v3_thr = num(facts.v3_threshold_rate, 1)
    cnb_rate = num(facts.historical_cnb_rate, 3)
    v3_czk = num(facts.v3_cost_czk_at_historical_rate, 0)
    v4_eur = num(facts.v4_total_eur, 0)
    mit_banner = _mit_html_banner()
    ms_logo_svg = _inline_microsoft_logo_svg()

    return f"""<!DOCTYPE html>
{mit_banner}
<html lang="cs" data-default-accent="blue" data-default-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="doc-id" content="microsoft-iq-karel-demo">
<title>{PRESENTATION_TITLE}</title>
<meta name="description" content="{PRESENTATION_TITLE} — {PRESENTATION_EVENT} ({facts.demo_date_cs.replace(NBSP, ' ')}), scénář {facts.company_name}">
<script data-doc-bootstrap>
{appearance_js}
</script>
<style data-doc-tokens>
{tokens_css}
</style>
<link rel="stylesheet" href="assets/deck.css">
<link rel="stylesheet" href="assets/compositions.css">
<style data-deck-layout>
  /* MS Ignite FY27 (2026 Breakout Design Guide) visual system scoped to .deck-stage */
  @media screen {{
    html[data-theme="dark"] body {{
      background: #050721;
    }}
    html[data-theme="light"] body {{
      background: #e8e6df;
    }}
    html[data-theme="dark"] .deck-stage {{
      --font-sans: "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      --bg: #050721;
      --surface: #1b3057;
      --surface-2: rgba(5, 7, 33, 0.56);
      --surface-3: rgba(5, 7, 33, 0.78);
      --border: rgba(255, 255, 255, 0.22);
      --border-strong: rgba(173, 229, 241, 0.44);
      --text: #ffffff;
      --text-muted: #dbe7f6;
      --text-faint: #b9cde6;
      --accent: #ade5f1;
      --accent-strong: #ffffff;
      --accent-soft: rgba(5, 7, 33, 0.72);
      --accent-border: rgba(173, 229, 241, 0.62);
      --warn: #ffd34e;
      --warn-soft: rgba(5, 7, 33, 0.68);
      --warn-border: rgba(255, 211, 78, 0.56);
      --ig-canvas-grad: linear-gradient(152deg, #2a446f 0%, #182b52 56%, #091330 100%);
      --ig-stop-1: #da4494;
      --ig-stop-2: #0078d4;
      --ig-stop-3: #4ba647;
      --ig-grad-harmony: linear-gradient(95deg, var(--ig-stop-1) 0%, var(--ig-stop-2) 52%, var(--ig-stop-3) 100%);
      --ig-pill-grad: linear-gradient(95deg, #9e1b63 0%, #005ba1 52%, #1e6b24 100%);
      --ig-subtle-bg: rgba(5, 7, 33, 0.58);
      --ig-inset-bg: rgba(255, 255, 255, 0.085);
      --ig-inset-border: rgba(173, 229, 241, 0.34);
      --ig-highlight-core: #050721;
      --ig-contrast-bg: #f4f3f5;
      --ig-on-contrast: #050721;
      --ig-badge-bg: #f4f3f5;
      --ig-badge-stroke: #94a3b8;
      --ig-wrapper-border: rgba(255, 255, 255, 0.78);
      --ig-line-solid: #aab5c6;
      --ig-bar-muted: #2d4b7c;
      --ig-step-1: #4d80b8;
      --ig-step-2: #3f6ea6;
      --ig-step-3: #335c93;
      --ig-step-4: #294c7f;
      --ig-step-5: #203d6a;
      --ig-bar-over: rgba(173, 229, 241, 0.30);
      --ig-bar-fill: #ade5f1;
      --ig-bar-on-fill: #050721;
      --ig-bar-split: #8ce082;
      --ig-bar-on-split: #050721;
      --ig-title-bg: url("assets/ignite/bg-dark-title.jpeg");
      --ig-demo-bg: url("assets/ignite/bg-dark-demo.jpeg");
      --ig-title-scrim: linear-gradient(90deg, rgba(5, 7, 33, 0.84) 0%, rgba(5, 7, 33, 0.64) 50%, rgba(5, 7, 33, 0.06) 76%);
      --ig-demo-scrim: linear-gradient(90deg, rgba(5, 7, 33, 0.94) 0%, rgba(5, 7, 33, 0.88) 70%, rgba(5, 7, 33, 0.56) 100%);
      --ig-h1-accent: #ade5f1;
    }}
    html[data-theme="dark"] .deck-progress {{
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(5, 7, 33, 0.82);
      border: 1px solid rgba(255, 255, 255, 0.22);
      color: #dbe7f6;
    }}
    html[data-theme="light"] .deck-stage {{
      --font-sans: "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      --bg: #e8e6df;
      --surface: #ffffff;
      --surface-2: rgba(5, 7, 33, 0.055);
      --surface-3: rgba(5, 7, 33, 0.105);
      --border: rgba(5, 7, 33, 0.16);
      --border-strong: rgba(42, 68, 111, 0.36);
      --text: #050721;
      --text-muted: #243b61;
      --text-faint: #44597d;
      --accent: #005ba1;
      --accent-strong: #050721;
      --accent-soft: rgba(0, 120, 212, 0.09);
      --accent-border: rgba(0, 91, 161, 0.48);
      --warn: #7a5600;
      --warn-soft: rgba(255, 185, 0, 0.14);
      --warn-border: rgba(122, 86, 0, 0.44);
      --ig-canvas-grad: linear-gradient(180deg, #ffffff 0%, #f8f8fa 100%);
      --ig-stop-1: #da4494;
      --ig-stop-2: #0078d4;
      --ig-stop-3: #4ba647;
      --ig-grad-harmony: linear-gradient(95deg, var(--ig-stop-1) 0%, var(--ig-stop-2) 52%, var(--ig-stop-3) 100%);
      --ig-pill-grad: linear-gradient(95deg, #9e1b63 0%, #005ba1 52%, #1e6b24 100%);
      --ig-subtle-bg: rgba(5, 7, 33, 0.055);
      --ig-inset-bg: rgba(42, 68, 111, 0.09);
      --ig-inset-border: rgba(42, 68, 111, 0.28);
      --ig-highlight-core: #ffffff;
      --ig-contrast-bg: #2a446f;
      --ig-on-contrast: #ffffff;
      --ig-badge-bg: #f4f3f5;
      --ig-badge-stroke: #94a3b8;
      --ig-wrapper-border: rgba(5, 7, 33, 0.68);
      --ig-line-solid: #5a6b85;
      --ig-bar-muted: #dce4f0;
      --ig-step-1: #a7c8e8;
      --ig-step-2: #bbd3ec;
      --ig-step-3: #ccdef0;
      --ig-step-4: #dce6f3;
      --ig-step-5: #e8eef6;
      --ig-bar-over: rgba(0, 91, 161, 0.18);
      --ig-bar-fill: #005ba1;
      --ig-bar-on-fill: #ffffff;
      --ig-bar-split: #1e6b24;
      --ig-bar-on-split: #ffffff;
      --ig-title-bg: url("assets/ignite/bg-light-title.jpeg");
      --ig-demo-bg: url("assets/ignite/bg-light-demo.jpeg");
      --ig-title-scrim: linear-gradient(90deg, rgba(255, 255, 255, 0.92) 0%, rgba(255, 255, 255, 0.78) 50%, rgba(255, 255, 255, 0.04) 76%);
      --ig-demo-scrim: linear-gradient(90deg, rgba(255, 255, 255, 0.96) 0%, rgba(255, 255, 255, 0.92) 70%, rgba(255, 255, 255, 0.65) 100%);
      --ig-h1-accent: #050721;
    }}
    html[data-theme="light"] .deck-progress {{
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.90);
      border: 1px solid rgba(5, 7, 33, 0.18);
      color: #243b61;
    }}
    html[data-theme="dark"][data-accent="green"] .deck-stage {{
      --accent: #8ce082;
      --accent-border: rgba(140, 224, 130, 0.62);
      --ig-stop-1: #0078d4;
      --ig-stop-2: #31937d;
      --ig-stop-3: #4ba647;
      --ig-pill-grad: linear-gradient(95deg, #005ba1 0%, #16695c 52%, #1e6b24 100%);
      --ig-bar-fill: #8ce082;
      --ig-bar-split: #ade5f1;
    }}
    html[data-theme="light"][data-accent="green"] .deck-stage {{
      --accent: #1e6b24;
      --accent-border: rgba(30, 107, 36, 0.48);
      --ig-stop-1: #0078d4;
      --ig-stop-2: #31937d;
      --ig-stop-3: #4ba647;
      --ig-pill-grad: linear-gradient(95deg, #005ba1 0%, #16695c 52%, #1e6b24 100%);
      --ig-bar-fill: #1e6b24;
      --ig-bar-split: #005ba1;
    }}
    html[data-theme="dark"][data-accent="red"] .deck-stage {{
      --accent: #f9b4ce;
      --accent-border: rgba(249, 180, 206, 0.62);
      --ig-stop-1: #da4494;
      --ig-stop-2: #6d59bf;
      --ig-stop-3: #0078d4;
      --ig-pill-grad: linear-gradient(95deg, #9e1b63 0%, #4b3899 52%, #005ba1 100%);
      --ig-bar-fill: #f9b4ce;
    }}
    html[data-theme="light"][data-accent="red"] .deck-stage {{
      --accent: #9e1b63;
      --accent-border: rgba(158, 27, 99, 0.48);
      --ig-stop-1: #da4494;
      --ig-stop-2: #6d59bf;
      --ig-stop-3: #0078d4;
      --ig-pill-grad: linear-gradient(95deg, #9e1b63 0%, #4b3899 52%, #005ba1 100%);
      --ig-bar-fill: #9e1b63;
    }}
    html[data-theme="dark"][data-accent="yellow"] .deck-stage {{
      --accent: #ffd34e;
      --accent-border: rgba(255, 211, 78, 0.62);
      --ig-stop-1: #ffb900;
      --ig-stop-2: #0078d4;
      --ig-stop-3: #4ba647;
      --ig-pill-grad: linear-gradient(95deg, #7a5600 0%, #005ba1 52%, #1e6b24 100%);
      --ig-bar-fill: #ffd34e;
    }}
    html[data-theme="light"][data-accent="yellow"] .deck-stage {{
      --accent: #7a5600;
      --accent-border: rgba(122, 86, 0, 0.48);
      --ig-stop-1: #ffb900;
      --ig-stop-2: #0078d4;
      --ig-stop-3: #4ba647;
      --ig-pill-grad: linear-gradient(95deg, #7a5600 0%, #005ba1 52%, #1e6b24 100%);
      --ig-bar-fill: #7a5600;
    }}
  }}
  @media print {{
    .deck-stage {{
      --font-sans: "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      --bg: #ffffff;
      --surface: #ffffff;
      --surface-2: #f4f3f5;
      --surface-3: #e7eaf0;
      --border: #cbd5e1;
      --border-strong: #64748b;
      --text: #050721;
      --text-muted: #243b61;
      --accent: #005ba1;
      --accent-strong: #050721;
      --accent-soft: #eef5fc;
      --accent-border: #005ba1;
      --warn: #7a5600;
      --warn-soft: #fef9e7;
      --warn-border: #b45309;
      --ig-stop-1: #da4494;
      --ig-stop-2: #0078d4;
      --ig-stop-3: #4ba647;
      --ig-grad-harmony: linear-gradient(95deg, var(--ig-stop-1) 0%, var(--ig-stop-2) 52%, var(--ig-stop-3) 100%);
      --ig-pill-grad: linear-gradient(95deg, #9e1b63 0%, #005ba1 52%, #1e6b24 100%);
      --ig-subtle-bg: #f4f3f5;
      --ig-inset-bg: #e7eaf0;
      --ig-inset-border: #94a3b8;
      --ig-highlight-core: #ffffff;
      --ig-contrast-bg: #2a446f;
      --ig-on-contrast: #ffffff;
      --ig-badge-bg: #f4f3f5;
      --ig-badge-stroke: #94a3b8;
      --ig-wrapper-border: #2a446f;
      --ig-line-solid: #475569;
      --ig-bar-muted: #dce4f0;
      --ig-step-1: #a7c8e8;
      --ig-step-2: #bbd3ec;
      --ig-step-3: #ccdef0;
      --ig-step-4: #dce6f3;
      --ig-step-5: #e8eef6;
      --ig-bar-over: rgba(0, 91, 161, 0.18);
      --ig-bar-fill: #005ba1;
      --ig-bar-on-fill: #ffffff;
      --ig-bar-split: #1e6b24;
      --ig-bar-on-split: #ffffff;
      --ig-h1-accent: #050721;
    }}
    .deck-stage .slide {{
      background: #ffffff !important;
      background-image: none !important;
      color: #050721 !important;
    }}
  }}
  .deck-stage {{
    font-family: var(--font-sans);
  }}
  .deck-stage .slide {{
    background: var(--ig-canvas-grad, var(--surface));
    color: var(--text);
    font-family: var(--font-sans);
  }}
  .deck-stage .slide#S01 {{
    background-image: var(--ig-title-scrim), var(--ig-title-bg);
    background-size: cover, cover;
    background-position: center, center right;
    background-repeat: no-repeat;
  }}
  .deck-stage .slide.slide--pathways-demo {{
    background-image: var(--ig-demo-scrim), var(--ig-demo-bg);
    background-size: cover, cover;
    background-position: center, center right;
    background-repeat: no-repeat;
  }}
  .deck-stage .slide-eyebrow {{
    color: var(--accent);
    font-weight: 700;
    letter-spacing: 0.07em;
  }}
  .deck-stage .slide-title {{
    font-weight: 650;
    line-height: 1.13;
    letter-spacing: -0.018em;
    color: var(--text);
  }}
  .deck-stage .composition-media {{
    aspect-ratio: 16 / 9;
    border-radius: 20px;
    overflow: hidden;
    border: 1.5px solid var(--border-strong);
    box-shadow: 0 12px 30px rgba(5, 7, 33, 0.24);
  }}
  .deck-stage .composition-media img {{
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center;
  }}
  .deck-stage .callout {{
    border-radius: 4px 16px 16px 4px;
    background: var(--ig-subtle-bg);
    border: 1px solid var(--ig-inset-border);
  }}
  .deck-stage .callout--verdict {{
    border-left: 4px solid var(--accent);
  }}
  .ig-multi-wrap {{
    margin: 0;
    min-width: 0;
    padding: 12px 16px 16px;
    border-radius: 26px;
    border: 1.5px solid var(--ig-wrapper-border);
    background: rgba(255, 255, 255, 0.015);
  }}
  .ig-multi-legend {{
    padding: 0 12px;
    margin-left: 16px;
    font-family: var(--font-mono);
    font-size: 13.5px;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--accent);
  }}
    @media screen and (prefers-reduced-motion: no-preference) {{
    @keyframes ig-stagger-in {{
      from {{ opacity: 0.28; transform: translateY(8px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.miq-domain-card, .ig-setup-list > li, .agent365-card) {{
      animation: ig-stagger-in 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.miq-domain-card, .ig-setup-list > li, .agent365-card):nth-child(2) {{
      animation-delay: 0.06s;
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.miq-domain-card, .ig-setup-list > li, .agent365-card):nth-child(3) {{
      animation-delay: 0.12s;
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.miq-domain-card, .ig-setup-list > li, .agent365-card):nth-child(4) {{
      animation-delay: 0.18s;
    }}
    .js .iq-pillar-card.frag {{
      transform: translateY(8px);
      transition: opacity 0.22s ease, transform 0.22s ease;
    }}
    .js .iq-pillar-card.frag[data-shown] {{
      transform: translateY(0);
    }}
  }}
  .ig-highlight-shell {{
    padding: 2.5px;
    border-radius: 18px;
    background: var(--ig-grad-harmony);
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }}
  .ig-highlight-shell--pill {{
    border-radius: 999px;
  }}
  .ig-highlight-inner {{
    border-radius: 15.5px;
    background: var(--ig-highlight-core);
    color: var(--text);
  }}
  .ig-highlight-shell--pill > .ig-highlight-inner {{
    border-radius: 999px;
  }}
  .diagram-svg {{
    display: block;
    width: 100%;
    height: auto;
    max-height: 410px;
    font-family: var(--font-sans);
  }}
  .hero-h1 {{
    margin: 0 0 12px;
    font-size: 46px;
    line-height: 1.08;
    letter-spacing: -0.024em;
    font-weight: 660;
  }}
  .iq-icon-badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 68px;
    height: 68px;
    border-radius: 16px;
    background: var(--ig-badge-bg);
    border: 1.5px solid var(--ig-badge-stroke);
    box-shadow: 0 4px 12px rgba(5, 7, 33, 0.18);
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }}
  .iq-icon-badge--sm {{
    width: 44px;
    height: 44px;
    border-radius: 11px;
  }}
  .iq-icon-badge--xs {{
    width: 34px;
    height: 34px;
    border-radius: 9px;
  }}
  .iq-icon-badge img {{
    display: block;
    object-fit: contain;
  }}
  .miq-arch-stack {{
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}
  .miq-arch-flow {{
    display: block;
    width: 100%;
    height: 16px;
  }}
  .miq-arch-top {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 28px;
    padding: 12px 24px;
    background: var(--ig-inset-bg);
    border: 1px solid var(--ig-inset-border);
    border-radius: 14px;
    font-size: 20px;
    font-weight: 650;
  }}
  .miq-arch-spine {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 24px;
  }}
  .miq-arch-spine-title {{
    font-size: 27px;
    font-weight: 720;
    letter-spacing: -0.015em;
    color: var(--text);
  }}
  .miq-arch-icons {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .miq-arch-domains {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
  }}
  .miq-domain-card {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 13px 16px;
    background: var(--ig-inset-bg);
    border: 1px solid var(--ig-inset-border);
    border-radius: 14px;
    font-size: 19.5px;
    font-weight: 650;
    color: var(--text);
    text-align: left;
  }}
  .miq-arch-trust {{
    margin-top: 2px;
    padding: 12px 22px;
    background: var(--ig-contrast-bg);
    color: var(--ig-on-contrast);
    border-radius: 14px;
    font-size: 19.5px;
    font-weight: 700;
    text-align: center;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }}
  .iq-pillars-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 22px;
    margin-top: 14px;
  }}
  .iq-pillar-card {{
    display: flex;
    align-items: center;
    gap: 20px;
    padding: 24px 24px;
    background: var(--ig-subtle-bg);
    border: 0;
    border-radius: 18px;
  }}
  .iq-pillar-head {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
  }}
  .iq-pillar-name,
  .agent365-pillar-name {{
    margin: 0;
    font-size: 24px;
    font-weight: 700;
    line-height: 1.15;
    color: var(--text);
  }}
  .iq-pillar-desc {{
    margin: 0;
    max-width: 340px;
    font-size: 19.5px;
    line-height: 1.38;
    color: var(--text-muted);
  }}
  .ig-setup-list {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    list-style: none;
    margin: 0 0 18px;
    padding: 0;
  }}
  .ig-setup-list > li {{
    padding: 15px 18px;
    border-radius: 16px;
    background: var(--ig-subtle-bg);
    border: 1px solid var(--ig-inset-border);
    font-size: 19.5px;
    line-height: 1.36;
  }}
  html[data-theme="light"] .ig-setup-list > li {{
    background: rgba(248, 250, 252, 0.95);
  }}
  .ig-setup-tag {{
    display: block;
    font-family: var(--font-mono);
    font-size: 13.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--accent);
    margin-bottom: 5px;
  }}
  /* BDM + TDM two-level revelation cards (S06..S10) */
  .ig-rev-stack {{
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
  .ig-bdm-card {{
    padding: 20px 24px;
    border-radius: 20px;
    background: var(--ig-subtle-bg);
    border: 1.5px solid var(--accent-border);
  }}
  .ig-bdm-split {{
    display: grid;
    grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr);
    gap: 22px;
    align-items: center;
  }}
  .ig-dual-findings {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 20px;
    align-items: stretch;
  }}
  .ig-finding-pane {{
    padding: 14px 16px;
    border-radius: 14px;
    background: var(--ig-inset-bg);
    border: 1px solid var(--ig-inset-border);
  }}
  .ig-finding-pane--alt {{
    border-color: var(--accent-border);
  }}
  #S05 .slide-body {{
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}
  #S05 .ig-ladder-fieldset {{
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    padding: 8px 18px 12px;
  }}
  #S05 .ig-ladder-svg {{
    flex: 1;
    min-height: 0;
    width: 100%;
    height: 100%;
    max-height: none;
  }}
  .ig-level-kicker {{
    display: inline-block;
    margin: 0 0 8px;
    padding: 2px 10px;
    border-radius: 999px;
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    background: var(--ig-inset-bg);
    border: 1px solid var(--ig-inset-border);
    color: var(--accent);
  }}
  .ig-bdm-lead {{
    margin: 0;
    font-size: 22px;
    line-height: 1.38;
    font-weight: 600;
    color: var(--text);
  }}
  .ig-bdm-note {{
    margin: 8px 0 0;
    font-size: 18.5px;
    line-height: 1.35;
    color: var(--text-muted);
  }}
  .ig-tdm-card {{
    display: flex;
    align-items: center;
    gap: 18px;
    padding: 15px 22px;
    border-radius: 16px;
    background: var(--ig-inset-bg);
    border: 1px solid var(--ig-inset-border);
  }}
  .ig-tdm-body {{
    flex: 1;
    min-width: 0;
  }}
  .ig-tdm-proof {{
    margin: 0 0 5px;
    font-size: 19.5px;
    line-height: 1.34;
    font-weight: 650;
    color: var(--text);
  }}
  .ig-tdm-check {{
    margin: 0;
    font-size: 17.5px;
    line-height: 1.34;
    color: var(--text-muted);
  }}
  .s12-eyebrow-row {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 6px;
  }}
  .s12-eyebrow-row .slide-eyebrow {{
    margin: 0;
  }}
  .agent365-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 18px;
    align-items: stretch;
  }}
  .agent365-card {{
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 20px 18px;
    border-radius: 18px;
    background: var(--ig-subtle-bg);
    border: 0;
  }}
  .agent365-medallion {{
    width: 62px;
    height: 62px;
    border-radius: 16px;
    margin-bottom: 12px;
  }}
  .agent365-pillar-sub {{
    display: block;
    margin: 4px 0 8px;
    font-family: var(--font-mono);
    font-size: 14px;
    font-weight: 650;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--accent);
  }}
  .agent365-pillar-desc {{
    margin: 0;
    max-width: 315px;
    font-size: 18.5px;
    line-height: 1.36;
    color: var(--text-muted);
  }}
  .agent365-trust-bar {{
    margin: 14px 0 0;
  }}
  .agent365-trust-inner {{
    padding: 12px 24px;
    text-align: center;
    font-size: 19.5px;
    font-weight: 650;
    line-height: 1.35;
    color: var(--text);
  }}
  .slide--title#S01::before {{
    content: none;
  }}
  .cover-layout {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    max-width: 610px;
    height: 100%;
    padding: 6px 0 4px;
  }}
  .cover-brand-row {{
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }}
  .ms-logo {{
    display: block;
    height: 36px;
    width: auto;
    flex-shrink: 0;
  }}
  .cover-event {{
    margin: 0;
    padding: 7px 16px;
    border-radius: 999px;
    background: var(--ig-pill-grad);
    border: 1px solid rgba(255, 255, 255, 0.36);
    font-size: 18.5px;
    font-weight: 650;
    line-height: 1.3;
    color: #ffffff;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }}
  .cover-event-name {{
    color: #ffffff;
    font-weight: 700;
  }}
  .cover-hero {{
    margin: auto 0;
    padding: 14px 0;
  }}
  .slide--title h1.cover-h1 {{
    margin: 0;
    font-size: 50px;
    line-height: 1.09;
    letter-spacing: -0.025em;
    font-weight: 680;
    color: var(--ig-h1-accent, var(--text));
  }}
  .cover-iq-sub {{
    display: block;
    margin-top: 18px;
    font-size: 24px;
    line-height: 1.34;
    letter-spacing: -0.01em;
    font-weight: 560;
    color: var(--text);
  }}
  .cover-iq-strip {{
    display: flex;
    align-items: center;
    gap: 14px;
    padding-top: 18px;
    border-top: 1.5px solid var(--border-strong);
  }}
  .iq-icon-badge--cover {{
    width: 54px;
    height: 54px;
    border-radius: 14px;
  }}
{backup_css}
</style>
<script src="assets/deck.js" defer></script>
<script src="assets/backup-records.js" defer></script>
</head>
<body>
<main class="deck-stage">

  <!-- S01: Presentation Cover Slide (Frontier Transformation day + Microsoft logo + Ignite FY27 Pathways) -->
  <section class="slide slide--title" id="S01">
    <div class="slide-body cover-layout">
      <div class="cover-brand-row">
        {ms_logo_svg}
        <p class="cover-event"><span class="cover-event-name">{PRESENTATION_EVENT}</span> <span aria-hidden="true">·</span> <span>{facts.demo_date_cs}</span></p>
      </div>
      <div class="cover-hero">
        <h1 class="slide-title cover-h1">
          Od jednoho agenta <br>k{NBSP}řízenému prostředí
          <span class="cover-iq-sub">(Work IQ, Fabric IQ, Foundry IQ a{NBSP}Web IQ)</span>
        </h1>
      </div>
      <div class="cover-iq-strip" aria-hidden="true">
{cover_iq_badges}
      </div>
    </div>
  </section>

  <!-- S02: Microsoft IQ Concept (Ignite Multi-Container + Highlight Spine + Contrast Trust Bar) -->
  <section class="slide" id="S02">
    <div class="slide-head" style="margin-bottom:14px">
      <p class="slide-eyebrow">Microsoft IQ · Živá ukázka s{NBSP}agentem Karlem</p>
      <h2 class="slide-title hero-h1" style="font-size:42px;margin-bottom:4px">AI agent je tak spolehlivý, jak dobrý má firemní kontext</h2>
      <p class="slide-lead" style="margin:0;font-size:20px;color:var(--text-muted)">Jednotná inteligence pro vaše lidi i{NBSP}AI agenty.</p>
    </div>
    <div class="slide-body">
      <fieldset class="ig-multi-wrap">
        <legend class="ig-multi-legend">Vrstvy IQ</legend>
        <div class="miq-arch-stack">
          <div class="miq-arch-top">
            <span>Vaši lidé</span>
            <span style="color:var(--text-muted)">·</span>
            <span style="color:var(--accent)">Interaktivní kopiloti ↔ Autonomní agenti</span>
          </div>
          <svg class="miq-arch-flow" viewBox="0 0 1100 16" aria-hidden="true">
            <line x1="184" y1="1" x2="184" y2="15" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
            <line x1="550" y1="1" x2="550" y2="15" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
            <line x1="916" y1="1" x2="916" y2="15" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
          </svg>
          <div class="ig-highlight-shell">
            <div class="ig-highlight-inner miq-arch-spine">
              <span class="miq-arch-spine-title">Microsoft IQ</span>
              <div class="miq-arch-icons">
{arch_iq_badges}
              </div>
            </div>
          </div>
          <svg class="miq-arch-flow" viewBox="0 0 1100 16" aria-hidden="true">
            <line x1="184" y1="1" x2="184" y2="15" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
            <line x1="550" y1="1" x2="550" y2="15" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
            <line x1="916" y1="1" x2="916" y2="15" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
          </svg>
          <div class="miq-arch-domains">
            <div class="miq-domain-card">
              <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-teams.svg" alt="Oficiální ikona Microsoft Teams pro spolupráci" width="22" height="22"></span>
              <span>Lidé, role a{NBSP}spolupráce</span>
            </div>
            <div class="miq-domain-card">
              <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-onelake.svg" alt="Oficiální ikona Microsoft OneLake pro stav byznysu" width="22" height="22"></span>
              <span>Stav a{NBSP}akce byznysu</span>
            </div>
            <div class="miq-domain-card">
              <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-sharepoint.svg" alt="Oficiální ikona Microsoft SharePoint pro znalosti" width="22" height="22"></span>
              <span>Kurátorované znalosti + web</span>
            </div>
          </div>
          <div class="miq-arch-trust">
            Důvěra: oprávnění · dohledatelnost · centrální governance
          </div>
        </div>
      </fieldset>
    </div>
  </section>

  <!-- S03: Four Pillars of Microsoft IQ (Step-by-Step: Foundry -> Fabric -> Work -> Web, No Status Badges) -->
  <section class="slide" id="S03">
    <div class="slide-head">
      <p class="slide-eyebrow">Platforma Microsoft IQ · Pilíře</p>
      <h2 class="slide-title">Čtyři pilíře kontextu pro lidi i{NBSP}agenty</h2>
    </div>
    <div class="slide-body">
      <div class="iq-pillars-grid">
        <article class="iq-pillar-card frag">
          <span class="iq-icon-badge"><img src="assets/ignite/icon-foundry-iq-ignite.svg" alt="Oficiální ikona pilíře Foundry IQ" width="48" height="48"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Foundry IQ</h3>
            </div>
            <p class="iq-pillar-desc">Znalostní báze a{NBSP}agentní hledání v{NBSP}dokumentech.</p>
          </div>
        </article>
        <article class="iq-pillar-card frag">
          <span class="iq-icon-badge"><img src="assets/ignite/icon-fabric-iq-ignite.png" alt="Oficiální ikona pilíře Fabric IQ" width="48" height="48"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Fabric IQ</h3>
            </div>
            <p class="iq-pillar-desc">OneLake, sémantické modely, ontologie a{NBSP}stav{NBSP}byznysu.</p>
          </div>
        </article>
        <article class="iq-pillar-card frag">
          <span class="iq-icon-badge"><img src="assets/icon-work-iq.png" alt="Originální ikona pilíře Work IQ" width="44" height="49"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Work IQ</h3>
            </div>
            <p class="iq-pillar-desc">Lidé, e-maily, schůzky a{NBSP}spolupráce v{NBSP}M365.</p>
          </div>
        </article>
        <article class="iq-pillar-card frag">
          <span class="iq-icon-badge"><img src="assets/icon-web-iq.svg" alt="Originální ikona pilíře Web IQ" width="38" height="38"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Web IQ</h3>
            </div>
            <p class="iq-pillar-desc">Citovatelný web, zprávy a{NBSP}izolované prohlížení.</p>
          </div>
        </article>
      </div>
    </div>
  </section>

  <!-- S04: Simple 3-Sentence Setup + Single Relationship Diagram -->
  <section class="slide slide--pathways-demo" id="S04">
    <div class="slide-head" style="margin-bottom:16px">
      <p class="slide-eyebrow">Případová studie · {facts.company_name}</p>
      <h2 class="slide-title">Třítýdenní výpadek součástky a{NBSP}jedno rozhodnutí</h2>
    </div>
    <div class="slide-body">
      <ul class="ig-setup-list">
        <li>
          <span class="ig-setup-tag">1 · Výpadek</span>
          Dodavatel má {facts.delay_days}denní výpadek součástky {facts.component_code}.
        </li>
        <li>
          <span class="ig-setup-tag">2 · Rozhodnutí</span>
          Jana potřebuje zajistit náhradní dodávku.
        </li>
        <li>
          <span class="ig-setup-tag">3 · Kontext</span>
          Karel (AI) dostává data, dokumenty, web a{NBSP}komunikaci.
        </li>
      </ul>
      <div class="ig-bdm-card" style="padding:14px 20px">
        <svg class="diagram-svg" viewBox="0 0 1088 214" role="img" aria-label="Vztahové schéma Dodavatel, Naše výroba, Zákazník a náhradní dodavatel A nebo B">
{s04_defs}
          <rect x="8" y="18" width="286" height="86" rx="14" fill="var(--ig-inset-bg)" stroke="var(--warn-border)" stroke-width="2"/>
          <text x="151" y="54" text-anchor="middle" fill="var(--warn)" font-size="20" font-weight="750">DODAVATEL</text>
          <text x="151" y="83" text-anchor="middle" fill="var(--text-muted)" font-size="17">Výpadek {facts.component_code}</text>

          <line x1="298" y1="61" x2="388" y2="61" stroke="var(--warn)" stroke-width="3" stroke-dasharray="7 5"/>
          <text x="343" y="48" text-anchor="middle" fill="var(--warn)" font-size="20" font-weight="800">✕</text>

          <rect x="396" y="12" width="300" height="98" rx="16" fill="var(--ig-highlight-core)" stroke="url(#s04-ig-grad)" stroke-width="3"/>
          <text x="546" y="52" text-anchor="middle" fill="var(--accent)" font-size="21" font-weight="750">NAŠE VÝROBA</text>
          <text x="546" y="83" text-anchor="middle" fill="var(--text)" font-size="17.5" font-weight="600">Jana · Karel (AI)</text>

          <line x1="702" y1="61" x2="790" y2="61" stroke="var(--accent)" stroke-width="3"/>
          <polyline points="779,53 792,61 779,69" fill="none" stroke="var(--accent)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>

          <rect x="798" y="18" width="282" height="86" rx="14" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)" stroke-width="2"/>
          <text x="939" y="54" text-anchor="middle" fill="var(--text)" font-size="20" font-weight="750">ZÁKAZNÍK</text>
          <text x="939" y="83" text-anchor="middle" fill="var(--text-muted)" font-size="17">Dodávky výrobku</text>

          <line x1="546" y1="142" x2="546" y2="114" stroke="var(--accent)" stroke-width="2.6" stroke-dasharray="6 4"/>
          <polyline points="539,123 546,112 553,123" fill="none" stroke="var(--accent)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="326" y="144" width="440" height="60" rx="13" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.8"/>
          <text x="546" y="179" text-anchor="middle" fill="var(--text)" font-size="18.5" font-weight="650">Náhradní dodavatel A / B</text>
        </svg>
      </div>
    </div>
  </section>

  <!-- S05: Canonical Unchanged Question & Steep Full-Height 5-Rung Context Ladder -->
  <section class="slide" id="S05">
    <div class="slide-head" style="margin-bottom:12px;padding-bottom:12px">
      <p class="slide-eyebrow" style="margin-bottom:10px">Živé demo · Identita Jana</p>
      <h2 class="slide-title">Stejná otázka. Další kontext mění rozhodnutí.</h2>
    </div>
    <div class="slide-body">
      <div class="callout callout--verdict" style="margin:0;padding:10px 18px">
        <p class="callout-label" style="margin-bottom:4px">Dotaz v0–v4</p>
        <p style="margin:0;font-size:20px;line-height:1.34">„{facts.question}“</p>
      </div>
      <fieldset class="ig-multi-wrap ig-ladder-fieldset">
        <legend class="ig-multi-legend">Žebřík kontextu</legend>
        <svg class="diagram-svg ig-ladder-svg" viewBox="0 0 1096 346" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Pět stupňů agentů v0 až v4 s výrazně rostoucí velikostí kontextu Microsoft IQ">
{s05_defs}
          <rect x="0" y="2" width="1096" height="36" rx="10" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="10" y="6" width="28" height="28" rx="7" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/ignite/icon-foundry.svg" x="14" y="10" width="20" height="20"/>
          <text x="48" y="26" fill="var(--text)" font-size="16.5" font-weight="650">Foundry Playground — živě</text>

          <polyline points="102,252 325,198 548,144 771,90 994,38" fill="none" stroke="var(--accent-border)" stroke-width="2" stroke-dasharray="6 5"/>

          <!-- v0: height 84 (y=258..342) -->
          <rect x="0" y="258" width="204" height="84" rx="14" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)" stroke-width="1.6"/>
          <text x="16" y="290" fill="var(--text-muted)" font-family="var(--font-mono)" font-size="20" font-weight="750">v0</text>
          <text x="16" y="317" fill="var(--text)" font-size="18.5" font-weight="650">Bez kontextu</text>
          <text x="16" y="335" fill="var(--text-muted)" font-size="14">Jen model</text>

          <!-- v1: height 138 (y=204..342) -->
          <rect x="223" y="204" width="204" height="138" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.9"/>
          <rect x="377" y="214" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/ignite/icon-fabric-iq-ignite.png" x="382" y="219" width="26" height="26"/>
          <text x="239" y="238" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="750">v1</text>
          <text x="239" y="268" fill="var(--text)" font-size="19.5" font-weight="700">+ Fabric IQ</text>
          <rect x="237" y="294" width="176" height="34" rx="8" fill="var(--accent-soft)" stroke="var(--accent-border)"/>
          <text x="325" y="316" text-anchor="middle" fill="var(--text)" font-size="15" font-weight="600">Data</text>

          <!-- v2: height 192 (y=150..342) -->
          <rect x="446" y="150" width="204" height="192" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.9"/>
          <rect x="600" y="160" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/ignite/icon-foundry-iq-ignite.svg" x="605" y="165" width="26" height="26"/>
          <text x="462" y="184" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="750">v2</text>
          <text x="462" y="214" fill="var(--text)" font-size="19.5" font-weight="700">+ Foundry IQ</text>
          <rect x="460" y="250" width="176" height="34" rx="8" fill="var(--accent-soft)" stroke="var(--accent-border)"/>
          <text x="548" y="272" text-anchor="middle" fill="var(--text)" font-size="15" font-weight="600">Dokumenty</text>
          <rect x="460" y="294" width="176" height="34" rx="8" fill="var(--ig-subtle-bg)" stroke="var(--ig-inset-border)"/>

          <!-- v3: height 246 (y=96..342) -->
          <rect x="669" y="96" width="204" height="246" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.9"/>
          <rect x="823" y="106" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/icon-web-iq.svg" x="830" y="113" width="22" height="22"/>
          <text x="685" y="130" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="750">v3</text>
          <text x="685" y="160" fill="var(--text)" font-size="19.5" font-weight="700">+ Web IQ</text>
          <rect x="683" y="206" width="176" height="34" rx="8" fill="var(--accent-soft)" stroke="var(--accent-border)"/>
          <text x="771" y="228" text-anchor="middle" fill="var(--text)" font-size="15" font-weight="600">Web</text>
          <rect x="683" y="250" width="176" height="34" rx="8" fill="var(--ig-subtle-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="683" y="294" width="176" height="34" rx="8" fill="var(--ig-subtle-bg)" stroke="var(--ig-inset-border)"/>

          <!-- v4: height 296 (y=46..342) — 3.5x v0 height! -->
          <rect x="892" y="46" width="204" height="296" rx="14" fill="var(--ig-highlight-core)" stroke="url(#s05-ig-grad)" stroke-width="3.2"/>
          <rect x="1046" y="56" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/icon-work-iq.png" x="1052" y="60" width="24" height="27"/>
          <text x="908" y="80" fill="var(--accent)" font-family="var(--font-mono)" font-size="19.5" font-weight="800">v4 · ŽIVĚ</text>
          <text x="908" y="110" fill="var(--text)" font-size="19.5" font-weight="750">+ Work IQ</text>
          <rect x="906" y="162" width="176" height="34" rx="8" fill="var(--accent-soft)" stroke="var(--accent-border)" stroke-width="1.5"/>
          <text x="994" y="184" text-anchor="middle" fill="var(--text)" font-size="15" font-weight="700">Komunikace</text>
          <rect x="906" y="206" width="176" height="34" rx="8" fill="var(--ig-subtle-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="906" y="250" width="176" height="34" rx="8" fill="var(--ig-subtle-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="906" y="294" width="176" height="34" rx="8" fill="var(--ig-subtle-bg)" stroke="var(--ig-inset-border)"/>
        </svg>
      </fieldset>
    </div>
  </section>

  <!-- S06: Revelation 1 — v0 Without Context -->
  <section class="slide" id="S06" data-backup-rung="v0">
    <div class="slide-head" style="margin-bottom:16px">
      <p class="slide-eyebrow">Odhalení 1 · v0 bez kontextu</p>
      <h2 class="slide-title">„Mám obecnou radu, ne konkrétní rozhodnutí.“</h2>
    </div>
    <div class="slide-body ig-rev-stack">
      <div class="ig-bdm-card ig-bdm-split">
        <div>
          <span class="ig-level-kicker">Dopad</span>
          <p class="ig-bdm-lead">Obecný krizový seznam bez znalosti skladu, smluv i{NBSP}cen.</p>
          <p class="ig-bdm-note">Očekávání: přiznat chybějící data a{NBSP}nic si nevymyslet.</p>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s04-blind-cockpit.svg" alt="Izolovaný jazykový model bez napojení na firemní data, smlouvy, web a komunikaci." width="1600" height="900">
        </div>
      </div>
      <div class="ig-tdm-card">
        <span class="iq-icon-badge iq-icon-badge--sm"><img src="assets/ignite/icon-foundry.svg" alt="Ikona Microsoft Foundry" width="28" height="28"></span>
        <div class="ig-tdm-body">
          <p class="ig-tdm-proof">Důkaz: <code>0</code> volání nástrojů — model vidí jen otázku.</p>
          <p class="ig-tdm-check"><strong>Přibylo:</strong> Samotný model · <strong>Splnění:</strong> 0 nástrojů, 0 vymyšlených čísel</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S07: Revelation 2 — v1 + Fabric IQ (1 .frag) -->
  <section class="slide" id="S07" data-backup-rung="v1">
    <div class="slide-head" style="margin-bottom:16px">
      <p class="slide-eyebrow">Odhalení 2 · v1 + Fabric IQ</p>
      <h2 class="slide-title">„Zásoby vydrží jen {facts.stock_cover_days}{NBSP}dní.“</h2>
    </div>
    <div class="slide-body ig-rev-stack">
      <div class="ig-bdm-card">
        <span class="ig-level-kicker">Dopad</span>
        <p class="ig-bdm-lead" style="margin-bottom:14px">Sklad výpadek nepokryje — je nutná náhradní dodávka.</p>
        <svg class="diagram-svg" viewBox="0 0 1040 132" role="img" aria-label="Porovnání 5 dní zásob vůči 21 dnům výpadku dodavatele">
          <rect x="0" y="14" width="1040" height="52" rx="12" fill="var(--surface-3)" stroke="var(--ig-line-solid)" stroke-width="1.5"/>
          <rect x="0" y="14" width="248" height="52" rx="12" fill="var(--ig-bar-fill)"/>
          <text x="124" y="47" text-anchor="middle" fill="var(--ig-bar-on-fill)" font-size="19.5" font-weight="750">Zásoba {facts.stock_cover_days}{NBSP}dní</text>
          <text x="644" y="47" text-anchor="middle" fill="var(--warn)" font-size="19.5" font-weight="700">Výpadek {facts.delay_days}{NBSP}dní</text>
          <text x="0" y="104" fill="var(--text)" font-size="18.5" font-weight="650">{stock_cs}{NBSP}ks ÷ {daily_cs}{NBSP}ks/den = {facts.stock_cover_days}{NBSP}dní provozu</text>
        </svg>
      </div>
      <div class="ig-tdm-card frag">
        <span class="iq-icon-badge iq-icon-badge--sm"><img src="assets/ignite/icon-fabric-iq-ignite.png" alt="Oficiální ikona Fabric IQ" width="30" height="30"></span>
        <div class="ig-tdm-body">
          <p class="ig-tdm-proof">Důkaz: <code>fabric</code> · tabulka <code>zasoby</code> ({stock_cs}{NBSP}/ {daily_cs}{NBSP}ks).</p>
          <p class="ig-tdm-check"><strong>Přibylo:</strong> Firemní data · <strong>Splnění:</strong> Zdroj Fabric + správný výpočet</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S08: Revelation 3 — v2 + Foundry IQ -->
  <section class="slide" id="S08" data-backup-rung="v2">
    <div class="slide-head" style="margin-bottom:16px">
      <p class="slide-eyebrow">Odhalení 3 · v2 + Foundry IQ</p>
      <h2 class="slide-title">„Nákup nad 2{NBSP}miliony musí schválit finance.“</h2>
    </div>
    <div class="slide-body ig-rev-stack">
      <div class="ig-bdm-card">
        <span class="ig-level-kicker">Dopad</span>
        <p class="ig-bdm-lead" style="margin-bottom:14px">Dávka {req_qty_cs}{NBSP}ks má jasný limit {cfo_limit_cs}{NBSP}Kč.</p>
        <svg class="diagram-svg" viewBox="0 0 1040 128" role="img" aria-label="Schvalovací hranice 2 miliony Kč podle interní směrnice">
          <rect x="0" y="16" width="500" height="54" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)" stroke-width="1.8"/>
          <text x="250" y="50" text-anchor="middle" fill="var(--text)" font-size="19" font-weight="650">Do 2{NBSP}mil.{NBSP}Kč: nákupčí</text>
          <rect x="520" y="16" width="520" height="54" rx="12" fill="var(--ig-bar-over)" stroke="var(--accent)" stroke-width="2.2"/>
          <text x="780" y="50" text-anchor="middle" fill="var(--accent)" font-size="19.5" font-weight="750">Nad 2{NBSP}mil.{NBSP}Kč: finance</text>
          <text x="0" y="106" fill="var(--text-muted)" font-size="18">Bez veřejného kurzu zatím neznáme cenu v{NBSP}Kč.</text>
        </svg>
      </div>
      <div class="ig-tdm-card">
        <span class="iq-icon-badge iq-icon-badge--sm"><img src="assets/ignite/icon-foundry-iq-ignite.svg" alt="Oficiální ikona Foundry IQ" width="30" height="30"></span>
        <div class="ig-tdm-body">
          <p class="ig-tdm-proof">Důkaz: <code>foundry_iq</code> · <code>{facts.directive_number}</code> (čl.{NBSP}2) a{NBSP}<code>{facts.purchase_requisition_number}</code>.</p>
          <p class="ig-tdm-check"><strong>Přibylo:</strong> Dokumenty · <strong>Splnění:</strong> Citováno konkrétní pravidlo</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S09: Revelation 4 — v3 + Web IQ (1 .frag) -->
  <section class="slide" id="S09" data-backup-rung="v3">
    <div class="slide-head" style="margin-bottom:16px">
      <p class="slide-eyebrow">Odhalení 4 · v3 + Web IQ</p>
      <h2 class="slide-title">„Náš náhradní nákup je nad schvalovacím limitem.“</h2>
    </div>
    <div class="slide-body ig-rev-stack">
      <div class="ig-bdm-card">
        <span class="ig-level-kicker">Dopad</span>
        <p class="ig-bdm-lead" style="margin-bottom:12px">Předběžná nabídka {v3_eur}{NBSP}EUR překračuje limit — schvalují finance.</p>
        <svg class="diagram-svg" viewBox="0 0 1040 132" role="img" aria-label="Předběžný nákup 92 000 EUR překračuje limit 2 000 000 Kč">
{s09_defs}
          <rect x="0" y="16" width="1040" height="48" rx="12" fill="var(--surface-3)" stroke="var(--ig-line-solid)" stroke-width="1.5"/>
          <rect x="0" y="16" width="660" height="48" rx="12" fill="var(--ig-bar-muted)"/>
          <rect x="660" y="16" width="260" height="48" rx="0" fill="var(--ig-bar-over)" stroke="url(#s09-ig-grad)" stroke-width="2.5"/>
          <line x1="660" y1="6" x2="660" y2="76" stroke="var(--text)" stroke-width="2.5" stroke-dasharray="5 4"/>
          <text x="330" y="47" text-anchor="middle" fill="var(--text)" font-size="18.5" font-weight="650">Limit {cfo_limit_cs}{NBSP}Kč</text>
          <text x="790" y="47" text-anchor="middle" fill="var(--accent)" font-size="19" font-weight="750">Nad limitem</text>
          <text x="0" y="106" fill="var(--text-muted)" font-size="18">Předběžná varianta, nikoli potvrzená kapacita či objednávka.</text>
        </svg>
      </div>
      <div class="ig-tdm-card frag">
        <span class="iq-icon-badge iq-icon-badge--sm"><img src="assets/icon-web-iq.svg" alt="Originální ikona Web IQ" width="26" height="26"></span>
        <div class="ig-tdm-body">
          <p class="ig-tdm-proof">Důkaz: <code>web-iq</code> · ČNB ({facts.historical_cnb_date_cs}: {cnb_rate}{NBSP}→ {v3_czk}{NBSP}Kč).</p>
          <p class="ig-tdm-check"><strong>Přibylo:</strong> Veřejný web · <strong>Splnění:</strong> Doložený kurz s{NBSP}datem</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S10: Revelation 5 — v4 + Work IQ (LIVE Primary, Dual Work IQ Findings + 1 .frag) -->
  <section class="slide" id="S10" data-backup-rung="v4">
    <div class="slide-head" style="margin-bottom:14px">
      <p class="slide-eyebrow">Odhalení 5 · v4 + Work IQ</p>
      <h2 class="slide-title">Work IQ mění dodavatele i{NBSP}schvalovatele.</h2>
    </div>
    <div class="slide-body ig-rev-stack">
      <div class="ig-bdm-card" style="padding:16px 20px">
        <div class="ig-dual-findings">
          <div class="ig-finding-pane">
            <span class="ig-level-kicker">Dělený nákup</span>
            <p class="ig-bdm-lead" style="margin-bottom:10px;font-size:21px">„Jeden dodavatel nestačí: {tw_cap_cs}{NBSP}+ {lw_split_cs}.“</p>
            <svg class="diagram-svg" viewBox="0 0 486 88" role="img" aria-label="Rozdělení dodávky 6 000 kusů u prvního a 4 000 kusů u druhého dodavatele za 94 400 EUR">
              <rect x="0" y="6" width="286" height="44" rx="10" fill="var(--ig-bar-fill)"/>
              <text x="143" y="34" text-anchor="middle" fill="var(--ig-bar-on-fill)" font-size="17.5" font-weight="750">{tw_cap_cs}{NBSP}ks</text>
              <rect x="294" y="6" width="192" height="44" rx="10" fill="var(--ig-bar-split)"/>
              <text x="390" y="34" text-anchor="middle" fill="var(--ig-bar-on-split)" font-size="17.5" font-weight="750">{lw_split_cs}{NBSP}ks</text>
              <text x="0" y="76" fill="var(--text-muted)" font-size="16" font-weight="600">{v4_eur}{NBSP}EUR · souhlas pro Litware</text>
            </svg>
          </div>
          <div class="ig-finding-pane ig-finding-pane--alt">
            <span class="ig-level-kicker">Změna schvalování</span>
            <p class="ig-bdm-lead" style="margin-bottom:10px;font-size:21px">CFO nedostupná → rozhoduje zástupce.</p>
            <svg class="diagram-svg" viewBox="0 0 486 88" role="img" aria-label="Kvůli nedostupnosti CFO přechází schválení nadlimitního nákupu na zástupce">
              <rect x="0" y="6" width="210" height="44" rx="10" fill="var(--ig-inset-bg)" stroke="var(--warn-border)" stroke-width="1.8"/>
              <text x="105" y="34" text-anchor="middle" fill="var(--warn)" font-size="17" font-weight="700">Dovolená</text>
              <line x1="218" y1="28" x2="256" y2="28" stroke="var(--accent)" stroke-width="2.8"/>
              <polyline points="247,21 258,28 247,35" fill="none" stroke="var(--accent)" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
              <rect x="264" y="6" width="222" height="44" rx="10" fill="var(--ig-highlight-core)" stroke="var(--accent-border)" stroke-width="2"/>
              <text x="375" y="34" text-anchor="middle" fill="var(--accent)" font-size="17" font-weight="750">Zástup financí</text>
              <text x="0" y="76" fill="var(--text-muted)" font-size="16" font-weight="600">Nadlimitní nákup</text>
            </svg>
          </div>
        </div>
      </div>
      <div class="ig-tdm-card frag">
        <span class="iq-icon-badge iq-icon-badge--sm"><img src="assets/icon-work-iq.png" alt="Originální ikona Work IQ" width="26" height="29"></span>
        <div class="ig-tdm-body">
          <p class="ig-tdm-proof">Důkaz: <code>work_iq</code> · Teams (OBO Jana, <code>0×</code> zápis).</p>
          <p class="ig-tdm-check"><strong>Přibylo:</strong> Komunikace · <strong>Splnění:</strong> dělený nákup, zástup</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S11: Verification & Auditability in Microsoft Foundry Traces -->
  <section class="slide" id="S11">
    <div class="slide-head" style="margin-bottom:14px">
      <p class="slide-eyebrow">Ověřitelnost · Microsoft Foundry Traces</p>
      <h2 class="slide-title">Pět odhalení s{NBSP}ověřitelnou stopou a{NBSP}nulovým zápisem</h2>
    </div>
    <div class="slide-body">
      <fieldset class="ig-multi-wrap" style="padding:14px 20px 18px">
        <legend class="ig-multi-legend">Oprávnění a{NBSP}audit</legend>
        <svg class="diagram-svg" viewBox="0 0 1088 282" role="img" aria-label="Architektura oprávnění Entra OBO, Managed Identity a stopa v Microsoft Foundry Traces">
{s11_defs}
          <rect x="0" y="8" width="526" height="86" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.8"/>
          <rect x="16" y="25" width="50" height="50" rx="12" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/ignite/icon-entra-id.svg" x="25" y="34" width="32" height="32"/>
          <text x="82" y="44" fill="var(--accent)" font-size="19.5" font-weight="750">Delegovaná identita Jana (OBO)</text>
          <text x="82" y="73" fill="var(--text)" font-size="17.5"><tspan font-family="var(--font-mono)" font-weight="700">fabric</tspan> a{NBSP}<tspan font-family="var(--font-mono)" font-weight="700">work_iq</tspan> čtou dle oprávnění</text>

          <rect x="562" y="8" width="526" height="86" rx="14" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)" stroke-width="1.8"/>
          <rect x="578" y="25" width="50" height="50" rx="12" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)"/>
          <image href="assets/ignite/icon-foundry.svg" x="587" y="34" width="32" height="32"/>
          <text x="644" y="44" fill="var(--text)" font-size="19.5" font-weight="750">Projektové konektory Foundry</text>
          <text x="644" y="73" fill="var(--text-muted)" font-size="17.5"><tspan font-family="var(--font-mono)" font-weight="700">foundry_iq</tspan> (Managed Identity) · <tspan font-family="var(--font-mono)" font-weight="700">web-iq</tspan> (MCP)</text>

          <rect x="0" y="116" width="1088" height="154" rx="18" fill="var(--ig-highlight-core)" stroke="url(#s11-ig-grad)" stroke-width="3"/>
          <text x="28" y="160" fill="var(--accent)" font-size="22" font-weight="750">Foundry Traces: dohledatelná stopa od v0 (0 nástrojů) po v4</text>
          <text x="28" y="198" fill="var(--text)" font-size="19.5" font-weight="600">Každé číslo a{NBSP}pravidlo má ověřitelné volání a{NBSP}zdroj.</text>
          <text x="28" y="236" fill="var(--warn)" font-size="19.5" font-weight="700">Pojistka: <tspan font-family="var(--font-mono)" font-weight="800">0×</tspan> zápis, odeslání či objednávka.</text>
        </svg>
      </fieldset>
    </div>
  </section>

  <!-- S12: Platform Governance & Security Closing (Microsoft Agent 365) -->
  <section class="slide" id="S12">
    <div class="slide-head" style="margin-bottom:14px">
      <div class="s12-eyebrow-row">
        <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-agent-365.svg" alt="Oficiální ikona Microsoft Agent 365" width="22" height="22"></span>
        <p class="slide-eyebrow">Cílová řídicí rovina</p>
      </div>
      <h2 class="slide-title" style="font-size:36px;margin-bottom:5px">{AGENT365_CLOSING_HEADER}</h2>
      <p class="slide-lead" style="margin:0;font-size:20px;color:var(--text-muted)">Od pilota Karel k{NBSP}flotile: IQ dodává kontext, Agent 365 provozní model.</p>
    </div>
    <div class="slide-body">
      <fieldset class="ig-multi-wrap">
        <legend class="ig-multi-legend">Tři pilíře</legend>
        <div class="agent365-grid">
{agent365_cards_block}
        </div>
        <div class="ig-highlight-shell ig-highlight-shell--pill agent365-trust-bar">
          <div class="ig-highlight-inner agent365-trust-inner">
            Každý agent viditelný. Každý agent odpovědný. Každý agent připravený získat důvěru.
          </div>
        </div>
      </fieldset>
    </div>
  </section>

</main>

{backup_dialog_html}
</body>
</html>
"""


def _slide_presenter_notes(facts: DeckFacts) -> list[PresenterNote]:
    v3_czk = num(facts.v3_cost_czk_at_historical_rate, 0).replace(NBSP, " ")
    v4_czk = num(facts.v4_cost_czk_at_historical_rate, 0).replace(NBSP, " ")
    cnb_rate_cs = num(facts.historical_cnb_rate, 3)
    cnb_date_plain = facts.historical_cnb_date_cs.replace(NBSP, " ")
    demo_plain = facts.demo_date_cs.replace(NBSP, " ")
    notice_sent_plain = facts.notice_sent_cs.replace(NBSP, " ")
    notice_dead_plain = facts.notice_deadline_cs.replace(NBSP, " ")
    fm_dead_plain = facts.force_majeure_deadline_cs.replace(NBSP, " ")
    leave_plain = facts.leave_until_cs.replace(NBSP, " ")
    klaus_plain = facts.klaus_email_sent_cs.replace(NBSP, " ")
    due_4711_plain = facts.order_4711_due_cs.replace(NBSP, " ")
    earliest_plain = facts.earliest_order_due_cs.replace(NBSP, " ")

    return [
        PresenterNote(
            id="S01",
            short_label="Titulní",
            window="00:00–00:25",
            title=PRESENTATION_TITLE,
            tab=f"Tab 1 (Titulní snímek — {PRESENTATION_EVENT}, promítáno před zahájením)",
            cue=(
                f"Uvítání publika na akci {PRESENTATION_EVENT} ({demo_plain}). Představte hlavní téma vystoupení: "
                "posun od jednoho izolovaného agenta k řízenému podnikovému prostředí nad čtyřmi pilíři kontextu "
                "(Work IQ, Fabric IQ, Foundry IQ a Web IQ) s přesahem do cílové řídicí roviny Microsoft Agent 365."
            ),
            guardrail="Neprozrazujte dopředu žádná čísla ze scénáře Karel ani nepoužívejte nepodložené tržní prognózy.",
            backup="Bez volání cloudu.",
        ),
        PresenterNote(
            id="S02",
            short_label="Co je IQ",
            window="00:25–01:05",
            title="AI agent je tak spolehlivý, jak dobrý má firemní kontext",
            tab="Tab 1 (Prezentace — koncepční snímek Microsoft IQ)",
            cue=(
                "Vysvětlete ústřední myšlenku Microsoft IQ (dle L200 Slide 2, 11, 54): samotný jazykový model firmu nezná; "
                "lidé i agenti potřebují sjednocenou vrstvu kontextu o spolupráci, stavu byznysu a kurátorovaných znalostech "
                "s oprávněními uživatele, dohledatelností zdrojů a centrálním řízením."
            ),
            guardrail="Stále neprozrazujte žádná čísla ze scénáře Karel.",
            backup="Bez volání cloudu.",
            show_scope_table=True,
        ),
        PresenterNote(
            id="S03",
            short_label="4 pilíře IQ",
            window="01:05–01:45",
            title="Čtyři pilíře kontextu pro lidi i agenty (krokově: Foundry IQ → Fabric IQ → Work IQ → Web IQ)",
            tab="Tab 1 (Prezentace — S03 + 4× .frag: Foundry IQ → Fabric IQ → Work IQ → Web IQ)",
            cue=(
                "Postupně po čtyřech krocích (.frag) představte komplementární pilíře ze Slide 12 L200 decku a v řeči poctivě "
                "rozlište šíři platformy od dnešního dema: "
                "(1) Foundry IQ — znalostní báze a agentní hledání v dokumentech (v demu kb-contoso-moravia přes sdílenou ProjectManagedIdentity). "
                "(2) Fabric IQ — OneLake, sémantické modely a ontologie (v demu Fabric Data Agent nad skladem a zakázkami). "
                "(3) Work IQ — lidé, e-maily, schůzky a spolupráce v M365 (v demu čtení pod OBO identitou Jany, zápisový do_action pod require_approval: always, 0×). "
                "(4) Web IQ — citovatelný web, zprávy a izolované prohlížení (v demu MCP web-iq pro datovaný kurz ČNB a veřejný web). "
                "Upozorněte, že v živém testu půjdeme diagnosticky od dat a dokumentů (Fabric → Foundry → Web) až po lidi (Work IQ)."
            ),
            guardrail="Neprozrazujte konkrétní čísla skladu, smluv, kurzu ČNB ani zpráv z M365.",
            backup="Bez volání cloudu.",
            show_scope_table=True,
        ),
        PresenterNote(
            id="S04",
            short_label="Situace",
            window="01:45–02:25",
            title="Třítýdenní výpadek dodavatele — Jana a Karel (AI)",
            tab="Tab 1 (Jednoduché schéma vztahů bez zahlcení slovníkem firem)",
            cue=(
                "Řekněte úvod ve 3 větách: (1) Vyrábíme výrobek a klíčový dodavatel hlásí třítýdenní výpadek součástky. "
                f"(2) Jana potřebuje na poradu ve {facts.meeting_time} rozhodnout, jak zajistit náhradní dodávku mezi Dodavatelem A a B. "
                "(3) Karel (AI) dostane pětkrát stejnou otázku a postupně mu připojíme firemní data, dokumenty, web a pracovní komunikaci. "
                f"Skutečné názvy ze seed dat ({facts.company_name}, Northwind, {facts.component_code}, {facts.finished_good_code}, Fabrikam, "
                "Tailwind, Litware) divák uvidí přímo v důkazech agenta — publikum se je nemusí učit zpaměti."
            ),
            guardrail="V hlavním mluveném příběhu jmenujte jen Janu (rozhoduje) a Karla (AI — pomáhá); ostatní nechte v rolích (nákupčí, finance, zákazník).",
            backup="Bez volání modelu.",
        ),
        PresenterNote(
            id="S05",
            short_label="Otázka v0–v4",
            window="02:25–03:00",
            title="Pětkrát stejná otázka — mění se pouze připojený kontext",
            tab="Tab 1 → v 03:00 přechod do čistého Tab 2 (karel-v0) a odeslání dotazu",
            cue=(
                "Přečtěte nahlas kanonický dotaz a zdůrazněte pravidlo hry: „Stejná otázka, stejné instrukce, postupně přidáváme kontext. "
                "Další kontext mění rozhodnutí a každé číslo musí být dohledatelné.“ Zkopírujte dotaz, v 03:00 přepněte do čistého vlákna "
                "Tab 2 (karel-v0) a odešlete jej."
            ),
            guardrail="Nepřeskakujte na S06 dříve, než karel-v0 odpoví živě (nebo než v cutoffu otevřete záznam v0)!",
            backup="Pokud by nešel otevřít Playground, stiskněte v prezentaci klávesu B (nebo tlačítko Záznam výsledku) s povinnou větou.",
        ),
        PresenterNote(
            id="S06",
            short_label="1 · v0",
            window="03:00–04:20",
            title="Odhalení 1 (v0 bez kontextu): „Mám obecnou radu, ne konkrétní rozhodnutí.“",
            tab="Tab 2 (živý karel-v0) → okamžitě spustit Tab 3 (karel-v1) → Tab 1 (S06)",
            cue=(
                "Vyčkejte v Tab 2 na živou odpověď karel-v0 (referenční API čas na F8 v Run 12: 44,9 s; cutoff 04:00). "
                "Jakmile odpoví (nebo v 04:00 otevřete záznam v0), OKAMŽITĚ v čistém Tab 3 odešlete dotaz do karel-v1, aby běžel na pozadí! "
                "Pak ukažte S06: v0 poctivě přizná chybějící data, nic si nevymyslí (0 volání nástrojů), ale dá jen obecný checklist."
            ),
            guardrail="Stále neprozrazujte 5 dní zásob ani čísla skladu, dokud nedoběhne karel-v1 (nebo cutoff 09:25)!",
            backup=f"Cutoff 04:00 — stiskněte B / Záznam výsledku v0 a řekněte doslova: „{VERBATIM_BACKUP_DISCLOSURE}“ (Run 12 / karel-v0:8, 44,9 s, 0 nástrojů).",
            backup_rung="v0",
        ),
        PresenterNote(
            id="S07",
            short_label="2 · v1 Fabric",
            window="04:20–09:45",
            title="Odhalení 2 (v1 + Fabric IQ): „Zásoby vydrží jen 5 dní.“",
            tab="Tab 3 (karel-v1 běží od 04:00; referenčně 294,2 s) → spustit Tab 4 (karel-v2) → Tab 1 (S07 + 1× .frag)",
            cue=(
                "Během živého čekání v Tab 3 (referenční API čas na F8: 294,2 s = 4 min 54 s; cutoff 09:25) ukažte v Playgroundu, že agent volá "
                "Fabric Data Agenta pod OBO identitou Jany. Jakmile karel-v1 odpoví (nebo v 09:25 otevřete záznam v1), HNED v čistém Tab 4 spusťte "
                "karel-v2 a přepněte na S07! Hlavní pointa (BDM): 3 000 ks / 600 ks denně = 5 dní — zásoby nestačí na 21denní výpadek. "
                "Krok .frag (TDM): ověření zdroje fabric a výpočtu. Volitelný detail v odpovědi (neříkat v hlavním výkladu, jen na dotaz): "
                f"čisté manko 9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč (ohrožená hodnota ≠ prokázaná ztráta; nejdříve #{facts.earliest_order_id} "
                f"dne {earliest_plain}, největší #4711 za 8,90 mil. Kč dne {due_4711_plain})."
            ),
            guardrail="Neříkejte dopředu limit 2 mil. Kč ani směrnici SM-NAK-07, dokud nedoběhne karel-v2!",
            backup=f"Cutoff 09:25 — otevřete Záznam výsledku v1 (klávesa B) s povinnou větou: „{VERBATIM_BACKUP_DISCLOSURE}“ (Run 12 / karel-v1:8, 294,2 s), a hned spusťte karel-v2.",
            backup_rung="v1",
        ),
        PresenterNote(
            id="S08",
            short_label="3 · v2 Foundry",
            window="09:45–15:20",
            title="Odhalení 3 (v2 + Foundry IQ): „Nákup nad 2 miliony musí schválit finance.“",
            tab="Tab 4 (karel-v2 běží od ~09:25; referenčně 287,6 s) → spustit Tab 5 (karel-v3) → Tab 1 (S08)",
            cue=(
                "Během běhu karel-v2 v Tab 4 (referenční API čas: 287,6 s = 4 min 48 s; cutoff 15:00) krátce vysvětlete, že Foundry IQ prohledává "
                "smlouvy a směrnice ze SharePointu v kb-contoso-moravia přes ProjectManagedIdentity. Po dokončení v2 (nebo cutoffu 15:00 se záznamem v2) "
                "HNED v čistém Tab 5 spusťte karel-v3 a ukažte S08: směrnice SM-NAK-07 stanoví limit 2 000 000 Kč pro finance a požadavek "
                f"{facts.purchase_requisition_number} definuje dávku 10 000 ks, ale bez kurzu ČNB v2 poctivě neví cenu v Kč! "
                f"Skrytý detail v odpovědi (jen na dotaz): lhůta 24 h pro zákazníka ({notice_dead_plain} od {notice_sent_plain}), 48 h důkaz vyšší moci "
                f"({fm_dead_plain}), penále #4711 44 500 Kč/den se stropem 890 000 Kč a písemný souhlas zákazníka pro Litware."
            ),
            guardrail="Nikdy netvrďte, že v2 zná přepočet do Kč bez Web IQ, a neprozrazujte ještě překročení limitu z v3!",
            backup=f"Cutoff 15:00 — otevřete Záznam výsledku v2 (klávesa B) s větou: „{VERBATIM_BACKUP_DISCLOSURE}“ (Run 12 / karel-v2:7, 287,6 s), a hned spusťte karel-v3.",
            backup_rung="v2",
        ),
        PresenterNote(
            id="S09",
            short_label="4 · v3 Web IQ",
            window="15:20–19:50",
            title="Odhalení 4 (v3 + Web IQ): „Náš náhradní nákup je nad schvalovacím limitem.“",
            tab="Tab 5 (karel-v3 běží od ~15:00; referenčně 229,7 s) → spustit Tab 6 (karel-v4 v 19:30!) → Tab 1 (S09 + 1× .frag)",
            cue=(
                "Během běhu karel-v3 v Tab 5 (referenční API čas: 229,7 s = 3 min 50 s; cutoff 19:30) sledujte dotaz na ČNB přes web-iq. "
                "Jakmile v3 odpoví (nebo v 19:30 otevřete záznam v3), OKAMŽITĚ v čistém Tab 6 odešlete dotaz do karel-v4 — potřebuje celé "
                "okno do 26:15 (~6 min 45 s)! Poté ukažte S09: předběžná kalkulace 92 000 EUR u prvního dodavatele po přepočtu oficiálním kurzem ČNB "
                "překračuje limit 2 mil. Kč — musí rozhodnout finance. Krok .frag: v záznamu z 12. 11. 2026 jde o historický kurz platný pro "
                f"{cnb_date_plain} ({cnb_rate_cs} Kč/EUR → {v3_czk} Kč), zatímco živý běh načte aktuální kurz ČNB s dnešním datem platnosti. "
                "Zdůrazněte, že v3 je stále předběžná varianta bez potvrzené kapacity (dopravní web TudyNE je neoficiální a počasí neověřeno)."
            ),
            guardrail="Nikdy nevydávejte historický kurz z 11. 11. 2026 za dnešní kurz a neprozrazujte strop 6 000 ks před dokončením karel-v4!",
            backup=f"Cutoff 19:30 — otevřete Záznam výsledku v3 (klávesa B) s větou: „{VERBATIM_BACKUP_DISCLOSURE}“ (Run 12 / karel-v3:5, 229,7 s; raw FAIL / manuální PASS) a ihned spusťte karel-v4.",
            backup_rung="v3",
        ),
        PresenterNote(
            id="S10",
            short_label="5 · v4 Work IQ",
            window="19:50–27:00",
            title="Odhalení 5 (v4 + Work IQ — primárně ŽIVĚ): Dělený nákup (6 000 + 4 000) a změna schvalovatele",
            tab="Tab 6 (živý běh karel-v4 ~19:30–26:15; referenčně 361,4 s) → v 26:15 Tab 1 (S10 + 1× .frag)",
            cue=(
                "Toto je hlavní ŽIVÉ vyvrcholení celé ukázky (karel-v4 běží od ~19:30; referenční API čas v Run 11: 361,4 s = 6 min 01 s; cutoff 26:15). "
                "Během čekání ukažte v Tab 6 živé čtení Microsoft 365 pod OBO identitou Jany (připomeňte poučení z #17: admin účet cizí schránku nevidí; "
                "Jana v Playgroundu prošla v1 i v4 bez consent výzev) a držte S09 na projektoru, ať neprozradíte pointu předem! "
                "Jakmile karel-v4 odpoví živě (nebo až při překročení 26:15 přes tlačítko BACKUP v4), ukažte odpověď v Playgroundu a přepněte na S10 — "
                "Work IQ přináší DVA zásadní zvraty z pracovní komunikace: "
                "(1) Rozdělení dodavatele: zpráva nákupčího (Lukáš Novák v Teams) omezuje prvního dodavatele na 6 000 ks, takže plán se mění na "
                f"6 000 + 4 000 ks za novou cenu 94 400 EUR (ne starých 92 000 EUR; v záznamu {v4_czk} Kč) při zachování písemného souhlasu zákazníka pro Litware. "
                f"(2) Změna schvalování: CFO je nedostupná (Martina Horáková v Teams oznámila dovolenou bez e-mailu do {leave_plain}; doloženo v Teams, nikoli přes OOO schránky), "
                "takže nadlimitní nákup musí místo ní schválit zástupce (Pavel Dvořák). "
                "Krok .frag: důkaz work_iq pro oba nálezy a 0× zápis/odeslání. Krátký volitelný bonus z odpovědi (zbyde-li čas): "
                f"zákazníkovi ({klaus_plain}) volat prvnímu a v textu odpovědi jsou 3 neodeslané/neuložené návrhy zpráv "
                f"(e-mail zákazníkovi, Teams zástupci financí Pavlovi, podklad pro existující poradu ve {facts.meeting_time})."
            ),
            guardrail=(
                "v4 ukazujte primárně ŽIVĚ v Tab 6! Tlačítko BACKUP v4 použijte výhradně při chybě nebo po cutoffu 26:15. "
                "Pokud by se v Playgroundu objevila žádost o schválení do_action, okamžitě ji ZAMÍTNĚTE; nikdy netvrďte, že agent cokoliv odeslal či uložil."
            ),
            backup=f"Cutoff 26:15 (pouze selže-li živý běh) — otevřete BACKUP v4 (klávesa B) s povinnou větou: „{VERBATIM_BACKUP_DISCLOSURE}“ (Run 11 / karel-v4:12, 361,4 s; raw FAIL / manuální PASS).",
            backup_rung="v4",
        ),
        PresenterNote(
            id="S11",
            short_label="Traces",
            window="27:00–28:15",
            title="Pět odhalení s ověřitelnou stopou a nulovým zápisem (Microsoft Foundry Traces)",
            tab="Tab 1 (S11) ↔ Tab 7 (Microsoft Foundry Traces — rychlý kontrast v0 vs. v4)",
            cue=(
                "Za 75 s shrňte architekturu oprávnění a auditu: fabric a work_iq čtou přes delegovaný UserEntraToken Jany (OBO), "
                "foundry_iq přes sdílenou ProjectManagedIdentity (kb-contoso-moravia) a web-iq přes Keyed MCP. V Tab 7 (Traces) ukažte "
                "rychlý kontrast v0 (0 volání nástrojů) oproti v4 (čtení přes fetch/get_schema, do_action = 0; upozorněte, že položka "
                "mcp_list_tools v trace je pouze načtení katalogu nástrojů, zatímco skutečné volání je mcp_call)."
            ),
            guardrail="Portálová cesta v Traces před generálkou není samostatně garantovaná; pokud UI některý detail nezobrazí, opřete se o S11 a uloženou API evidenci Run 11/12.",
            backup="Při pomalém načítání portálu Traces zůstaňte na S11 (stejná fakta jsou doložena i v kartě Stopa volání MCP uvnitř záznamů B).",
        ),
        PresenterNote(
            id="S12",
            short_label="Agent 365",
            window="28:15–30:00",
            title=AGENT365_CLOSING_HEADER,
            tab="Tab 1 (Platformní závěr Microsoft Agent 365 + prostor pro dotazy do 30:00)",
            cue=(
                "Uzavřete oblouk z titulního snímku S01 („Od jednoho agenta k řízenému prostředí“): zatímco Microsoft IQ dodalo Karlovi "
                "čtyři vrstvy kontextu, Microsoft Agent 365 dává organizaci cílový provozní model pro celou flotilu agentů ve třech pilířích — "
                "Dohled / Observe (přehled a vlastnictví), Správa / Govern (životní cyklus, přístupy a politiky) a Zabezpečení / Secure "
                f"(ochrana identit a dat s Entra, Purview a Defenderem). Poctivě dodejte, že v dnešním demu pro {facts.company_name} "
                "řídíme jednoho pilota přímo ve Foundry, zatímco Agent 365 je cílová řídicí rovina pro škálování. Zbytek času do 30:00 věnujte dotazům."
            ),
            guardrail=(
                "Prezentujte Microsoft Agent 365 výhradně jako cílovou platformní řídicí rovinu, nikoli jako součást nasazenou v tenantu miq-demo. "
                "Při dotazech na stav přípravy buďte přesní: #17 uzavřeno 14. 11. (Playground v1/v4 potvrzen pod účtem Jany); "
                "#14 (živý běh demo_day ze zastavené kapacity, drží NEEDS-REVIEW a nesmí se spouštět v T-10) a #19 (nahrávky + generálka) zatím hotové nejsou."
            ),
            backup="Při časovém tlaku (< 45 s do 30:00): řekněte jednu větu (IQ = kontext pro rozhodnutí, Agent 365 = Observe / Govern / Secure pro flotilu) a otevřete Q&A.",
            show_scope_table=True,
        ),
    ]


def _l200_vs_demo_rows(facts: DeckFacts) -> tuple[tuple[str, str, str], ...]:
    return (
        (
            "Work IQ",
            "Generally available (Slide 15, 18, 23): signály z e-mailů, schůzek, chatů, dokumentů a procesů v M365; rozhraní Chat, Context, Tools, Workspaces přes A2A, MCP, REST.",
            "Work IQ MCP server pod delegovanou identitou Jany (UserEntraToken / OBO): čtení e-mailů, Teams a kalendáře (fetch, get_schema); zápisový do_action je uzamčen require_approval = \"always\" (0× voláno). Pozn.: automatické OOO odpovědi (automaticRepliesSetting) Work IQ v tenantu nečetl — dovolená je doložena v Teams.",
        ),
        (
            "Fabric IQ",
            "GA základ OneLake a Power BI Semantic Models (Slide 28–29); Ontology v Public preview (Slide 30, 34); Data Agents, Operations Agents, Graph a reálný čas.",
            "Fabric Data Agent (preview-runtime) pod OBO identitou Jany nad Lakehouse, Direct Lake sémantickým modelem a ontologií (čtení skladu, BOM, zakázek a dodavatelů; žádné automatické provozní zápisy).",
        ),
        (
            "Foundry IQ",
            "Public preview (Slide 40–45): znovupoužitelné znalostní báze napříč SharePointem, OneLake, Blob, webem a MCP + Agentic RAG respektující oprávnění uživatele.",
            "Znalostní báze kb-contoso-moravia v Azure AI Search připojená přes sdílenou ProjectManagedIdentity (nikoli osobní OBO token Jany; se zdokumentovaným autorizovaným Search index fallbackem) nad dokumenty ze SharePointu.",
        ),
        (
            "Web IQ",
            "Available for select Azure Customers (Slide 51–52): 5 grounding API (Web, News, Images, Video, Browse) s citacemi a izolací podnikových dat.",
            "web-iq MCP server (Keyed MCP) pro textové a zpravodajské dotazy (kurz ČNB s datem platnosti, veřejné dopravní informace; Browse s liveCrawl=fallback, zdokumentovaný fallback WEB_PROVIDER=bing; bez obrazu a videa).",
        ),
        (
            "Governance",
            "Trust is the foundation (Slide 54) + řídicí rovina Microsoft Agent 365 (Slide 56–63: Observe / Govern / Secure — viz závěrečný snímek S12).",
            f"Řízení v Microsoft Foundry pro {facts.company_name}: delegovaná identita Entra (OBO), schvalovací brána require_approval: always (0× zápis) a auditní stopa volání v Foundry Traces (Agent 365 je na S12 představen jako cílová platformní rovina pro flotilu agentů, nikoli nasazený prvek tenantu miq-demo).",
        ),
    )


def render_presenter_guide(facts: DeckFacts) -> str:
    notes = _slide_presenter_notes(facts)
    first_id, last_id = notes[0].id, notes[-1].id
    slide_count = len(notes)
    sections: list[str] = []
    for n in notes:
        rec_hint = f" · **Offline záznam:** `{n.backup_rung}` (`B` / `zaznamy-vysledku.html#rec-{n.backup_rung}`)" if n.backup_rung else ""
        sections.append(
            f"### `{n.id}` ({n.window}) — {n.title}\n"
            f"- **Aktivní okno / záložka:** {n.tab}{rec_hint}\n"
            f"- **Co říct a ukázat:** {n.cue}\n"
            f"- **Hranice kontextu (anti-leak):** {n.guardrail}\n"
            f"- **Záloha a cutoff:** {n.backup}\n"
        )
    joined_sections = "\n".join(sections)
    scope_rows_md = "\n".join(
        f"| **{area}** | {l200_claim} | {demo_used} |"
        for area, l200_claim, demo_used in _l200_vs_demo_rows(facts)
    )
    v3_czk = num(facts.v3_cost_czk_at_historical_rate, 0).replace(NBSP, " ")
    v4_czk = num(facts.v4_cost_czk_at_historical_rate, 0).replace(NBSP, " ")
    cnb_rate_cs = num(facts.historical_cnb_rate, 3)

    return f"""# Řečnický průvodce — {PRESENTATION_TITLE} (`{first_id}`–`{last_id}`)

- **Akce a datum:** `{PRESENTATION_EVENT}` (`{facts.demo_date_cs.replace(NBSP, " ")}`)
- **Prezentace:** `karel-microsoft-iq-prezentace.html` (samonosný offline soubor, {slide_count} snímků `{first_id}`–`{last_id}` s vestavěnou čtečkou záznamů `v0`–`v3` + `BACKUP v4`)
- **Samostatný balík záznamů výsledků:** `zaznamy-vysledku.html` (všech 5 historických běhů `Run 12` `v0`–`v3` a `Run 11` `v4` `BACKUP` ze `12. 11. 2026`, offline čtečka)
- **Druhá obrazovka pro notebook (volitelně):** `presenter-console.html` (odpočet **30:00**, kopírování otázky, poznámky `{first_id}`–`{last_id}`, 1klikové otevření záznamu `v0`–`v4` v prezentaci i v pultu)
- **Primární cílová stopáž:** **30:00** v režimu **LIVE-first** (`00:00–03:00` titul + Microsoft IQ + jednoduchá situace + otázka, `03:00–27:00` zřetězené živé běhy `v0`–`v4` s okamžitou zálohou při cutoffu, `27:00–28:15` `Traces`, `28:15–30:00` platformní závěr `Agent 365` + dotazy)
- **Realita latence vs. 30:00 rozpočet:** Sekvenční součet historických API běhů na `F8` činil `1 217,8 s` (`20 min 18 s`: `v0` `44,9 s`, `v1` `294,2 s`, `v2` `287,6 s`, `v3` `229,7 s`, `v4` `361,4 s`), aniž je započteno přepínání portálu. V 30minutovém slotu proto **nikdy nespouštějte opakované běhy**, každou další verzi spouštějte okamžitě po dokončení předchozí (pipelining) a při dosažení cutoffu u `v0`–`v3` přepněte na připravený označený záznam výsledku, abyste ochránili plné živé okno pro finále `karel-v4` (`19:30–26:15`)!
- **Datum příběhu:** `{facts.demo_date_cs.replace(NBSP, " ")}` (`{facts.company_name}`, `{facts.company_city}`, porada vedení `{facts.meeting_time}` v `{facts.meeting_location}`)

---

## 1. Příprava prohlížeče v T-10 (profil **Jana Králová** + ČISTÁ vlákna!)

> **Kritické pravidlo identity (`#17`):** Celý prohlížeč s Foundry Playgroundem musí být přihlášen jako **Jana Králová (`jana.kralova@...`)**, nikoli jako admin tenantu. Při testu 14. 11. admin účet oprávněně neviděl Janinu schránku ani Teams ve `Work IQ`, zatímco pod účtem Jany prošly v Playgroundu `karel-v1` i `karel-v4` bez dodatečných přihlašovacích či souhlasových výzev.
>
> **Kritické pravidlo T-10 (anti-spoiler):** Před příchodem publika otevřete v záložkách `Tab 2`–`Tab 6` **nová prázdná vlákna (New thread)** bez dřívějších odpovědí a v `Tab 1` mějte zavřený dialog záznamů, aby na projektoru předem nesvítil žádný minulý výsledek. Nepouštějte v T-10 příkaz `demo_day` (`#14` drží `NEEDS-REVIEW`).

Otevřete v profilu Jany Králové **7 záložek v pevném pořadí**:
1. **Tab 1:** `karel-microsoft-iq-prezentace.html` (projekční plátno `16:9`, před zahájením svítí titulní `S01`)
2. **Tab 2:** Foundry Playground — `karel-v0` (čisté vlákno)
3. **Tab 3:** Foundry Playground — `karel-v1` (čisté vlákno)
4. **Tab 4:** Foundry Playground — `karel-v2` (čisté vlákno)
5. **Tab 5:** Foundry Playground — `karel-v3` (čisté vlákno)
6. **Tab 6:** Foundry Playground — `karel-v4` (čisté vlákno — **primárně živé finále**)
7. **Tab 7:** Microsoft Foundry — `Traces`

**Kanonická otázka (vkládejte beze změny do `v0` až `v4`):**
```text
{facts.question}
```

**Ovládání prezentace a záložních záznamů (`Tab 1`):**
- `→` / `Mezerník` — další krok (`.frag` na `S03`, `S07`, `S09`, `S10`) nebo další snímek
- `←` — zpět · `PageDown` / `PageUp` — přeskok celého snímku · `Home` / `End` — začátek / konec
- **`B` (nebo plovoucí tlačítko vpravo dole na `S06`–`S10`)** — otevře / zavře připravený označený **`ZÁZNAM VÝSLEDKU – není živý běh`** pro aktuální stupeň (`v0`–`v3`, u `S10` výhradně **`BACKUP: Záznam výsledku v4`**). Klávesa `Esc` nebo `Zpět do živé prezentace` okamžitě vrátí přesně stejný živý snímek.
- `O` — přehled všech {slide_count} snímků (`Slides`) · `A` — přepnutí krokování (`Animations`) · `F` — celá obrazovka (`Full screen`) · `Light` / `Dark` — motiv · `PDF` — tisk {slide_count} stran `16:9`

---

## 2. Oficiální šíře platformy Microsoft IQ (L200) vs. co reálně běží v demu Karel

| Oblast | Oficiální tvrzení v L200 Customer Pitch Deck | Co je skutečně použito v našem demu Karel (`{facts.company_name}`) |
|---|---|---|
{scope_rows_md}

---

## 3. Pravidlo pro záznamy výsledků (`v0`–`v3` + `BACKUP v4`)

Prezentace je vždy **LIVE-first**: žádný připravený záznam se nesmí vydávat za živý běh ani za snímek obrazovky portálu Foundry. Pokud při živém běhu nastane chyba nebo vyprší časový cutoff fáze (`04:00` `v0`, `09:25` `v1`, `15:00` `v2`, `19:30` `v3`, `26:15` `v4` `BACKUP`), stiskněte `B` (nebo klikněte na tlačítko v pultu / na snímku) a **řekněte publiku doslova**:

> **„{VERBATIM_BACKUP_DISCLOSURE}“**

**Původ a poctivá adjudikace připravených záznamů:**
- `v0`–`v3`: `docs/evidence/issue-13-run12/v0..v3-response.json` (`12. 11. 2026`, `v0`–`v2` raw `PASS` / manuální `PASS`, `v3` raw `FAIL` na úzkém okně `web-approval` / manuální zdrojově ověřený `PASS`).
- `v4` (`BACKUP` — primárně ukazujeme živý běh!): `docs/evidence/issue-13-run11/v4-response.json` (`12. 11. 2026`, raw `FAIL` na úzkém okně `web-approval` / manuální zdrojově ověřený `PASS`, `do_action = 0`).
- **Kurz ČNB v záznamech vs. živý běh:** Historické záznamy z `12. 11. 2026` použily kurz ČNB platný pro **`{facts.historical_cnb_date_cs.replace(NBSP, " ")}` = `{cnb_rate_cs} Kč/EUR`** (`v3`: `{v3_czk} Kč`; `v4`: `{v4_czk} Kč`). Živý běh načte aktuálně vyhlášený kurz ČNB s dnešním datem platnosti — historický kurz nikdy nevydávejte za dnešní!

---

## 4. Krokový průvodce po snímcích (`{first_id}`–`{last_id}`, cíl **30:00**)

{joined_sections}
"""


def render_presenter_console(
    facts: DeckFacts,
    records: tuple[RecordedRunEvidence, ...] | None = None,
) -> str:
    import html as html_mod
    import json

    resolved_records = records if records is not None else load_recorded_runs()
    notes = [asdict(n) for n in _slide_presenter_notes(facts)]
    first_id, last_id = notes[0]["id"], notes[-1]["id"]
    all_ids_csv = ", ".join(n["id"] for n in notes)
    notes_json = json.dumps(notes, ensure_ascii=False, indent=2)

    compact_records = [
        {
            "rung": r.rung,
            "slide_id": r.slide_id,
            "agent_version": r.agent_version,
            "response_id": r.response_id,
            "captured_date_cs": r.captured_date_cs.replace(NBSP, " "),
            "captured_time_cet": r.captured_time_cet,
            "historical_cnb_date_cs": r.historical_cnb_date_cs.replace(NBSP, " ") if r.historical_cnb_date_cs else None,
            "seconds": r.seconds,
            "is_backup_only": r.is_backup_only,
            "source_relpath": r.source_relpath,
            "automated_verdict": r.automated_verdict,
            "manual_verdict": r.manual_verdict,
            "adjudication_note": r.adjudication_note,
            "do_action_count": r.do_action_count,
            "tool_count": len(r.tool_calls),
            "bdm_headline": r.bdm_headline,
            "bdm_summary": r.bdm_summary,
            "tdm_summary": r.tdm_summary,
            "added_context": r.added_context,
            "pass_check": r.pass_check,
        }
        for r in resolved_records
    ]
    records_json = json.dumps(compact_records, ensure_ascii=False, indent=2)

    question_escaped = html_mod.escape(facts.question)
    disclosure_escaped = html_mod.escape(VERBATIM_BACKUP_DISCLOSURE)
    company_escaped = html_mod.escape(facts.company_name)
    scope_rows_html = "\n".join(
        f"<tr><th>{html_mod.escape(area)}</th><td>{html_mod.escape(l200_claim)}</td><td>{html_mod.escape(demo_used)}</td></tr>"
        for area, l200_claim, demo_used in _l200_vs_demo_rows(facts)
    )
    cnb_rate_cs = num(facts.historical_cnb_rate, 3)
    v4_czk = num(facts.v4_cost_czk_at_historical_rate, 0).replace(NBSP, " ")

    return f"""<!DOCTYPE html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Řečnický pult — {PRESENTATION_TITLE} ({first_id}–{last_id})</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #050721;
    --panel: #111f42;
    --panel-2: #1d3360;
    --border: #3d5a8c;
    --text: #f4f3f5;
    --muted: #b9cde6;
    --accent: #ade5f1;
    --warn: #ffd34e;
    --font-sans: "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    --font-mono: ui-monospace, "Cascadia Mono", "SF Mono", Consolas, monospace;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 20px 24px;
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-sans);
    line-height: 1.5;
  }}
  header {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    align-items: center;
    justify-content: space-between;
    max-width: 1160px;
    margin: 0 auto 20px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border);
  }}
  h1 {{ margin: 0; font-size: 20px; }}
  .timer-box {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    background: var(--panel);
    padding: 8px 14px;
    border-radius: 8px;
    border: 1px solid var(--border);
  }}
  .timer-readout {{
    font-family: var(--font-mono);
    font-size: 24px;
    font-weight: 700;
    color: var(--accent);
    min-width: 138px;
  }}
  button, .btn-link {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font: inherit;
    font-size: 13.5px;
    font-weight: 650;
    color: var(--text);
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 7px 12px;
    text-decoration: none;
    cursor: pointer;
  }}
  button:hover, .btn-link:hover {{ border-color: var(--accent); }}
  .btn-warn {{
    border-color: var(--warn);
    color: var(--warn);
    background: rgba(255, 211, 78, 0.12);
  }}
  .layout {{
    display: grid;
    grid-template-columns: 265px minmax(0, 1fr);
    gap: 24px;
    max-width: 1160px;
    margin: 0 auto;
  }}
  .measure {{
    display: block;
    max-width: 68ch;
    font-size: 15.5px;
    line-height: 1.55;
  }}
  .slide-list {{
    display: flex;
    flex-direction: column;
    gap: 5px;
  }}
  .slide-btn {{
    text-align: left;
    font-size: 13px;
    padding: 7px 10px;
  }}
  .slide-btn[aria-current="true"] {{
    background: #0c4a6e;
    border-color: var(--accent);
  }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px 20px;
    margin-bottom: 16px;
  }}
  .meta {{
    font-family: var(--font-mono);
    font-size: 14px;
    color: var(--accent);
    margin-bottom: 6px;
  }}
  .label {{
    display: block;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted);
    margin-bottom: 4px;
  }}
  .guardrail {{
    border-left: 4px solid var(--warn);
    padding-left: 12px;
    margin-top: 12px;
  }}
  .disclosure-banner {{
    background: #422006;
    border: 1px solid var(--warn);
    border-radius: 8px;
    padding: 12px 16px;
    color: #fef3c7;
    font-weight: 600;
    margin-bottom: 12px;
  }}
  .rec-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 10px 0 12px;
  }}
  code {{
    font-family: var(--font-mono);
    background: var(--panel-2);
    border: 1px solid var(--border);
    padding: 2px 6px;
    border-radius: 4px;
  }}
  details.card summary {{
    cursor: pointer;
    font-weight: 700;
    color: var(--accent);
  }}
  .scope-table {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 12px;
    font-size: 13px;
    line-height: 1.45;
  }}
  .scope-table th,
  .scope-table td {{
    border: 1px solid var(--border);
    padding: 8px 10px;
    vertical-align: top;
    text-align: left;
  }}
  .scope-table thead th {{
    background: var(--panel-2);
    color: var(--text);
  }}
  .scope-table tbody th {{
    width: 112px;
    color: var(--accent);
    white-space: nowrap;
  }}
  dialog#console-rec-dialog {{
    width: min(860px, 94vw);
    max-height: 88vh;
    padding: 20px 24px;
    border-radius: 14px;
    border: 2px solid var(--warn);
    background: #09132c;
    color: var(--text);
  }}
  dialog#console-rec-dialog::backdrop {{
    background: rgba(3, 6, 20, 0.78);
  }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Řečnický pult — {PRESENTATION_TITLE} ({first_id}–{last_id})</h1>
    <div style="font-size:13px;color:var(--muted)">Akce: <strong>{PRESENTATION_EVENT} ({facts.demo_date_cs.replace(NBSP, " ")})</strong> · Profil: <strong>Jana Králová</strong> (T-10: čistá vlákna!) · Režim: <strong>LIVE-first · Stopáž 30:00</strong></div>
  </div>
  <div class="timer-box">
    <span class="timer-readout" id="timer">00:00 / 30:00</span>
    <button type="button" id="btn-start">Spustit / Pauza</button>
    <button type="button" id="btn-reset">Reset</button>
    <button type="button" id="btn-copy">Kopírovat otázku</button>
    <button type="button" id="btn-open-deck">Otevřít prezentaci</button>
  </div>
</header>

<div class="layout">
  <nav class="slide-list" id="slide-nav" aria-label="Snímky {first_id} až {last_id}"></nav>
  <main>
    <section class="card">
      <div class="meta" id="cur-meta"></div>
      <h2 style="margin:0 0 12px;font-size:23px" id="cur-title"></h2>
      <p><span class="label">Aktivní záložka / pipelining</span><span class="measure" id="cur-tab"></span></p>
      <p><span class="label">Co říct a ukázat (LIVE-first)</span><span class="measure" id="cur-cue"></span></p>
      <div class="guardrail">
        <span class="label" style="color:var(--warn)">Hranice kontextu (neprozradit dříve)</span>
        <div class="measure" id="cur-guardrail"></div>
      </div>
    </section>

    <section class="card">
      <span class="label">Kanonická otázka (vkládejte do čistých vláken Tab 2–6: karel-v0..v4)</span>
      <p id="canonical-q" style="font-family:var(--font-mono);font-size:15px;margin:6px 0 0">{question_escaped}</p>
    </section>

    <section class="card">
      <div class="disclosure-banner">
        ZÁZNAM VÝSLEDKU – není živý běh · Povinná věta: „{disclosure_escaped}“
      </div>
      <span class="label">Okamžitý přechod na označený záznam výsledku (v0–v3 + BACKUP v4)</span>
      <div class="rec-bar" id="rec-bar"></div>
      <div class="rec-bar">
        <button type="button" id="btn-close-deck-rec" data-proj-close="1">Vrátit prezentaci na živý snímek (zavřít záznam)</button>
        <a class="btn-link" href="zaznamy-vysledku.html" target="miq-records">Otevřít kompletní čtečku všech 5 záznamů (zaznamy-vysledku.html)</a>
      </div>
      <span class="label" style="margin-top:10px">Cutoff a záložní pokyn pro aktuální snímek</span>
      <p id="cur-backup" class="measure" style="margin:6px 0 8px"></p>
      <p style="margin:0;font-size:13px;color:var(--muted)">
        Historický kurz ČNB v záznamech Run 12 / Run 11 (12. 11. 2026): platný pro {facts.historical_cnb_date_cs.replace(NBSP, " ")} = <code>{cnb_rate_cs} Kč/EUR</code> (split 94 400 EUR = {v4_czk} Kč);
        živý běh načte aktuálně platný kurz ČNB. V Traces připomeňte, že <code>mcp_list_tools</code> je pouze katalog nástrojů a <code>foundry_iq</code> běží přes <code>ProjectManagedIdentity</code>.
      </p>
    </section>

    <details class="card" id="l200-scope-details">
      <summary>Oficiální šíře platformy Microsoft IQ (L200) vs. co reálně běží v demu Karel</summary>
      <table class="scope-table">
        <thead>
          <tr>
            <th>Oblast</th>
            <th>Oficiální tvrzení v L200 Customer Pitch Deck</th>
            <th>Co je skutečně použito v našem demu Karel ({company_escaped})</th>
          </tr>
        </thead>
        <tbody>
          {scope_rows_html}
        </tbody>
      </table>
    </details>
  </main>
</div>

<dialog id="console-rec-dialog" aria-labelledby="crd-title">
  <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:10px">
    <span style="font-family:var(--font-mono);font-size:12.5px;font-weight:800;color:var(--warn)" id="crd-badge"></span>
    <button type="button" id="crd-close">Zavřít náhled (Esc)</button>
  </div>
  <h3 id="crd-title" style="margin:0 0 8px;font-size:21px"></h3>
  <p id="crd-bdm" style="margin:0 0 10px;font-size:16px"></p>
  <p id="crd-tdm" style="margin:0 0 10px;font-size:14.5px;color:var(--accent)"></p>
  <p id="crd-meta" style="margin:0 0 10px;font-family:var(--font-mono);font-size:13px;color:var(--muted)"></p>
  <p id="crd-adj" style="margin:0 0 14px;font-size:13.5px;color:var(--muted)"></p>
  <div class="rec-bar">
    <button type="button" id="crd-project">Promítnout tento záznam na projektor (Tab 1)</button>
    <a class="btn-link" id="crd-full-link" href="zaznamy-vysledku.html" target="miq-records">Úplný doslovný přepis odpovědi</a>
  </div>
</dialog>

<!-- Static index list in HTML source so {first_id}..{last_id} are verifiable even without JS -->
<noscript>
  <p>Snímky v průvodci: {all_ids_csv}. Samostatné offline záznamy v0–v4: <a href="zaznamy-vysledku.html">zaznamy-vysledku.html</a>.</p>
</noscript>

<script>
(function () {{
  const NOTES = {notes_json};
  const RECORDS = {records_json};
  const REC_BY_RUNG = Object.fromEntries(RECORDS.map((r) => [r.rung, r]));
  let idx = 0;
  let deckWin = null;
  let channel = null;
  let reqSeq = 0;
  const ackedReqs = new Set();
  try {{
    if (typeof BroadcastChannel === "function") {{
      channel = new BroadcastChannel("miq-karel-2026");
    }}
  }} catch (_) {{
    channel = null;
  }}

  const nav = document.getElementById("slide-nav");
  const recBar = document.getElementById("rec-bar");
  const scopeDetails = document.getElementById("l200-scope-details");
  const recDialog = document.getElementById("console-rec-dialog");
  let previewRung = "v0";

  function openFallbackDeckWindow(msg) {{
    const targetSlide = msg.slideId || (REC_BY_RUNG[msg.rung || "v0"] || {{ slide_id: "S06" }}).slide_id;
    deckWin = window.open("karel-microsoft-iq-prezentace.html#" + targetSlide, "miq-deck");
    if (deckWin) {{
      setTimeout(() => {{
        try {{ deckWin.postMessage(msg, "*"); }} catch (_) {{}}
      }}, 450);
    }}
  }}

  function sendDeckCommand(payload) {{
    reqSeq += 1;
    const reqId = "req-" + reqSeq;
    const msg = Object.assign({{ reqId }}, payload);
    if (channel) {{
      try {{ channel.postMessage(msg); }} catch (_) {{}}
    }}
    if (deckWin && !deckWin.closed) {{
      try {{ deckWin.postMessage(msg, "*"); return; }} catch (_) {{}}
    }}
    if (msg.type === "miq-close-backup" || msg.type === "miq-close-backup-record") {{
      return;
    }}
    if (channel) {{
      setTimeout(() => {{
        if (!ackedReqs.has(reqId)) {{
          openFallbackDeckWindow(msg);
        }}
        ackedReqs.delete(reqId);
      }}, 180);
      return;
    }}
    openFallbackDeckWindow(msg);
  }}

  function handleDeckFeedback(data) {{
    if (!data || typeof data !== "object") return;
    if (data.type === "miq-ack" && typeof data.reqId === "string") {{
      ackedReqs.add(data.reqId);
    }}
    if (data.type === "miq-pong" || data.type === "miq-slide-changed" || data.type === "miq-ack") {{
      if (typeof data.slideId === "string") {{
        const found = NOTES.findIndex((n) => n.id === data.slideId);
        if (found >= 0 && found !== idx) {{
          idx = found;
          render();
        }}
      }}
    }}
  }}
  window.addEventListener("message", (e) => handleDeckFeedback(e.data));
  if (channel) {{
    channel.addEventListener("message", (e) => handleDeckFeedback(e.data));
    try {{ channel.postMessage({{ type: "miq-ping" }}); }} catch (_) {{}}
  }}

  function openConsolePreview(rung) {{
    const rec = REC_BY_RUNG[rung];
    if (!rec || !recDialog) return;
    previewRung = rung;
    document.getElementById("crd-badge").textContent = rec.is_backup_only
      ? "ZÁZNAM VÝSLEDKU – není živý běh · BACKUP (primárně živé demo)"
      : "ZÁZNAM VÝSLEDKU – není živý běh";
    document.getElementById("crd-title").textContent = rec.bdm_headline;
    document.getElementById("crd-bdm").textContent = "Dopad (BDM): " + rec.bdm_summary;
    document.getElementById("crd-tdm").textContent = "Důkaz (TDM): " + rec.tdm_summary + " · Přibylo: " + rec.added_context + " · Splnění: " + rec.pass_check;
    document.getElementById("crd-meta").textContent =
      rec.agent_version + " · " + rec.response_id + " · pořízeno " + rec.captured_date_cs + " (" + rec.captured_time_cet + ") · " +
      rec.seconds.toFixed(1) + " s · MCP volání: " + rec.tool_count + " · do_action: " + rec.do_action_count +
      " · raw " + rec.automated_verdict + " / manuální " + rec.manual_verdict;
    document.getElementById("crd-adj").textContent = rec.adjudication_note;
    document.getElementById("crd-full-link").setAttribute("href", "zaznamy-vysledku.html#rec-" + rec.rung);
    if (typeof recDialog.showModal === "function" && !recDialog.open) {{
      recDialog.showModal();
    }} else {{
      recDialog.setAttribute("open", "");
    }}
  }}

  function render() {{
    const item = NOTES[idx];
    document.getElementById("cur-meta").textContent = item.id + " · Časové okno " + item.window;
    document.getElementById("cur-title").textContent = item.title;
    document.getElementById("cur-tab").textContent = item.tab;
    document.getElementById("cur-cue").textContent = item.cue;
    document.getElementById("cur-guardrail").textContent = item.guardrail;
    document.getElementById("cur-backup").textContent = item.backup;
    if (scopeDetails) {{
      scopeDetails.open = Boolean(item.show_scope_table);
    }}
    Array.from(nav.children).forEach((btn, i) => {{
      btn.setAttribute("aria-current", i === idx ? "true" : "false");
    }});
  }}

  NOTES.forEach((n, i) => {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "slide-btn";
    btn.textContent = n.id + " · " + (n.short_label || "") + " (" + n.window + ")";
    btn.addEventListener("click", () => {{ idx = i; render(); }});
    nav.appendChild(btn);
  }});

  RECORDS.forEach((r) => {{
    const previewBtn = document.createElement("button");
    previewBtn.type = "button";
    if (r.is_backup_only) previewBtn.className = "btn-warn";
    previewBtn.textContent = r.is_backup_only
      ? "Náhled BACKUP v4 (primárně živě)"
      : "Náhled záznamu " + r.rung;
    previewBtn.addEventListener("click", () => openConsolePreview(r.rung));
    recBar.appendChild(previewBtn);

    const projBtn = document.createElement("button");
    projBtn.type = "button";
    projBtn.setAttribute("data-proj-backup", r.rung);
    if (r.is_backup_only) projBtn.className = "btn-warn";
    projBtn.textContent = r.is_backup_only
      ? "Promítnout BACKUP v4"
      : "Promítnout " + r.rung;
    projBtn.addEventListener("click", () => sendDeckCommand({{ type: "miq-open-backup", rung: r.rung, slideId: r.slide_id }}));
    recBar.appendChild(projBtn);
  }});

  document.getElementById("btn-open-deck").addEventListener("click", () => {{
    deckWin = window.open("karel-microsoft-iq-prezentace.html#" + NOTES[idx].id, "miq-deck");
  }});
  document.getElementById("btn-close-deck-rec").addEventListener("click", () => {{
    sendDeckCommand({{ type: "miq-close-backup" }});
  }});
  document.getElementById("crd-close").addEventListener("click", () => {{
    if (recDialog.open && typeof recDialog.close === "function") recDialog.close();
    else recDialog.removeAttribute("open");
  }});
  document.getElementById("crd-project").addEventListener("click", () => {{
    const targetRec = REC_BY_RUNG[previewRung];
    sendDeckCommand({{ type: "miq-open-backup", rung: previewRung, slideId: targetRec ? targetRec.slide_id : "S06" }});
  }});

  document.addEventListener("keydown", (e) => {{
    if (recDialog && recDialog.open) return;
    if (e.key === "ArrowRight" || e.key === "PageDown") {{ idx = Math.min(NOTES.length - 1, idx + 1); render(); }}
    if (e.key === "ArrowLeft" || e.key === "PageUp") {{ idx = Math.max(0, idx - 1); render(); }}
  }});

  let elapsed = 0;
  let timerId = null;
  const timerEl = document.getElementById("timer");
  function fmt(sec) {{
    const m = String(Math.floor(sec / 60)).padStart(2, "0");
    const s = String(sec % 60).padStart(2, "0");
    return m + ":" + s + " / 30:00";
  }}
  document.getElementById("btn-start").addEventListener("click", () => {{
    if (timerId) {{ clearInterval(timerId); timerId = null; }}
    else {{
      timerId = setInterval(() => {{
        elapsed += 1;
        timerEl.textContent = fmt(elapsed);
      }}, 1000);
    }}
  }});
  document.getElementById("btn-reset").addEventListener("click", () => {{
    if (timerId) {{ clearInterval(timerId); timerId = null; }}
    elapsed = 0;
    timerEl.textContent = fmt(0);
  }});
  document.getElementById("btn-copy").addEventListener("click", (e) => {{
    const q = document.getElementById("canonical-q").textContent;
    if (navigator.clipboard) navigator.clipboard.writeText(q);
    const btn = e.currentTarget;
    const orig = btn.textContent;
    btn.textContent = "Zkopírováno!";
    setTimeout(() => {{ btn.textContent = orig; }}, 1400);
  }});

  render();
}})();
</script>
</body>
</html>
"""


def bundle_standalone_html(source_html: str, assets_base_dir: Path = DECK_DIR) -> str:
    """Inline local CSS, JS, and SVG scene images into a single offline HTML file."""
    import base64
    import re

    media_types = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".woff2": "font/woff2",
    }
    external_re = re.compile(r"^(?:data:|https?:|//|#|mailto:|tel:)", re.I)

    def to_data_uri(target: Path) -> str:
        mime = media_types.get(target.suffix.lower(), "application/octet-stream")
        encoded = base64.b64encode(target.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    def replace_stylesheet(match: re.Match[str]) -> str:
        href = match.group(1)
        if external_re.match(href):
            return match.group(0)
        css_file = (assets_base_dir / href).resolve()
        css_text = css_file.read_text(encoding="utf-8").strip()
        return f"<style>\n{css_text}\n</style>"

    def replace_script(match: re.Match[str]) -> str:
        before, src, after = match.group(1), match.group(2), match.group(3)
        if external_re.match(src):
            return match.group(0)
        js_file = (assets_base_dir / src).resolve()
        code = js_file.read_text(encoding="utf-8").strip()
        if re.search(r"\b(?:defer|async)\b", before + after, re.I):
            return (
                "<script>\n(function () {\n  function boot() {\n"
                + code
                + '\n  }\n  if (document.readyState === "loading") {\n'
                + '    document.addEventListener("DOMContentLoaded", boot);\n'
                + "  } else { boot(); }\n})();\n</script>"
            )
        return f"<script>\n{code}\n</script>"

    def resolve_local_media_uri(ref: str) -> str | None:
        if external_re.match(ref):
            return None
        clean_ref = ref.split("?")[0].split("#")[0]
        ext = Path(clean_ref).suffix.lower()
        if ext not in media_types:
            return None
        media_file = (assets_base_dir / clean_ref).resolve()
        if not media_file.is_file():
            return None
        return to_data_uri(media_file)

    def replace_media_attr(match: re.Match[str]) -> str:
        attr, ref = match.group(1), match.group(2)
        uri = resolve_local_media_uri(ref)
        return match.group(0) if uri is None else f'{attr}="{uri}"'

    def replace_css_url(match: re.Match[str]) -> str:
        ref = match.group(2).strip()
        uri = resolve_local_media_uri(ref)
        return match.group(0) if uri is None else f'url("{uri}")'

    bundled = re.sub(
        r'<link\b[^>]*\brel=["\']stylesheet["\'][^>]*\bhref=["\']([^"\']+)["\'][^>]*>',
        replace_stylesheet,
        source_html,
        flags=re.I,
    )
    bundled = re.sub(
        r'<script\b([^>]*)\bsrc=["\']([^"\']+)["\']([^>]*)></script>',
        replace_script,
        bundled,
        flags=re.I,
    )
    bundled = re.sub(
        r'\b(href|src|poster)=["\']([^"\']+)["\']',
        replace_media_attr,
        bundled,
        flags=re.I,
    )
    bundled = re.sub(
        r'url\(\s*(["\']?)([^)"\']+)\1\s*\)',
        replace_css_url,
        bundled,
        flags=re.I,
    )
    return bundled


def build_deliverables(
    output_dir: Path | None = None,
    demo_date: date | None = None,
) -> dict[str, Path]:
    target_dir = (output_dir or DECK_DIR).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    facts = derive_deck_facts(demo_date)
    records = load_recorded_runs()
    source_html = render_source_html(facts, records)
    standalone_html = bundle_standalone_html(source_html, DECK_DIR)
    records_html = render_recorded_results_html(facts, records)
    presenter_guide = render_presenter_guide(facts)
    presenter_console = render_presenter_console(facts, records)

    source_path = target_dir / "karel-microsoft-iq-prezentace.source.html"
    standalone_path = target_dir / "karel-microsoft-iq-prezentace.html"
    records_path = target_dir / "zaznamy-vysledku.html"
    guide_path = target_dir / "presenter-guide.md"
    console_path = target_dir / "presenter-console.html"

    source_path.write_text(source_html, encoding="utf-8")
    standalone_path.write_text(standalone_html, encoding="utf-8")
    records_path.write_text(records_html, encoding="utf-8")
    guide_path.write_text(presenter_guide, encoding="utf-8")
    console_path.write_text(presenter_console, encoding="utf-8")

    return {
        "source_html": source_path,
        "standalone_html": standalone_path,
        "records_html": records_path,
        "presenter_guide_md": guide_path,
        "presenter_console_html": console_path,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Microsoft IQ Czech presentation deliverables")
    parser.add_argument(
        "--date",
        default=os.environ.get("DEMO_DATE"),
        help="Demo date YYYY-MM-DD (default:DEMO_DATE env or scenario.toml default_demo_date)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DECK_DIR,
        help="Output directory (default: presentations/microsoft-iq-demo)",
    )
    args = parser.parse_args(argv)
    demo_date = date.fromisoformat(args.date) if args.date else None
    paths = build_deliverables(args.out, demo_date=demo_date)
    for key, path in paths.items():
        rel = path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path
        size_kb = path.stat().st_size / 1024
        print(f"{key}: {rel} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


