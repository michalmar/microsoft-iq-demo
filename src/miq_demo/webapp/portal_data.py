"""Baseline Contoso Moravia a.s. (Zlín) ERP portal data model.

Strictly derived from baseline scenario / Fabric ERP data ONLY.
NEVER reads or exposes ``scenario.data["workiq"]`` (Tailwind 6 000 ks cap, CFO leave, deputy, Klaus mail)
nor contract/directive clauses from Foundry IQ documents, preserving the progressive stage story across v0-v4.
"""
from __future__ import annotations

from typing import Any

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name
from miq_demo.scenario import Scenario, load_scenario

VERSION_CATALOG: list[dict[str, Any]] = [
    {
        "version": "v0",
        "agent_name": agent_name("v0"),
        "label": "Karel v0",
        "subtitle": "Základní model (bez firemních dat)",
        "badge": "Pouze model",
        "sources_summary": "Žádné připojené nástroje — obecná manažerská doporučení bez znalosti Contoso Moravia.",
        "tools": list(VERSION_TOOLS["v0"]),
    },
    {
        "version": "v1",
        "agent_name": agent_name("v1"),
        "label": "Karel v1",
        "subtitle": "+ Fabric IQ (provozní a nákupní data)",
        "badge": "📊 Fabric IQ",
        "sources_summary": "Přístup k tabulkám zásob, kusovníku, otevřených zakázek a dodavatelů v Microsoft Fabric.",
        "tools": list(VERSION_TOOLS["v1"]),
    },
    {
        "version": "v2",
        "agent_name": agent_name("v2"),
        "label": "Karel v2",
        "subtitle": "+ Foundry IQ (smlouvy a směrnice)",
        "badge": "📊 + 📚 Foundry IQ",
        "sources_summary": "Navíc znalostní báze smluv, sankčních ujednání, limitů schvalování a registru dodavatelů.",
        "tools": list(VERSION_TOOLS["v2"]),
    },
    {
        "version": "v3",
        "agent_name": agent_name("v3"),
        "label": "Karel v3",
        "subtitle": "+ Web IQ (kurz ČNB a trasa)",
        "badge": "📊 + 📚 + 🌐 Web IQ",
        "sources_summary": "Navíc ověření aktuálního kurzu EUR/CZK (ČNB) a veřejných dopravních/meteorologických výstrah.",
        "tools": list(VERSION_TOOLS["v3"]),
    },
    {
        "version": "v4",
        "agent_name": agent_name("v4"),
        "label": "Karel v4",
        "subtitle": "+ Work IQ (e-maily, Teams a kalendář Jany)",
        "badge": "📊 + 📚 + 🌐 + 👥 Work IQ",
        "sources_summary": "Plný kontext provozní ředitelky v Microsoft 365 (delegovaně jako přihlášený uživatel, pouze čtení).",
        "tools": list(VERSION_TOOLS["v4"]),
    },
]


