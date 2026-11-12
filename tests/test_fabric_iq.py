import base64
import csv
import io
import json
import uuid
import re
import unittest
from datetime import date

from miq_demo.fabric_data import TABLES, generate_csvs
from miq_demo.fabric_iq import (
    AGENT_NAME,
    CHAIN,
    ONTOLOGY_NAME,
    SEMANTIC_MODEL_NAME,
    SM_MEASURES,
    TABLE_DESCRIPTIONS,
    TABLE_SCHEMA,
    answer_failures,
    data_agent_definition,
    ask_mcp,
    ensure_iq,
    mcp_url,
    ontology_definition,
    semantic_model_definition,
)
from miq_demo.scenario import load_scenario

WS, LH = "ws-1", "lh-1"
S = load_scenario(date(2026, 11, 26))


def parts(definition):
    return {p["path"]: base64.b64decode(p["payload"]).decode("utf-8") for p in definition["parts"]}


class SchemaTest(unittest.TestCase):
    def test_semantic_schema_matches_every_generated_lakehouse_column(self):
        csvs = generate_csvs(S)
        for table in TABLES:
            header = next(csv.reader(io.StringIO(csvs[table])))
            self.assertEqual([c.name for c in TABLE_SCHEMA[table]], header,
                             f"semantic model/ontology columns drifted from lakehouse table {table}")


class SemanticModelTest(unittest.TestCase):
    def setUp(self):
        self.p = parts(semantic_model_definition(WS, LH))

    def test_all_seven_tables_are_direct_lake_over_the_demo_lakehouse(self):
        for table in TABLES:
            tmdl = self.p[f"definition/tables/{table}.tmdl"]
            self.assertIn("mode: directLake", tmdl, table)
            self.assertIn(f"entityName: {table}", tmdl)
        self.assertIn(f"https://onelake.dfs.fabric.microsoft.com/{WS}/{LH}", self.p["definition/expressions.tmdl"])

    def test_relationships_follow_the_supply_chain(self):
        rel = self.p["definition/relationships.tmdl"]
        for frm, to in [("komponenty.dodavatel_id", "dodavatele.dodavatel_id"),
                        ("kusovnik.komponenta_id", "komponenty.komponenta_id"),
                        ("objednavky_zakazniku.vyrobek_id", "kusovnik.vyrobek_id"),
                        ("zasoby.komponenta_id", "komponenty.komponenta_id")]:
            self.assertIn(f"fromColumn: {frm}\n\ttoColumn: {to}", rel)

    def test_story_measures_exist(self):
        orders = self.p["definition/tables/objednavky_zakazniku.tmdl"]
        self.assertIn("measure 'Počet ohrožených objednávek'", orders)
        self.assertIn("measure 'Hodnota ohrožených objednávek (Kč)'", orders)
        stock = self.p["definition/tables/zasoby.tmdl"]
        self.assertIn("measure 'Pokrytí zásob (dny)'", stock)
        self.assertIn("measure 'Nedostatek (ks)'", stock)

    def test_definition_is_deterministic(self):
        self.assertEqual(semantic_model_definition(WS, LH), semantic_model_definition(WS, LH))

    def test_query_guidance_is_in_native_model_descriptions(self):
        orders = self.p["definition/tables/objednavky_zakazniku.tmdl"]
        for name in ("Počet ohrožených objednávek", "Hodnota ohrožených objednávek (Kč)"):
            desc = next(desc for measure, _, _, desc in SM_MEASURES["objednavky_zakazniku"] if measure == name)
            self.assertIn("TODAY()", desc)
            self.assertIn(f"\t/// {desc}\n\tmeasure '{name}'", orders)
        components = self.p["definition/tables/komponenty.tmdl"]
        self.assertIn("Pouze současný dodavatel komponenty, nikoli alternativy", components)
        suppliers = self.p["definition/tables/dodavatele.tmdl"]
        self.assertIn("nefiltruj je přes komponenty.dodavatel_id", suppliers)
        self.assertIn('FORMAT(..., "d. m. yyyy")', orders)

    def test_native_query_guidance_fits_the_first_200_characters(self):
        descriptions = [
            *TABLE_DESCRIPTIONS.values(),
            *(c.description for cols in TABLE_SCHEMA.values() for c in cols),
            *(desc for measures in SM_MEASURES.values() for _, _, _, desc in measures),
        ]
        for desc in descriptions:
            self.assertLessEqual(len(desc), 200, desc)


