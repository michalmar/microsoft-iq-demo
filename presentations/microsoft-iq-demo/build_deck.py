"""Build and verify the standalone Czech HTML5 presentation for Microsoft IQ demo (#20).

Derives all scenario facts directly from ``src/miq_demo/scenario.toml`` via
``miq_demo.scenario.load_scenario`` so slide numbers, dates, and thresholds
cannot drift from the canonical scenario model.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from miq_demo.scenario import Order, Scenario, load_scenario  # noqa: E402

NBSP = "\u00a0"

# Historical ČNB exchange-rate baselines recorded in repository evidence:
# - Run 12 (v3) & Run 11 (v4) executed on 12. 11. 2026 used ČNB rate valid 11. 11. 2026 = 24.380 CZK/EUR
# - Issue #17 manual Jana Playground v4 check on 14. 11. 2026 used ČNB rate valid 13. 11. 2026 = 24.425 CZK/EUR
HISTORICAL_CNB_RATE_RUN11_12 = Decimal("24.380")
HISTORICAL_CNB_DATE_RUN11_12 = date(2026, 11, 11)
HISTORICAL_CNB_RATE_ISSUE17 = Decimal("24.425")
HISTORICAL_CNB_DATE_ISSUE17 = date(2026, 11, 13)


def format_date_cs(d: date) -> str:
    return f"{d.day}.{NBSP}{d.month}.{NBSP}{d.year}"


def format_short_date_cs(d: date) -> str:
    return f"{d.day}.{NBSP}{d.month}."


def format_datetime_cs(dt: datetime) -> str:
    return f"{format_date_cs(dt.date())} {dt:%H:%M}"


def format_int_cs(value: int | Decimal, sep: str = " ") -> str:
    n = int(Decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return f"{n:,}".replace(",", sep)


def format_dec_cs(value: Decimal, decimals: int = 2, sep: str = " ") -> str:
    q = Decimal(1).scaleb(-decimals)
    quantized = value.quantize(q, rounding=ROUND_HALF_UP)
    sign = "-" if quantized < 0 else ""
    abs_val = abs(quantized)
    whole, _, frac = f"{abs_val:.{decimals}f}".partition(".")
    whole_fmt = f"{int(whole):,}".replace(",", sep)
    return f"{sign}{whole_fmt},{frac}" if decimals > 0 else f"{sign}{whole_fmt}"


@dataclass(frozen=True)
class DeckFacts:
    demo_date: date
    demo_date_cs: str
    company_name: str
    company_city: str
    component_code: str
    finished_good_code: str
    finished_good_name: str
    question: str
    meeting_time: str
    meeting_location: str

    stock_units: int
    daily_consumption_units: int
    stock_cover_days: int
    stock_exhausted_date_cs: str
    delay_days: int
    gross_demand_units: int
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
    notice_deadline_cs: str
    force_majeure_deadline_cs: str
    fabrikam_contract_number: str
    northwind_contract_number: str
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

    issue17_cnb_rate: Decimal
    issue17_cnb_date_cs: str
    v4_cost_czk_at_issue17_rate: Decimal

    leave_until_cs: str
    klaus_email_sent_cs: str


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
    gross_demand = p["delay_days"] * p["daily_consumption_units"]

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
    v4_czk_issue17 = (v4_total_eur * HISTORICAL_CNB_RATE_ISSUE17).quantize(Decimal("0.01"))

    leave_offset = workiq["out_of_office"]["leave_until_day_offset"]
    leave_until = s.demo_date + timedelta(days=leave_offset)

    klaus_cfg = workiq["emails"]["klaus"]
    klaus_day = s.demo_date + timedelta(days=klaus_cfg["day_offset"])
    klaus_sent_cs = f"{format_date_cs(klaus_day)} {klaus_cfg['time']}"

    stock_exhausted = s.demo_date + timedelta(days=s.stock_cover_days)

    return DeckFacts(
        demo_date=s.demo_date,
        demo_date_cs=format_date_cs(s.demo_date),
        company_name=s.data["company"]["name"],
        company_city=s.data["company"]["city"],
        component_code=p["component"],
        finished_good_code=p["finished_good_code"],
        finished_good_name=p["finished_good_name"],
        question=s.data["meta"]["question"],
        meeting_time=s.data["meta"]["meeting_time"],
        meeting_location=workiq["meeting"]["location"],
        stock_units=p["stock_units"],
        daily_consumption_units=p["daily_consumption_units"],
        stock_cover_days=s.stock_cover_days,
        stock_exhausted_date_cs=format_short_date_cs(stock_exhausted),
        delay_days=p["delay_days"],
        gross_demand_units=gross_demand,
        shortage_units=shortage,
        batch_buffer_units=batch_buffer,
        purchase_units=purchase_units,
        orders=orders_tuple,
        at_risk_total_czk=s.at_risk_total_czk,
        order_4711_value_czk=order_4711.value_czk,
        order_4711_due_cs=format_date_cs(order_4711.due_date),
        earliest_order_id=earliest_order.id,
        earliest_order_due_cs=format_date_cs(earliest_order.due_date),
        notice_sent_cs=format_datetime_cs(s.notice_sent_at),
        notice_deadline_cs=format_datetime_cs(s.notice_deadline),
        force_majeure_deadline_cs=format_datetime_cs(s.force_majeure_proof_deadline),
        fabrikam_contract_number=docs["fabrikam_contract_number"],
        northwind_contract_number=docs["northwind_contract_number"],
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
        historical_cnb_date_cs=format_date_cs(HISTORICAL_CNB_DATE_RUN11_12),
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
        issue17_cnb_rate=HISTORICAL_CNB_RATE_ISSUE17,
        issue17_cnb_date_cs=format_date_cs(HISTORICAL_CNB_DATE_ISSUE17),
        v4_cost_czk_at_issue17_rate=v4_czk_issue17,
        leave_until_cs=format_date_cs(leave_until),
        klaus_email_sent_cs=klaus_sent_cs,
    )


DECK_DIR = Path(__file__).resolve().parent
ASSETS_DIR = DECK_DIR / "assets"

HTML_DOCS_MIT_BANNER = """<!--
  Microsoft IQ Demo Presentation — "Karel a dodávka, která nedorazí"
  Scenario facts derived from src/miq_demo/scenario.toml.
  Presentation runtime & design tokens adapted from html-docs (MIT License, see presentations/microsoft-iq-demo/LICENSE):
  Copyright (c) Microsoft Corporation / html-docs contributors. Permission is hereby granted, free of charge,
  to deal in the Software without restriction under the MIT License.
