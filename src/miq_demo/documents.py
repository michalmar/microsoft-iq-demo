"""Generator for the four Czech contract documents (#9), derived only from the scenario model.

    python3 -m miq_demo.documents [--out generated/documents] [--date YYYY-MM-DD] [--pdf]

DOCX output is byte-deterministic for a given scenario and DEMO_DATE. ``--pdf`` additionally converts
the DOCX files with LibreOffice (for reading/printing; PDFs are not part of the determinism guarantee).
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from miq_demo.docx_writer import Block, build_docx
from miq_demo.scenario import Scenario, load_scenario

NBSP = "\u00a0"

FABRIKAM_CONTRACT = "01-ramcova-smlouva-fabrikam.docx"
NORTHWIND_CONTRACT = "02-smlouva-northwind.docx"
DIRECTIVE = "03-smernice-nouzove-nakupy.docx"
REGISTER = "04-registr-kvalifikovanych-dodavatelu.docx"
FILENAMES = (FABRIKAM_CONTRACT, NORTHWIND_CONTRACT, DIRECTIVE, REGISTER)


def num(value: Decimal | int, decimals: int | None = None) -> str:
    """Czech number: NBSP thousands separator, decimal comma; trailing zeros dropped unless fixed."""
    d = Decimal(value)
    if decimals is None:
        decimals = max(-d.normalize().as_tuple().exponent, 0)
    text = f"{d:,.{decimals}f}".replace(",", NBSP).replace(".", ",")
    return text


def czk(value: Decimal | int) -> str:
    return f"{num(value)}{NBSP}Kč"


def eur(value: Decimal | int, decimals: int | None = None) -> str:
    return f"{num(value, decimals)}{NBSP}€"


def pct(value: Decimal | str | int) -> str:
    return f"{num(Decimal(value))}{NBSP}%"


def cz_date(d: date) -> str:
    return f"{d.day}.{NBSP}{d.month}.{NBSP}{d.year}"


def _full_names() -> dict[str, str]:
    from miq_demo.identities import PERSONAS
    return {p.alias.split(".")[0]: f"{p.given_name} {p.surname}" for p in PERSONAS}


def _party(s: Scenario) -> str:
    c = s.data["company"]
    return f"{c['name']}, {c['city']}"


def _doc_date(s: Scenario, key: str) -> date:
    return s.demo_date + timedelta(days=s.data["documents"][key])


def fabrikam_contract(s: Scenario) -> list[Block]:
    doc, c = s.data["documents"], s.data["contract"]
    customer = next(x for x in s.data["customers"] if x["key"] == "fabrikam")
    order = s.order(c["penalty_order"])
    hours = c["notice_hours"]
    rate, cap = Decimal(c["penalty_rate_per_day_percent"]), Decimal(c["penalty_cap_percent"])
    approved = [x for x in s.suppliers if x.role == "current" or x.approved_second_source]
    orders = [o for o in s.orders if o.customer == "fabrikam"]
    return [
        ("title", f"Rámcová kupní smlouva č. {doc['fabrikam_contract_number']}"),
        ("p", f"uzavřená dne {cz_date(_doc_date(s, 'fabrikam_signed_offset_days'))} mezi smluvními stranami:"),
        ("li", f"{_party(s)} (dále jen „Dodavatel“),"),
        ("li", f"{customer['name']} (dále jen „Odběratel“), kontaktní osoba: {customer['contact']}."),
        ("h1", "Čl. I – Předmět smlouvy"),
        ("p", f"Dodavatel se zavazuje dodávat Odběrateli sestavy obsahující konektory {s.data['product']['component']} "
              "na základě jednotlivých objednávek Odběratele a v termínech v nich uvedených."),
        ("h1", "Čl. II – Oznámení o zpoždění dodávky"),
        ("p", f"Hrozí-li zpoždění dodávky, je Dodavatel povinen informovat Odběratele písemně nejpozději "
              f"do {hours}{NBSP}hodin od okamžiku, kdy se o příčině zpoždění dozvěděl."),
        ("h1", "Čl. III – Smluvní pokuta"),
        ("p", f"Při prodlení s dodávkou zaplatí Dodavatel Odběrateli smluvní pokutu ve výši {pct(rate)} z hodnoty "
              f"opožděné objednávky za každý započatý den prodlení, nejvýše však {pct(cap)} z hodnoty této objednávky."),
        ("p", f"Příklad: u objednávky č.{NBSP}{order.id} v hodnotě {czk(order.value_czk)} činí pokuta "
              f"{czk(s.penalty_per_day_czk)} za den a nejvýše {czk(s.penalty_cap_czk)}."),
        ("h1", "Čl. IV – Schválení poddodavatelé"),
        ("p", "Dodavatel smí pro výrobu konektorů využít pouze následující schválené poddodavatele:"),
        ("table", ["Poddodavatel", "Postavení"],
         [[x.name, "stávající dodavatel" if x.role == "current" else "schválený druhý zdroj"] for x in approved]),
        ("p", "Využití jiného poddodavatele vyžaduje předchozí písemný souhlas Odběratele."),
        ("h1", "Příloha 1 – Otevřené objednávky Odběratele"),
        ("table", ["Číslo objednávky", "Hodnota", "Termín dodání"],
         [[o.id, czk(o.value_czk), cz_date(o.due_date)] for o in orders]),
    ]


def northwind_contract(s: Scenario) -> list[Block]:
    doc = s.data["documents"]
    supplier = s.supplier("northwind")
    hours = s.data["northwind_contract"]["force_majeure_proof_hours"]
    return [
        ("title", f"Rámcová kupní smlouva č. {doc['northwind_contract_number']}"),
        ("p", f"uzavřená dne {cz_date(_doc_date(s, 'northwind_signed_offset_days'))} mezi smluvními stranami:"),
        ("li", f"{_party(s)} (dále jen „Odběratel“),"),
        ("li", f"{supplier.name} (dále jen „Dodavatel“)."),
        ("h1", "Čl. I – Předmět smlouvy"),
        ("p", f"Dodavatel se zavazuje dodávat Odběrateli konektory {s.data['product']['component']} "
              "v množství a termínech určených objednávkami Odběratele."),
        ("h1", "Čl. II – Zpoždění dodávky"),
        ("p", "Dodavatel je povinen Odběratele neprodleně písemně informovat o každém zpoždění dodávky "
              "a o jeho předpokládané délce."),
        ("h1", "Čl. III – Vyšší moc"),
        ("p", "Za vyšší moc se považuje zejména požár, povodeň nebo jiná mimořádná událost, kterou Dodavatel nemohl "
              "předvídat ani odvrátit."),
        ("p", f"Dodavatel, který se zpoždění dodávky z důvodu vyšší moci zprošťuje odpovědnosti, je povinen "
              f"existenci vyšší moci doložit Odběrateli nejpozději do {hours}{NBSP}hodin od oznámení zpoždění. "
              "Nebude-li důkaz v této lhůtě předložen, nemá Dodavatel nárok na zproštění odpovědnosti."),
    ]


def emergency_directive(s: Scenario) -> list[Block]:
    doc = s.data["documents"]
    names = _full_names()
    cfo = next(p for p in s.data["people"] if p["role"] == "CFO")
    deputy = next(p for p in s.data["people"] if p["role"] == "Zástupce CFO")
    buyer = next(p for p in s.data["people"] if p["key"] == "lukas")
    limit = Decimal(s.data["directive"]["cfo_approval_above_czk"])
    return [
        ("title", f"Směrnice {doc['directive_number']} – Nouzové nákupy"),
        ("p", f"{s.data['company']['name']} – účinnost od {cz_date(_doc_date(s, 'directive_effective_offset_days'))}"),
        ("h1", "Čl. 1 – Účel"),
        ("p", "Směrnice stanoví postup při nouzovém nákupu materiálu, jehož nedostatek ohrožuje plnění zakázek "
              "zákazníků nebo plynulost výroby."),
        ("h1", "Čl. 2 – Schvalování"),
        ("li", f"Nouzový nákup do hodnoty {czk(limit)} včetně schvaluje vedoucí nákupu ({names[buyer['key']]})."),
        ("li", f"Nouzový nákup nad {czk(limit)} vyžaduje předchozí schválení finančního ředitele "
               f"(CFO, {names[cfo['key']]})."),
        ("li", f"V nepřítomnosti CFO schvaluje nákupy nad {czk(limit)} jeho zástupce "
               f"({names[deputy['key']]}, {deputy['role']})."),
        ("h1", "Čl. 3 – Přepočet cizí měny"),
        ("p", "Hodnota nákupu v cizí měně se pro účely limitu přepočítává kurzem České národní banky "
              "platným v den podání žádosti o schválení."),
        ("h1", "Čl. 4 – Výběr dodavatele"),
        ("p", "Nouzový nákup se přednostně realizuje u dodavatele uvedeného v Registru kvalifikovaných dodavatelů. "
              "Nákup u dodavatele, který je schváleným druhým zdrojem, nevyžaduje další kvalifikační řízení."),
    ]


def supplier_register(s: Scenario) -> list[Block]:
    doc = s.data["documents"]
    rows = []
    for x in s.suppliers:
        if x.role == "current":
            status, second = "Kvalifikovaný – stávající dodavatel", "—"
        elif x.approved_second_source:
            status, second = "Kvalifikovaný", "Ano"
        else:
            status, second = "Kvalifikovaný – pouze nouzový nákup", "Ne"
        rows.append([x.name, status,
                     f"{x.otif_percent}{NBSP}%" if x.otif_percent is not None else "—",
                     f"{eur(x.price_eur, 2)}/ks" if x.price_eur is not None else "—",
                     second])
    return [
        ("title", "Registr kvalifikovaných dodavatelů"),
        ("p", f"{s.data['company']['name']} – komponenta {s.data['product']['component']} – "
              f"stav ke dni {cz_date(_doc_date(s, 'register_review_offset_days'))}"),
        ("table", ["Dodavatel", "Stav kvalifikace", "OTIF", "Cena", "Schválený druhý zdroj"], rows),
        ("p", f"Cena dodavatele {s.supplier('litware').name} zahrnuje leteckou přepravu."),
    ]


def build_documents(s: Scenario) -> dict[str, bytes]:
    specs = {
        FABRIKAM_CONTRACT: ("Rámcová kupní smlouva – Fabrikam Auto", fabrikam_contract),
        NORTHWIND_CONTRACT: ("Rámcová kupní smlouva – Northwind Connectors", northwind_contract),
        DIRECTIVE: ("Směrnice – Nouzové nákupy", emergency_directive),
        REGISTER: ("Registr kvalifikovaných dodavatelů", supplier_register),
    }
    return {name: build_docx(title, make(s)) for name, (title, make) in specs.items()}


def write_documents(s: Scenario, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, data in build_documents(s).items():
        path = out / name
        path.write_bytes(data)
        paths.append(path)
    return paths


def convert_pdfs(docx_paths: list[Path], out: Path) -> list[Path]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("LibreOffice (soffice) is required for --pdf")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([soffice, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
                        "--outdir", str(out), *map(str, docx_paths)], check=True, capture_output=True)
    return [out / p.with_suffix(".pdf").name for p in docx_paths]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="miq_demo.documents", description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("generated/documents"))
    ap.add_argument("--date", default=os.environ.get("DEMO_DATE"), help="DEMO_DATE (default: scenario default)")
    ap.add_argument("--pdf", action="store_true", help="also convert to PDF with LibreOffice")
    args = ap.parse_args(argv)
    s = load_scenario(date.fromisoformat(args.date) if args.date else None)
    paths = write_documents(s, args.out)
    if args.pdf:
        paths += convert_pdfs(paths, args.out)
    for p in paths:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
