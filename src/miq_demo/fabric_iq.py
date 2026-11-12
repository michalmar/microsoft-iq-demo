"""Fabric IQ layer over the demo lakehouse: semantic model, ontology and the Czech data agent (issue #7).

Every item is built from a deterministic definition and upserted by display name: the first run creates it,
re-runs call ``updateDefinition`` with the same parts, so the pipeline can be re-run after scenario changes.
The data agent definition always carries identical ``draft`` and ``published`` stages, so it is published and
its MCP endpoint (``mcp_url``) is live after every run.

Run (admin, after ``fabric_provision``):
  python -m miq_demo.fabric_iq                 # upsert the three items, print ids + MCP endpoint
  python -m miq_demo.fabric_iq --ask           # also ask the canonical question over MCP and check the facts
  python -m miq_demo.fabric_iq --ask-only --config-dir ~/.azure-365-jana   # ask as another signed-in profile
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.fabric_client import API, FabricClient, FabricError, Response, az_token, urllib_http
from miq_demo.fabric_provision import LAKEHOUSE_NAME, WORKSPACE_NAME
from miq_demo.scenario import Scenario, load_scenario

SEMANTIC_MODEL_NAME = "sm_contoso_moravia"
ONTOLOGY_NAME = "onto_contoso_moravia"
AGENT_NAME = "da_contoso_moravia"
AGENT_DESCRIPTION = ("Data agent Contoso Moravia: ohrožené zákaznické objednávky, zásoby komponent, "
                     "dodavatelé a jejich alternativy (Fabric IQ).")
CHAIN = ("Dodavatel", "Komponenta", "Vyrobek", "Objednavka", "Zakaznik")
QUESTION = ("Northwind posouvá dodávky K-200 o 3 týdny. Které zákaznické objednávky jsou ohrožené, jaká je jejich "
            "celková hodnota a největší objednávka? Na kolik dní vystačí zásoby K-200 a jací jsou alternativní "
            "dodavatelé (OTIF, cena)?")

_NS = uuid.UUID("5f1f6d2e-7a39-4c0b-9b55-6d0f4a1e0c07")


@dataclass(frozen=True)
class Column:
    name: str
    kind: str  # string | int64 | double | dateTime
    description: str


def _c(name: str, kind: str, description: str) -> Column:
    return Column(name, kind, description)


TABLE_SCHEMA: dict[str, list[Column]] = {
    "dodavatele": [_c("dodavatel_id", "string", "Klíč dodavatele"), _c("nazev", "string", "Název dodavatele"),
                   _c("role", "string", "stávající = současný dodavatel, alternativa = možný náhradní dodavatel")],
    "komponenty": [_c("komponenta_id", "string", "Kód komponenty, např. K-200"), _c("nazev", "string", "Název komponenty"),
                   _c("jednotka", "string", "Měrná jednotka"),
                   _c("dodavatel_id", "string", "Pouze současný dodavatel komponenty, nikoli alternativy. Alternativní dodavatele "
                      "hledej podle dodavatele[role], bez spojení přes tento sloupec.")],
    "kusovnik": [_c("vyrobek_id", "string", "Kód hotového výrobku"), _c("vyrobek_nazev", "string", "Název výrobku"),
                 _c("komponenta_id", "string", "Komponenta potřebná pro výrobek"),
                 _c("mnozstvi_na_kus", "int64", "Počet komponent na jeden výrobek")],
    "objednavky_zakazniku": [_c("cislo_objednavky", "int64", "Číslo zákaznické objednávky"),
                             _c("zakaznik", "string", "Název zákazníka"), _c("vyrobek_id", "string", "Objednaný výrobek"),
                             _c("hodnota_czk", "int64", "Hodnota objednávky v Kč"),
                             _c("termin_dodani", "dateTime", "Smluvní termín dodání, nikoli filtr ohrožení. Pro textový výstup použij "
                                "FORMAT(..., \"d. m. yyyy\"), ne převod číselného sériového data."),
                             _c("stav", "string", "Stav objednávky")],
    "zasoby": [_c("komponenta_id", "string", "Komponenta na skladě"), _c("sklad_ks", "int64", "Zásoba na skladě v ks"),
               _c("spotreba_ks_denne", "int64", "Denní spotřeba ve výrobě v ks"),
               _c("pokryti_dnu", "int64", "Na kolik dní výroby vystačí zásoba"), _c("datum_stavu", "dateTime", "Datum stavu zásob")],
    "vykonnost_dodavatelu": [_c("dodavatel_id", "string", "Klíč dodavatele"),
                             _c("otif_procent", "int64", "Spolehlivost dodávek OTIF v %"),
                             _c("cena_eur_ks", "double", "Cena komponenty v EUR za kus"), _c("poznamka", "string", "Poznámka k ceně")],
    "udalosti_dodavatelu": [_c("udalost_id", "string", "Klíč události"), _c("dodavatel_id", "string", "Dodavatel, který událost oznámil"),
                            _c("komponenta_id", "string", "Zasažená komponenta"), _c("typ", "string", "Typ události"),
                            _c("cas_udalosti", "dateTime", "Kdy dodavatel událost oznámil"),
                            _c("zpozdeni_dni", "int64", "Zpoždění dodávek ve dnech"), _c("popis", "string", "Popis události")],
}
TABLE_DESCRIPTIONS = {
    "dodavatele": "Stávající i alternativní dodavatelé. Alternativy: role = alternativa; nefiltruj je přes "
                  "komponenty.dodavatel_id, který obsahuje pouze současného dodavatele.",
    "komponenty": "Nakupované komponenty; dodavatel_id označuje pouze současného dodavatele, nikoli alternativní dodavatele.",
    "kusovnik": "Kusovník: které komponenty jsou ve kterém výrobku.",
    "objednavky_zakazniku": "Otevřené zákaznické objednávky výrobků.",
    "zasoby": "Skladové zásoby komponent a jejich pokrytí ve dnech.",
    "vykonnost_dodavatelu": "OTIF a ceny dodavatelů (EUR/ks), bez vazby na komponentu. Pro alternativy použij měru "
                           "'Alternativní dodavatelé'; nespojuj je přes současného dodavatele komponenty.",
    "udalosti_dodavatelu": "Události u dodavatelů, např. zpoždění dodávek.",
}
# many-to-one, from the fact side to the lookup side
SM_RELATIONSHIPS = [
    ("komponenty", "dodavatel_id", "dodavatele", "dodavatel_id"),
    ("kusovnik", "komponenta_id", "komponenty", "komponenta_id"),
    ("objednavky_zakazniku", "vyrobek_id", "kusovnik", "vyrobek_id"),
    ("zasoby", "komponenta_id", "komponenty", "komponenta_id"),
    ("vykonnost_dodavatelu", "dodavatel_id", "dodavatele", "dodavatel_id"),
    ("udalosti_dodavatelu", "komponenta_id", "komponenty", "komponenta_id"),
]
_AT_RISK = "TREATAS(VALUES(udalosti_dodavatelu[komponenta_id]), kusovnik[komponenta_id])"
SM_MEASURES = {
    "objednavky_zakazniku": [
        ("Počet ohrožených objednávek", f"CALCULATE(COUNTROWS(objednavky_zakazniku), {_AT_RISK})", "0",
         "Počet ohrožených objednávek: výrobek obsahuje zasaženou komponentu. Použij tuto měru; "
         "ohrožení nezávisí na termínu dodání ani TODAY()."),
        ("Hodnota ohrožených objednávek (Kč)", f"CALCULATE(SUM(objednavky_zakazniku[hodnota_czk]), {_AT_RISK})", "#,0",
         "Hodnota ohrožených objednávek v Kč podle zasažené komponenty. Použij tuto měru, bez filtru termínu "
         "dodání nebo TODAY(); nesčítej spojení s kusovníkem."),
    ],
    "zasoby": [
        ("Pokrytí zásob (dny)", "DIVIDE(SUM(zasoby[sklad_ks]), SUM(zasoby[spotreba_ks_denne]))", "0",
         "Na kolik dní výroby vystačí zásoba"),
        ("Nedostatek (ks)", "MAX(0, MAX(udalosti_dodavatelu[zpozdeni_dni]) * SUM(zasoby[spotreba_ks_denne]) - SUM(zasoby[sklad_ks]))",
         "#,0", "Chybějící kusy za dobu zpoždění dodávek"),
    ],
    "vykonnost_dodavatelu": [
        ("Alternativní dodavatelé",
         'CONCATENATEX(FILTER(ALL(vykonnost_dodavatelu), RELATED(dodavatele[role]) = "alternativa"), '
         'RELATED(dodavatele[nazev]) & ": OTIF " & IF(ISBLANK(vykonnost_dodavatelu[otif_procent]), "neuvedeno", '
         'FORMAT(vykonnost_dodavatelu[otif_procent], "0") & " %") & ", cena " & FORMAT(vykonnost_dodavatelu[cena_eur_ks], "0.00") '
         '& " EUR/ks" & IF(vykonnost_dodavatelu[poznamka] <> "", " (" & vykonnost_dodavatelu[poznamka] & ")"), "; ")',
         "", "Použij pro alternativní dodavatele s OTIF a cenou. Měra ignoruje filtr komponenty; "
         "komponenty.dodavatel_id obsahuje pouze současného dodavatele, nikoli alternativy."),
    ],
}


def _guid(seed: str) -> str:
    return str(uuid.uuid5(_NS, seed))


def _id64(seed: str) -> str:
    v = int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8], "big") & ((1 << 63) - 1)
    return str(v or 1)


def _part(path: str, content: str | dict) -> dict:
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, indent=2)
    return {"path": path, "payload": base64.b64encode(text.encode("utf-8")).decode(), "payloadType": "InlineBase64"}


# ---------------------------------------------------------------- semantic model (TMDL, Direct Lake on OneLake)

_EXPR = "DirectLake - OneLake"


def _tmdl_table(table: str) -> str:
    out = [f"/// {TABLE_DESCRIPTIONS[table]}", f"table {table}", f"\tlineageTag: {_guid('sm:' + table)}",
           f"\tsourceLineageTag: [dbo].[{table}]", ""]
    for m_name, expr, fmt, desc in SM_MEASURES.get(table, []):
        out += [f"\t/// {desc}", f"\tmeasure '{m_name}' = {expr}"] + ([f"\t\tformatString: {fmt}"] if fmt else [])
        out += [f"\t\tlineageTag: {_guid(f'sm:{table}:m:{m_name}')}", ""]
    for c in TABLE_SCHEMA[table]:
        is_key = c.name.endswith("_id") or c.name == "cislo_objednavky"
        out += [f"\t/// {c.description}", f"\tcolumn {c.name}", f"\t\tdataType: {c.kind}"]
        if c.kind in ("int64", "double"):
            out.append("\t\tformatString: 0" if c.kind == "int64" else "\t\tformatString: 0.00")
        elif c.kind == "dateTime":
            out.append("\t\tformatString: Short Date")
        summarize = "sum" if c.kind in ("int64", "double") and not is_key else "none"
        out += [f"\t\tlineageTag: {_guid(f'sm:{table}:{c.name}')}", f"\t\tsourceLineageTag: {c.name}",
                f"\t\tsummarizeBy: {summarize}", f"\t\tsourceColumn: {c.name}", ""]
    out += [f"\tpartition {table} = entity", "\t\tmode: directLake", "\t\tsource",
            f"\t\t\tentityName: {table}", f"\t\t\texpressionSource: '{_EXPR}'", ""]
    return "\n".join(out)


def semantic_model_definition(workspace_id: str, lakehouse_id: str) -> dict:
    tables = list(TABLE_SCHEMA)
    model = "\n".join(["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
                       "\tsourceQueryCulture: en-US", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull",
                       "", f'annotation PBI_QueryOrder = ["{_EXPR}"]', ""] + [f"ref table {t}" for t in tables]) + "\n"
    expression = "\n".join([
        f"expression '{_EXPR}' =", "\t\tlet",
        f'\t\t    Source = AzureStorage.DataLake("https://onelake.dfs.fabric.microsoft.com/{workspace_id}/{lakehouse_id}", '
        "[HierarchicalNavigation=true])", "\t\tin", "\t\t    Source", f"\tlineageTag: {_guid('sm:expr')}", ""])
    rels = "\n".join(
        f"relationship {_guid(f'sm:rel:{ft}.{fc}')}\n\tfromColumn: {ft}.{fc}\n\ttoColumn: {tt}.{tc}\n"
        for ft, fc, tt, tc in SM_RELATIONSHIPS)
    return {"parts": [
        _part("definition.pbism", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/"
                                   "definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}}),
        _part("definition/database.tmdl", "database\n\tcompatibilityLevel: 1606\n"),
        _part("definition/model.tmdl", model),
        _part("definition/expressions.tmdl", expression),
        _part("definition/relationships.tmdl", rels),
        *[_part(f"definition/tables/{t}.tmdl", _tmdl_table(t)) for t in tables],
    ]}


# ---------------------------------------------------------------- ontology (Fabric IQ item definition, JSON format)

_VALUE_TYPES = {"string": "String", "int64": "BigInt", "double": "Double", "dateTime": "DateTime"}
# entity -> (key column, display column, [(table, [columns])]); the key column is bound in every table
ENTITIES: dict[str, tuple[str, str, list[tuple[str, list[str]]]]] = {
    "Dodavatel": ("dodavatel_id", "nazev", [("dodavatele", ["dodavatel_id", "nazev", "role"])]),
    "Komponenta": ("komponenta_id", "nazev", [("komponenty", ["komponenta_id", "nazev", "jednotka"])]),
    "Vyrobek": ("vyrobek_id", "vyrobek_nazev", [("kusovnik", ["vyrobek_id", "vyrobek_nazev"])]),
    "Objednavka": ("cislo_objednavky", "cislo_objednavky",
                   [("objednavky_zakazniku", ["cislo_objednavky", "hodnota_czk", "termin_dodani", "stav"])]),
    "Zakaznik": ("zakaznik", "zakaznik", [("objednavky_zakazniku", ["zakaznik"])]),
    "UdalostDodavatele": ("udalost_id", "typ", [("udalosti_dodavatelu", ["udalost_id", "typ", "cas_udalosti", "zpozdeni_dni", "popis"])]),
    # Fabric allows one static binding per entity type, so stock and supplier KPIs are their own entities
    "StavZasob": ("komponenta_id", "komponenta_id",
                  [("zasoby", ["komponenta_id", "sklad_ks", "spotreba_ks_denne", "pokryti_dnu", "datum_stavu"])]),
    "VykonnostDodavatele": ("dodavatel_id", "dodavatel_id",
                            [("vykonnost_dodavatelu", ["dodavatel_id", "otif_procent", "cena_eur_ks", "poznamka"])]),
}
# (name, source entity, target entity, table, source key column, target key column)
RELATIONSHIPS = [
    ("dodava", "Dodavatel", "Komponenta", "komponenty", "dodavatel_id", "komponenta_id"),
    ("je_soucasti", "Komponenta", "Vyrobek", "kusovnik", "komponenta_id", "vyrobek_id"),
    ("je_objednan", "Vyrobek", "Objednavka", "objednavky_zakazniku", "vyrobek_id", "cislo_objednavky"),
    ("pro_zakaznika", "Objednavka", "Zakaznik", "objednavky_zakazniku", "cislo_objednavky", "zakaznik"),
    ("oznamil", "Dodavatel", "UdalostDodavatele", "udalosti_dodavatelu", "dodavatel_id", "udalost_id"),
    ("zasahuje", "UdalostDodavatele", "Komponenta", "udalosti_dodavatelu", "udalost_id", "komponenta_id"),
    ("ma_zasobu", "Komponenta", "StavZasob", "zasoby", "komponenta_id", "komponenta_id"),
    ("ma_vykonnost", "Dodavatel", "VykonnostDodavatele", "vykonnost_dodavatelu", "dodavatel_id", "dodavatel_id"),
]


def _column(table: str, name: str) -> Column:
    return next(c for c in TABLE_SCHEMA[table] if c.name == name)


def ontology_definition(workspace_id: str, lakehouse_id: str, schema: str | None = None) -> dict:
    parts = [_part(".platform", {"metadata": {"type": "Ontology", "displayName": ONTOLOGY_NAME}}), _part("definition.json", "{}")]
    entity_ids: dict[str, str] = {}
    prop_ids: dict[tuple[str, str], str] = {}
    # sourceSchema only for schema-enabled lakehouses; otherwise Fabric resolves Tables/<schema>/<table> and fails
    source = lambda table: {"sourceType": "LakehouseTable", "workspaceId": workspace_id, "itemId": lakehouse_id,
                            "sourceTableName": table} | ({"sourceSchema": schema} if schema else {})
    for name, (key, display, bindings) in ENTITIES.items():
        eid = entity_ids[name] = _id64(f"entity:{name}")
        props = []
        for table, cols in bindings:
            for col in cols:
                if (name, col) not in prop_ids:
                    prop_ids[name, col] = _id64(f"prop:{name}:{col}")
                    props.append({"id": prop_ids[name, col], "name": col, "redefines": None, "baseTypeNamespaceType": None,
                                  "valueType": _VALUE_TYPES[_column(table, col).kind]})
        parts.append(_part(f"EntityTypes/{eid}/definition.json", {
            "id": eid, "namespace": "usertypes", "baseEntityTypeId": None, "name": name,
            "entityIdParts": [prop_ids[name, key]], "displayNamePropertyId": prop_ids[name, display],
            "namespaceType": "Custom", "visibility": "Visible", "properties": props, "timeseriesProperties": []}))
        for table, cols in bindings:
            bid = _guid(f"binding:{name}:{table}")
            parts.append(_part(f"EntityTypes/{eid}/DataBindings/{bid}.json", {"id": bid, "dataBindingConfiguration": {
                "dataBindingType": "NonTimeSeries",
                "propertyBindings": [{"sourceColumnName": c, "targetPropertyId": prop_ids[name, c]} for c in cols],
                "sourceTableProperties": source(table)}}))
    for rel, src, tgt, table, src_col, tgt_col in RELATIONSHIPS:
        rid = _id64(f"rel:{rel}")
        parts.append(_part(f"RelationshipTypes/{rid}/definition.json", {
            "namespace": "usertypes", "id": rid, "name": rel, "namespaceType": "Custom",
            "source": {"entityTypeId": entity_ids[src]}, "target": {"entityTypeId": entity_ids[tgt]}}))
        cid = _guid(f"ctx:{rel}")
        parts.append(_part(f"RelationshipTypes/{rid}/Contextualizations/{cid}.json", {
            "id": cid, "dataBindingTable": source(table),
            "sourceKeyRefBindings": [{"sourceColumnName": src_col, "targetPropertyId": prop_ids[src, ENTITIES[src][0]]}],
            "targetKeyRefBindings": [{"sourceColumnName": tgt_col, "targetPropertyId": prop_ids[tgt, ENTITIES[tgt][0]]}]}))
    return {"parts": parts}


# ---------------------------------------------------------------- data agent

INSTRUCTIONS = """Jsi datový analytik výrobce Contoso Moravia a.s. (Zlín). Odpovídej vždy česky, stručně a jen z dat.