class SemanticModelCultureTest(unittest.TestCase):
    def test_model_culture_is_en_us_so_the_data_agent_can_generate_dax(self):
        # live Fabric: with culture cs-CZ the data agent's NL2DAX never produced a query; en-US answers correctly.
        # Czech stays in names, descriptions and agent instructions.
        model = parts(semantic_model_definition(WS, LH))["definition/model.tmdl"]
        self.assertIn("\tculture: en-US", model)
        self.assertNotIn("cs-CZ", model)


class OntologyTest(unittest.TestCase):
    def setUp(self):
        self.p = parts(ontology_definition(WS, LH))
        self.entities = {json.loads(v)["id"]: json.loads(v) for k, v in self.p.items()
                         if re.fullmatch(r"EntityTypes/\d+/definition\.json", k)}
        self.by_name = {e["name"]: e for e in self.entities.values()}
        self.rels = [json.loads(v) for k, v in self.p.items() if re.fullmatch(r"RelationshipTypes/\d+/definition\.json", k)]

    def test_chain_dodavatel_komponenta_vyrobek_objednavka_zakaznik(self):
        self.assertEqual(CHAIN, ("Dodavatel", "Komponenta", "Vyrobek", "Objednavka", "Zakaznik"))
        edges = {(self.entities[r["source"]["entityTypeId"]]["name"], self.entities[r["target"]["entityTypeId"]]["name"])
                 for r in self.rels}
        for a, b in zip(CHAIN, CHAIN[1:]):
            self.assertIn((a, b), edges, f"ontology misses {a} → {b}")

    def test_ids_and_names_follow_the_ontology_definition_rules(self):
        self.assertEqual(json.loads(self.p[".platform"])["metadata"], {"type": "Ontology", "displayName": ONTOLOGY_NAME})
        self.assertEqual(self.p["definition.json"], "{}")
        for e in self.entities.values():
            self.assertRegex(e["name"], r"^[a-zA-Z][a-zA-Z0-9_-]{0,127}$")
            self.assertTrue(0 < int(e["id"]) < 2 ** 63)
            props = {p["id"] for p in e["properties"]}
            self.assertTrue(set(e["entityIdParts"]) <= props and e["displayNamePropertyId"] in props)
            for p in e["properties"]:
                self.assertIn(p["valueType"], {"String", "Boolean", "DateTime", "BigInt", "Double", "Object"})

    def test_every_property_is_bound_to_a_lakehouse_table(self):
        bound = {}
        for k, v in self.p.items():
            m = re.fullmatch(r"EntityTypes/(\d+)/DataBindings/[0-9a-f-]{36}\.json", k)
            if m:
                cfg = json.loads(v)["dataBindingConfiguration"]
                src = cfg["sourceTableProperties"]
                self.assertEqual((src["sourceType"], src["workspaceId"], src["itemId"]), ("LakehouseTable", WS, LH))
                self.assertIn(src["sourceTableName"], TABLES)
                bound.setdefault(m.group(1), set()).update(b["targetPropertyId"] for b in cfg["propertyBindings"])
        for e in self.entities.values():
            self.assertEqual(bound.get(e["id"]), {p["id"] for p in e["properties"]}, f"{e['name']} has unbound properties")

    def test_source_schema_only_for_schema_enabled_lakehouses(self):
        # live Fabric: graph refresh looked for Tables/dbo/<table> (PathNotFound) in a lakehouse without schemas
        def schemas(defn):
            out = set()
            for k, v in parts(defn).items():
                j = json.loads(v) if k.endswith(".json") and v.startswith("{") else {}
                src = (j.get("dataBindingConfiguration") or {}).get("sourceTableProperties") or j.get("dataBindingTable")
                if src:
                    out.add(src.get("sourceSchema"))
            return out
        self.assertEqual(schemas(ontology_definition(WS, LH)), {None})
        self.assertEqual(schemas(ontology_definition(WS, LH, schema="dbo")), {"dbo"})

    def test_each_entity_has_exactly_one_static_binding(self):
        # live Fabric: "Only one static (NonTimeSeries) mapping is allowed per entity type"
        for e in self.entities.values():
            bindings = [k for k in self.p if k.startswith(f"EntityTypes/{e['id']}/DataBindings/")]
            self.assertEqual(len(bindings), 1, e["name"])

    def test_every_relationship_is_contextualized_by_entity_keys(self):
        for r in self.rels:
            ctx = [json.loads(v) for k, v in self.p.items() if k.startswith(f"RelationshipTypes/{r['id']}/Contextualizations/")]
            self.assertEqual(len(ctx), 1, r["name"])
            src, tgt = self.entities[r["source"]["entityTypeId"]], self.entities[r["target"]["entityTypeId"]]
            self.assertEqual([b["targetPropertyId"] for b in ctx[0]["sourceKeyRefBindings"]], src["entityIdParts"])
            self.assertEqual([b["targetPropertyId"] for b in ctx[0]["targetKeyRefBindings"]], tgt["entityIdParts"])