-->"""


def _read_canonical_head_assets() -> tuple[str, str]:
    appearance_js = (ASSETS_DIR / "appearance.js").read_text(encoding="utf-8").strip()
    tokens_css = (ASSETS_DIR / "tokens.css").read_text(encoding="utf-8").strip()
    return appearance_js, tokens_css


def render_source_html(facts: DeckFacts) -> str:
    appearance_js, tokens_css = _read_canonical_head_assets()

    orders_by_due = sorted(facts.orders, key=lambda o: o.due_date)
    order_bars_svg: list[str] = []
    max_order_val = max(o.value_czk for o in orders_by_due)
    for idx, order in enumerate(orders_by_due):
        y = 54 + idx * 50
        width = int((order.value_czk / max_order_val) * 360)
        is_4711 = order.id == "4711"
        fill = "var(--accent)" if is_4711 else "var(--surface-3)"
        stroke = "var(--accent-strong)" if is_4711 else "var(--border-strong)"
        due_short = format_short_date_cs(order.due_date).replace(NBSP, "")
        mil = format_dec_cs(order.value_czk / Decimal("1000000"), 2)
        label_left = f"#{order.id} ({due_short})"
        order_bars_svg.append(
            f'          <g transform="translate(0,{y})">\n'
            f'            <text x="0" y="23" fill="var(--text)" font-size="18" font-family="var(--font-mono)" font-weight="{"700" if is_4711 else "500"}">{label_left}</text>\n'
            f'            <rect x="170" y="4" width="{width}" height="26" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>\n'
            f'            <text x="{182 + width}" y="23" fill="var(--text)" font-size="18" font-weight="{"700" if is_4711 else "500"}">{mil}M</text>\n'
            f'          </g>'
        )
    orders_svg_block = "\n".join(order_bars_svg)

    at_risk_mil = format_dec_cs(facts.at_risk_total_czk / Decimal("1000000"), 2)
    order_4711_mil = format_dec_cs(facts.order_4711_value_czk / Decimal("1000000"), 2)
    tw_price = format_dec_cs(facts.tailwind_price_eur, 2)
    lw_price = format_dec_cs(facts.litware_price_eur, 2)
    v1_tw_eur = format_int_cs(facts.v1_tailwind_9600_eur, NBSP)
    v1_lw_eur = format_int_cs(facts.v1_litware_9600_eur, NBSP)
    pen_day = format_int_cs(facts.penalty_per_day_czk, NBSP)
    pen_cap = format_int_cs(facts.penalty_cap_czk, NBSP)
    v3_eur = format_int_cs(facts.v3_cost_eur, NBSP)
    v3_thr = format_dec_cs(facts.v3_threshold_rate, 1)
    cnb_rate = format_dec_cs(facts.historical_cnb_rate, 3)
    v3_czk = format_int_cs(facts.v3_cost_czk_at_historical_rate, NBSP)
    v3_over = format_int_cs(facts.v3_cost_czk_at_historical_rate - facts.cfo_limit_czk, NBSP)
    v4_tw_eur = format_int_cs(facts.v4_tailwind_eur, NBSP)
    v4_lw_eur = format_int_cs(facts.v4_litware_eur, NBSP)
    v4_eur = format_int_cs(facts.v4_total_eur, NBSP)
    v4_extra_eur = format_int_cs(facts.v4_extra_eur, NBSP)
    v4_thr = format_dec_cs(facts.v4_threshold_rate, 2)
    v4_czk = format_int_cs(facts.v4_cost_czk_at_historical_rate, NBSP)
    v4_extra_czk = format_int_cs(facts.v4_extra_czk_at_historical_rate, NBSP)
    v4_pen_days = format_dec_cs(facts.v4_extra_in_penalty_days, 1)

    return f"""<!DOCTYPE html>
{HTML_DOCS_MIT_BANNER}
<html lang="cs" data-default-accent="blue" data-default-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="doc-id" content="microsoft-iq-karel-demo">
<title>Microsoft IQ: Karel a dodávka, která nedorazí</title>
<meta name="description" content="Prezentace 35minutového živého dema Microsoft IQ (Fabric IQ, Foundry IQ, Web IQ, Work IQ) pro scénář Contoso Moravia a.s.">
<script data-doc-bootstrap>
{appearance_js}
</script>
<style data-doc-tokens>
{tokens_css}
</style>
<link rel="stylesheet" href="assets/deck.css">
<link rel="stylesheet" href="assets/compositions.css">
<style data-deck-layout>
  .diagram-svg {{
    display: block;
    width: 100%;
    height: auto;
    max-height: 410px;
  }}
  .slide-body .composition--hero {{
    max-height: 540px;
    min-height: 470px;
  }}
  .slide-body .composition--hero > .composition-copy {{
    width: 54%;
  }}
  .hero-h1 {{
    margin: 0 0 14px;
    font-size: 52px;
    line-height: 1.08;
    letter-spacing: -0.025em;
    font-weight: 680;
  }}
  .compact-grid-3 {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    margin-top: 16px;
  }}
  .compact-card {{
    padding: 16px 18px;
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-top: 3px solid var(--accent);
    border-radius: var(--radius-sm);
    font-size: 20px;
    line-height: 1.38;
  }}
  .compact-card .card-heading {{
    display: block;
    margin-bottom: 6px;
    font-size: 21px;
    font-weight: 700;
    color: var(--text);
  }}
  .slide p.demo-cue {{
    margin-top: 18px;
    padding: 10px 16px;
    background: var(--accent-soft);
    border: 1px solid var(--accent-border);
    border-radius: var(--radius-sm);
    font-family: var(--font-mono);
    font-size: 18px;
    color: var(--text);
  }}
