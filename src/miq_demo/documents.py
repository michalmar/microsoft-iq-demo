"""Generator for the Czech scenario documents (#9; the purchase requisition was added in #10/#11), derived only from the scenario model.

    python3 -m miq_demo.documents [--out generated/documents] [--date YYYY-MM-DD] [--pdf]

DOCX and PDF output is byte-deterministic for a given scenario, DEMO_DATE and LibreOffice build: the PDFs
are converted from the DOCX files with LibreOffice, whose only varying bytes (timestamps and file ID) are
pinned afterwards. ``--no-pdf`` skips the PDFs (they need LibreOffice).
"""
from __future__ import annotations

import argparse
import os
import re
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
PURCHASE_REQUISITION = "05-nakupni-pozadavek-k200.docx"
FILENAMES = (FABRIKAM_CONTRACT, NORTHWIND_CONTRACT, DIRECTIVE, REGISTER, PURCHASE_REQUISITION)
PDF_FILENAMES = tuple(Path(n).with_suffix(".pdf").name for n in FILENAMES)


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


def purchase_requisition(s: Scenario) -> list[Block]:
    """The purchase demand only; supplier choice, price and approval are left to the agent and the directive."""
    doc, product = s.data["documents"], s.data["product"]
    issued = _doc_date(s, "purchase_requisition_offset_days")
    buyer = next(p for p in s.data["people"] if p["key"] == "lukas")
    return [
        ("title", f"Nákupní požadavek č. {doc['purchase_requisition_number'].format(year=issued.year)}"),
        ("p", f"{s.data['company']['name']} – oddělení nákupu – vystaveno dne {cz_date(issued)}"),
        ("table", ["Položka", "Údaj"], [
            ["Komponenta", product["component"]],
            ["Požadované množství", f"{num(s.purchase_units)}{NBSP}ks"],
            ["Důvod", f"Náhrada dodávek od {s.supplier(product['primary_supplier']).name} "
                      f"zpožděných o {product['delay_days']}{NBSP}dní"],
            ["Vystavil", f"{_full_names()[buyer['key']]}, vedoucí nákupu"],
        ]),
        ("p", "Dodavatel bude vybrán podle Registru kvalifikovaných dodavatelů a nákup schválen podle směrnice "
              f"{doc['directive_number']}."),
    ]


def build_documents(s: Scenario) -> dict[str, bytes]:
    specs = {
        FABRIKAM_CONTRACT: ("Rámcová kupní smlouva – Fabrikam Auto", fabrikam_contract),
        NORTHWIND_CONTRACT: ("Rámcová kupní smlouva – Northwind Connectors", northwind_contract),
        DIRECTIVE: ("Směrnice – Nouzové nákupy", emergency_directive),
        REGISTER: ("Registr kvalifikovaných dodavatelů", supplier_register),
        PURCHASE_REQUISITION: ("Nákupní požadavek – K-200", purchase_requisition),
    }
    return {name: build_docx(title, make(s)) for name, (title, make) in specs.items()}


_PDF_STAMP = re.compile(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d")
_PDF_DATE = re.compile(rb"D:\d{14}[+-Z]\d\d'\d\d'")
_PDF_ID = re.compile(rb"(/ID \[[^\]]*\])")
_PDF_CHECKSUM = re.compile(rb"(/DocChecksum /)([0-9A-Fa-f]+)")
_HEX32 = re.compile(rb"[0-9A-Fa-f]{32}")


def pin_pdf(pdf: bytes) -> bytes:
    """Replace the timestamps and file ID by constants of identical length (keeps xref offsets valid)."""
    pdf = _PDF_STAMP.sub(b"2000-01-01T00:00:00+00:00", pdf)
    pdf = _PDF_DATE.sub(b"D:20000101000000+00'00'", pdf)
    pdf = _PDF_CHECKSUM.sub(lambda m: m[1] + b"0" * len(m[2]), pdf)
    return _PDF_ID.sub(lambda m: _HEX32.sub(b"0" * 32, m[1]), pdf)


def build_pdfs(files: dict[str, bytes]) -> dict[str, bytes]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("LibreOffice (soffice) is required to generate the PDFs (or pass --no-pdf)")
    with tempfile.TemporaryDirectory() as tmp:
        src, out, profile = Path(tmp, "src"), Path(tmp, "out"), Path(tmp, "profile")
        src.mkdir()
        for name, data in files.items():
            (src / name).write_bytes(data)
        subprocess.run([soffice, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
                        "--outdir", str(out), *(str(src / n) for n in files)], check=True, capture_output=True)
        return {Path(n).with_suffix(".pdf").name: pin_pdf((out / Path(n).with_suffix(".pdf").name).read_bytes())
                for n in files}


def build_all(s: Scenario, pdf: bool = True) -> dict[str, bytes]:
    """The DOCX files and (unless ``pdf`` is false) their PDF renditions."""
    files = build_documents(s)
    if pdf:
        files |= build_pdfs(files)
    return files


def write_documents(s: Scenario, out: Path, pdf: bool = True) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = build_all(s, pdf)
    paths = []
    for name, data in files.items():
        path = out / name
        path.write_bytes(data)
        paths.append(path)
    return paths


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="miq_demo.documents", description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("generated/documents"))
    ap.add_argument("--date", default=os.environ.get("DEMO_DATE"), help="DEMO_DATE (default: scenario default)")
    ap.add_argument("--no-pdf", action="store_true", help="skip the PDF files (they need LibreOffice)")
    args = ap.parse_args(argv)
    s = load_scenario(date.fromisoformat(args.date) if args.date else None)
    for p in write_documents(s, args.out, pdf=not args.no_pdf):
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