class DataAgentTest(unittest.TestCase):
    def setUp(self):
        self.p = parts(data_agent_definition(WS, "sm-1", "onto-1", LH))

    def test_semantic_model_source_has_verified_dax_fewshots_in_both_stages(self):
        # live Fabric: without examples the agent filtered by supplier name and got blank measures
        shots = {k: json.loads(v) for k, v in self.p.items() if k.endswith("/fewshots.json")}
        self.assertEqual({k.split("/")[2] for k in shots}, {"draft", "published"})
        for k, f in shots.items():
            self.assertTrue(k.split("/")[3].startswith("semantic_model-"), k)
            self.assertEqual(f["$schema"], "1.0.0")
            self.assertGreaterEqual(len(f["fewShots"]), 3)
            for shot in f["fewShots"]:
                uuid.UUID(shot["id"])
                self.assertTrue(shot["question"] and shot["query"].startswith("EVALUATE"))
            joined = " ".join(x["query"] for x in f["fewShots"])
            kpi = next(x["query"] for x in f["fewShots"] if "Počet ohrožených objednávek" in x["query"])
            self.assertIn("[Alternativní dodavatelé]", kpi, "one query must also return the alternatives")
            alt = next(x["query"] for x in f["fewShots"] if "alternativa" in x["query"])
            self.assertNotIn("komponenta_id", alt, "alternatives have no component link")
            for needle in ("Počet ohrožených objednávek", "Pokrytí zásob (dny)", 'RELATED(dodavatele[role]) = "alternativa"',
                           'komponenty[komponenta_id] = "K-200"'):
                self.assertIn(needle, joined)

    def test_instructions_do_not_hint_the_expected_answer(self):
        # the live answer must come from retrieval, not from values embedded in the agent's instructions
        cfg = " ".join(v for k, v in self.p.items() if k.endswith(("stage_config.json", "datasource.json")))
        largest = max(S.at_risk_orders, key=lambda o: o.value_czk)
        hints = [f"{S.at_risk_total_czk / 1_000_000:.2f}".replace(".", ","), largest.id,
                 f"{largest.value_czk / 1_000_000:.1f}".replace(".", ","), "Tailwind", "Litware", "9,20", "9,80"]
        for hint in hints:
            self.assertNotIn(hint, cfg)

    def test_at_risk_definition_is_not_reinterpreted_as_a_due_date_window(self):
        # live trace: the planner rephrased "posun o 3 týdny" to "ohrožená posunem o 21 dní" and NL2DAX
        # invented termin_dodani <= TODAY() + 21, returning 0 at-risk orders instead of the model measure
        ds = next(json.loads(v) for k, v in self.p.items()
                  if k.startswith("Files/Config/published/semantic_model-") and k.endswith("datasource.json"))
        self.assertIn("TODAY", ds["dataSourceInstructions"])
        shots = json.loads(next(v for k, v in self.p.items() if k.endswith("published/" + k.split("published/")[-1])
                                and k.endswith("fewshots.json")))["fewShots"]
        delay = [s for s in shots if "21 dní" in s["question"]]
        self.assertTrue(delay, "a fewshot must cover the delay-in-days wording")
        for s in delay:
            self.assertIn("[Počet ohrožených objednávek]", s["query"])
        for s in shots:
            self.assertNotIn("TODAY", s["query"])

    def test_fewshot_dates_are_formatted_not_serial_numbers(self):
        # live trace: termin_dodani came back as 46368 and the model mis-converted it to 18. 12.
        shots = json.loads(next(v for k, v in self.p.items() if k.endswith("published/" + k.split("published/")[-1])
                                and k.endswith("fewshots.json")))["fewShots"]
        orders = next(s["query"] for s in shots if "cislo_objednavky" in s["query"])
        self.assertIn('FORMAT(objednavky_zakazniku[termin_dodani], "d. m. yyyy")', orders)

    def test_draft_and_published_stages_are_identical_and_czech(self):
        draft = {k.replace("/draft/", "/"): v for k, v in self.p.items() if "/draft/" in k}
        published = {k.replace("/published/", "/"): v for k, v in self.p.items() if "/published/" in k}
        self.assertEqual(draft, published, "published data agent differs from draft")
        self.assertIn("Files/Config/publish_info.json", self.p)
        instr = json.loads(self.p["Files/Config/published/stage_config.json"])["aiInstructions"]
        for word in ("česky", "ohrožen", "pokrytí", "alternativ"):
            self.assertIn(word, instr.lower())

    def test_published_agent_runs_on_the_preview_runtime(self):
        # live 2026-11-11: only after the Preview runtime switch did 5/5 first attempts attribute alternatives
        # correctly; a redeploy without this flag would silently publish the Standard runtime again
        for stage in ("draft", "published"):
            cfg = json.loads(self.p[f"Files/Config/{stage}/stage_config.json"])
            self.assertIs(cfg.get("experimental", {}).get("enableExperimentalFeatures"), True)

    def test_numbers_are_routed_to_the_semantic_model_not_the_ontology(self):
        # live Fabric: ontology-only answers returned wrong totals (1 248 orders) or "0 at-risk orders"
        instr = json.loads(self.p["Files/Config/published/stage_config.json"])["aiInstructions"]
        self.assertIn("sémantick", instr.lower())
        onto = next(json.loads(v) for k, v in self.p.items()
                    if k.startswith("Files/Config/published/ontology-") and k.endswith("datasource.json"))
        self.assertIn("nepoužívej", onto["dataSourceInstructions"].lower())

    def test_sources_are_the_semantic_model_and_the_ontology(self):
        sources = {json.loads(v)["type"]: json.loads(v) for k, v in self.p.items()
                   if k.startswith("Files/Config/published/") and k.endswith("datasource.json")}
        self.assertEqual(sources["semantic_model"]["artifactId"], "sm-1")
        self.assertEqual(sources["ontology"]["artifactId"], "onto-1")
        self.assertTrue(all(s["workspaceId"] == WS for s in sources.values()))

    def test_tailwind_december_capacity_is_not_leaked_into_the_agent(self):
        blob = " ".join(self.p.values()).lower()
        for leak in ("6 000", "6000", "prosin"):
            self.assertNotIn(leak, blob, "v4 reveal (Tailwind December capacity) leaked into the data agent")

    def test_mcp_endpoint_follows_documented_pattern(self):
        self.assertEqual(mcp_url("w", "a"), "https://api.fabric.microsoft.com/v1/mcp/workspaces/w/dataagents/a/agent")