</style>
<script src="assets/deck.js" defer></script>
</head>
<body>
<main class="deck-stage">

  <!-- S01: Hero Title -->
  <section class="slide" id="S01">
    <div class="slide-body">
      <div class="composition composition--hero">
        <div class="composition-media">
          <img src="assets/scene-s01-zlin-halt.svg" alt="Zastavená montážní linka modulu CM-100 ve Zlíně s prázdnou paticí konektoru K-200." width="1600" height="900">
        </div>
        <div class="composition-copy">
          <p class="slide-eyebrow">Contoso Moravia ({facts.company_city}) · {facts.demo_date_cs} · Komentovaná ukázka (35{NBSP}min)</p>
          <h1 class="hero-h1">Karel a{NBSP}dodávka, která nedorazí</h1>
          <p class="slide-lead">Jeden dotaz. Pět stupňů kontextu před poradou ve{NBSP}{facts.meeting_time}.</p>
          <div class="callout callout--verdict">
            <p class="callout-label">Kanonický dotaz pro v0–v4</p>
            <p>„{facts.question}“</p>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- S02: Operational Shock -->
  <section class="slide" id="S02">
    <div class="slide-head">
      <p class="slide-eyebrow">01 · Výchozí situace · {facts.company_name} ({facts.company_city})</p>
      <h2 class="slide-title">Požár u{NBSP}Northwindu zastavuje klíčový konektor {facts.component_code}</h2>
    </div>
    <div class="slide-body">
      <div class="composition composition--split">
        <div class="composition-copy">
          <ol class="steps">
            <li>
              <h3>25.{NBSP}11. večer · Výpadek dodavatele</h3>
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

  <!-- S03: 5-step Architecture Ladder -->
  <section class="slide" id="S03">
    <div class="slide-head">
      <p class="slide-eyebrow">02 — Architektura experimentu</p>
      <h2 class="slide-title">Stejný model i{NBSP}dotaz. Roste pouze kontext Microsoft IQ.</h2>
    </div>
    <div class="slide-body">
      <svg class="diagram-svg" viewBox="0 0 1136 370" role="img" aria-label="Pětistupňový žebřík agentů karel-v0 až karel-v4 v Microsoft Foundry">
        <rect x="0" y="6" width="1136" height="46" rx="6" fill="var(--surface-2)" stroke="var(--border)"/>
        <text x="24" y="35" fill="var(--text)" font-size="19" font-weight="600">Microsoft Foundry — identita Jana Králová, neměnný dotaz v0–v4</text>

        <g transform="translate(0,74)">
          <rect x="0" y="156" width="208" height="128" rx="8" fill="var(--surface-2)" stroke="var(--border-strong)" stroke-width="1.5"/>
          <text x="18" y="192" fill="var(--text-muted)" font-family="var(--font-mono)" font-size="20" font-weight="700">karel-v0</text>
          <text x="18" y="224" fill="var(--text)" font-size="21" font-weight="650">Bez nástrojů</text>
          <text x="18" y="254" fill="var(--text-muted)" font-size="18">Obecný model</text>

          <rect x="232" y="118" width="208" height="166" rx="8" fill="var(--surface-2)" stroke="var(--accent-border)" stroke-width="1.8"/>
          <text x="250" y="154" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="700">karel-v1</text>
          <text x="250" y="186" fill="var(--text)" font-size="21" font-weight="650">Fabric IQ</text>
          <text x="250" y="218" fill="var(--text-muted)" font-size="18">Sklad, zakázky</text>

          <rect x="464" y="80" width="208" height="204" rx="8" fill="var(--surface-2)" stroke="var(--accent-border)" stroke-width="1.8"/>
          <text x="482" y="116" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="700">karel-v2</text>
          <text x="482" y="148" fill="var(--text)" font-size="21" font-weight="650">Foundry IQ</text>
          <text x="482" y="180" fill="var(--text-muted)" font-size="18">Smlouvy, limity</text>

          <rect x="696" y="42" width="208" height="242" rx="8" fill="var(--surface-2)" stroke="var(--accent-border)" stroke-width="1.8"/>
          <text x="714" y="78" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="700">karel-v3</text>
          <text x="714" y="110" fill="var(--text)" font-size="21" font-weight="650">Web IQ</text>
          <text x="714" y="142" fill="var(--text-muted)" font-size="18">Kurz ČNB, trasa</text>

          <rect x="928" y="4" width="208" height="280" rx="8" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2.5"/>
          <text x="946" y="42" fill="var(--accent)" font-family="var(--font-mono)" font-size="20" font-weight="700">karel-v4</text>
          <text x="946" y="74" fill="var(--text)" font-size="21" font-weight="650">Work IQ</text>
          <text x="946" y="106" fill="var(--text)" font-size="18">Maily, Teams, kalendář</text>
          <text x="946" y="256" fill="var(--accent)" font-size="18" font-weight="650">3 návrhy textů</text>
        </g>
      </svg>
      <p class="demo-cue">DEMO: Foundry Playground — karel-v0</p>
    </div>
  </section>

  <!-- S04: v0 Blind Baseline -->
  <section class="slide" id="S04">
    <div class="slide-head">
      <p class="slide-eyebrow">03 — Stupeň v0 (izolovaný model)</p>
      <h2 class="slide-title">Výmluvná slepota: uhlazený sloh bez jediného faktu</h2>
    </div>
    <div class="slide-body">
      <div class="composition composition--split">
        <div class="composition-copy">
          <ul class="arrow-list">
            <li>Neví, kolik kusů {facts.component_code} leží ve skladu ani dokdy vydrží.</li>
            <li>Nezná ohrožené zakázky, penále ani interní limity.</li>
            <li>Nevidí ranní e-maily, chaty v{NBSP}Teams ani kalendář.</li>
          </ul>
          <p class="demo-cue">DEMO: karel-v1 (Fabric IQ)</p>
        </div>
        <div class="composition-media composition-media--diagonal">
          <img src="assets/scene-s04-blind-cockpit.svg" alt="Izolovaný terminál jazykového modelu odpojený od skladu, smluv, webu a komunikace." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S05: v1 Fabric IQ (Chart #1 + 2 fragments) -->
  <section class="slide" id="S05">
    <div class="slide-head">
      <p class="slide-eyebrow">04 — Stupeň v1 (Fabric IQ)</p>
      <h2 class="slide-title">Zásoba {facts.stock_cover_days}{NBSP}dní, manko 9{NBSP}600{NBSP}ks, 6{NBSP}ohrožených zakázek</h2>
    </div>
    <div class="slide-body">
      <div class="two-col two-col--wide-left">
        <div>
          <svg class="diagram-svg" viewBox="0 0 650 375" role="img" aria-label="Sloupcový graf šesti ohrožených zakázek Fabrikam Auto v celkové hodnotě 21,62 milionu Kč">
            <text x="0" y="26" fill="var(--text-muted)" font-size="18" font-weight="600">Ohrožené zakázky: {at_risk_mil}M{NBSP}Kč (nikoli ztráta)</text>
{orders_svg_block}
          </svg>
        </div>
        <div>
          <div class="summary-item frag" style="margin-bottom:16px">
            <span class="summary-label">Sklad</span>
            3{NBSP}000{NBSP}ks (600/den, ~{facts.stock_exhausted_date_cs.replace(NBSP, "")}), chybí <strong>9{NBSP}600{NBSP}ks</strong>.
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

  <!-- S06: v2 Foundry IQ Part 1/2 (48h Deadlines + #4711 Penalty) -->
  <section class="slide" id="S06">
    <div class="slide-head">
      <p class="slide-eyebrow">05 — Stupeň v2, 1/2 (Foundry IQ — smlouvy)</p>
      <h2 class="slide-title">Dvě smluvní uzávěrky do 48{NBSP}h a{NBSP}pokuta jen u{NBSP}#4711</h2>
    </div>
    <div class="slide-body">
      <svg class="diagram-svg" viewBox="0 0 1136 180" role="img" aria-label="Časová osa smluvních lhůt od hlášení Northwindu 25. 11. 22:14">
        <line x1="70" y1="84" x2="1066" y2="84" stroke="var(--border-strong)" stroke-width="4"/>
        <line x1="70" y1="84" x2="660" y2="84" stroke="var(--accent)" stroke-width="5"/>

        <circle cx="70" cy="84" r="11" fill="var(--surface)" stroke="var(--text)" stroke-width="3"/>
        <text x="70" y="42" fill="var(--text)" font-size="18" font-weight="650">25.11. 22:14</text>
        <text x="70" y="128" fill="var(--text-muted)" font-size="17">Hlášení požáru</text>

        <circle cx="360" cy="84" r="9" fill="var(--surface-3)" stroke="var(--text-muted)" stroke-width="2.5"/>
        <text x="360" y="42" text-anchor="middle" fill="var(--text-muted)" font-size="18" font-weight="600">26.11. {facts.meeting_time}</text>
        <text x="360" y="128" text-anchor="middle" fill="var(--text-muted)" font-size="17">Porada vedení</text>

        <circle cx="660" cy="84" r="13" fill="var(--accent)"/>
        <text x="660" y="42" text-anchor="middle" fill="var(--accent)" font-size="19" font-weight="700">26.11. 22:14 (24h)</text>
        <text x="660" y="128" text-anchor="middle" fill="var(--text)" font-size="17">Oznámit Fabrikamu</text>

        <circle cx="1066" cy="84" r="11" fill="var(--surface-3)" stroke="var(--accent)" stroke-width="3"/>
        <text x="1066" y="42" text-anchor="end" fill="var(--text)" font-size="18" font-weight="650">27.11. 22:14 (48h)</text>
        <text x="1066" y="128" text-anchor="end" fill="var(--text-muted)" font-size="17">Důkaz vyšší moci</text>
      </svg>
      <div class="two-col" style="margin-top:18px">
        <div class="compact-card">
          <span class="card-heading">Smluvní pokuta (RS-FAB-2024/017)</span>
          0,5{NBSP}%/den = <strong>{pen_day}{NBSP}Kč/den</strong>, strop <strong>{pen_cap}{NBSP}Kč</strong>.
        </div>
        <div class="compact-card">
          <span class="card-heading">Přesný rozsah sankce</span>
          Platí výhradně pro zakázku <strong>#4711 ({order_4711_mil}M{NBSP}Kč)</strong>, nikoli 21,62M.
        </div>
      </div>
    </div>
  </section>

  <!-- S07: v2 Foundry IQ Part 2/2 (10 000 Batch + Supplier & CFO Governance) -->
  <section class="slide" id="S07">
    <div class="slide-head">
      <p class="slide-eyebrow">06 — Stupeň v2, 2/2 (Foundry IQ)</p>
      <h2 class="slide-title">Požadavek {facts.purchase_requisition_number}: 10{NBSP}000{NBSP}ks; nad 2M{NBSP}Kč schvaluje CFO</h2>
    </div>
    <div class="slide-body">
      <svg class="diagram-svg" viewBox="0 0 1136 145" role="img" aria-label="Složení nákupního požadavku 9 600 ks čistý schodek plus 400 ks provozní rezerva rovná se 10 000 ks">
        <rect x="0" y="34" width="768" height="54" rx="6" fill="var(--accent)" opacity="0.88"/>
        <text x="22" y="68" fill="var(--bg)" font-size="19" font-weight="700">9{NBSP}600{NBSP}ks čistý schodek</text>
        <rect x="774" y="34" width="126" height="54" rx="6" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2"/>
        <text x="837" y="68" text-anchor="middle" fill="var(--text)" font-size="17" font-weight="700">+400 rezerva</text>
        <text x="920" y="58" fill="var(--text)" font-size="21" font-weight="700">= 10{NBSP}000{NBSP}ks</text>
        <text x="920" y="86" fill="var(--accent)" font-size="18" font-weight="650">{v3_eur}{NBSP}EUR (Tailwind)</text>
      </svg>
      <div class="two-col" style="margin-top:16px">
        <div class="compact-card">
          <span class="card-heading">Dodavatelé</span>
          Tailwind schválen; Litware jen s{NBSP}<strong>písemným souhlasem Fabrikamu</strong>.
        </div>
        <div class="compact-card">
          <span class="card-heading">Směrnice {facts.directive_number}</span>
          Nad <strong>2{NBSP}000{NBSP}000{NBSP}Kč</strong> schvaluje CFO dle kurzu ČNB.
        </div>
      </div>
      <p class="demo-cue">DEMO: karel-v3 (Web IQ)</p>
    </div>
  </section>

  <!-- S08: v3 Web IQ (Threshold Scale + Honest Unknowns) -->
  <section class="slide" id="S08">
    <div class="slide-head">
      <p class="slide-eyebrow">07 — Stupeň v3 (Web IQ)</p>
      <h2 class="slide-title">Kurz ČNB překračuje limit CFO; neověřené počasí Karel nevymýšlí</h2>
    </div>
    <div class="slide-body">
      <div class="two-col two-col--wide-left">
        <div>
          <svg class="diagram-svg" viewBox="0 0 650 300" role="img" aria-label="Porovnání prahového kurzu 21,7 Kč/EUR a kurzu ČNB 24,380 Kč/EUR pro nákup 92 000 EUR">
            <text x="0" y="28" fill="var(--text-muted)" font-size="18" font-weight="600">92{NBSP}000{NBSP}EUR vůči limitu 2M{NBSP}Kč</text>
            <rect x="0" y="64" width="620" height="44" rx="8" fill="var(--surface-2)" stroke="var(--border)"/>
            <rect x="0" y="64" width="380" height="44" rx="8" fill="var(--surface-3)"/>
            <rect x="380" y="64" width="165" height="44" rx="0" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2"/>
            <line x1="380" y1="48" x2="380" y2="128" stroke="var(--text)" stroke-width="2.5" stroke-dasharray="5 4"/>
            <text x="380" y="152" text-anchor="middle" fill="var(--text)" font-size="18" font-weight="650">Práh {v3_thr}{NBSP}Kč/EUR (2,00M)</text>

            <circle cx="545" cy="86" r="10" fill="var(--accent)"/>
            <line x1="545" y1="96" x2="545" y2="192" stroke="var(--accent)" stroke-width="2.5"/>
            <rect x="190" y="194" width="430" height="86" rx="8" fill="var(--accent-soft)" stroke="var(--accent-border)"/>
            <text x="210" y="228" fill="var(--accent)" font-size="19" font-weight="700">ČNB ({facts.historical_cnb_date_cs}): {cnb_rate}{NBSP}Kč/EUR</text>
            <text x="210" y="260" fill="var(--text)" font-size="21" font-weight="650">{v3_czk}{NBSP}Kč (+{v3_over} nad limit)</text>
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

  <!-- S09: v4 Work IQ Twist (Scene + 2 fragments) -->
  <section class="slide" id="S09">
    <div class="slide-head">
      <p class="slide-eyebrow">08 — Stupeň v4, 1/2 (Work IQ)</p>
      <h2 class="slide-title">Tři živé signály z{NBSP}M365 mění celý plán</h2>
    </div>
    <div class="slide-body">
      <div class="composition composition--split">
        <div class="composition-copy">
          <div class="summary-item" style="margin-bottom:14px">
            <span class="summary-label">Lukáš Novák (Teams)</span>
            Tailwind zvládne v{NBSP}prosinci <strong>max. 6{NBSP}000{NBSP}ks</strong> {facts.component_code}.
          </div>
          <div class="summary-item frag" style="margin-bottom:14px">
            <span class="summary-label">Martina Horáková (Teams)</span>
            Dovolená do <strong>{facts.leave_until_cs}</strong>; nad 2M zastupuje <strong>Pavel</strong>.
          </div>
          <div class="summary-item frag">
            <span class="summary-label">Klaus Weber ({facts.klaus_email_sent_cs}) + Porada {facts.meeting_time}</span>
            „December is critical“ — #4711 do {facts.order_4711_due_cs}, <strong>zavolat prvnímu</strong>.
          </div>
        </div>
        <div class="composition-media">
          <img src="assets/scene-s09-m365-signals.svg" alt="Vizualizace tří komunikačních signálů z Outlooku, Teams a kalendáře v Microsoft 365." width="1600" height="900">
        </div>
      </div>
    </div>
  </section>

  <!-- S10: Decision Economics Chart (Two unit-pure bars ks + EUR & 2 fragments) -->
  <section class="slide" id="S10">
    <div class="slide-head">
      <p class="slide-eyebrow">09 — Ekonomika v4</p>
      <h2 class="slide-title">Příplatek +{v4_extra_czk}{NBSP}Kč ({v4_pen_days}{NBSP}dne penále #4711)</h2>
    </div>
    <div class="slide-body">
      <svg class="diagram-svg" viewBox="0 0 1136 245" role="img" aria-label="Dva oddělené grafy porovnávající pokrytí v kusech a náklady v EUR mezi v3 a v4">
        <text x="0" y="24" fill="var(--text-muted)" font-size="17" font-weight="650">Kapacita (ks)</text>
        <text x="0" y="64" fill="var(--text-muted)" font-size="18" font-weight="600">v3</text>
        <rect x="48" y="38" width="432" height="36" rx="5" fill="var(--surface-3)"/>
        <rect x="484" y="38" width="288" height="36" rx="5" fill="none" stroke="var(--border-strong)" stroke-width="2" stroke-dasharray="6 4"/>
        <text x="64" y="62" fill="var(--text)" font-size="17">6{NBSP}000 TW</text>
        <text x="502" y="62" fill="var(--text-muted)" font-size="17">4{NBSP}000 chybí</text>

        <text x="0" y="110" fill="var(--accent)" font-size="18" font-weight="700">v4</text>
        <rect x="48" y="84" width="432" height="36" rx="5" fill="var(--accent)" opacity="0.88"/>
        <rect x="484" y="84" width="288" height="36" rx="5" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2"/>
        <text x="64" y="108" fill="var(--bg)" font-size="17" font-weight="700">6{NBSP}000 TW</text>
        <text x="502" y="108" fill="var(--text)" font-size="17" font-weight="650">4{NBSP}000 LW</text>
        <text x="790" y="108" fill="var(--text)" font-size="19" font-weight="700">10{NBSP}000{NBSP}ks</text>

        <text x="0" y="158" fill="var(--text-muted)" font-size="17" font-weight="650">Náklady (EUR)</text>
        <text x="0" y="196" fill="var(--text-muted)" font-size="18" font-weight="600">v3</text>
        <rect x="48" y="170" width="700" height="34" rx="5" fill="var(--surface-3)" stroke="var(--border-strong)" stroke-dasharray="6 4"/>
        <text x="64" y="193" fill="var(--text-muted)" font-size="17">{v3_eur}{NBSP}EUR</text>

        <text x="0" y="238" fill="var(--accent)" font-size="18" font-weight="700">v4</text>
        <rect x="48" y="212" width="420" height="34" rx="5" fill="var(--accent)" opacity="0.88"/>
        <rect x="472" y="212" width="298" height="34" rx="5" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2"/>
        <text x="64" y="235" fill="var(--bg)" font-size="17" font-weight="700">{v4_tw_eur}</text>
        <text x="488" y="235" fill="var(--text)" font-size="17" font-weight="650">{v4_lw_eur}</text>
        <text x="790" y="235" fill="var(--text)" font-size="19" font-weight="700">{v4_eur}{NBSP}EUR</text>
      </svg>
      <div class="two-col" style="margin-top:14px">
        <div class="summary-item frag">
          <span class="summary-label">ČNB 11.11. (+{v4_extra_eur}{NBSP}EUR)</span>
          <strong>{v4_czk}{NBSP}Kč</strong>; chrání <strong>{order_4711_mil}M{NBSP}Kč</strong>.
        </div>
        <div class="summary-item frag">
          <span class="summary-label">Podmínky ({v4_thr})</span>
          <strong>Pavel</strong> + souhlas Fabrikamu.
        </div>
      </div>
    </div>
  </section>

  <!-- S11: Governance & Unsent Drafts -->
  <section class="slide" id="S11">
    <div class="slide-head">
      <p class="slide-eyebrow">10 — Bezpečná exekutiva (require_approval: always)</p>
      <h2 class="slide-title">Tři neodeslané návrhy v{NBSP}odpovědi, 0× zápis do M365</h2>
    </div>
    <div class="slide-body">
      <svg class="diagram-svg" viewBox="0 0 1136 225" role="img" aria-label="Schéma bezpečných textových návrhů v odpovědi agenta bez automatického odeslání">
        <rect x="0" y="56" width="250" height="114" rx="8" fill="var(--surface-2)" stroke="var(--accent)" stroke-width="2"/>
        <text x="22" y="98" fill="var(--accent)" font-family="var(--font-mono)" font-size="19" font-weight="700">karel-v4</text>
        <text x="22" y="128" fill="var(--text)" font-size="19" font-weight="600">do_action: 0×</text>
        <text x="22" y="154" fill="var(--text-muted)" font-size="17">Čistý text</text>

        <line x1="250" y1="113" x2="368" y2="113" stroke="var(--accent)" stroke-width="3"/>
        <rect x="368" y="34" width="236" height="158" rx="10" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2.2"/>
        <text x="390" y="76" fill="var(--accent)" font-size="17" font-weight="700">SCHVÁLENÍ</text>
        <text x="390" y="108" fill="var(--text)" font-size="20" font-weight="650">Jana Králová</text>
        <text x="390" y="138" fill="var(--text-muted)" font-size="17">Zkontroluje texty</text>
        <text x="390" y="164" fill="var(--text-muted)" font-size="17">Neuloženo v M365</text>

        <line x1="604" y1="113" x2="684" y2="50" stroke="var(--border-strong)" stroke-width="2"/>
        <line x1="604" y1="113" x2="684" y2="113" stroke="var(--border-strong)" stroke-width="2"/>
        <line x1="604" y1="113" x2="684" y2="176" stroke="var(--border-strong)" stroke-width="2"/>

        <rect x="684" y="18" width="452" height="56" rx="6" fill="var(--surface-2)" stroke="var(--border)"/>
        <text x="704" y="53" fill="var(--text)" font-size="19">1. E-mail Klausovi (telefonát + Litware)</text>

        <rect x="684" y="85" width="452" height="56" fill="var(--surface-2)" rx="6" stroke="var(--border)"/>
        <text x="704" y="120" fill="var(--text)" font-size="19">2. Teams Pavlovi (schválení 94{NBSP}400{NBSP}EUR)</text>

        <rect x="684" y="152" width="452" height="56" rx="6" fill="var(--surface-2)" stroke="var(--border)"/>
        <text x="704" y="187" fill="var(--text)" font-size="19">3. Podklad pro existující Poradu {facts.meeting_time}</text>
      </svg>
      <p class="demo-cue">DEMO: Tab 7 — Microsoft Foundry Traces</p>
    </div>
  </section>

  <!-- S12: Architecture & Foundry Traces Auditability -->
  <section class="slide" id="S12">
    <div class="slide-head">
      <p class="slide-eyebrow">11 — Architektura a{NBSP}stopy v{NBSP}Microsoft Foundry</p>
      <h2 class="slide-title">Čtyři řízené konektory a{NBSP}ověřitelná stopa v{NBSP}Traces</h2>
    </div>
    <div class="slide-body">
      <svg class="diagram-svg" viewBox="0 0 1136 335" role="img" aria-label="Osmiblokové architektonické schéma identit a konektorů Microsoft IQ se stopami v Traces">
        <rect x="0" y="88" width="184" height="106" rx="8" fill="var(--surface-2)" stroke="var(--border-strong)" stroke-width="1.8"/>
        <text x="18" y="128" fill="var(--text)" font-size="19" font-weight="700">Jana Králová</text>
        <text x="18" y="158" fill="var(--text-muted)" font-size="17">Entra ID</text>

        <line x1="184" y1="141" x2="232" y2="141" stroke="var(--accent)" stroke-width="3"/>

        <rect x="232" y="72" width="224" height="138" rx="8" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2.2"/>
        <text x="250" y="110" fill="var(--accent)" font-family="var(--font-mono)" font-size="18" font-weight="700">karel-v0..v4</text>
        <text x="250" y="142" fill="var(--text)" font-size="19" font-weight="650">GPT 6.1 Sol</text>
        <text x="250" y="172" fill="var(--text-muted)" font-size="17">Stejné instrukce</text>

        <line x1="456" y1="141" x2="516" y2="34" stroke="var(--border-strong)" stroke-width="2"/>
        <line x1="456" y1="141" x2="516" y2="104" stroke="var(--border-strong)" stroke-width="2"/>
        <line x1="456" y1="141" x2="516" y2="174" stroke="var(--border-strong)" stroke-width="2"/>
        <line x1="456" y1="141" x2="516" y2="244" stroke="var(--accent)" stroke-width="2.5"/>

        <rect x="516" y="8" width="620" height="52" rx="6" fill="var(--surface-2)" stroke="var(--border)"/>
        <text x="534" y="40" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">fabric</text>
        <text x="680" y="40" fill="var(--text)" font-size="17" font-weight="600">OBO UserEntraToken</text>
        <text x="915" y="40" fill="var(--text-muted)" font-size="17">Sklad, zakázky</text>

        <rect x="516" y="78" width="620" height="52" rx="6" fill="var(--surface-2)" stroke="var(--border)"/>
        <text x="534" y="110" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">foundry_iq</text>
        <text x="680" y="110" fill="var(--text)" font-size="17" font-weight="600">Managed Identity</text>
        <text x="915" y="110" fill="var(--text-muted)" font-size="17">kb-contoso-moravia</text>

        <rect x="516" y="148" width="620" height="52" rx="6" fill="var(--surface-2)" stroke="var(--border)"/>
        <text x="534" y="180" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">web (web-iq)</text>
        <text x="680" y="180" fill="var(--text)" font-size="17" font-weight="600">Keyed MCP</text>
        <text x="915" y="180" fill="var(--text-muted)" font-size="17">Kurz ČNB, D55</text>

        <rect x="516" y="218" width="620" height="52" rx="6" fill="var(--accent-soft)" stroke="var(--accent-border)"/>
        <text x="534" y="250" fill="var(--accent)" font-family="var(--font-mono)" font-size="17" font-weight="700">work_iq</text>
        <text x="680" y="250" fill="var(--text)" font-size="17" font-weight="650">OBO (do_action=0)</text>
        <text x="915" y="250" fill="var(--text)" font-size="17">Maily, Teams, kalendář</text>

        <rect x="0" y="286" width="1136" height="44" rx="6" fill="var(--surface-3)"/>
        <text x="20" y="314" fill="var(--text)" font-size="18" font-weight="650">Foundry Traces: kontrast v0 (0 nástrojů) vs. v4 (audit čtení, 0× zápis)</text>
      </svg>
    </div>
  </section>

  <!-- S13: Closing Anchor -->
  <section class="slide" id="S13">
    <div class="slide-body">
      <div class="composition composition--hero">
        <div class="composition-media">
          <img src="assets/scene-s13-boardroom-ready.svg" alt="Zasedací místnost ve Zlíně připravená na poradu vedení ve 14:00 se třemi podklady rozhodnutí." width="1600" height="900">
        </div>
        <div class="composition-copy">
          <p class="slide-eyebrow">Microsoft IQ · Závěr a{NBSP}diskuse</p>
          <h2 class="slide-title">Model píše česky už ve{NBSP}v0. Rozhodnutí přináší až kontext.</h2>
          <ul class="arrow-list">
            <li><strong>Fabric + Foundry IQ:</strong> přesná čísla skladu a{NBSP}smluv.</li>
            <li><strong>Web + Work IQ:</strong> kurz trhu, kapacity a{NBSP}zástupy lidí.</li>
            <li><strong>Člověk v{NBSP}řízení:</strong> návrhy ke schválení, plná stopa.</li>
          </ul>
        </div>
      </div>
    </div>
  </section>

</main>
</body>
</html>
"""


VERBATIM_BACKUP_DISCLOSURE = "Toto je zaznamenaný běh, ne právě dokončená živá odpověď."


def _slide_presenter_notes(facts: DeckFacts) -> list[dict[str, str]]:
    v3_czk = format_int_cs(facts.v3_cost_czk_at_historical_rate)
    v4_czk = format_int_cs(facts.v4_cost_czk_at_historical_rate)
    v4_issue17_czk = format_int_cs(facts.v4_cost_czk_at_issue17_rate)
    return [
        {
            "id": "S01",
            "window": "00:00–01:15",
            "title": "Karel a dodávka, která nedorazí",
            "tab": "Tab 1 (Prezentace)",
            "cue": (
                "Uvítání publika. Představte scénář Contoso Moravia a.s. ve Zlíně, datum příběhu "
                f"{facts.demo_date_cs} a poradu vedení ve {facts.meeting_time}. Přečtěte nahlas kanonický dotaz."
            ),
            "guardrail": "Neprozrazujte žádná čísla skladu, smluv, kurzu ani e-mailů.",
            "backup": "Bez volání modelu.",
        },
        {
            "id": "S02",
            "window": "01:15–02:30",
            "title": "Požár u Northwindu zastavuje klíčový konektor K-200",
            "tab": "Tab 1 (Prezentace)",
            "cue": (
                "Vysvětlete fyzický řetězec: včera 25. 11. večer hlásil Martin Kučera požár linky Northwindu "
                "a výpadek K-200 na 21 dní. Každý řídicí modul CM-100 pro Fabrikam Auto potřebuje 1× K-200."
            ),
            "guardrail": "Stále neříkejte, kolik kusů máme na skladě ani kolik zakázek je ohroženo.",
            "backup": "Bez volání modelu.",
        },
        {
            "id": "S03",
            "window": "02:30–04:00",
            "title": "Stejný model i dotaz. Roste pouze kontext Microsoft IQ.",
            "tab": "Tab 1 → přechod na Tab 2 (karel-v0)",
            "cue": (
                "Řekněte větu z runbooku: „Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“ "
                "Upozorněte, že Karel na vstupu dostává jen tuto holou dvouvětou otázku pod přihlášenou identitou Jany Králové. "
                "Zkopírujte otázku a přepněte na Tab 2 (karel-v0)."
            ),
            "guardrail": "Nepopisujte dopředu zjištění z v1–v4; ukažte jen 5 vrstev architektury.",
            "backup": "Pokud by nešel otevřít Playground, přejděte na označený záznam Run 12 s povinnou větou.",
        },
        {
            "id": "S04",
            "window": "04:00–06:00",
            "title": "Výmluvná slepota: uhlazený sloh bez jediného faktu (v0)",
            "tab": "Tab 2 (karel-v0) ↔ Tab 1 → Tab 3 (karel-v1)",
            "cue": (
                "Odešlete dotaz v Tab 2 (karel-v0; referenční API čas na F8 v Run 12: 44,9 s). Ukažte, že agent poctivě přizná absenci "
                "nástrojů a nevymýšlí si fakta, ale nedá jediné číslo skladu, zakázek ani smluv. Poté spusťte stejný dotaz v Tab 3 (karel-v1)."
            ),
            "guardrail": "Stále neprozrazujte čísla z Fabricu dříve, než se rozběhne a zodpoví karel-v1.",
            "backup": f"Cutoff 06:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v0:8 (44,9 s, 0 nástrojů): obecný krizový checklist bez čísel.",
        },
        {
            "id": "S05",
            "window": "06:00–12:00",
            "title": "Zásoba 5 dní, manko 9 600 ks, 6 ohrožených zakázek (v1 — Fabric IQ)",
            "tab": "Tab 3 (karel-v1) ↔ Tab 1 (2 kroky .frag) → Tab 4 (karel-v2)",
            "cue": (
                "Během čekání na Fabric Data Agenta (referenční API čas v Run 12: 294,2 s na F8) vysvětlete 7 tabulek Lakehouse, Direct Lake model "
                "a ontologii pod OBO identitou Jany. Postupně ukažte graf a 2 kroky .frag: (1) 3 000 ks / 600 ks denně = 5 dní (~1. 12.), čisté manko "
                "9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč (OHROŽENÁ hodnota ≠ prokázaná ztráta; nejdříve #4712 dne 8. 12., největší #4711 za "
                "8,90 mil. Kč dne 12. 12.). (2) 9 600 ks vychází na 88 320 EUR u Tailwindu nebo 94 080 EUR u Litware. Zkontrolujte v1 a spusťte Tab 4 (karel-v2)."
            ),
            "guardrail": "Nezmiňujte ještě smluvní penále 44 500 Kč/den, dávku 10 000 ks ani strop Tailwindu 6 000 ks!",
            "backup": f"Cutoff 12:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v1:8 (294,2 s): 3 000 ks (5 dní), manko 9 600 ks, 6 zakázek 21,62 mil. Kč.",
        },
        {
            "id": "S06",
            "window": "12:00–14:30",
            "title": "Dvě smluvní uzávěrky do 48 h a pokuta jen u #4711 (v2, 1/2 — Foundry IQ)",
            "tab": "Tab 4 (karel-v2 běží) + Tab 1",
            "cue": (
                "První ze dvou klidných snímků během běhu karel-v2 (referenční API čas v Run 12: 287,6 s). Ukažte časovou osu ze smluv v SharePointu "
                "(kb-contoso-moravia): od 25. 11. 22:14 běží 24 h na písemné oznámení Fabrikamu (dnes 26. 11. 22:14) a 48 h na důkaz vyšší moci "
                "Northwindu (27. 11. 22:14). Penále 0,5 %/den = 44 500 Kč/den se stropem 890 000 Kč platí VÝHRADNĚ pro zakázku #4711 (nikoli 21,62M)."
            ),
            "guardrail": "Nespěchejte — druhý díl smluvních pravidel je na S07.",
            "backup": "Pokračujte plynule na S07, zatímco karel-v2 dokončuje odpověď.",
        },
        {
            "id": "S07",
            "window": "14:30–18:00",
            "title": "Požadavek NP-2026/118: 10 000 ks; nad 2M Kč schvaluje CFO (v2, 2/2 — Foundry IQ)",
            "tab": "Tab 1 ↔ Tab 4 (kontrola karel-v2) → Tab 5 (karel-v3)",
            "cue": (
                "Vysvětlete skok z 9 600 ks na 10 000 ks: nákupní požadavek NP-2026/118 zahrnuje 400 ks provozní rezervu = 92 000 EUR u schváleného "
                "Tailwindu (Litware vyžaduje předchozí písemný souhlas Fabrikamu). Směrnice SM-NAK-07 vyžaduje nad 2 000 000 Kč schválení CFO dle kurzu "
                "ČNB. Zkontrolujte odpověď a citace karel-v2 v Tab 4 a odešlete dotaz do Tab 5 (karel-v3)."
            ),
            "guardrail": "Neříkejte ještě konkrétní kurz ČNB ani kapacitní strop Tailwindu.",
            "backup": f"Cutoff 18:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v2:7 (287,6 s): RS-FAB-2024/017 (24 h, 44 500 Kč/den), NP-2026/118 (10 000 ks = 92 000 EUR), SM-NAK-07 (>2 mil. Kč CFO).",
        },
        {
            "id": "S08",
            "window": "18:00–23:00",
            "title": "Kurz ČNB překračuje limit CFO; neověřené počasí Karel nevymýšlí (v3 — Web IQ)",
            "tab": "Tab 5 (karel-v3) ↔ Tab 1 → Tab 6 (spuštění karel-v4)",
            "cue": (
                "Během běhu karel-v3 přes Web IQ MCP (web-iq; referenční API čas v Run 12: 229,7 s) ukažte dvě věci: (1) 92 000 EUR překročí 2 mil. Kč "
                f"už při kurzu 21,7 Kč/EUR; v referenčním běhu s kurzem ČNB z {facts.historical_cnb_date_cs} ({format_dec_cs(facts.historical_cnb_rate, 3)} Kč/EUR) "
                f"vychází {v3_czk} Kč (živý běh použije aktuální kurz ČNB s uvedeným datem). (2) Důkazní kázeň: cnb.cz je oficiální, TudyNE o D55 "
                "je neoficiální bez prokázaného dopadu na trasu a u výstrah počasí Karel poctivě přizná, že stav není ověřen. Na závěr v Tab 6 spusťte karel-v4!"
            ),
            "guardrail": "Stále neprozrazujte e-mail Klause, dovolenou Martiny ani strop 6 000 ks u Tailwindu dříve, než spustíte karel-v4!",
            "backup": f"Cutoff 23:00 — {VERBATIM_BACKUP_DISCLOSURE} Run 12 / karel-v3:5 (229,7 s): ČNB 11. 11. 2026 = 24,380 Kč/EUR → 2 242 960 Kč; TudyNE neoficiální, počasí neověřeno.",
        },
        {
            "id": "S09",
            "window": "23:00–25:30",
            "title": "Tři živé signály z M365 mění celý plán (v4, 1/2 — Work IQ)",
            "tab": "Tab 6 (karel-v4 běží) + Tab 1 (2 kroky .frag)",
            "cue": (
                "První část okna v4 (referenční API čas v Run 11: 361,4 s; při součtu živých běhů ~20 min držte cutoff na hranicích segmentů!). "
                "Projděte 3 signály v M365 pod identitou Jany Králové: (1) Lukáš v Teams: Tailwind v prosinci max. 6 000 ks K-200 — 100% nákup padá. "
                "(2) Krok .frag: Martina v Teams potvrzuje dovolenou do 4. 12. 2026 a zástup Pavla nad 2 mil. Kč (pozn.: Work IQ nečetl automatické "
                "OOO odpovědi schránky, důkazem je zpráva v Teams; v Entra ID má Pavel jobTitle Obchodní ředitel a Martina Vedoucí plánování výroby). "
                "(3) Krok .frag: E-mail Klause z 25. 11. 16:35 („December is critical“, #4711 do 12. 12., zavolat mu jako prvnímu) + existující Porada vedení ve 14:00."
            ),
            "guardrail": "Připomeňte poučení z #17: admin účet schránku Jany neviděl; přihlášená Jana prošla v Playgroundu v1 i v4 bez consent výzev.",
            "backup": "Pokud by se v Playgroundu objevila jakákoli žádost o schválení akce (do_action), okamžitě ji ZAMÍTNĚTE.",
        },
        {
            "id": "S10",
            "window": "25:30–28:45",
            "title": "Příplatek +58 512 Kč je menší než 1,5 dne penále #4711 (v4, 2/2)",
            "tab": "Tab 1 (2 kroky .frag) → Tab 6 (čtení živé odpovědi karel-v4)",
            "cue": (
                "Ukažte oba měřítkově čisté grafy (kapacita v ks nahoře, náklady v EUR dole): split 6 000 ks Tailwind (55 200 EUR) + 4 000 ks Litware "
                f"(39 200 EUR) = 94 400 EUR ({v4_czk} Kč při kurzu 24,380 z 11. 11.; v ověření Jany #17 dne 14. 11. s kurzem 24,425 z 13. 11. vyšlo "
                f"{v4_issue17_czk} Kč). Krok .frag 1: vícenáklad +2 400 EUR (+58 512 Kč) odpovídá jen 1,3 dne penále u #4711 (44 500 Kč/den) a chrání "
                "zakázku za 8,90 mil. Kč. Krok .frag 2: práh klesl na 21,19 Kč/EUR, schvaluje Pavel + písemný souhlas Fabrikamu. Poté ukažte živou odpověď v Tab 6!"
            ),
            "guardrail": "Vždy uvádějte datum platnosti kurzu ČNB — historický listopadový kurz nevydávejte za kurz dne 26. 11.",
            "backup": f"Cutoff 28:45 — {VERBATIM_BACKUP_DISCLOSURE} Run 11 / karel-v4:12 (361,4 s): split 6 000 + 4 000 = 94 400 EUR, Pavel, volat Klausovi prvnímu, 3 návrhy v textu.",
        },
        {
            "id": "S11",
            "window": "28:45–30:00",
            "title": "Tři neodeslané návrhy v odpovědi, 0× zápis do M365",
            "tab": "Tab 6 (spodní část karel-v4) ↔ Tab 1",
            "cue": (
                "Teprve po přečtení živé odpovědi v Playgroundu shrňte bezpečnostní hranici: karel-v4 nevytvořil drafty v Outlooku, neposlal Teams zprávu, "
                "nezaložil duplicitní schůzku ani nevystavil objednávku. Čte přes fetch/get_schema a zápisový do_action má require_approval: always (0× voláno). "
                "Všechny 3 návrhy (e-mail Klausovi, Teams Pavlovi, text k existující Poradě ve 14:00) čekají v odpovědi na rozhodnutí Jany."
            ),
            "guardrail": "Nikdy netvrďte, že agent sám odeslal e-mail nebo uložil koncept do M365.",
            "backup": "Ukažte text tří návrhů v odpovědi karel-v4 (nebo v označeném záznamu Run 11).",
        },
        {
            "id": "S12",
            "window": "30:00–32:00",
            "title": "Čtyři řízené konektory a ověřitelná stopa v Traces",
            "tab": "Tab 1 → Tab 7 (Microsoft Foundry Traces)",
            "cue": (
                "Na 8blokovém schématu ukažte modely oprávnění: fabric a work_iq běží přes delegovaný UserEntraToken Jany (OBO), foundry_iq přes Managed "
                "Identity projektu (kb-contoso-moravia) a web (web-iq) přes Keyed MCP. V Tab 7 (Traces) ukažte jen rychlý kontrast v0 (0 nástrojů) vs. v4 "
                "(work_iq fetch, do_action = 0; mcp_list_tools je pouze katalog, nikoli volání)."
            ),
            "guardrail": "Portálová proklikávací cesta v Traces je navržená a před generálkou neověřená; pokud portál některé pole nezobrazí, otevřeně to pojmenujte a opřete se o API evidenci Run 11/12.",
            "backup": "Při pomalém portálu zůstaňte u schématu na S12 a evidence docs/evidence/issue-13-run11/.",
        },
        {
            "id": "S13",
            "window": "32:00–35:00",
            "title": "Model píše česky už ve v0. Rozhodnutí přináší až kontext.",
            "tab": "Tab 1 (Závěr a Q&A / časová rezerva)",
            "cue": (
                "Závěrečná syntéza za 45 s: model píše česky už v bodě nula, ale obhajitelné rozhodnutí dává až spojení provozních čísel (Fabric IQ), "
                "smluv (Foundry IQ), datovaného webu (Web IQ) a živé komunikace lidí (Work IQ) s člověkem v řízení. Zbytek do 35:00 je rezerva a Q&A."
            ),
            "guardrail": "Při dotazech na stav přípravy buďte přesní: #17 (Jana v Playgroundu v1/v4 bez promptů) je ověřeno; #14 (živý běh demo_day ze zastavené kapacity, drží NEEDS-REVIEW a nesmí běžet v T-10) a #19 (záložní nahrávky + generálka) zatím hotové nejsou.",
            "backup": "Závěrečný snímek.",
        },
    ]


def render_presenter_guide(facts: DeckFacts) -> str:
    notes = _slide_presenter_notes(facts)
    sections: list[str] = []
    for n in notes:
        sections.append(
            f"### `{n['id']}` ({n['window']}) — {n['title']}\n"
            f"- **Aktivní okno / záložka:** {n['tab']}\n"
            f"- **Co říct a ukázat:** {n['cue']}\n"
            f"- **Hranice kontextu (anti-leak):** {n['guardrail']}\n"
            f"- **Záloha:** {n['backup']}\n"
        )
    joined_sections = "\n".join(sections)
    v3_czk = format_int_cs(facts.v3_cost_czk_at_historical_rate)
    v4_czk = format_int_cs(facts.v4_cost_czk_at_historical_rate)
    v4_issue17_czk = format_int_cs(facts.v4_cost_czk_at_issue17_rate)

    return f"""# Řečnický průvodce a scénář přechodů (`S01`–`S13`)

- **Prezentace:** `karel-microsoft-iq-prezentace.html` (samonosný offline soubor)
- **Druhá obrazovka pro notebook (volitelně):** `presenter-console.html` (odpočet 35 min, kopírování otázky, poznámky `S01`–`S13`, nouzové záznamy)
- **Celková stopáž:** **35:00** včetně živých ukázek v Microsoft Foundry, čekání na nástroje, kontroly `Traces` a rezervy
- **Datum příběhu:** `{facts.demo_date_cs}` (`{facts.company_name}`, `{facts.company_city}`, porada vedení `{facts.meeting_time}` v `{facts.meeting_location}`)

---

## 1. Příprava prohlížeče před vystoupením (profil **Jana Králová**)

> **Kritické pravidlo identity (`#17`):** Celý prohlížeč s Foundry Playgroundem musí být přihlášen jako **Jana Králová (`jana.kralova@...`)**, nikoli jako admin tenantu. Při testu 14. 11. admin účet oprávněně neviděl Janinu schránku ani Teams ve `Work IQ`, zatímco pod účtem Jany prošly v Playgroundu `karel-v1` i `karel-v4` bez dodatečných přihlašovacích či souhlasových výzev.

Otevřete v profilu Jany Králové **7 záložek v pevném pořadí**:
1. **Tab 1:** `karel-microsoft-iq-prezentace.html` (projekční plátno `16:9`)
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
- `→` / `Mezerník` — další krok (`.frag` pouze na `S05`, `S09`, `S10`) nebo další snímek
- `←` — zpět · `PageDown` / `PageUp` — přeskok celého snímku · `Home` / `End` — začátek / konec
- `O` — přehled všech 13 snímků (`Slides`) · `A` — přepnutí krokování / okamžitého zobrazení (`Animations`)
- `F` — celá obrazovka (`Full`) · tlačítko `Theme` — přepnutí `Dark` / `Light` podle osvětlení sálu · `PDF` — tisk 13 stran `16:9`

---

## 2. Pravidlo pro nouzový záložní režim

Záložní video nahrávky (`#19`) a finální generálka jsou samostatné navazující úkoly mimo tuto prezentaci. Pokud během živého vystoupení selže síť nebo služba a použijete uložený výstup z kvalifikovaných běhů (`docs/evidence/issue-13-run12/` pro `v0`–`v3`, `docs/evidence/issue-13-run11/` pro `v4`, případně budoucí nahrávku z `#19`), **řekněte publiku doslova**:

> **„{VERBATIM_BACKUP_DISCLOSURE}“**

**Referenční kurzy ČNB v evidenci (vždy uvádějte s datem platnosti):**
- Kvalifikované běhy `Run 12` (`v3`) a `Run 11` (`v4`) z `12. 11. 2026` použily kurz ČNB platný pro **`{facts.historical_cnb_date_cs}` = `24,380 Kč/EUR`** (`v3`: `{v3_czk} Kč`; `v4`: `{v4_czk} Kč`).
- Ruční ověření Playgroundu Janou v `#17` dne `14. 11. 2026` použilo kurz ČNB platný pro **`{facts.issue17_cnb_date_cs}` = `24,425 Kč/EUR`** (`v4`: `94 400 EUR = {v4_issue17_czk} Kč`).
- Živý běh dne `{facts.demo_date_cs}` načte přes `Web IQ` aktuálně platný kurz ČNB a uvede jeho datum.

---

## 3. Krokový průvodce po snímcích (`S01`–`S13`)

{joined_sections}
"""


def render_presenter_console(facts: DeckFacts) -> str:
    import html as html_mod
    import json

    notes = _slide_presenter_notes(facts)
    notes_json = json.dumps(notes, ensure_ascii=False, indent=2)
    question_escaped = html_mod.escape(facts.question)
    disclosure_escaped = html_mod.escape(VERBATIM_BACKUP_DISCLOSURE)
    v4_issue17_czk = format_int_cs(facts.v4_cost_czk_at_issue17_rate)

    return f"""<!DOCTYPE html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Řečnický pult — Microsoft IQ: Karel (S01–S13)</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #10141d;
    --panel: #182030;
    --panel-2: #202b40;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --warn: #fbbf24;
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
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
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 20px;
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
    grid-template-columns: 250px minmax(0, 1fr);
    gap: 20px;
  }}
  .slide-list {{
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}
  .slide-btn {{
    text-align: left;
    font-size: 13px;
    padding: 8px 10px;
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
    padding: 2px 6px;
    border-radius: 4px;
  }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Řečnický pult — Karel a dodávka, která nedorazí (S01–S13)</h1>
    <div style="font-size:13px;color:var(--muted)">Profil prohlížeče: <strong>Jana Králová</strong> · Stopáž celkem 35:00 · Oddělené okno pro notebook prezentujícího</div>
  </div>
  <div class="timer-box">
    <span class="timer-readout" id="timer">00:00 / 35:00</span>
    <button type="button" id="btn-start">Spustit / Pauza</button>
    <button type="button" id="btn-reset">Reset</button>
    <button type="button" id="btn-copy">Kopírovat otázku</button>
  </div>
</header>

<div class="layout">
  <nav class="slide-list" id="slide-nav" aria-label="Snímky S01 až S13"></nav>
  <main>
    <section class="card">
      <div class="meta" id="cur-meta"></div>
      <h2 style="margin:0 0 12px;font-size:24px" id="cur-title"></h2>
      <p><span class="label">Aktivní záložka / přechod</span><span id="cur-tab"></span></p>
      <p><span class="label">Co říct a ukázat</span><span id="cur-cue"></span></p>
      <div class="guardrail">
        <span class="label" style="color:var(--warn)">Hranice kontextu (neprozradit dříve)</span>
        <div id="cur-guardrail"></div>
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
        Poznámka ke kurzům ČNB: Run 12/11 (12. 11. 2026) použil kurz z 11. 11. 2026 = <code>24,380 Kč/EUR</code>;
        ověření Jany Králové v #17 (14. 11. 2026) použilo kurz z 13. 11. 2026 = <code>24,425 Kč/EUR</code> (94 400 EUR = {v4_issue17_czk} Kč).
      </p>
    </section>
  </main>
</div>

<!-- Static index list in HTML source so S01..S13 are verifiable even without JS -->
<noscript>
  <p>Snímky v průvodci: S01, S02, S03, S04, S05, S06, S07, S08, S09, S10, S11, S12, S13.</p>
</noscript>

<script>
(function () {{
  const NOTES = {notes_json};
  let idx = 0;
  const nav = document.getElementById("slide-nav");

  function render() {{
    const item = NOTES[idx];
    document.getElementById("cur-meta").textContent = item.id + " · Časové okno " + item.window;
    document.getElementById("cur-title").textContent = item.title;
    document.getElementById("cur-tab").textContent = item.tab;
    document.getElementById("cur-cue").textContent = item.cue;
    document.getElementById("cur-guardrail").textContent = item.guardrail;
    document.getElementById("cur-backup").textContent = item.backup;
    Array.from(nav.children).forEach((btn, i) => {{
      btn.setAttribute("aria-current", i === idx ? "true" : "false");
    }});
  }}

  NOTES.forEach((n, i) => {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "slide-btn";
    btn.textContent = n.id + " (" + n.window + ")";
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

    def replace_media_attr(match: re.Match[str]) -> str:
        attr, ref = match.group(1), match.group(2)
        if external_re.match(ref):
            return match.group(0)
        clean_ref = ref.split("?")[0].split("#")[0]
        ext = Path(clean_ref).suffix.lower()
        if ext not in media_types:
            return match.group(0)
        media_file = (assets_base_dir / clean_ref).resolve()
        return f'{attr}="{to_data_uri(media_file)}"'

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


def main() -> None:
    paths = build_deliverables()
    for key, path in paths.items():
        size_kb = path.stat().st_size / 1024
        print(f"{key}: {path.relative_to(REPO_ROOT)} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()


