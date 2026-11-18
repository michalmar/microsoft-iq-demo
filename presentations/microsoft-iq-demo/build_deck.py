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


def render_source_html(facts: DeckFacts) -> str:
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
    s06_defs = _svg_harmony_defs("s06-ig-grad")
    s11_defs = _svg_harmony_defs("s11-ig-grad", y2="0")
    s14_defs = _svg_harmony_defs("s14-ig-grad")
    s15_defs = _svg_harmony_defs("s15-ig-grad")

    orders_by_due = sorted(facts.orders, key=lambda o: o.due_date)
    order_bars_svg: list[str] = []
    max_order_val = max(o.value_czk for o in orders_by_due)
    non_4711_step = 0
    for idx, order in enumerate(orders_by_due):
        y = 54 + idx * 50
        width = int((order.value_czk / max_order_val) * 356)
        is_4711 = order.id == "4711"
        if is_4711:
            fill = "var(--ig-bar-fill)"
            stroke = "var(--accent)"
        else:
            non_4711_step += 1
            fill = f"var(--ig-step-{non_4711_step})"
            stroke = "var(--ig-line-solid)"
        due_short = format_short_date_cs(order.due_date).replace(NBSP, "")
        mil = num(order.value_czk / Decimal("1000000"), 2)
        label_left = f"#{order.id} ({due_short})"
        order_bars_svg.append(
            f'          <g transform="translate(0,{y})">\n'
            f'            <text x="0" y="23" fill="var(--text)" font-size="18" font-family="var(--font-mono)" font-weight="{"700" if is_4711 else "500"}">{label_left}</text>\n'
            f'            <rect x="172" y="4" width="{width}" height="26" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>\n'
            f'            <text x="{184 + width}" y="23" fill="{"var(--accent)" if is_4711 else "var(--text)"}" font-size="18" font-weight="{"700" if is_4711 else "500"}">{mil}M</text>\n'
            f'          </g>'
        )
    orders_svg_block = "\n".join(order_bars_svg)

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
    shortage_cs = num(facts.shortage_units, 0)
    buffer_cs = num(facts.batch_buffer_units, 0)
    req_qty_cs = num(facts.purchase_units, 0)
    tw_cap_cs = num(facts.tailwind_capacity_units, 0)
    lw_split_cs = num(facts.litware_split_units, 0)
    cfo_limit_cs = num(facts.cfo_limit_czk, 0)
    cfo_limit_mil = num(facts.cfo_limit_czk / Decimal("1000000"), 2)
    at_risk_mil = num(facts.at_risk_total_czk / Decimal("1000000"), 2)
    order_4711_mil = num(facts.order_4711_value_czk / Decimal("1000000"), 2)
    tw_price = num(facts.tailwind_price_eur, 2)
    lw_price = num(facts.litware_price_eur, 2)
    v1_tw_eur = num(facts.v1_tailwind_9600_eur, 0)
    v1_lw_eur = num(facts.v1_litware_9600_eur, 0)
    pen_day = num(facts.penalty_per_day_czk, 0)
    pen_cap = num(facts.penalty_cap_czk, 0)
    v3_eur = num(facts.v3_cost_eur, 0)
    v3_thr = num(facts.v3_threshold_rate, 1)
    cnb_rate = num(facts.historical_cnb_rate, 3)
    v3_czk = num(facts.v3_cost_czk_at_historical_rate, 0)
    v3_over = num(facts.v3_cost_czk_at_historical_rate - facts.cfo_limit_czk, 0)
    v4_tw_eur = num(facts.v4_tailwind_eur, 0)
    v4_lw_eur = num(facts.v4_litware_eur, 0)
    v4_eur = num(facts.v4_total_eur, 0)
    v4_thr = num(facts.v4_threshold_rate, 2)
    v4_czk = num(facts.v4_cost_czk_at_historical_rate, 0)
    v4_extra_czk = num(facts.v4_extra_czk_at_historical_rate, 0)
    v4_pen_days = num(facts.v4_extra_in_penalty_days, 1)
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
      --ig-demo-scrim: linear-gradient(90deg, rgba(5, 7, 33, 0.95) 0%, rgba(5, 7, 33, 0.88) 54%, rgba(5, 7, 33, 0.16) 84%);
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
      --ig-demo-scrim: linear-gradient(90deg, rgba(255, 255, 255, 0.96) 0%, rgba(255, 255, 255, 0.90) 54%, rgba(255, 255, 255, 0.14) 84%);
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
  .deck-stage .two-col {{
    align-items: stretch;
  }}
  .deck-stage .composition--split .composition-media {{
    aspect-ratio: 16 / 9;
  }}
  .deck-stage .slide.slide--pathways-demo .composition--split {{
    max-width: 944px;
    grid-template-columns: minmax(0, 1.04fr) minmax(0, 0.96fr);
    gap: 22px;
  }}
  .deck-stage .composition-media {{
    border-radius: 20px;
    overflow: hidden;
    border: 1.5px solid var(--border-strong);
    box-shadow: 0 12px 30px rgba(5, 7, 33, 0.24);
  }}
  .deck-stage .summary-item {{
    border-radius: 16px;
    background: var(--ig-subtle-bg);
    border: 0;
  }}
  .deck-stage .callout {{
    border-radius: 4px 16px 16px 4px;
    background: var(--ig-subtle-bg);
    border: 1px solid var(--ig-inset-border);
  }}
  .deck-stage .callout--verdict {{
    border-left: 4px solid var(--accent);
  }}
  .deck-stage .callout--warning {{
    border-color: var(--warn-border);
    border-left: 4px solid var(--warn);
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
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.iq-pillar-card, .miq-domain-card, .steps > li, .agent365-card) {{
      animation: ig-stagger-in 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.iq-pillar-card, .miq-domain-card, .steps > li, .agent365-card):nth-child(2) {{
      animation-delay: 0.06s;
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.iq-pillar-card, .miq-domain-card, .steps > li, .agent365-card):nth-child(3) {{
      animation-delay: 0.12s;
    }}
    html.js:has([data-deck="reveal"][aria-pressed="true"]) .slide[data-current] :is(.iq-pillar-card, .miq-domain-card, .steps > li, .agent365-card):nth-child(4) {{
      animation-delay: 0.18s;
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
  .compact-grid-3 {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    margin-top: 16px;
  }}
  .compact-card {{
    padding: 18px 20px;
    background: var(--ig-subtle-bg);
    border: 0;
    border-radius: 16px;
    font-size: 20px;
    line-height: 1.38;
  }}
  .compact-card .card-heading {{
    display: block;
    margin-bottom: 6px;
    font-size: 21px;
    font-weight: 680;
    color: var(--accent);
  }}
  .slide p.demo-cue {{
    display: inline-block;
    margin-top: 16px;
    padding: 8px 18px;
    background: var(--ig-pill-grad);
    border: 1px solid rgba(255, 255, 255, 0.36);
    border-radius: 999px;
    font-family: var(--font-mono);
    font-size: 17px;
    font-weight: 650;
    color: #ffffff;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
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
  .iq-status-pill {{
    display: inline-block;
    padding: 3px 12px;
    border-radius: 999px;
    background: var(--ig-pill-grad);
    border: 1px solid rgba(255, 255, 255, 0.34);
    font-family: var(--font-mono);
    font-size: 14.5px;
    font-weight: 650;
    color: #ffffff;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }}
  .iq-pillar-desc {{
    margin: 0;
    max-width: 340px;
    font-size: 19.5px;
    line-height: 1.38;
    color: var(--text-muted);
  }}
  .signal-row-head {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 4px;
  }}
  .signal-row-head .summary-label {{
    margin-bottom: 0;
  }}
  .s17-eyebrow-row {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 6px;
  }}
  .s17-eyebrow-row .slide-eyebrow {{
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
</style>
<script src="assets/deck.js" defer></script>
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
      <p class="slide-eyebrow">Microsoft IQ · Komentovaná ukázka s{NBSP}agentem Karlem</p>
      <h2 class="slide-title hero-h1" style="font-size:42px;margin-bottom:4px">AI agent je tak spolehlivý, jak hluboký má firemní kontext</h2>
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

  <!-- S03: Four Pillars of Microsoft IQ with Official Icons & Ignite Status Pills -->
  <section class="slide" id="S03">
    <div class="slide-head">
      <p class="slide-eyebrow">Platforma Microsoft IQ · Pilíře</p>
      <h2 class="slide-title">Čtyři pilíře kontextu pro lidi i{NBSP}agenty</h2>
    </div>
    <div class="slide-body">
      <div class="iq-pillars-grid">
        <article class="iq-pillar-card">
          <span class="iq-icon-badge"><img src="assets/icon-work-iq.png" alt="Originální ikona pilíře Work IQ" width="44" height="49"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Work IQ</h3>
              <span class="iq-status-pill">GA</span>
            </div>
            <p class="iq-pillar-desc">Lidé, e-maily, schůzky a{NBSP}spolupráce v{NBSP}M365.</p>
          </div>
        </article>
        <article class="iq-pillar-card">
          <span class="iq-icon-badge"><img src="assets/ignite/icon-fabric-iq-ignite.png" alt="Oficiální ikona pilíře Fabric IQ" width="48" height="48"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Fabric IQ</h3>
              <span class="iq-status-pill">GA základ · Ontologie Preview</span>
            </div>
            <p class="iq-pillar-desc">OneLake, sémantické modely, ontologie a{NBSP}stav{NBSP}byznysu.</p>
          </div>
        </article>
        <article class="iq-pillar-card">
          <span class="iq-icon-badge"><img src="assets/ignite/icon-foundry-iq-ignite.svg" alt="Oficiální ikona pilíře Foundry IQ" width="48" height="48"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Foundry IQ</h3>
              <span class="iq-status-pill">Preview</span>
            </div>
            <p class="iq-pillar-desc">Znalostní báze a{NBSP}agentní hledání v{NBSP}dokumentech.</p>
          </div>
        </article>
        <article class="iq-pillar-card">
          <span class="iq-icon-badge"><img src="assets/icon-web-iq.svg" alt="Originální ikona pilíře Web IQ" width="38" height="38"></span>
          <div>
            <div class="iq-pillar-head">
              <h3 class="iq-pillar-name">Web IQ</h3>
              <span class="iq-status-pill">Vybraní zákazníci</span>
            </div>
            <p class="iq-pillar-desc">Citovatelný web, zprávy a{NBSP}izolované prohlížení.</p>
          </div>
        </article>
      </div>
    </div>
  </section>

  <!-- S04: Karel Case Study Opener (Ignite Demo Pathways + Rounded Media Frame) -->
  <section class="slide slide--pathways-demo" id="S04">
    <div class="slide-body" style="display:flex;align-items:center">
      <div class="composition composition--split" style="width:100%;align-items:center">
        <div class="composition-copy">
          <p class="slide-eyebrow">Contoso Moravia ({facts.company_city}) · {facts.demo_date_cs}{NBSP}· Komentovaná{NBSP}ukázka (35{NBSP}min)</p>
          <h2 class="hero-h1">Karel a{NBSP}dodávka, která nedorazí</h2>
          <p class="slide-lead">Jeden dotaz. Pět stupňů kontextu před{NBSP}poradou ve{NBSP}{facts.meeting_time}.</p>
          <div class="callout callout--verdict">
            <p class="callout-label">Kanonický dotaz pro v0–v4</p>
            <p>„{facts.question}“</p>
          </div>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s01-zlin-halt.svg" alt="Zastavená montážní linka modulu CM-100 ve Zlíně s prázdnou paticí konektoru K-200." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S05: Operational Shock -->
  <section class="slide" id="S05">
    <div class="slide-head">
      <p class="slide-eyebrow">01 · Výchozí situace · {facts.company_name} ({facts.company_city})</p>
      <h2 class="slide-title">Požár u{NBSP}Northwindu zastavuje klíčový konektor {facts.component_code}</h2>
    </div>
    <div class="slide-body">
      <div class="composition composition--split">
        <div class="composition-copy">
          <ol class="steps">
            <li>
              <h3>{facts.notice_day_short_cs} večer · Výpadek dodavatele</h3>
              <p>Požár linky posouvá dodávky {facts.component_code} o{NBSP}{facts.delay_days}{NBSP}dní.</p>
            </li>
            <li>
              <h3>Výroba modulu {facts.finished_good_code}</h3>
              <p>Každý kus pro Fabrikam Auto vyžaduje 1×{NBSP}{facts.component_code}.</p>
            </li>
            <li>
              <h3>Porada vedení dnes ve{NBSP}{facts.meeting_time}</h3>
              <p>Jana Králová potřebuje obhajitelné rozhodnutí.</p>
            </li>
          </ol>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s02-k200-chain.svg" alt="Schéma přerušeného dodavatelského toku konektoru K-200 mezi Northwindem, Zlínem a Fabrikam Auto." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S06: 5-step Architecture Ladder -->
  <section class="slide" id="S06">
    <div class="slide-head" style="margin-bottom:12px">
      <p class="slide-eyebrow">02 · Architektura experimentu</p>
      <h2 class="slide-title">Stejný model i{NBSP}dotaz. Roste pouze kontext Microsoft IQ.</h2>
    </div>
    <div class="slide-body">
      <fieldset class="ig-multi-wrap" style="padding:10px 18px 14px">
        <legend class="ig-multi-legend">Žebřík v0–v4</legend>
        <svg class="diagram-svg" viewBox="0 0 1100 344" role="img" aria-label="Pětistupňový žebřík agentů karel-v0 až karel-v4 v Microsoft Foundry">
{s06_defs}
          <rect x="0" y="2" width="1100" height="48" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="12" y="9" width="34" height="34" rx="8" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/ignite/icon-foundry.svg" x="16" y="13" width="26" height="26"/>
          <text x="58" y="33" fill="var(--text)" font-size="19" font-weight="650">Microsoft Foundry — identita Jana Králová, neměnný dotaz v0–v4</text>

          <g transform="translate(0,64)">
            <path d="M24 118 L636 22" fill="none" stroke="var(--ig-line-solid)" stroke-width="2" stroke-dasharray="6 5"/>
            <polyline points="625,17 639,21 629,31" fill="none" stroke="var(--ig-line-solid)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            <text x="24" y="96" transform="rotate(-8.6 24 96)" fill="var(--text-muted)" font-size="15.5" font-weight="600">+ kumulativní vrstvy firemního kontextu</text>

            <rect x="0" y="148" width="204" height="128" rx="14" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)" stroke-width="1.5"/>
            <text x="18" y="184" fill="var(--text-muted)" font-family="var(--font-mono)" font-size="19.5" font-weight="700">karel-v0</text>
            <text x="18" y="216" fill="var(--text)" font-size="20.5" font-weight="650">Bez nástrojů</text>
            <text x="18" y="246" fill="var(--text-muted)" font-size="17.5">Obecný model</text>

            <rect x="224" y="112" width="204" height="164" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.8"/>
            <rect x="374" y="126" width="38" height="38" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
            <image href="assets/ignite/icon-fabric-iq-ignite.png" x="379" y="131" width="28" height="28"/>
            <text x="242" y="150" fill="var(--accent)" font-family="var(--font-mono)" font-size="19.5" font-weight="700">karel-v1</text>
            <text x="242" y="186" fill="var(--text)" font-size="20.5" font-weight="650">Fabric IQ</text>
            <text x="242" y="216" fill="var(--text-muted)" font-size="17.5">Sklad, zakázky</text>

            <rect x="448" y="76" width="204" height="200" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.8"/>
            <rect x="598" y="90" width="38" height="38" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
            <image href="assets/ignite/icon-foundry-iq-ignite.svg" x="603" y="95" width="28" height="28"/>
            <text x="466" y="114" fill="var(--accent)" font-family="var(--font-mono)" font-size="19.5" font-weight="700">karel-v2</text>
            <text x="466" y="150" fill="var(--text)" font-size="20.5" font-weight="650">Foundry IQ</text>
            <text x="466" y="180" fill="var(--text-muted)" font-size="17.5">Smlouvy, limity</text>

            <rect x="672" y="40" width="204" height="236" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="1.8"/>
            <rect x="822" y="54" width="38" height="38" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
            <image href="assets/icon-web-iq.svg" x="830" y="62" width="22" height="22"/>
            <text x="690" y="78" fill="var(--accent)" font-family="var(--font-mono)" font-size="19.5" font-weight="700">karel-v3</text>
            <text x="690" y="114" fill="var(--text)" font-size="20.5" font-weight="650">Web IQ</text>
            <text x="690" y="144" fill="var(--text-muted)" font-size="17.5">Kurz ČNB, trasa</text>

            <rect x="896" y="4" width="204" height="272" rx="14" fill="var(--ig-highlight-core)" stroke="url(#s06-ig-grad)" stroke-width="3"/>
            <rect x="1046" y="18" width="38" height="38" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
            <image href="assets/icon-work-iq.png" x="1052.5" y="23" width="25" height="28"/>
            <text x="914" y="44" fill="var(--accent)" font-family="var(--font-mono)" font-size="19.5" font-weight="700">karel-v4</text>
            <text x="914" y="80" fill="var(--text)" font-size="20.5" font-weight="650">Work IQ</text>
            <text x="914" y="110" fill="var(--text)" font-size="17">Maily, Teams, kalendář</text>
            <text x="914" y="248" fill="var(--accent)" font-size="18" font-weight="700">3 návrhy textů</text>
          </g>
        </svg>
      </fieldset>
      <p class="demo-cue">DEMO: Foundry Playground — karel-v0</p>
    </div>
  </section>

  <!-- S07: v0 Blind Baseline -->
  <section class="slide" id="S07">
    <div class="slide-head">
      <p class="slide-eyebrow">03 · Stupeň v0 (izolovaný model)</p>
      <h2 class="slide-title">Poctivé přiznání slepoty, nulový podklad pro poradu</h2>
    </div>
    <div class="slide-body">
      <div class="composition composition--split">
        <div class="composition-copy">
          <p><em>„Nemám k{NBSP}dispozici Fabric, Foundry IQ, Work IQ ani webové nástroje…“</em> (Run{NBSP}12)</p>
          <ul class="arrow-list">
            <li>Neví stav skladu {facts.component_code} ani ohrožené zakázky.</li>
            <li>Nezná smluvní lhůty, penále ani schvalovací limity.</li>
          </ul>
          <p class="demo-cue">DEMO: karel-v1 (Fabric IQ)</p>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s04-blind-cockpit.svg" alt="Izolovaný terminál jazykového modelu odpojený od skladu, smluv, webu a komunikace." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S08: v1 Fabric IQ (Chart #1 + 2 fragments) -->
  <section class="slide" id="S08">
    <div class="slide-head">
      <p class="slide-eyebrow">04 · Stupeň v1 (Fabric IQ)</p>
      <h2 class="slide-title">Zásoba {facts.stock_cover_days}{NBSP}dní, manko {shortage_cs}{NBSP}ks, {len(facts.orders)}{NBSP}ohrožených zakázek</h2>
    </div>
    <div class="slide-body">
      <div class="two-col two-col--wide-left">
        <div class="compact-card" style="padding:14px 18px">
          <svg class="diagram-svg" viewBox="0 0 650 365" role="img" aria-label="Sloupcový graf šesti ohrožených zakázek Fabrikam Auto v celkové hodnotě 21,62 milionu Kč">
            <text x="0" y="26" fill="var(--text-muted)" font-size="18" font-weight="650">Ohrožené zakázky: {at_risk_mil}M{NBSP}Kč (nikoli ztráta)</text>
{orders_svg_block}
          </svg>
        </div>
        <div>
          <div class="summary-item frag" style="margin-bottom:16px">
            <span class="summary-label">Sklad</span>
            {stock_cs}{NBSP}ks ({daily_cs}/den, ~{facts.stock_exhausted_date_cs.replace(NBSP, "")}), chybí <strong>{shortage_cs}{NBSP}ks</strong>.
          </div>
          <div class="summary-item frag">
            <span class="summary-label">Alternativy</span>
            Tailwind <strong>{v1_tw_eur}{NBSP}EUR</strong> ({tw_price}; OTIF {facts.tailwind_otif_percent}%), Litware <strong>{v1_lw_eur}{NBSP}EUR</strong> ({lw_price}).
          </div>
          <p class="demo-cue">DEMO: karel-v2</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S09: v2 Foundry IQ Part 1/2 (48h Deadlines + #4711 Penalty) -->
  <section class="slide" id="S09">
    <div class="slide-head">
      <p class="slide-eyebrow">05 · Stupeň v2, 1/2 (Foundry IQ)</p>
      <h2 class="slide-title">Dvě smluvní uzávěrky do 48{NBSP}h a{NBSP}pokuta jen u{NBSP}#4711</h2>
    </div>
    <div class="slide-body">
      <div class="compact-card" style="padding:16px 20px">
        <svg class="diagram-svg" viewBox="0 0 1096 172" role="img" aria-label="Časová osa smluvních lhůt od hlášení Northwindu">
          <line x1="128" y1="84" x2="366" y2="84" stroke="var(--accent)" stroke-width="5"/>
          <line x1="390" y1="84" x2="653" y2="84" stroke="var(--accent)" stroke-width="5"/>
          <line x1="681" y1="84" x2="966" y2="84" stroke="var(--ig-line-solid)" stroke-width="4"/>

          <circle cx="116" cy="84" r="11" fill="var(--ig-highlight-core)" stroke="var(--text)" stroke-width="3"/>
          <text x="116" y="42" text-anchor="middle" fill="var(--text)" font-size="18" font-weight="650">{facts.notice_sent_short_cs}</text>
          <text x="116" y="128" text-anchor="middle" fill="var(--text-muted)" font-size="17">Hlášení požáru</text>

          <circle cx="378" cy="84" r="10" fill="var(--ig-highlight-core)" stroke="var(--ig-line-solid)" stroke-width="2.5"/>
          <text x="378" y="42" text-anchor="middle" fill="var(--text-muted)" font-size="18" font-weight="600">{facts.demo_short_cs} {facts.meeting_time}</text>
          <text x="378" y="128" text-anchor="middle" fill="var(--text-muted)" font-size="17">Porada vedení</text>

          <circle cx="667" cy="84" r="13" fill="var(--ig-bar-fill)" stroke="var(--accent)" stroke-width="2"/>
          <text x="667" y="42" text-anchor="middle" fill="var(--accent)" font-size="19" font-weight="700">{facts.notice_deadline_short_cs} (24h)</text>
          <text x="667" y="128" text-anchor="middle" fill="var(--text)" font-size="17">Oznámit Fabrikamu</text>

          <circle cx="978" cy="84" r="11" fill="var(--ig-highlight-core)" stroke="var(--accent)" stroke-width="3"/>
          <text x="978" y="42" text-anchor="middle" fill="var(--text)" font-size="18" font-weight="650">{facts.force_majeure_deadline_short_cs} (48h)</text>
          <text x="978" y="128" text-anchor="middle" fill="var(--text-muted)" font-size="17">Důkaz vyšší moci</text>
        </svg>
      </div>
      <div class="two-col" style="margin-top:18px">
        <div class="compact-card">
          <span class="card-heading">Smluvní pokuta ({facts.fabrikam_contract_number})</span>
          0,5{NBSP}%/den = <strong>{pen_day}{NBSP}Kč/den</strong>, strop <strong>{pen_cap}{NBSP}Kč</strong>.
        </div>
        <div class="compact-card">
          <span class="card-heading">Přesný rozsah sankce</span>
          Platí výhradně pro zakázku <strong>#4711 ({order_4711_mil}M{NBSP}Kč)</strong>, nikoli {at_risk_mil}M.
        </div>
      </div>
    </div>
  </section>

  <!-- S10: v2 Foundry IQ Part 2/2 (10 000 Batch + Supplier & CFO Governance) -->
  <section class="slide" id="S10">
    <div class="slide-head">
      <p class="slide-eyebrow">06 · Stupeň v2, 2/2 (Foundry IQ)</p>
      <h2 class="slide-title">Požadavek {facts.purchase_requisition_number}: {req_qty_cs}{NBSP}ks; nad 2M{NBSP}Kč schvaluje CFO</h2>
    </div>
    <div class="slide-body">
      <div class="compact-card" style="padding:12px 20px">
        <svg class="diagram-svg" viewBox="0 0 1096 126" role="img" aria-label="Složení nákupního požadavku čistý schodek plus provozní rezerva">
          <rect x="0" y="28" width="710" height="56" rx="10" fill="var(--ig-bar-fill)"/>
          <text x="24" y="63" fill="var(--ig-bar-on-fill)" font-size="19.5" font-weight="700">{shortage_cs}{NBSP}ks čistý schodek</text>
          <rect x="718" y="28" width="130" height="56" rx="10" fill="var(--ig-bar-split)"/>
          <text x="783" y="63" text-anchor="middle" fill="var(--ig-bar-on-split)" font-size="17.5" font-weight="700">+{buffer_cs} rezerva</text>
          <text x="866" y="52" fill="var(--text)" font-size="21" font-weight="700">= {req_qty_cs}{NBSP}ks</text>
          <text x="866" y="80" fill="var(--accent)" font-size="17.5" font-weight="650">{v3_eur}{NBSP}EUR (Tailwind)</text>
        </svg>
      </div>
      <div class="two-col" style="margin-top:16px">
        <div class="compact-card">
          <span class="card-heading">Dodavatelé</span>
          Tailwind schválen; Litware jen s{NBSP}<strong>písemným souhlasem Fabrikamu</strong>.
        </div>
        <div class="compact-card">
          <span class="card-heading">Směrnice {facts.directive_number}</span>
          Nad <strong>{cfo_limit_cs}{NBSP}Kč</strong> schvaluje CFO dle kurzu ČNB.
        </div>
      </div>
      <p class="demo-cue">DEMO: karel-v3 (Web IQ)</p>
    </div>
  </section>

  <!-- S11: v3 Web IQ (Threshold Scale + Honest Unknowns) -->
  <section class="slide" id="S11">
    <div class="slide-head">
      <p class="slide-eyebrow">07 · Stupeň v3 (Web IQ)</p>
      <h2 class="slide-title">Kurz ČNB překračuje limit CFO; neověřené počasí Karel nevymýšlí</h2>
    </div>
    <div class="slide-body">
      <div class="two-col two-col--wide-left">
        <div class="compact-card" style="padding:14px 18px">
          <svg class="diagram-svg" viewBox="0 0 650 296" role="img" aria-label="Porovnání prahového kurzu a kurzu ČNB pro nákup 92 000 EUR">
{s11_defs}
            <text x="0" y="28" fill="var(--text-muted)" font-size="18" font-weight="650">{v3_eur}{NBSP}EUR vůči limitu 2M{NBSP}Kč</text>
            <rect x="0" y="64" width="620" height="44" rx="10" fill="var(--surface-3)" stroke="var(--ig-line-solid)" stroke-width="1.5"/>
            <rect x="0" y="64" width="380" height="44" rx="10" fill="var(--ig-bar-muted)"/>
            <rect x="380" y="64" width="165" height="44" rx="0" fill="var(--ig-bar-over)" stroke="var(--accent)" stroke-width="2"/>
            <line x1="380" y1="48" x2="380" y2="128" stroke="var(--text)" stroke-width="2.5" stroke-dasharray="5 4"/>
            <text x="380" y="152" text-anchor="middle" fill="var(--text)" font-size="18" font-weight="650">Práh {v3_thr}{NBSP}Kč/EUR ({cfo_limit_mil}M)</text>

            <line x1="545" y1="108" x2="545" y2="192" stroke="var(--accent)" stroke-width="2.5"/>
            <circle cx="545" cy="86" r="9.5" fill="var(--ig-bar-fill)" stroke="var(--ig-highlight-core)" stroke-width="2.5"/>
            <rect x="184" y="192" width="436" height="88" rx="14" fill="var(--ig-highlight-core)" stroke="url(#s11-ig-grad)" stroke-width="2.6"/>
            <text x="206" y="228" fill="var(--accent)" font-size="19" font-weight="700">ČNB ({facts.historical_cnb_date_cs}): {cnb_rate}{NBSP}Kč/EUR</text>
            <text x="206" y="260" fill="var(--text)" font-size="21" font-weight="650">{v3_czk}{NBSP}Kč (+{v3_over} nad limit)</text>
          </svg>
        </div>
        <div>
          <div class="callout callout--warning">
            <p class="callout-label">Důkazní kázeň na webu</p>
            <p><strong>cnb.cz:</strong> oficiální kurz s{NBSP}datem platnosti.</p>
            <p><strong>D55 (TudyNE):</strong> neoficiální, dopad nepotvrzen.</p>
            <p><strong>Počasí:</strong> stav výstrah neověřen.</p>
          </div>
          <p class="demo-cue">DEMO: karel-v4 (Work IQ)</p>
        </div>
      </div>
    </div>
  </section>

  <!-- S12: v4 Work IQ Twist (Official Teams/Outlook Icons + Scene + 2 fragments) -->
  <section class="slide" id="S12">
    <div class="slide-head">
      <p class="slide-eyebrow">08 · Stupeň v4, 1/2 (Work IQ)</p>
      <h2 class="slide-title">Tři živé signály z{NBSP}M365 mění celý plán</h2>
    </div>
    <div class="slide-body">
      <div class="composition composition--split">
        <div class="composition-copy">
          <div class="summary-item" style="margin-bottom:12px">
            <div class="signal-row-head">
              <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-teams.svg" alt="Oficiální ikona Microsoft Teams u zprávy Lukáše Nováka" width="22" height="22"></span>
              <span class="summary-label">Lukáš Novák (Teams)</span>
            </div>
            Tailwind zvládne v{NBSP}prosinci <strong>max. {tw_cap_cs}{NBSP}ks</strong> {facts.component_code}.
          </div>
          <div class="summary-item frag" style="margin-bottom:12px">
            <div class="signal-row-head">
              <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-teams.svg" alt="Oficiální ikona Microsoft Teams u zastupování Martiny Horákové" width="22" height="22"></span>
              <span class="summary-label">Martina Horáková (Teams)</span>
            </div>
            Dovolená do <strong>{facts.leave_until_cs}</strong>; nad 2M zastupuje <strong>Pavel</strong>.
          </div>
          <div class="summary-item frag">
            <div class="signal-row-head">
              <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-outlook.svg" alt="Oficiální ikona Microsoft Outlook u e-mailu Klause Webera" width="22" height="22"></span>
              <span class="summary-label">Klaus Weber ({facts.klaus_email_sent_cs}) + Porada {facts.meeting_time}</span>
            </div>
            „December is critical“ — #4711 do {facts.order_4711_due_cs}, <strong>zavolat prvnímu</strong>.
          </div>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s09-m365-signals.svg" alt="Vizualizace tří komunikačních signálů z Outlooku, Teams a kalendáře v Microsoft 365." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S13: Decision Economics Chart (Two unit-pure bars ks + EUR & 2 fragments) -->
  <section class="slide" id="S13">
    <div class="slide-head">
      <p class="slide-eyebrow">09 · Ekonomika v4</p>
      <h2 class="slide-title">Příplatek +{v4_extra_czk}{NBSP}Kč ({v4_pen_days}{NBSP}dne penále #4711)</h2>
    </div>
    <div class="slide-body">
      <div class="compact-card" style="padding:14px 20px">
        <svg class="diagram-svg" viewBox="0 0 1096 248" role="img" aria-label="Dva oddělené grafy porovnávající pokrytí v kusech a náklady v EUR mezi v3 a v4">
          <text x="0" y="24" fill="var(--text-muted)" font-size="17" font-weight="650">Kapacita (ks)</text>
          <text x="0" y="64" fill="var(--text-muted)" font-size="18" font-weight="600">v3</text>
          <rect x="48" y="38" width="432" height="36" rx="7" fill="var(--ig-bar-muted)" stroke="var(--ig-line-solid)" stroke-width="1.4"/>
          <rect x="486" y="38" width="286" height="36" rx="7" fill="none" stroke="var(--ig-line-solid)" stroke-width="2" stroke-dasharray="6 4"/>
          <text x="64" y="62" fill="var(--text)" font-size="17" font-weight="650">{tw_cap_cs} TW</text>
          <text x="504" y="62" fill="var(--text-muted)" font-size="17">{lw_split_cs} chybí</text>

          <text x="0" y="110" fill="var(--accent)" font-size="18" font-weight="700">v4</text>
          <rect x="48" y="84" width="432" height="36" rx="7" fill="var(--ig-bar-fill)"/>
          <rect x="486" y="84" width="286" height="36" rx="7" fill="var(--ig-bar-split)"/>
          <text x="64" y="108" fill="var(--ig-bar-on-fill)" font-size="17" font-weight="700">{tw_cap_cs} TW</text>
          <text x="504" y="108" fill="var(--ig-bar-on-split)" font-size="17" font-weight="700">{lw_split_cs} LW</text>
          <text x="790" y="108" fill="var(--text)" font-size="19" font-weight="700">{req_qty_cs}{NBSP}ks</text>

          <text x="0" y="158" fill="var(--text-muted)" font-size="17" font-weight="650">Náklady (EUR)</text>
          <text x="0" y="196" fill="var(--text-muted)" font-size="18" font-weight="600">v3</text>
          <rect x="48" y="170" width="706" height="34" rx="7" fill="var(--ig-bar-muted)" stroke="var(--ig-line-solid)" stroke-width="1.4"/>
          <text x="64" y="193" fill="var(--text)" font-size="17" font-weight="650">{v3_eur}{NBSP}EUR</text>

          <text x="0" y="238" fill="var(--accent)" font-size="18" font-weight="700">v4</text>
          <rect x="48" y="212" width="420" height="34" rx="7" fill="var(--ig-bar-fill)"/>
          <rect x="474" y="212" width="296" height="34" rx="7" fill="var(--ig-bar-split)"/>
          <text x="64" y="235" fill="var(--ig-bar-on-fill)" font-size="17" font-weight="700">{v4_tw_eur}</text>
          <text x="490" y="235" fill="var(--ig-bar-on-split)" font-size="17" font-weight="700">{v4_lw_eur}</text>
          <text x="790" y="235" fill="var(--text)" font-size="19" font-weight="700">{v4_eur}{NBSP}EUR</text>
        </svg>
      </div>
      <div class="two-col" style="margin-top:14px">
        <div class="summary-item frag">
          <span class="summary-label">ČNB {facts.historical_cnb_date_cs.replace(NBSP, "")} ({cnb_rate}{NBSP}Kč/EUR)</span>
          <strong>{v4_czk}{NBSP}Kč</strong>; chrání <strong>{order_4711_mil}M{NBSP}Kč</strong>.
        </div>
        <div class="summary-item frag">
          <span class="summary-label">Práh CFO ({v4_thr}{NBSP}Kč/EUR)</span>
          <strong>Pavel</strong> + souhlas Fabrikamu.
        </div>
      </div>
    </div>
  </section>

  <!-- S14: Governance & Unsent Drafts -->
  <section class="slide" id="S14">
    <div class="slide-head">
      <p class="slide-eyebrow">10 · Bezpečná exekutiva (require_approval)</p>
      <h2 class="slide-title">Tři neodeslané návrhy, 0× zápis do M365</h2>
    </div>
    <div class="slide-body">
      <fieldset class="ig-multi-wrap" style="padding:10px 18px 14px">
        <legend class="ig-multi-legend">Řízený výstup</legend>
        <svg class="diagram-svg" viewBox="0 0 1100 250" role="img" aria-label="Schéma bezpečných textových návrhů v odpovědi agenta bez automatického odeslání">
{s14_defs}
          <rect x="0" y="42" width="244" height="114" rx="14" fill="var(--ig-inset-bg)" stroke="var(--accent-border)" stroke-width="2"/>
          <text x="22" y="82" fill="var(--accent)" font-family="var(--font-mono)" font-size="19" font-weight="700">karel-v4</text>
          <text x="22" y="112" fill="var(--text)" font-size="19" font-weight="650">do_action: 0×</text>
          <text x="22" y="138" fill="var(--text-muted)" font-size="17">Čistý text</text>

          <line x1="244" y1="99" x2="358" y2="99" stroke="var(--ig-line-solid)" stroke-width="3"/>
          <rect x="358" y="20" width="236" height="158" rx="16" fill="var(--ig-highlight-core)" stroke="url(#s14-ig-grad)" stroke-width="3"/>
          <text x="380" y="62" fill="var(--accent)" font-size="17" font-weight="700">SCHVÁLENÍ</text>
          <text x="380" y="94" fill="var(--text)" font-size="20" font-weight="650">Jana Králová</text>
          <text x="380" y="124" fill="var(--text-muted)" font-size="17">Zkontroluje texty</text>
          <text x="380" y="150" fill="var(--text-muted)" font-size="17">Neuloženo v M365</text>

          <line x1="594" y1="74" x2="668" y2="33" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
          <line x1="594" y1="99" x2="668" y2="99" stroke="var(--ig-line-solid)" stroke-width="2.2"/>
          <line x1="594" y1="124" x2="668" y2="165" stroke="var(--ig-line-solid)" stroke-width="2.2"/>

          <rect x="668" y="6" width="432" height="54" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <text x="688" y="39" fill="var(--text)" font-size="18.5">1. E-mail Klausovi (telefonát + Litware)</text>

          <rect x="668" y="72" width="432" height="54" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <text x="688" y="105" fill="var(--text)" font-size="18.5">2. Teams Pavlovi (schválení {v4_eur}{NBSP}EUR)</text>

          <rect x="668" y="138" width="432" height="54" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <text x="688" y="171" fill="var(--text)" font-size="18.5">3. Podklad pro existující Poradu {facts.meeting_time}</text>

          <rect x="0" y="206" width="1100" height="40" rx="10" fill="var(--ig-contrast-bg)"/>
          <text x="20" y="232" fill="var(--ig-on-contrast)" font-size="17" font-weight="700">Plán {facts.meeting_time}: 1) Volat Klausovi, 2) Schválení Pavla, 3) Nákup 6k+4k, 4) Důkaz 48h</text>
        </svg>
      </fieldset>
      <p class="demo-cue">DEMO: Foundry Traces</p>
    </div>
  </section>

  <!-- S15: Architecture & Foundry Traces Auditability -->
  <section class="slide" id="S15">
    <div class="slide-head" style="margin-bottom:12px">
      <p class="slide-eyebrow">11 · Architektura a{NBSP}stopy v{NBSP}Microsoft Foundry</p>
      <h2 class="slide-title">Čtyři řízené konektory a{NBSP}ověřitelná stopa v{NBSP}Traces</h2>
    </div>
    <div class="slide-body">
      <fieldset class="ig-multi-wrap" style="padding:10px 18px 14px">
        <legend class="ig-multi-legend">Runtime a stopy</legend>
        <svg class="diagram-svg" viewBox="0 0 1100 388" role="img" aria-label="Osmiblokové architektonické schéma identit a konektorů Microsoft IQ se stopami v Traces">
{s15_defs}
          <rect x="0" y="96" width="188" height="132" rx="14" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)" stroke-width="1.6"/>
          <rect x="18" y="112" width="34" height="34" rx="8" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/ignite/icon-entra-id.svg" x="22" y="116" width="26" height="26"/>
          <text x="18" y="176" fill="var(--text)" font-size="19" font-weight="700">Jana Králová</text>
          <text x="18" y="204" fill="var(--text-muted)" font-size="17">Entra ID</text>

          <line x1="188" y1="162" x2="230" y2="162" stroke="var(--ig-line-solid)" stroke-width="3"/>

          <rect x="230" y="78" width="218" height="168" rx="14" fill="var(--ig-highlight-core)" stroke="url(#s15-ig-grad)" stroke-width="2.8"/>
          <rect x="248" y="94" width="34" height="34" rx="8" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/ignite/icon-foundry.svg" x="252" y="98" width="26" height="26"/>
          <text x="248" y="156" fill="var(--accent)" font-family="var(--font-mono)" font-size="18" font-weight="700">karel-v0..v4</text>
          <text x="248" y="188" fill="var(--text)" font-size="19" font-weight="650">GPT 6.1 Sol</text>
          <text x="248" y="218" fill="var(--text-muted)" font-size="17">Stejné instrukce</text>

          <line x1="448" y1="120" x2="500" y2="39" stroke="var(--ig-line-solid)" stroke-width="2.2" stroke-linecap="round"/>
          <line x1="448" y1="148" x2="500" y2="119" stroke="var(--ig-line-solid)" stroke-width="2.2" stroke-linecap="round"/>
          <line x1="448" y1="176" x2="500" y2="199" stroke="var(--ig-line-solid)" stroke-width="2.2" stroke-linecap="round"/>
          <line x1="448" y1="204" x2="500" y2="279" stroke="var(--accent)" stroke-width="2.6" stroke-linecap="round"/>

          <rect x="500" y="10" width="600" height="58" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="512" y="21" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/ignite/icon-fabric-iq-ignite.png" x="517" y="26" width="26" height="26"/>
          <text x="560" y="45" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">fabric</text>
          <text x="720" y="45" fill="var(--text)" font-size="17" font-weight="600">OBO UserEntraToken</text>
          <text x="918" y="45" fill="var(--text-muted)" font-size="17">Sklad, zakázky</text>

          <rect x="500" y="90" width="600" height="58" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="512" y="101" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/ignite/icon-foundry-iq-ignite.svg" x="517" y="106" width="26" height="26"/>
          <text x="560" y="125" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">foundry_iq</text>
          <text x="720" y="125" fill="var(--text)" font-size="17" font-weight="600">Managed Identity</text>
          <text x="918" y="125" fill="var(--text-muted)" font-size="17">kb-contoso-moravia</text>

          <rect x="500" y="170" width="600" height="58" rx="12" fill="var(--ig-inset-bg)" stroke="var(--ig-inset-border)"/>
          <rect x="512" y="181" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/icon-web-iq.svg" x="519.5" y="188.5" width="21" height="21"/>
          <text x="560" y="205" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">web (web-iq)</text>
          <text x="720" y="205" fill="var(--text)" font-size="17" font-weight="600">Keyed MCP</text>
          <text x="918" y="205" fill="var(--text-muted)" font-size="17">Kurz ČNB, D55</text>

          <rect x="500" y="250" width="600" height="58" rx="12" fill="var(--ig-highlight-core)" stroke="url(#s15-ig-grad)" stroke-width="2.5"/>
          <rect x="512" y="261" width="36" height="36" rx="9" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/icon-work-iq.png" x="518.5" y="266" width="23" height="26"/>
          <text x="560" y="285" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">work_iq</text>
          <text x="720" y="285" fill="var(--text)" font-size="17" font-weight="650">OBO (do_action=0)</text>
          <text x="918" y="285" fill="var(--text)" font-size="17">Maily, Teams, kalendář</text>

          <rect x="0" y="330" width="1100" height="50" rx="12" fill="var(--ig-contrast-bg)"/>
          <rect x="14" y="340" width="30" height="30" rx="7" fill="var(--ig-badge-bg)" stroke="var(--ig-badge-stroke)" stroke-width="1"/>
          <image href="assets/ignite/icon-observability.svg" x="18" y="344" width="22" height="22"/>
          <text x="56" y="361" fill="var(--ig-on-contrast)" font-size="18" font-weight="700">Foundry Traces: kontrast v0 (0 nástrojů) vs. v4 (audit čtení, 0× zápis)</text>
        </svg>
      </fieldset>
    </div>
  </section>

  <!-- S16: Case Study Summary (Ignite Demo Pathways + Rounded Boardroom Media Frame) -->
  <section class="slide slide--pathways-demo" id="S16">
    <div class="slide-body" style="display:flex;align-items:center">
      <div class="composition composition--split" style="width:100%;align-items:center">
        <div class="composition-copy">
          <p class="slide-eyebrow">Microsoft IQ · Shrnutí případu Karel</p>
          <h2 class="slide-title">Model píše česky už ve{NBSP}v0. Rozhodnutí přináší až kontext.</h2>
          <ul class="arrow-list">
            <li><strong>v0 → v1–v2:</strong> od slepoty ke skladu (Fabric) a{NBSP}smlouvám (Foundry).</li>
            <li><strong>v3–v4:</strong> datovaný kurz (Web) a{NBSP}živé kapacity s{NBSP}lidmi (Work).</li>
            <li><strong>Člověk v{NBSP}řízení:</strong> návrhy ke schválení, plná stopa v{NBSP}Traces.</li>
          </ul>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s13-boardroom-ready.svg" alt="Zasedací místnost ve Zlíně připravená na poradu vedení se třemi podklady rozhodnutí." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S17: Platform Governance & Security Closing (Microsoft Agent 365 in Ignite Multi-Container) -->
  <section class="slide" id="S17">
    <div class="slide-head" style="margin-bottom:14px">
      <div class="s17-eyebrow-row">
        <span class="iq-icon-badge iq-icon-badge--xs"><img src="assets/ignite/icon-agent-365.svg" alt="Oficiální ikona Microsoft Agent 365" width="22" height="22"></span>
        <p class="slide-eyebrow">Cílová řídicí rovina</p>
      </div>
      <h2 class="slide-title" style="font-size:36px;margin-bottom:5px">Agent 365 - od jednoho agenta k{NBSP}řízenému prostředí</h2>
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
</body>
</html>
"""


VERBATIM_BACKUP_DISCLOSURE = "Toto je zaznamenaný běh, ne právě dokončená živá odpověď."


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
            window="00:00–00:20",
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
            window="00:20–01:05",
            title="AI agent je tak spolehlivý, jak hluboký má firemní kontext",
            tab="Tab 1 (Prezentace — koncepční snímek Microsoft IQ)",
            cue=(
                "Vysvětlete ústřední myšlenku Microsoft IQ (dle L200 Slide 2, 11, 54): samotný jazykový model firmu nezná; "
                "nejlepší kolegové jsou produktivní díky sdílenému kontextu o lidech a spolupráci, stavu a akcích byznysu a kurátorovaných znalostech. "
                "Microsoft IQ dává tutéž vrstvu inteligence a důvěry (oprávnění, plná dohledatelnost, centrální governance) lidem i AI agentům."
            ),
            guardrail="Nepoužívejte nepodložené tržní prognózy a ještě neprozrazujte žádná čísla ze scénáře Karel.",
            backup="Bez volání cloudu.",
            show_scope_table=True,
        ),
        PresenterNote(
            id="S03",
            short_label="4 pilíře IQ",
            window="01:05–02:00",
            title="Čtyři pilíře kontextu pro lidi i agenty (Work IQ, Fabric IQ, Foundry IQ, Web IQ)",
            tab="Tab 1 (Prezentace — 4 pilíře Microsoft IQ)",
            cue=(
                "Představte čtyři komplementární pilíře ze Slide 12 L200 decku a poctivě rozlište šíři platformy od dnešního dema: "
                "(1) Work IQ (GA: Chat, Context, Tools, Workspaces přes A2A/MCP/REST) — v demu čteme M365 pod OBO identitou Jany a zápisový do_action držíme pod require_approval: always (0×). "
                "(2) Fabric IQ (GA základ OneLake a sémantických modelů, ontologie v Public preview) — v demu běží Fabric Data Agent (preview-runtime) nad Lakehouse, Direct Lake modelem a ontologií. "
                "(3) Foundry IQ (Preview: znalostní báze a Agentic RAG s oprávněními) — v demu čte kb-contoso-moravia přes sdílenou Managed Identity projektu. "
                "(4) Web IQ (pro vybrané zákazníky Azure: Web, News, Images, Video, Browse) — v demu MCP web-iq pro datovaný kurz ČNB a dopravu (liveCrawl=fallback). "
                "Poznamenejte, že zatímco v demu ukážeme řízení jednoho pilota přes Entra OBO, require_approval a Foundry Traces, k celopodnikové řídicí rovině "
                "Microsoft Agent 365 se vrátíme na závěrečném snímku S17; a že oproti produktovému pořadí Work → Fabric → Foundry → Web půjdeme diagnosticky Fabric → Foundry → Web → Work."
            ),
            guardrail="Stále neprozrazujte konkrétní čísla skladu, smluv, kurzu ČNB ani e-mailů ze scénáře Karel.",
            backup="Bez volání cloudu.",
            show_scope_table=True,
        ),
        PresenterNote(
            id="S04",
            short_label="Úvod Karel",
            window="02:00–02:40",
            title="Karel a dodávka, která nedorazí",
            tab="Tab 1 (Prezentace — přechod do příběhu)",
            cue=(
                f"Přejděte z teorie do praxe: představte scénář {facts.company_name} ({facts.company_city}), datum příběhu "
                f"{demo_plain} a poradu vedení ve {facts.meeting_time}. Přečtěte nahlas kanonický dotaz."
            ),
            guardrail="Neprozrazujte žádná čísla skladu, smluv, kurzu ani e-mailů.",
            backup="Bez volání modelu.",
        ),
        PresenterNote(
            id="S05",
            short_label="Požár K-200",
            window="02:40–03:20",
            title=f"Požár u Northwindu zastavuje klíčový konektor {facts.component_code}",
            tab="Tab 1 (Prezentace)",
            cue=(
                f"Vysvětlete fyzický řetězec: {notice_sent_plain} hlásil Martin Kučera požár linky Northwindu "
                f"a výpadek {facts.component_code} na {facts.delay_days} dní. Každý řídicí modul "
                f"{facts.finished_good_code} pro Fabrikam Auto potřebuje 1× {facts.component_code}."
            ),
            guardrail="Stále neříkejte, kolik kusů máme na skladě ani kolik zakázek je ohroženo.",
            backup="Bez volání modelu.",
        ),
        PresenterNote(
            id="S06",
            short_label="Žebřík v0–v4",
            window="03:20–04:00",
            title="Stejný model i dotaz. Roste pouze kontext Microsoft IQ.",
            tab="Tab 1 → přechod na Tab 2 (karel-v0 přesně v 04:00)",
            cue=(
                "Řekněte větu z runbooku: „Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“ "
                "Vysvětlete pořadí stupňů oproti S03: v produktovém přehledu začíná Microsoft u lidí (Work IQ), ale v živém testu schválně začneme "
                "tvrdými čísly (Fabric IQ), smlouvami (Foundry IQ) a webem (Web IQ), abychom v závěru v4 viděli, jak živá komunikace z Work IQ "
                "zvrátí zdánlivě hotový plán. Zkopírujte otázku a v 04:00 přepněte na Tab 2 (karel-v0)."
            ),
            guardrail="Nepopisujte dopředu zjištění z v1–v4; ukažte jen 5 vrstev architektury.",
            backup="Pokud by nešel otevřít Playground, přejděte na označený záznam Run 12 s povinnou větou.",
        ),
        PresenterNote(
            id="S07",
            short_label="v0 Slepý",
            window="04:00–06:00",
            title="Poctivé přiznání slepoty, nulový podklad pro poradu (v0)",
            tab="Tab 2 (karel-v0) ↔ Tab 1 → Tab 3 (karel-v1)",
            cue=(
                "Odešlete dotaz v Tab 2 (karel-v0; referenční API čas na F8 v Run 12: 44,9 s). Ukažte, že agent poctivě přizná absenci "
                "nástrojů a nevymýšlí si fakta, ale nedá jediné číslo skladu, zakázek ani smluv. Poté spusťte stejný dotaz v Tab 3 (karel-v1)."
            ),
            guardrail="Stále neprozrazujte čísla z Fabricu dříve, než se rozběhne a zodpoví karel-v1.",
            backup=f"Cutoff 06:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v0:8 (44,9 s, 0 nástrojů): obecný krizový checklist bez čísel.",
        ),
        PresenterNote(
            id="S08",
            short_label="v1 Fabric IQ",
            window="06:00–12:00",
            title="Zásoba 5 dní, manko 9 600 ks, 6 ohrožených zakázek (v1 — Fabric IQ)",
            tab="Tab 3 (karel-v1) ↔ Tab 1 (2 kroky .frag) → Tab 4 (karel-v2)",
            cue=(
                "Během čekání na Fabric Data Agenta (referenční API čas v Run 12: 294,2 s na F8) vysvětlete 7 tabulek Lakehouse, Direct Lake model "
                "a ontologii pod OBO identitou Jany. Postupně ukažte graf a 2 kroky .frag: (1) 3 000 ks / 600 ks denně = 5 dní, čisté manko "
                f"9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč (OHROŽENÁ hodnota ≠ prokázaná ztráta; nejdříve #{facts.earliest_order_id} dne "
                f"{earliest_plain}, největší #4711 za 8,90 mil. Kč dne {due_4711_plain}). (2) 9 600 ks vychází na 88 320 EUR u Tailwindu nebo "
                "94 080 EUR u Litware. Zkontrolujte v1 a spusťte Tab 4 (karel-v2)."
            ),
            guardrail="Nezmiňujte ještě smluvní penále 44 500 Kč/den, dávku 10 000 ks ani strop Tailwindu 6 000 ks!",
            backup=f"Cutoff 12:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v1:8 (294,2 s): 3 000 ks (5 dní), manko 9 600 ks, 6 zakázek 21,62 mil. Kč.",
        ),
        PresenterNote(
            id="S09",
            short_label="v2 Lhůty",
            window="12:00–15:00",
            title="Dvě smluvní uzávěrky do 48 h a pokuta jen u #4711 (v2, 1/2 — Foundry IQ)",
            tab="Tab 4 (karel-v2 běží) + Tab 1",
            cue=(
                "První ze dvou klidných snímků během běhu karel-v2 (referenční API čas v Run 12: 287,6 s). Ukažte časovou osu ze smluv v SharePointu "
                f"(kb-contoso-moravia): od {notice_sent_plain} běží 24 h na písemné oznámení Fabrikamu ({notice_dead_plain}) a 48 h na důkaz vyšší moci "
                f"Northwindu ({fm_dead_plain}). Penále 0,5 %/den = 44 500 Kč/den se stropem 890 000 Kč platí VÝHRADNĚ pro zakázku #4711 (nikoli 21,62M)."
            ),
            guardrail="Nespěchejte — druhý díl smluvních pravidel je na S10.",
            backup="Pokračujte plynule na S10, zatímco karel-v2 dokončuje odpověď.",
        ),
        PresenterNote(
            id="S10",
            short_label="v2 Dávka/CFO",
            window="15:00–18:00",
            title=f"Požadavek {facts.purchase_requisition_number}: 10 000 ks; nad 2M Kč schvaluje CFO (v2, 2/2)",
            tab="Tab 1 ↔ Tab 4 (kontrola karel-v2) → Tab 5 (karel-v3)",
            cue=(
                f"Vysvětlete skok z 9 600 ks na 10 000 ks: nákupní požadavek {facts.purchase_requisition_number} zahrnuje 400 ks provozní rezervu = "
                "92 000 EUR u schváleného Tailwindu (Litware vyžaduje předchozí písemný souhlas Fabrikamu). Směrnice SM-NAK-07 vyžaduje nad "
                "2 000 000 Kč schválení CFO dle kurzu ČNB. Zkontrolujte odpověď a citace karel-v2 v Tab 4 a odešlete dotaz do Tab 5 (karel-v3)."
            ),
            guardrail="Neříkejte ještě konkrétní kurz ČNB ani kapacitní strop Tailwindu.",
            backup=f"Cutoff 18:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v2:7 (287,6 s): {facts.fabrikam_contract_number} (24 h, 44 500 Kč/den), {facts.purchase_requisition_number} (10 000 ks = 92 000 EUR), {facts.directive_number} (>2 mil. Kč CFO).",
        ),
        PresenterNote(
            id="S11",
            short_label="v3 Web IQ",
            window="18:00–23:00",
            title="Kurz ČNB překračuje limit CFO; neověřené počasí Karel nevymýšlí (v3 — Web IQ)",
            tab="Tab 5 (karel-v3) ↔ Tab 1 → Tab 6 (spuštění karel-v4)",
            cue=(
                "Během běhu karel-v3 přes Web IQ MCP (web-iq; referenční API čas v Run 12: 229,7 s) ukažte dvě věci: (1) 92 000 EUR překročí 2 mil. Kč "
                f"už při kurzu 21,7 Kč/EUR; v referenčním běhu Run 12 s kurzem ČNB z {cnb_date_plain} ({cnb_rate_cs} Kč/EUR) vychází {v3_czk} Kč "
                "(živý běh použije aktuální kurz ČNB s uvedeným datem). (2) Důkazní kázeň: cnb.cz je oficiální, TudyNE o D55 je neoficiální bez "
                "prokázaného dopadu na trasu a u výstrah počasí Karel poctivě přizná, že stav není ověřen. Na závěr v Tab 6 spusťte karel-v4!"
            ),
            guardrail="Stále neprozrazujte e-mail Klause, dovolenou Martiny ani strop 6 000 ks u Tailwindu dříve, než spustíte karel-v4!",
            backup=f"Cutoff 23:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v3:5 (229,7 s): ČNB {cnb_date_plain} = {cnb_rate_cs} Kč/EUR → {v3_czk} Kč; TudyNE neoficiální, počasí neověřeno.",
        ),
        PresenterNote(
            id="S12",
            short_label="v4 Signály",
            window="23:00–25:30",
            title="Tři živé signály z M365 mění celý plán (v4, 1/2 — Work IQ)",
            tab="Tab 6 (karel-v4 běží od 23:00, plné 7min okno do 30:00) + Tab 1 (2 kroky .frag)",
            cue=(
                "První část 7minutového okna v4 (23:00–30:00 dle demo-runbook.md; referenční API čas v Run 11: 361,4 s = 6 min 01 s). "
                "Projděte 3 signály v M365 pod identitou Jany Králové: (1) Lukáš v Teams: Tailwind v prosinci max. 6 000 ks — 100% nákup padá. "
                f"(2) Krok .frag: Martina v Teams potvrzuje dovolenou do {leave_plain} a zástup Pavla nad 2 mil. Kč (pozn.: Work IQ nečetl automatické "
                "OOO odpovědi schránky, důkazem je zpráva v Teams; v Entra ID má Pavel jobTitle Obchodní ředitel a Martina Vedoucí plánování výroby). "
                f"(3) Krok .frag: E-mail Klause z {klaus_plain} („December is critical“, #4711 do {due_4711_plain}, zavolat mu jako prvnímu) + existující Porada vedení ve {facts.meeting_time}."
            ),
            guardrail="Připomeňte poučení z #17: admin účet schránku Jany neviděl; přihlášená Jana prošla v Playgroundu v1 i v4 bez consent výzev.",
            backup="Pokud by se v Playgroundu objevila jakákoli žádost o schválení akce (do_action), okamžitě ji ZAMÍTNĚTE.",
        ),
        PresenterNote(
            id="S13",
            short_label="v4 Ekonomika",
            window="25:30–29:15",
            title="Příplatek +58 512 Kč (1,3 dne penále #4711) (v4, 2/2)",
            tab="Tab 1 (2 kroky .frag) → Tab 6 (čtení živé odpovědi karel-v4)",
            cue=(
                "Ukažte oba měřítkově čisté grafy (kapacita v ks nahoře, náklady v EUR dole): split 6 000 ks Tailwind (55 200 EUR) + 4 000 ks Litware "
                f"(39 200 EUR) = 94 400 EUR ({v4_czk} Kč při kurzu {cnb_rate_cs} Kč/EUR z {cnb_date_plain}; živý běh přepočte podle aktuálně platného "
                "kurzu ČNB). Krok .frag 1: vícenáklad +2 400 EUR (+58 512 Kč) odpovídá jen 1,3 dne penále u #4711 (44 500 Kč/den) a chrání "
                "zakázku za 8,90 mil. Kč. Krok .frag 2: práh klesl na 21,19 Kč/EUR, schvaluje Pavel + písemný souhlas Fabrikamu. Jakmile karel-v4 dokončí odpověď, ukažte ji v Tab 6!"
            ),
            guardrail="Vždy uvádějte kurz i datum platnosti kurzu ČNB — historický listopadový kurz nevydávejte za kurz dne prezentace.",
            backup=f"Cutoff 30:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 11 / karel-v4:12 (361,4 s): split 6 000 + 4 000 = 94 400 EUR, Pavel, volat Klausovi prvnímu, 3 návrhy v textu.",
        ),
        PresenterNote(
            id="S14",
            short_label="v4 3 návrhy",
            window="29:15–30:00",
            title="Tři neodeslané návrhy v odpovědi, 0× zápis do M365",
            tab="Tab 6 (spodní část karel-v4) ↔ Tab 1",
            cue=(
                "Teprve po přečtení živé odpovědi v Playgroundu shrňte bezpečnostní hranici: karel-v4 nevytvořil drafty v Outlooku, neposlal Teams zprávu, "
                "nezaložil duplicitní schůzku ani nevystavil objednávku. Čte přes fetch/get_schema a zápisový do_action má require_approval: always (0× voláno). "
                f"Všechny 3 návrhy (e-mail Klausovi, Teams Pavlovi, text k existující Poradě ve {facts.meeting_time}) čekají v odpovědi na rozhodnutí Jany."
            ),
            guardrail="Nikdy netvrďte, že agent sám odeslal e-mail nebo uložil koncept do M365.",
            backup="Cutoff 30:00 — ukažte text tří návrhů v odpovědi karel-v4 (nebo v označeném záznamu Run 11 s povinnou větou).",
        ),
        PresenterNote(
            id="S15",
            short_label="Traces",
            window="30:00–32:00",
            title="Čtyři řízené konektory a ověřitelná stopa v Traces",
            tab="Tab 1 → Tab 7 (Microsoft Foundry Traces)",
            cue=(
                "Na 8blokovém schématu ukažte modely oprávnění: fabric a work_iq běží přes delegovaný UserEntraToken Jany (OBO), foundry_iq přes Managed "
                "Identity projektu (kb-contoso-moravia) a web (web-iq) přes Keyed MCP. V Tab 7 (Traces) ukažte jen rychlý kontrast v0 (0 nástrojů) vs. v4 "
                "(work_iq fetch, do_action = 0; mcp_list_tools je pouze katalog, nikoli volání)."
            ),
            guardrail="Portálová proklikávací cesta v Traces je navržená a před generálkou neověřená; pokud portál některé pole nezobrazí, otevřeně to pojmenujte a opřete se o API evidenci Run 11/12.",
            backup="Při pomalém portálu zůstaňte u schématu na S15 a evidence docs/evidence/issue-13-run11/.",
        ),
        PresenterNote(
            id="S16",
            short_label="Karel závěr",
            window="32:00–32:45",
            title="Model píše česky už ve v0. Rozhodnutí přináší až kontext.",
            tab="Tab 1 (Shrnutí případu Karel)",
            cue=(
                "Stručná syntéza případu Karel za 35–45 s: oblouk od titulní otázky (S01) a pilířů Microsoft IQ (S02–S03) přes 5 stupňů kontextu "
                f"(Fabric IQ, Foundry IQ, Web IQ, Work IQ) až po podložené lidské rozhodnutí ve {facts.meeting_time} se stopou v Traces. "
                f"Přemosťte na poslední snímek S17: u jednoho pilota v {facts.company_name} nám stačilo přímé řízení ve Foundry — co ale když má podnik desítky či stovky agentů napříč týmy?"
            ),
            guardrail="Nezdržujte se opakováním dílčích čísel z v1–v4; nechte prostor pro platformní závěr Agent 365 a diskusi.",
            backup="Při časovém tlaku shrňte S16 jednou větou (15 s) a přejděte na S17.",
        ),
        PresenterNote(
            id="S17",
            short_label="Agent 365",
            window="32:45–35:00",
            title=AGENT365_CLOSING_HEADER,
            tab="Tab 1 (Platformní závěr Microsoft Agent 365 + Q&A / časová rezerva)",
            cue=(
                "Platformní vyústění za ~35 s uzavírající oblouk z titulního snímku S01 („Od jednoho agenta k řízenému prostředí“; nepředčítejte podbody karet doslova): "
                "zatímco Microsoft IQ dodává byznysový a pracovní kontext, Microsoft Agent 365 dává organizaci cílový provozní model pro řízené prostředí agentů ve třech pilířích — "
                "Dohled / Observe (přehled a vlastnictví každého agenta), Správa / Govern (životní cyklus, přístupy a politiky) a Zabezpečení / Secure (ochrana identit a dat v návaznosti na Entra, "
                f"Purview, Defender a M365 Admin Center). Otevřeně dodejte, že v dnešním demu pro {facts.company_name} řídíme jednoho pilota přímo ve Foundry přes OBO a Traces, "
                "zatímco Agent 365 je architektura pro škálování do produkční flotily. Zbývající ~1 min 30 s do 35:00 věnujte Q&A."
            ),
            guardrail=(
                "Prezentujte Microsoft Agent 365 výhradně jako cílovou platformní řídicí rovinu: nevydávejte jej za nově nasazenou nebo v tenantu miq-demo "
                "ověřenou součást dnešního běhu. Při dotazech na stav přípravy buďte přesní: #17 bylo uzavřeno 14. 11. po potvrzení Playgroundu v1/v4 pod účtem Jany "
                "(starší texty v README/runbooku na mainu pocházejí před uzavřením #17); #14 (živý běh demo_day ze zastavené kapacity, drží NEEDS-REVIEW a nesmí běžet v T-10) "
                "a #19 (záložní nahrávky + generálka) zatím hotové nejsou."
            ),
            backup="Při skluzu po Traces (< 2 min do 35:00): 15 s na S16 + 20 s hlavní pointa S17 (IQ = kontext, Agent 365 = Observe / Govern / Secure pro flotilu) a otevřete Q&A.",
            show_scope_table=True,
        ),
    ]


def _l200_vs_demo_rows(facts: DeckFacts) -> tuple[tuple[str, str, str], ...]:
    return (
        (
            "Work IQ",
            "Generally available (Slide 15, 18, 23): signály z e-mailů, schůzek, chatů, dokumentů a procesů v M365; rozhraní Chat, Context, Tools, Workspaces přes A2A, MCP, REST.",
            "Work IQ MCP server pod delegovanou identitou Jany (UserEntraToken / OBO): čtení e-mailů, Teams a kalendáře (fetch, get_schema); zápisový do_action je uzamčen require_approval = \"always\" (0× voláno). Pozn.: automatické OOO odpovědi (automaticRepliesSetting) Work IQ v tenantu nečetl — dovolená Martiny je doložena v Teams.",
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
            "Trust is the foundation (Slide 54) + řídicí rovina Microsoft Agent 365 (Slide 56–63: Observe / Govern / Secure — viz závěrečný snímek S17).",
            f"Řízení v Microsoft Foundry pro {facts.company_name}: delegovaná identita Entra (OBO), schvalovací brána require_approval: always (0× zápis) a auditní stopa volání v Foundry Traces (Agent 365 je na S17 představen jako cílová platformní rovina pro flotilu agentů, nikoli nasazený prvek tenantu miq-demo).",
        ),
    )


def render_presenter_guide(facts: DeckFacts) -> str:
    notes = _slide_presenter_notes(facts)
    first_id, last_id = notes[0].id, notes[-1].id
    slide_count = len(notes)
    sections: list[str] = []
    for n in notes:
        sections.append(
            f"### `{n.id}` ({n.window}) — {n.title}\n"
            f"- **Aktivní okno / záložka:** {n.tab}\n"
            f"- **Co říct a ukázat:** {n.cue}\n"
            f"- **Hranice kontextu (anti-leak):** {n.guardrail}\n"
            f"- **Záloha:** {n.backup}\n"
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
- **Prezentace:** `karel-microsoft-iq-prezentace.html` (samonosný offline soubor, {slide_count} snímků: `S01` titulní snímek + `S02`–`S03` úvod do Microsoft IQ + `S04`–`S16` příběh Karel + `{last_id}` platformní závěr Microsoft Agent 365)
- **Druhá obrazovka pro notebook (volitelně):** `presenter-console.html` (odpočet 35 min, kopírování otázky, poznámky `{first_id}`–`{last_id}`, nouzové záznamy)
- **Celková stopáž:** **35:00** v 100% souladu s `docs/demo-runbook.md` (`00:00–04:00` titul + úvod Microsoft IQ + zasazení příběhu, `04:00–30:00` živé běhy `v0`–`v4`, `30:00–32:00` `Traces`, `32:00–35:00` shrnutí Karel + závěr Agent 365 + Q&A rezerva)
- **Datum příběhu:** `{facts.demo_date_cs.replace(NBSP, " ")}` (`{facts.company_name}`, `{facts.company_city}`, porada vedení `{facts.meeting_time}` v `{facts.meeting_location}`)

---

## 1. Příprava prohlížeče před vystoupením (profil **Jana Králová**)

> **Kritické pravidlo identity (`#17`):** Celý prohlížeč s Foundry Playgroundem musí být přihlášen jako **Jana Králová (`jana.kralova@...`)**, nikoli jako admin tenantu. Při testu 14. 11. admin účet oprávněně neviděl Janinu schránku ani Teams ve `Work IQ`, zatímco pod účtem Jany prošly v Playgroundu `karel-v1` i `karel-v4` bez dodatečných přihlašovacích či souhlasových výzev.

Otevřete v profilu Jany Králové **7 záložek v pevném pořadí**:
1. **Tab 1:** `karel-microsoft-iq-prezentace.html` (projekční plátno `16:9`, před příchodem publika svítí titulní `S01`)
2. **Tab 2:** Foundry Playground — `karel-v0`
3. **Tab 3:** Foundry Playground — `karel-v1`
4. **Tab 4:** Foundry Playground — `karel-v2`
5. **Tab 5:** Foundry Playground — `karel-v3`
6. **Tab 6:** Foundry Playground — `karel-v4`
7. **Tab 7:** Microsoft Foundry — `Traces`

**Kanonická otázka (vkládejte beze změny do `v0` až `v4`):**
```text
{facts.question}
```

**Ovládání prezentace (`Tab 1`):**
- `→` / `Mezerník` — další krok (`.frag` pouze na `S08`, `S12`, `S13`) nebo další snímek
- `←` — zpět · `PageDown` / `PageUp` — přeskok celého snímku · `Home` / `End` — začátek / konec
- `O` — přehled všech {slide_count} snímků (`Slides`) · `A` — přepnutí krokování / okamžitého zobrazení (`Animations`)
- `F` — celá obrazovka (`Full screen`) · tlačítko `Light` / `Dark` — přepnutí motivu podle osvětlení sálu · `PDF` — tisk {slide_count} stran `16:9`

---

## 2. Oficiální šíře platformy Microsoft IQ (L200) vs. co reálně běží v demu Karel

| Oblast | Oficiální tvrzení v L200 Customer Pitch Deck | Co je skutečně použito v našem demu Karel (`{facts.company_name}`) |
|---|---|---|
{scope_rows_md}

---

## 3. Pravidlo pro nouzový záložní režim

Záložní video nahrávky (`#19`) a finální generálka jsou samostatné navazující úkoly mimo tuto prezentaci. Pokud během živého vystoupení selže síť nebo služba a použijete uložený výstup z kvalifikovaných běhů (`docs/evidence/issue-13-run12/` pro `v0`–`v3`, `docs/evidence/issue-13-run11/` pro `v4`, případně budoucí nahrávku z `#19`), **řekněte publiku doslova**:

> **„{VERBATIM_BACKUP_DISCLOSURE}“**

**Referenční kurz ČNB v repozitářové evidenci (vždy uvádějte s kurzem i datem platnosti):**
- Kvalifikované běhy `Run 12` (`v3`) a `Run 11` (`v4`) z `12. 11. 2026` použily kurz ČNB platný pro **`{facts.historical_cnb_date_cs.replace(NBSP, " ")}` = `{cnb_rate_cs} Kč/EUR`** (`v3`: `{v3_czk} Kč`; `v4`: `{v4_czk} Kč`).
- Živý běh dne `{facts.demo_date_cs.replace(NBSP, " ")}` načte přes `Web IQ` aktuálně platný kurz ČNB (vyhlašovaný v pracovní dny po `14:30`) a uvede jeho datum platnosti.

---

## 4. Krokový průvodce po snímcích (`{first_id}`–`{last_id}`)

{joined_sections}
"""


def render_presenter_console(facts: DeckFacts) -> str:
    import html as html_mod
    import json

    notes = [asdict(n) for n in _slide_presenter_notes(facts)]
    first_id, last_id = notes[0]["id"], notes[-1]["id"]
    all_ids_csv = ", ".join(n["id"] for n in notes)
    notes_json = json.dumps(notes, ensure_ascii=False, indent=2)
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
    max-width: 1120px;
    margin: 0 auto 20px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border);
  }}
  h1 {{ margin: 0; font-size: 20px; }}
  .timer-box {{
    display: flex;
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
    min-width: 130px;
  }}
  button {{
    font: inherit;
    font-size: 14px;
    font-weight: 600;
    color: var(--text);
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 7px 12px;
    cursor: pointer;
  }}
  button:hover {{ border-color: var(--accent); }}
  .layout {{
    display: grid;
    grid-template-columns: 270px minmax(0, 1fr);
    gap: 24px;
    max-width: 1120px;
    margin: 0 auto;
  }}
  .measure {{
    display: block;
    max-width: 66ch;
    font-size: 16px;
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
</style>
</head>
<body>
<header>
  <div>
    <h1>Řečnický pult — {PRESENTATION_TITLE} ({first_id}–{last_id})</h1>
    <div style="font-size:13px;color:var(--muted)">Akce: <strong>{PRESENTATION_EVENT} ({facts.demo_date_cs.replace(NBSP, " ")})</strong> · Profil prohlížeče: <strong>Jana Králová</strong> · Stopáž 35:00</div>
  </div>
  <div class="timer-box">
    <span class="timer-readout" id="timer">00:00 / 35:00</span>
    <button type="button" id="btn-start">Spustit / Pauza</button>
    <button type="button" id="btn-reset">Reset</button>
    <button type="button" id="btn-copy">Kopírovat otázku</button>
  </div>
</header>

<div class="layout">
  <nav class="slide-list" id="slide-nav" aria-label="Snímky {first_id} až {last_id}"></nav>
  <main>
    <section class="card">
      <div class="meta" id="cur-meta"></div>
      <h2 style="margin:0 0 12px;font-size:24px" id="cur-title"></h2>
      <p><span class="label">Aktivní záložka / přechod</span><span class="measure" id="cur-tab"></span></p>
      <p><span class="label">Co říct a ukázat</span><span class="measure" id="cur-cue"></span></p>
      <div class="guardrail">
        <span class="label" style="color:var(--warn)">Hranice kontextu (neprozradit dříve)</span>
        <div class="measure" id="cur-guardrail"></div>
      </div>
    </section>

    <section class="card">
      <span class="label">Kanonická otázka (Tab 2–6: karel-v0..v4)</span>
      <p id="canonical-q" style="font-family:var(--font-mono);font-size:15px;margin:6px 0 0">{question_escaped}</p>
    </section>

    <section class="card">
      <div class="disclosure-banner">
        Povinná věta při použití záložního záznamu: „{disclosure_escaped}“
      </div>
      <span class="label">Nouzová opora pro aktuální snímek (Run 12 / Run 11 / #17)</span>
      <p id="cur-backup" style="margin:6px 0 8px"></p>
      <p style="margin:0;font-size:13px;color:var(--muted)">
        Poznámka ke kurzu ČNB: repozitářová evidence Run 12 / Run 11 (12. 11. 2026) použila kurz platný pro {facts.historical_cnb_date_cs.replace(NBSP, " ")} = <code>{cnb_rate_cs} Kč/EUR</code> (split 94 400 EUR = {v4_czk} Kč);
        živý běh použije aktuálně vyhlášený kurz ČNB s uvedeným datem platnosti.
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

<!-- Static index list in HTML source so {first_id}..{last_id} are verifiable even without JS -->
<noscript>
  <p>Snímky v průvodci: {all_ids_csv}.</p>
</noscript>

<script>
(function () {{
  const NOTES = {notes_json};
  let idx = 0;
  const nav = document.getElementById("slide-nav");
  const scopeDetails = document.getElementById("l200-scope-details");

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

  document.addEventListener("keydown", (e) => {{
    if (e.key === "ArrowRight" || e.key === "PageDown") {{ idx = Math.min(NOTES.length - 1, idx + 1); render(); }}
    if (e.key === "ArrowLeft" || e.key === "PageUp") {{ idx = Math.max(0, idx - 1); render(); }}
  }});

  let elapsed = 0;
  let timerId = null;
  const timerEl = document.getElementById("timer");
  function fmt(sec) {{
    const m = String(Math.floor(sec / 60)).padStart(2, "0");
    const s = String(sec % 60).padStart(2, "0");
    return m + ":" + s + " / 35:00";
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
    source_html = render_source_html(facts)
    standalone_html = bundle_standalone_html(source_html, DECK_DIR)
    presenter_guide = render_presenter_guide(facts)
    presenter_console = render_presenter_console(facts)

    source_path = target_dir / "karel-microsoft-iq-prezentace.source.html"
    standalone_path = target_dir / "karel-microsoft-iq-prezentace.html"
    guide_path = target_dir / "presenter-guide.md"
    console_path = target_dir / "presenter-console.html"

    source_path.write_text(source_html, encoding="utf-8")
    standalone_path.write_text(standalone_html, encoding="utf-8")
    guide_path.write_text(presenter_guide, encoding="utf-8")
    console_path.write_text(presenter_console, encoding="utf-8")

    return {
        "source_html": source_path,
        "standalone_html": standalone_path,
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