GOOD = ("Ohroženo je 6 objednávek v celkové hodnotě 21,62 mil. Kč; největší je #4711 (8,9 mil. Kč). "
        "Zásoby K-200 pokryjí 5 dní. Alternativy: Tailwind Components (OTIF 96 %, 9,20 €/ks) a Litware Supply (9,80 €/ks).")


class AnswerTest(unittest.TestCase):
    def test_full_answer_passes(self):
        self.assertEqual(answer_failures(GOOD, S), [])

    def test_alternative_number_formats_pass(self):
        alt = GOOD.replace("21,62 mil. Kč", "21 620 000 Kč").replace("6 objednávek", "šest objednávek")
        self.assertEqual(answer_failures(alt, S), [])

    def test_count_listed_under_an_orders_heading_counts(self):
        # observed live (v5): "Celkem ohrožené objednávky:\n  - Počet: 6"
        alt = GOOD.replace("Ohroženo je 6 objednávek", "Celkem ohrožené objednávky:\n  - Počet: 6\n  - Hodnota")
        self.assertEqual(answer_failures(alt, S), [])

    def test_stated_due_date_of_largest_order_must_match_data(self):
        due = S.order("4711").due_date
        ok = GOOD.replace("#4711 (8,9 mil. Kč)", f"#4711 (8,9 mil. Kč, termín {due.day}. {due.month}. {due.year})")
        self.assertEqual(answer_failures(ok, S), [])
        # observed live (v5, trace9): serial date mis-converted by the agent
        bad = GOOD.replace("#4711 (8,9 mil. Kč)", "#4711 – 8,90 mil. Kč, termín dodání 11. 1. 2027")
        self.assertEqual(answer_failures(bad, S), ["data agent answer misses order #4711 due date "
                                                   f"{due.day}. {due.month}. {due.year}"])

    def test_missing_facts_are_named(self):
        bad = GOOD.replace("#4711", "jedna velká").replace("Litware Supply", "jiný dodavatel").replace("5 dní", "pár dní")
        fails = " ".join(answer_failures(bad, S))
        for fact in ("4711", "Litware", "5 days"):
            self.assertIn(fact, fails)


    def test_wrong_alternative_prices_or_otif_fail(self):
        bad = GOOD.replace("OTIF 96 %", "OTIF 91 %").replace("9,80 €", "10,50 €")
        fails = " ".join(answer_failures(bad, S))
        self.assertIn("Tailwind OTIF 96", fails)
        self.assertIn("Litware price 9,80", fails)

    def test_alternative_must_not_carry_another_suppliers_otif_or_price(self):
        # live q1/q5 2026-11-11: both alternatives listed as "OTIF 96 %, 9,20 EUR/ks" (cross-joined query)
        cross = GOOD.replace("Tailwind Components (OTIF 96 %, 9,20 €/ks) a Litware Supply (9,80 €/ks)",
                             "Litware Supply (OTIF 96 %, 9,20 €/ks, 9,80 €/ks) a Tailwind Components (OTIF 96 %, 9,20 €/ks, 9,80 €/ks)")
        fails = " ".join(answer_failures(cross, S))
        self.assertIn("Litware OTIF not stated", fails)
        self.assertIn("Litware price not 9,20", fails)
        self.assertIn("Tailwind price not 9,80", fails)
        unstated = GOOD.replace("Litware Supply (9,80 €/ks)", "Litware Supply (OTIF v datech neuvedeno, 9,80 €/ks)")
        self.assertEqual(answer_failures(unstated, S), [])

    def test_order_count_must_be_tied_to_orders(self):
        # "0 ohrožených objednávek" plus an unrelated 6 (e.g. a date) must not pass
        bad = GOOD.replace("Ohroženo je 6 objednávek", "Ohroženo je 0 objednávek, stav k 6. 12.")
        self.assertIn("data agent answer misses 6 at-risk orders", answer_failures(bad, S))
        listed = GOOD.replace("Ohroženo je 6 objednávek", "Počet ohrožených objednávek: 6;")
        self.assertEqual(answer_failures(listed, S), [])