Zdroje: všechna čísla (počty, hodnoty, zásoby, OTIF, ceny) zjišťuj ze sémantického modelu sm_contoso_moravia
filtrem komponenty[komponenta_id] (např. "K-200"); ontologii použij jen k vysvětlení vazeb mezi entitami.

Pojmy a výpočty:
- Ohrožené objednávky: otevřené zákaznické objednávky výrobků, které obsahují zasaženou komponentu
  (komponenta -> kusovnik -> výrobek -> objednavky_zakazniku); událost v udalosti_dodavatelu k tomu nepotřebuješ hledat
  zvlášť. Uveď počet, celkovou hodnotu a vyjmenuj objednávky s hodnotou a termínem; největší objednávku zvýrazni
  jako #číslo.
- Pokrytí zásob: zasoby.pokryti_dnu (= sklad_ks / spotreba_ks_denne), ve dnech.
- Nedostatek: zpozdeni_dni × spotreba_ks_denne − sklad_ks, v ks.
- Alternativní dodavatelé: dodavatele s rolí "alternativa" včetně OTIF (%) a ceny (EUR/ks) z vykonnost_dodavatelu
  a poznámky (např. cena včetně letecké přepravy).

Formát: částky v Kč česky v milionech se dvěma desetinnými místy (např. 1,23 mil. Kč), data jako 1. 2. 2026,
desetinná čárka.
Kapacity dodavatelů, smluvní podmínky ani jiné údaje, které v datech nejsou, si nevymýšlej - napiš, že v datech chybí."""

SM_SOURCE_INSTRUCTIONS = ("Počet a celkovou hodnotu ohrožených objednávek ber vždy z měr 'Počet ohrožených objednávek' a "
                          "'Hodnota ohrožených objednávek (Kč)' (nesčítej řádky sám - kusovník by je zdvojil); seznam objednávek "
                          "vypiš z objednavky_zakazniku. Ohrožená = výrobek obsahuje zasaženou komponentu; nezávisí na termínu "
                          "dodání, délce zpoždění ani na TODAY() - délka zpoždění ovlivní jen 'Nedostatek (ks)'. "
                          "Data vracej přes FORMAT(..., \"d. m. yyyy\"). Pro zásoby použij 'Pokrytí zásob (dny)' a 'Nedostatek (ks)'. "
                          "Alternativy jsou dodavatele[role] = \"alternativa\" s OTIF a cenou z vykonnost_dodavatelu; "
                          "dodavatele ani vykonnost_dodavatelu nefiltruj podle komponenty (alternativy na ni nemají vazbu).")
ONTOLOGY_SOURCE_INSTRUCTIONS = ("Ontologie Dodavatel -> Komponenta -> Vyrobek -> Objednavka -> Zakaznik; UdalostDodavatele "
                                "zasahuje Komponentu. Slouží k vysvětlení vazeb; pro počty, součty a hodnoty ji nepoužívej - "
                                "ty ber ze sémantického modelu.")
PUBLISH_DESCRIPTION = "Karel v1 – data Contoso Moravia (Fabric IQ)"


def _sm_elements() -> list[dict]:
    out = []
    for table, cols in TABLE_SCHEMA.items():
        children = [{"id": _guid(f"da:{table}:{c.name}"), "is_selected": True, "display_name": c.name,
                     "type": "semantic_model.column", "data_type": c.kind, "description": c.description} for c in cols]
        children += [{"id": _guid(f"da:{table}:m:{m}"), "is_selected": True, "display_name": m,
                      "type": "semantic_model.measure", "description": d} for m, _, _, d in SM_MEASURES.get(table, [])]
        out.append({"id": _guid(f"da:{table}"), "is_selected": True, "display_name": table, "type": "semantic_model.table",
                    "description": TABLE_DESCRIPTIONS[table], "children": children})
    return out


# DAX verified live via Power BI executeQueries against sm_contoso_moravia (6 / 21 620 000 / 5 days / Tailwind, Litware)
SM_FEWSHOTS = [
    ("Které zákaznické objednávky ohrožuje zpoždění komponenty K-200?",
     'EVALUATE CALCULATETABLE(SELECTCOLUMNS(objednavky_zakazniku, "cislo_objednavky", objednavky_zakazniku[cislo_objednavky], '
     '"zakaznik", objednavky_zakazniku[zakaznik], "hodnota_czk", objednavky_zakazniku[hodnota_czk], '
     '"termin_dodani", FORMAT(objednavky_zakazniku[termin_dodani], "d. m. yyyy")), komponenty[komponenta_id] = "K-200") '
     'ORDER BY [hodnota_czk] DESC'),
    # live trace: "posun o 21 dní" made NL2DAX invent termin_dodani <= TODAY() + 21 (0 orders)
    ("Dodavatel posouvá dodávky K-200 o 21 dní. Kolik objednávek je ohrožených, jaká je jejich hodnota a nedostatek?",
     'EVALUATE CALCULATETABLE(ROW("pocet_ohrozenych_objednavek", [Počet ohrožených objednávek], '
     '"hodnota_ohrozenych_czk", [Hodnota ohrožených objednávek (Kč)], "nedostatek_ks", [Nedostatek (ks)], '
     '"alternativni_dodavatele", [Alternativní dodavatelé]), komponenty[komponenta_id] = "K-200")'),
    ("Kolik objednávek je ohroženo výpadkem K-200, jaká je jejich hodnota a na kolik dní vystačí zásoby?",
     'EVALUATE CALCULATETABLE(ROW("pocet_objednavek", [Počet ohrožených objednávek], "hodnota_czk", '
     '[Hodnota ohrožených objednávek (Kč)], "pokryti_dnu", [Pokrytí zásob (dny)], "nedostatek_ks", [Nedostatek (ks)], '
     '"alternativni_dodavatele", [Alternativní dodavatelé]), '
     'komponenty[komponenta_id] = "K-200")'),
    # alternatives have no component link: never filter them by komponenta_id
    ("Jací jsou alternativní dodavatelé pro K-200 a jaké mají OTIF a cenu?",
     'EVALUATE SELECTCOLUMNS(FILTER(vykonnost_dodavatelu, RELATED(dodavatele[role]) = "alternativa"), '
     '"dodavatel", RELATED(dodavatele[nazev]), "otif_procent", vykonnost_dodavatelu[otif_procent], '
     '"cena_eur_ks", vykonnost_dodavatelu[cena_eur_ks], "poznamka", vykonnost_dodavatelu[poznamka])'),
]


def data_agent_definition(workspace_id: str, semantic_model_id: str, ontology_id: str, lakehouse_id: str) -> dict:
    # Preview runtime (fabric-data-agent-sdk enable_preview_runtime); published agents keep the publish-time runtime
    stage = {"$schema": "1.0.0", "aiInstructions": INSTRUCTIONS, "experimental": {"enableExperimentalFeatures": True}}
    sources = {
        f"semantic_model-{SEMANTIC_MODEL_NAME}": {
            "$schema": "1.0.0", "artifactId": semantic_model_id, "workspaceId": workspace_id, "displayName": SEMANTIC_MODEL_NAME,
            "type": "semantic_model", "userDescription": "Sémantický model nad lakehouse lh_contoso_moravia",
            "dataSourceInstructions": SM_SOURCE_INSTRUCTIONS, "elements": _sm_elements()},
        f"ontology-{ONTOLOGY_NAME}": {
            "$schema": "1.0.0", "artifactId": ontology_id, "workspaceId": workspace_id, "displayName": ONTOLOGY_NAME,
            "type": "ontology", "userDescription": "Ontologie dodavatelského řetězce Contoso Moravia",
            "dataSourceInstructions": ONTOLOGY_SOURCE_INSTRUCTIONS},
    }
    parts = [_part("Files/Config/data_agent.json", {"$schema": "2.1.0"}),
             _part("Files/Config/publish_info.json", {"$schema": "1.0.0", "description": PUBLISH_DESCRIPTION})]
    for stage_name in ("draft", "published"):
        parts.append(_part(f"Files/Config/{stage_name}/stage_config.json", stage))
        for folder, ds in sources.items():
            parts.append(_part(f"Files/Config/{stage_name}/{folder}/datasource.json", ds))
        parts.append(_part(f"Files/Config/{stage_name}/semantic_model-{SEMANTIC_MODEL_NAME}/fewshots.json", {
            "$schema": "1.0.0",
            "fewShots": [{"id": _guid(f"fewshot:{q}"), "question": q, "query": dax} for q, dax in SM_FEWSHOTS]}))
    return {"parts": parts}


def mcp_url(workspace_id: str, agent_id: str) -> str:
    return f"{API}/mcp/workspaces/{workspace_id}/dataagents/{agent_id}/agent"


# ---------------------------------------------------------------- idempotent upsert


@dataclass
class IqReport:
    steps: dict[str, str] = field(default_factory=dict)
    ids: dict[str, str] = field(default_factory=dict)
    answer: dict | None = None

    def to_json(self) -> str:
        return json.dumps({"steps": self.steps, "ids": self.ids, "answer": self.answer}, indent=2, ensure_ascii=False)


_ID_KEYS = {"semanticModels": "semanticModel", "ontologies": "ontology", "dataAgents": "dataAgent"}


def keep_portal_parts(existing: dict, generated: dict) -> dict:
    """Carry over semantic-model parts that only the portal writes (e.g. Prep for AI cultures/Copilot files).

    updateDefinition replaces the whole definition. Generated parts win; stale table parts and .platform are dropped;
    `ref cultureInfo` lines and portal-added model annotations (e.g. PBI_ProTooling) of the deployed model.tmdl are kept."""
    gen = {p["path"]: p for p in generated["parts"]}
    parts = list(generated["parts"])
    for p in existing.get("parts") or []:
        path = p["path"]
        if path == "definition/model.tmdl" and path in gen:
            model = base64.b64decode(gen[path]["payload"]).decode("utf-8")
            names = {l.split("=")[0].strip() for l in model.splitlines() if l.startswith("annotation ")}
            missing = [l for l in base64.b64decode(p["payload"]).decode("utf-8").splitlines()
                       if (l.startswith("ref cultureInfo ") and l not in model.splitlines())
                       or (l.startswith("annotation ") and l.split("=")[0].strip() not in names)]
            if missing:
                parts[parts.index(gen[path])] = _part(path, model.rstrip("\n") + "\n" + "\n".join(missing) + "\n")
        elif path not in gen and path != ".platform" and not path.startswith("definition/tables/"):
            parts.append(p)
    return {"parts": parts}


def _upsert(client: FabricClient, ws: str, kind: str, name: str, definition: dict, r: IqReport,
            description: str = "", merge: Callable[[dict, dict], dict] | None = None) -> str:
    existing = next((i for i in client.list(f"/workspaces/{ws}/{kind}") if i.get("displayName") == name), None)
    if existing is None:
        body = {"displayName": name, "definition": definition} | ({"description": description} if description else {})
        created = client.post(f"/workspaces/{ws}/{kind}", body)
        item_id = (created or {}).get("id") or next(
            i["id"] for i in client.list(f"/workspaces/{ws}/{kind}") if i.get("displayName") == name)
        r.steps[kind] = "created"
    else:
        item_id = existing["id"]
        if merge:
            current = client.post(f"/workspaces/{ws}/{kind}/{item_id}/getDefinition", {}) or {}
            definition = merge(current.get("definition") or {}, definition)
        client.post(f"/workspaces/{ws}/{kind}/{item_id}/updateDefinition", {"definition": definition})
        r.steps[kind] = "updated"
    r.ids[_ID_KEYS[kind]] = item_id
    return item_id


POWERBI = "https://api.powerbi.com/v1.0/myorg"
POWERBI_RESOURCE = "https://analysis.windows.net/powerbi/api"


def powerbi_framer(token: Callable[[], str], http: Http = urllib_http, poll_s: float = 5, attempts: int = 60) -> Callable[[str, str], str]:
    """Frame a Direct Lake model (Power BI dataset refresh); returns the final refresh status."""
    def frame(ws: str, sm: str) -> str:
        url = f"{POWERBI}/groups/{ws}/datasets/{sm}/refreshes"
        hdrs = lambda: {"Authorization": f"Bearer {token()}", "Content-Type": "application/json"}
        resp = http("POST", url, hdrs(), json.dumps({"type": "full"}).encode())
        if resp.status != 202:
            raise FabricError(resp.status, "POST", url, str(resp.body))
        for _ in range(attempts):
            time.sleep(poll_s)
            poll = http("GET", url + "?$top=1", hdrs(), None)
            if poll.status >= 300:
                raise FabricError(poll.status, "GET", url, json.dumps(poll.body, ensure_ascii=False) if poll.body else "")
            latest = (poll.body or {}).get("value") or [{}]
            status = latest[0].get("status", "Unknown")
            if status not in ("Unknown", "NotStarted", "InProgress"):
                if status != "Completed":
                    raise FabricError(500, "GET", url, json.dumps(latest[0]))
                return status
        raise FabricError(504, "GET", url, "Direct Lake framing did not finish")
    return frame


def ensure_iq(client: FabricClient, ws: str, lh: str, frame: Callable[[str, str], str] | None = None,
              lakehouse_schema: str | None = None) -> IqReport:
    r = IqReport()
    sm = _upsert(client, ws, "semanticModels", SEMANTIC_MODEL_NAME, semantic_model_definition(ws, lh), r,
                 merge=keep_portal_parts)
    if frame:
        r.steps["directLakeFraming"] = frame(ws, sm)
    onto = _upsert(client, ws, "ontologies", ONTOLOGY_NAME, ontology_definition(ws, lh, lakehouse_schema), r)
    agent = _upsert(client, ws, "dataAgents", AGENT_NAME, data_agent_definition(ws, sm, onto, lh), r, AGENT_DESCRIPTION)
    r.ids["workspace"], r.ids["lakehouse"], r.ids["mcp"] = ws, lh, mcp_url(ws, agent)
    return r


# ---------------------------------------------------------------- answer check


def _norm(text: str) -> str:
    return re.sub(r"[\u00a0\u202f ]", " ", text)


def answer_failures(answer: str, s: Scenario) -> list[str]:
    """Named story facts (ticket #7) missing from a data agent answer."""
    a = _norm(answer)
    low = a.lower()
    total_m = f"{s.at_risk_total_czk / 1_000_000:.2f}".replace(".", ",")  # 21,62
    total_full = f"{int(s.at_risk_total_czk):,}".replace(",", " ")  # 21 620 000
    count = len(s.at_risk_orders)
    words = {6: "šest", 5: "pět"}
    n = rf"(\b{count}\b|{words.get(count, '#')})"
    largest = max(s.at_risk_orders, key=lambda o: o.value_czk).id
    checks = {
        f"{count} at-risk orders": re.search(rf"{n}\s+(\w+\s+){{0,2}}objednáv|objednáv\w*\**\s*(:|je|celkem)\s*\**\s*{n}"
                                             rf"|objednáv\w*\**\s*:\s*[-*•]?\s*počet\s*:?\s*\**\s*{n}", low) is not None,
        f"{total_m} mil. Kč total": any(v in a for v in (total_m, total_m.replace(",", "."), total_full,
                                                         total_full.replace(" ", ""), total_full.replace(" ", ","))),
        f"order #{largest}": largest in a,
        f"stock covers {s.stock_cover_days} days": re.search(
            rf"(\b{s.stock_cover_days}\b|{words.get(s.stock_cover_days, '#')})\s*(pracovních\s+)?(dn|den|day)", low) is not None,
    }
    due = s.order(largest).due_date
    stated = re.search(rf"#?{largest}\b[^\n]{{0,80}}?\b(\d{{1,2}})\.\s*(\d{{1,2}})\.\s*(\d{{4}})", a)
    if stated:  # optional fact, but a stated date must be the real one (agents mis-convert serial dates)
        checks[f"order #{largest} due date {due.day}. {due.month}. {due.year}"] = \
            tuple(map(int, stated.groups())) == (due.day, due.month, due.year)
    alts = [x for x in s.suppliers if x.role == "alternative"]
    for x in alts:
        short = x.name.split()[0]
        at = low.find(short.lower())
        checks[f"{short} alternative"] = at >= 0
        if at < 0:
            continue
        nxt = [i for y in alts if y is not x and (i := low.find(y.name.split()[0].lower(), at + 1)) > at]
        seg = low[at:min(nxt + [at + 400])]
        if x.price_eur is not None:
            p1 = f"{x.price_eur:.2f}".replace(".", ",")
            variants = {p1, p1.rstrip("0").rstrip(","), p1.replace(",", ".")}
            checks[f"{short} price {p1} EUR"] = any(v in seg for v in variants)
        if x.otif_percent is not None:
            checks[f"{short} OTIF {x.otif_percent} %"] = re.search(rf"\b{x.otif_percent}\s*%", seg) is not None
        else:  # no OTIF in the data: a stated percentage is another supplier's value
            checks[f"{short} OTIF not stated (none in data)"] = re.search(r"otif[^\n%]{0,20}?\d+([,.]\d+)?\s*%", seg) is None
        for y in alts:
            if y is not x and y.price_eur is not None and y.price_eur != x.price_eur:
                q = f"{y.price_eur:.2f}".replace(".", ",")
                checks[f"{short} price not {q} EUR ({y.name.split()[0]}'s)"] = not any(
                    re.search(rf"(?<![\d,.]){re.escape(v)}(?![\d])", seg) for v in {q, q.replace(",", ".")})
    return [f"data agent answer misses {fact}" for fact, ok in checks.items() if not ok]


# ---------------------------------------------------------------- MCP client (streamable HTTP, JSON-RPC)

Http = Callable[[str, str, dict[str, str], bytes | None], Response]


def _rpc_result(resp: Response) -> dict:
    body = resp.body
    if isinstance(body, str):  # text/event-stream: take the last JSON-RPC message
        msgs = [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:") and line[5:].strip()]
        body = next((m for m in reversed(msgs) if "result" in m or "error" in m), {})
    if resp.status >= 300 or "error" in (body or {}):
        raise FabricError(resp.status, "MCP", "", json.dumps(body, ensure_ascii=False))
    return body.get("result", {})


def ask_mcp(url: str, token: str, question: str, http: Http = urllib_http,
            sleep: Callable[[float], None] = time.sleep, timeout: float = 600) -> str:
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json",
               "Accept": "application/json, text/event-stream"}
    seq = iter(range(1, 10_000))

    def call(method: str, params: dict | None = None, notify: bool = False) -> dict:
        msg = {"jsonrpc": "2.0", "method": method} | ({"params": params} if params is not None else {})
        if not notify:
            msg["id"] = next(seq)
        resp = http("POST", url, headers, json.dumps(msg).encode())
        if sid := resp.headers.get("mcp-session-id"):
            headers["Mcp-Session-Id"] = sid
        return {} if notify else _rpc_result(resp)

    def poll(method: str, params: dict, attempts: int = 5) -> dict:
        # tasks/get and tasks/result are idempotent reads: retry transient network / 5xx failures
        for i in range(attempts):
            try:
                return call(method, params)
            except (urllib.error.URLError, OSError, FabricError) as e:
                if i == attempts - 1 or (isinstance(e, FabricError) and e.status < 500):
                    raise
                sleep(5)
        raise AssertionError("unreachable")

    init = call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "miq-demo", "version": "0.1"}})
    if v := init.get("protocolVersion"):
        headers["MCP-Protocol-Version"] = v
    call("notifications/initialized", notify=True)
    tool = call("tools/list")["tools"][0]
    arg, schema = next(iter(tool["inputSchema"]["properties"].items()))
    # e.g. Foundry IQ knowledge_base_retrieve takes {"query_variants": [question]}
    value = [question] if schema.get("type") == "array" else question
    params = {"name": tool["name"], "arguments": {arg: value}}
    if (tool.get("execution") or {}).get("taskSupport") in ("optional", "required"):
        params["task"] = {"ttl": int(timeout * 1000)}  # MCP tasks: poll instead of one long request
    try:
        result = call("tools/call", params)
    except FabricError as e:
        # Foundry IQ KB MCP advertises taskSupport but has no task store: fall back to a plain call
        if "task" not in params or "Task-augmented requests are not supported" not in str(e):
            raise
        del params["task"]
        result = call("tools/call", params)
    deadline = time.monotonic() + timeout
    while task := result.get("task"):
        status = task.get("status")
        if status == "completed":
            result = poll("tasks/result", {"taskId": task["taskId"]})
            break
        if status not in ("working", "submitted"):  # failed / cancelled / input_required: nothing to wait for
            raise FabricError(500, "MCP", url, f"data agent task {task.get('taskId')} {status}: {task.get('statusMessage', '')}")
        if time.monotonic() > deadline:
            raise FabricError(408, "MCP", url, "data agent task did not finish in time")
        sleep(float(task.get("pollInterval", 3000)) / 1000)
        result = {"task": poll("tasks/get", {"taskId": task["taskId"]})}
    texts = [b.get("text", "") for b in result.get("content", []) if b.get("type") == "text"]
    if result.get("isError"):
        raise FabricError(500, "MCP", url, "\n".join(texts))
    return "\n".join(texts)


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", default=None)
    ap.add_argument("--ask", action="store_true", help="ask the canonical question over MCP and check the story facts")
    ap.add_argument("--ask-only", action="store_true", help="skip the upsert; only look up the agent and ask")
    ap.add_argument("--config-dir", help="az profile used for asking (default: the admin profile)")
    ap.add_argument("--question", default=QUESTION)
    args = ap.parse_args(argv)
    try:
        env = load_environment(Path.cwd())
        s = load_settings(env)
        account = current_account(s.azure_config_dir)
        verify_target(account)
        client = FabricClient(lambda resource: az_token(resource, s.azure_config_dir))
        ws = next((w["id"] for w in client.list("/workspaces") if w["displayName"] == WORKSPACE_NAME), None)
        lh = ws and next((i["id"] for i in client.list(f"/workspaces/{ws}/lakehouses") if i["displayName"] == LAKEHOUSE_NAME), None)
        if not lh:
            raise ConfigError(f"workspace {WORKSPACE_NAME!r} / lakehouse {LAKEHOUSE_NAME!r} missing; run miq_demo.fabric_provision first")
        if args.ask_only:
            r = IqReport()
            agent = next(i["id"] for i in client.list(f"/workspaces/{ws}/dataAgents") if i["displayName"] == AGENT_NAME)
            r.ids |= {"workspace": ws, "dataAgent": agent, "mcp": mcp_url(ws, agent)}
        else:
            schema = (client.get(f"/workspaces/{ws}/lakehouses/{lh}").get("properties") or {}).get("defaultSchema")
            r = ensure_iq(client, ws, lh, frame=powerbi_framer(lambda: az_token(POWERBI_RESOURCE, s.azure_config_dir)),
                          lakehouse_schema=schema)
        if args.ask or args.ask_only:
            cfg = args.config_dir or s.azure_config_dir
            asker = current_account(cfg)
            verify_target(asker)
            scenario = load_scenario(date.fromisoformat(args.date) if args.date else None)
            text = ask_mcp(r.ids["mcp"], az_token("https://api.fabric.microsoft.com", cfg), args.question)
            fails = answer_failures(text, scenario)
            r.answer = {"as": asker["user"]["name"], "question": args.question, "text": text, "missing": fails}
    except (ConfigError, FabricError, subprocess.CalledProcessError, StopIteration) as e:
        print(f"fabric IQ provisioning refused/failed: {e!r}", file=sys.stderr)
        return 2
    print(r.to_json())
    return 1 if r.answer and r.answer["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