def _format_czk(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " Kč"


def build_portal_payload(scenario: Scenario | None = None) -> dict[str, Any]:
    """Construct the mock ERP view payload without any Work IQ or Foundry IQ spoilers."""
    s = scenario or load_scenario()
    p = s.data["product"]
    customers = {c["key"]: c["name"] for c in s.data["customers"]}
    roles_cs = {"current": "Stávající primární", "alternative": "Evidovaná alternativa"}
    perf_notes = {
        "northwind": "Výpadek linky — hlášeno zpoždění dodávek o 21 dní (UD-001)",
        "tailwind": "Standardní pozemní přeprava EU",
        "litware": "Cena včetně letecké přepravy",
    }

    suppliers = [
        {
            "id": sup.key,
            "name": sup.name,
            "role": roles_cs[sup.role],
            "role_code": sup.role,
            "otif_percent": sup.otif_percent,
            "price_eur": float(sup.price_eur) if sup.price_eur is not None else None,
            "note": perf_notes.get(sup.key, ""),
            "status": "Zpoždění 21 dní" if sup.role == "current" else "Aktivní v ERP",
        }
        for sup in s.suppliers
    ]

    orders = [
        {
            "id": f"#{o.id}",
            "customer": customers[o.customer],
            "product_code": p["finished_good_code"],
            "product_name": p["finished_good_name"],
            "value_czk": int(o.value_czk),
            "value_formatted": _format_czk(int(o.value_czk)),
            "due_date": o.due_date.isoformat(),
            "due_in_days": (o.due_date - s.demo_date).days,
            "status": "Otevřená · ohroženo výpadkem K-200",
            "priority": "Vysoká" if (o.due_date - s.demo_date).days <= 16 else "Standardní",
        }
        for o in sorted(s.orders, key=lambda item: item.due_date)
    ]

    warehouses = [
        {
            "warehouse_code": "ZL-A1",
            "warehouse_name": "Sklad A1 — Vstupní komponenty Zlín",
            "item_code": p["component"],
            "item_name": f"Průmyslový konektor {p['component']}",
            "stock_units": p["stock_units"],
            "daily_consumption": p["daily_consumption_units"],
            "cover_days": s.stock_cover_days,
            "unit": "ks",
            "status": "Kritická zásoba (5 dnů)",
            "severity": "danger",
            "is_demo_auxiliary": False,
        },
        {
            "warehouse_code": "ZL-A1",
            "warehouse_name": "Sklad A1 — Vstupní komponenty Zlín",
            "item_code": "DPS-104",
            "item_name": "Osazená deska řídicí jednotky CM",
            "stock_units": 14400,
            "daily_consumption": 600,
            "cover_days": 24,
            "unit": "ks",
            "status": "Dostatečná zásoba",
            "severity": "ok",
            "is_demo_auxiliary": True,
        },
        {
            "warehouse_code": "ZL-B2",
            "warehouse_name": "Sklad B2 — Montážní linka CM-100",
            "item_code": "KRY-100",
            "item_name": "Tlakový odlitek pouzdra IP67",
            "stock_units": 13200,
            "daily_consumption": 600,
            "cover_days": 22,
            "unit": "ks",
            "status": "Dostatečná zásoba",
            "severity": "ok",
            "is_demo_auxiliary": True,
        },
        {
            "warehouse_code": "ZL-C1",
            "warehouse_name": "Sklad C1 — Expedice hotových výrobků",
            "item_code": p["finished_good_code"],
            "item_name": p["finished_good_name"],
            "stock_units": 420,
            "daily_consumption": 600,
            "cover_days": 0,
            "unit": "ks",
            "status": "Průběžná expedice dle zakázek",
            "severity": "warning",
            "is_demo_auxiliary": True,
        },
    ]

    return {
        "demo_notice": "Ukázková provozní data pro scénář dema · žádné reálné objednávky ani odesílání zpráv",
        "company": {
            "name": s.data["company"]["name"],
            "city": s.data["company"]["city"],
            "system_name": "Contoso Moravia ERP · Provoz, sklady a nákup",
            "scenario_date": s.demo_date.isoformat(),
            "meeting_time": s.data["meta"]["meeting_time"],
        },
        "canonical_question": s.data["meta"]["question"],
        "kpis": {
            "component": p["component"],
            "stock_units": p["stock_units"],
            "daily_consumption_units": p["daily_consumption_units"],
            "stock_cover_days": s.stock_cover_days,
            "delay_days": p["delay_days"],
            "net_shortage_units": s.shortage_units,
            "at_risk_orders_count": len(s.orders),
            "at_risk_total_czk": int(s.at_risk_total_czk),
            "at_risk_total_millions_cs": f"{s.at_risk_total_czk / 1_000_000:.2f}".replace(".", ",") + " mil. Kč",
            "alternative_suppliers_count": sum(1 for sup in s.suppliers if sup.role == "alternative"),
        },
        "incident": {
            "event_id": "UD-001",
            "supplier_name": s.supplier(p["primary_supplier"]).name,
            "component": p["component"],
            "reported_at": s.notice_sent_at.strftime("%Y-%m-%d %H:%M"),
            "delay_days": p["delay_days"],
            "summary": (
                f"Dodavatel {s.supplier(p['primary_supplier']).name} nahlásil posun dodávek komponenty "
                f"{p['component']} o {p['delay_days']} dní (3 týdny) po požáru výrobní linky."
            ),
        },
        "bom": {
            "finished_good_code": p["finished_good_code"],
            "finished_good_name": p["finished_good_name"],
            "component_code": p["component"],
            "units_per_finished_good": p["bom_units_per_finished_good"],
        },
        "warehouses": warehouses,
        "suppliers": suppliers,
        "orders": orders,
        "versions": [dict(v) for v in VERSION_CATALOG if v["version"] in AGENT_VERSIONS],
    }