class FakeFabric:
    def __init__(self, portal_parts=None):
        self.items, self.calls, self.bodies, self.portal_parts = {}, [], {}, portal_parts or []

    def list(self, path, key="value"):
        kind = path.rsplit("/", 1)[1]
        return [{"id": i, "displayName": n} for (k, n), i in self.items.items() if k == kind]

    def post(self, path, body=None):
        self.calls.append(path)
        kind = path.split("/")[3]
        if path.endswith("/updateDefinition"):
            self.bodies[path] = body
            return {}
        if path.endswith("/getDefinition"):
            return {"definition": {"parts": list(self.portal_parts)}}
        if body and "displayName" in body:
            item_id = f"{kind}-{len(self.items) + 1}"
            self.items[(kind, body["displayName"])] = item_id
            return {"id": item_id, "displayName": body["displayName"]}
        raise AssertionError(path)


class EnsureTest(unittest.TestCase):
    def test_second_run_updates_definitions_without_creating_duplicates(self):
        fab = FakeFabric()
        first = ensure_iq(fab, WS, LH)
        n_items = len(fab.items)
        fab.calls.clear()
        second = ensure_iq(fab, WS, LH)
        self.assertEqual(n_items, 3)
        self.assertEqual(len(fab.items), 3, "re-run created duplicate Fabric items")
        self.assertEqual(first.ids, second.ids)
        self.assertTrue(all(c.endswith(("/updateDefinition", "/getDefinition")) for c in fab.calls), fab.calls)
        self.assertEqual(set(second.steps.values()), {"updated"})
        self.assertEqual(second.ids["mcp"], mcp_url(WS, second.ids["dataAgent"]))
        self.assertEqual({SEMANTIC_MODEL_NAME, ONTOLOGY_NAME, AGENT_NAME}, {n for _, n in fab.items})

    def test_model_update_keeps_prep_for_ai_parts_saved_in_the_portal(self):
        # Prep for AI is portal-only; updateDefinition replaces the whole definition, so carry those parts over
        b64 = lambda t: base64.b64encode(t.encode()).decode()
        portal = [{"path": "definition/cultures/en-US.tmdl", "payload": b64("cultureInfo en-US\n"), "payloadType": "InlineBase64"},
                  {"path": "Copilot/Instructions/instructions.md", "payload": b64("x"), "payloadType": "InlineBase64"},
                  {"path": "definition/model.tmdl", "payload": b64("model Model\n\nannotation PBI_ProTooling = [\"WebModelingEdit\",\"CopilotTooling\"]\n\n"
                                                                 "ref table zasoby\nref cultureInfo en-US\n"),
                   "payloadType": "InlineBase64"},
                  {"path": "definition/tables/stara.tmdl", "payload": b64("table stara\n"), "payloadType": "InlineBase64"},
                  {"path": ".platform", "payload": b64("{}"), "payloadType": "InlineBase64"}]
        fab = FakeFabric(portal)
        ensure_iq(fab, WS, LH)
        ensure_iq(fab, WS, LH)
        sm = fab.items[("semanticModels", SEMANTIC_MODEL_NAME)]
        parts = {p["path"]: base64.b64decode(p["payload"]).decode()
                 for p in fab.bodies[f"/workspaces/{WS}/semanticModels/{sm}/updateDefinition"]["definition"]["parts"]}
        self.assertEqual(parts["definition/cultures/en-US.tmdl"], "cultureInfo en-US\n")
        self.assertEqual(parts["Copilot/Instructions/instructions.md"], "x")
        self.assertIn("ref cultureInfo en-US", parts["definition/model.tmdl"])
        self.assertIn('annotation PBI_ProTooling = ["WebModelingEdit","CopilotTooling"]', parts["definition/model.tmdl"])
        self.assertEqual(parts["definition/model.tmdl"].count("annotation PBI_QueryOrder"), 1)
        self.assertIn("ref table udalosti_dodavatelu", parts["definition/model.tmdl"], "generated model must win")
        self.assertNotIn("definition/tables/stara.tmdl", parts, "stale tables must not be resurrected")
        self.assertNotIn(".platform", parts)

    def test_direct_lake_model_is_framed_on_every_run(self):
        # live Fabric: an unframed Direct Lake model fails every DAX query the data agent sends
        fab, framed = FakeFabric(), []
        for _ in range(2):
            report = ensure_iq(fab, WS, LH, frame=lambda ws, sm: framed.append((ws, sm)) or "Completed")
        self.assertEqual(framed, [(WS, report.ids["semanticModel"])] * 2)
        self.assertEqual(report.steps["directLakeFraming"], "Completed")


class PowerBiFramerTest(unittest.TestCase):
    def test_posts_refresh_and_polls_until_completed(self):
        from miq_demo.fabric_client import Response
        from miq_demo.fabric_iq import powerbi_framer
        calls, states = [], iter(["NotStarted", "Completed"])

        def http(method, url, headers, data):
            calls.append((method, url))
            if method == "POST":
                self.assertEqual(json.loads(data), {"type": "full"})
                return Response(202)
            return Response(200, {"value": [{"status": next(states)}]})

        self.assertEqual(powerbi_framer(lambda: "t", http, poll_s=0)(WS, "sm-1"), "Completed")
        self.assertEqual(calls[0], ("POST", f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/sm-1/refreshes"))
        self.assertEqual(len(calls), 3)

    def test_failed_framing_raises(self):
        from miq_demo.fabric_client import FabricError, Response
        from miq_demo.fabric_iq import powerbi_framer
        http = lambda m, u, h, d: Response(202) if m == "POST" else Response(200, {"value": [{"status": "Failed"}]})
        with self.assertRaises(FabricError):
            powerbi_framer(lambda: "t", http, poll_s=0)(WS, "sm-1")


    def test_polling_errors_surface_the_http_status(self):
        # 401/403/429 must not be swallowed as "Unknown" until a generic timeout
        from miq_demo.fabric_client import FabricError, Response
        from miq_demo.fabric_iq import powerbi_framer
        http = lambda m, u, h, d: Response(202) if m == "POST" else Response(403, {"error": {"code": "Forbidden"}})
        with self.assertRaises(FabricError) as ctx:
            powerbi_framer(lambda: "t", http, poll_s=0, attempts=3)(WS, "sm-1")
        self.assertEqual(ctx.exception.status, 403)
        self.assertIn("Forbidden", str(ctx.exception))


class AskMcpTest(unittest.TestCase):
    def fake_server(self, task_support, final="completed"):
        from miq_demo.fabric_client import Response
        sent, polls = [], iter(["working", final])

        def http(method, url, headers, data):
            msg = json.loads(data)
            sent.append(msg)
            m, rid = msg["method"], msg.get("id")
            ok = lambda result: Response(200, {"jsonrpc": "2.0", "id": rid, "result": result}, {"mcp-session-id": "s1"})
            if m == "initialize":
                return ok({"protocolVersion": "2025-06-18"})
            if m.startswith("notifications/"):
                return Response(202)
            if m == "tools/list":
                return ok({"tools": [{"name": "DataAgent_x", "inputSchema": {"properties": {"userQuestion": {}}},
                                      "execution": {"taskSupport": task_support}}]})
            if m == "tools/call" and "task" in msg["params"]:
                return ok({"task": {"taskId": "t1", "status": "working", "pollInterval": 0}})
            if m == "tools/call":
                return ok({"content": [{"type": "text", "text": "sync odpověď"}]})
            if m == "tasks/get":
                return ok({"taskId": "t1", "status": next(polls), "pollInterval": 0, "statusMessage": "agent zprava"})
            if m == "tasks/result":
                return ok({"content": [{"type": "text", "text": "task odpověď"}]})
            raise AssertionError(m)
        return http, sent

    def test_uses_task_augmented_call_when_the_tool_supports_tasks(self):
        # live Fabric: long synchronous tools/call intermittently returned JSON-RPC -32603 (HTTP 500)
        http, sent = self.fake_server("optional")
        self.assertEqual(ask_mcp("u", "t", "otázka", http, sleep=lambda s: None), "task odpověď")
        call = next(m for m in sent if m["method"] == "tools/call")
        self.assertEqual(call["params"]["arguments"], {"userQuestion": "otázka"})
        self.assertIn("ttl", call["params"]["task"])
        self.assertEqual([m["method"] for m in sent].count("tasks/get"), 2)

    def test_task_polls_survive_transient_network_errors(self):
        # live: a tasks/get poll hit "Connection refused" mid-run; polls are idempotent reads
        import urllib.error
        http, sent = self.fake_server("optional")
        fails = iter([urllib.error.URLError("refused"), None])

        def flaky(method, url, headers, data):
            if json.loads(data)["method"] == "tasks/get" and (e := next(fails, None)):
                raise e
            return http(method, url, headers, data)
        self.assertEqual(ask_mcp("u", "t", "otázka", flaky, sleep=lambda s: None), "task odpověď")

    def test_failed_cancelled_or_input_required_tasks_raise_with_details(self):
        from miq_demo.fabric_client import FabricError
        for final in ("failed", "cancelled", "input_required"):
            http, sent = self.fake_server("optional", final)
            with self.assertRaises(FabricError, msg=final) as ctx:
                ask_mcp("u", "t", "otázka", http, sleep=lambda s: None)
            self.assertIn(final, str(ctx.exception))
            self.assertIn("agent zprava", str(ctx.exception))
            self.assertEqual([m["method"] for m in sent].count("tasks/get"), 2, final)

    def test_plain_call_when_tasks_are_unsupported(self):
        http, sent = self.fake_server("forbidden")
        self.assertEqual(ask_mcp("u", "t", "otázka", http, sleep=lambda s: None), "sync odpověď")
        self.assertNotIn("task", next(m for m in sent if m["method"] == "tools/call")["params"])

    def test_knowledge_base_array_argument_and_advertised_but_unsupported_tasks(self):
        # live Foundry IQ KB MCP: taskSupport advertised, yet task calls fail -32600 "No task store configured"
        from miq_demo.fabric_client import Response
        sent = []

        def http(method, url, headers, data):
            msg = json.loads(data)
            sent.append(msg)
            m, rid = msg["method"], msg.get("id")
            ok = lambda result: Response(200, {"jsonrpc": "2.0", "id": rid, "result": result})
            if m == "initialize":
                return ok({"protocolVersion": "2025-06-18"})
            if m.startswith("notifications/"):
                return Response(202)
            if m == "tools/list":
                return ok({"tools": [{"name": "knowledge_base_retrieve", "execution": {"taskSupport": "optional"},
                                      "inputSchema": {"properties": {"query_variants": {"type": "array"}}}}]})
            if "task" in msg["params"]:
                return Response(200, {"jsonrpc": "2.0", "id": rid, "error": {
                    "code": -32600, "message": "Task-augmented requests are not supported. No task store configured."}})
            return ok({"content": [{"type": "text", "text": "KB odpověď"}]})
        self.assertEqual(ask_mcp("u", "t", "otázka", http, sleep=lambda s: None), "KB odpověď")
        calls = [m["params"] for m in sent if m["method"] == "tools/call"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[-1], {"name": "knowledge_base_retrieve", "arguments": {"query_variants": ["otázka"]}})


if __name__ == "__main__":
    unittest.main()
