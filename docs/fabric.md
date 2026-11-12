# Fabric data (issue #6)

## Commands (run with `PYTHONPATH=src`, `AZURE_CONFIG_DIR=$HOME/.azure-365`)

```
python3 -m miq_demo.fabric_data --out generated/fabric      # 7 deterministic Czech CSVs
python3 -m miq_demo.validate                                # cross-artifact validation
python3 -m miq_demo.fabric_settings status|apply --checklist docs/manual/M3-fabric-settings.md
FABRIC_CAPACITY_NAME=<capacity> MIQ_JANA_OBJECT_ID=<oid> python3 -m miq_demo.fabric_provision [--skip-sql]
```

`fabric_provision` is idempotent: it verifies tenant/subscription, reuses the workspace
"Contoso Moravia - Karel Demo", lakehouse `lh_contoso_moravia` and role assignments,
uploads CSVs to OneLake `Files/csv`, loads 7 Delta tables (Overwrite) and runs the
SQL endpoint check (6 at-risk orders = 21 620 000 CZK).

Tailwind's December capacity is deliberately absent from Fabric data; the validator checks every CSV cell.

## SQL endpoint helper
ODBC Driver 18 crashes on the dev machine (OpenSSL load failure), and python-tds fails
with "Invalid packet type 18". The check therefore uses Node `tedious`
(`tools/sql_query`, installed on demand with `npm install`) with an Entra token.

## Data agent tenant setting
`AISkillArtifactTenantSwitch` is not listed in this tenant's tenant settings and a
`/update` probe returns 400. #7 confirmed that `POST /workspaces/{ws}/dataAgents` returns
201 as admin without it, and the published agent answers over MCP. No manual Fabric tenant
setting remains for #7 (#18 closed as not needed). `fabric_settings` now reports this toggle as
`unreadable_functional` (value unknown, never `enabled`) when the demo data agent item exists,
so the generated [M3 checklist](manual/M3-fabric-settings.md) no longer asks for a manual step.
Without that item it is still a manual M3 step.

## Not verified
Jana's first-use sign-in (M2) and queries with her own token; access rests on her
workspace Member role.

# Semantic model, ontology and data agent (issue #7)

```
python3 -m miq_demo.fabric_iq            # idempotent upsert of the three items + Direct Lake framing
python3 -m miq_demo.fabric_iq --ask      # ... then ask the canonical Czech question over MCP and check facts
python3 -m miq_demo.fabric_iq --ask-only [--config-dir ~/.azure-365-jana]   # ask only (admin or Jana)
```

Output is JSON (`steps`, `ids`, `answer.text`, `answer.missing`, `answer.as`). Exit code 1 means the answer
is missing story facts; 2 means a refused or failed call. Items are upserted by display name
(create, or `updateDefinition`), so a re-run reports `updated` and keeps the same ids.

| Item | Name | Notes |
|---|---|---|
| SemanticModel | `sm_contoso_moravia` | TMDL, Direct Lake on OneLake over the 7 Delta tables; measures for at-risk orders, stock cover, shortage and alternatives |
| Ontology | `onto_contoso_moravia` | Dodavatel→Komponenta→Vyrobek→Objednavka→Zakaznik plus UdalostDodavatele, StavZasob, VykonnostDodavatele |
| DataAgent | `da_contoso_moravia` | Czech instructions; sources: semantic model (with verified DAX fewshots) + ontology; published |

## Semantic-model query guidance

The [source support matrix](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-add-datasources#tab/dax)
does **not** support data-source instructions, descriptions or example queries for semantic models.
The generated agent definition still includes these fields, but a successful round-trip does not prove that
NL2DAX consumes them. [Microsoft's semantic-model guidance](https://learn.microsoft.com/en-us/fabric/data-science/semantic-model-best-practices)
says query generation uses native model metadata and Prep for AI; agent instructions guide routing and response formatting.

The native TMDL descriptions therefore explain that at-risk measures are not delivery-date windows and that
`komponenty.dodavatel_id` is the current supplier only, not a component-to-alternative-supplier mapping.
Guidance stays within 200 characters per description. This is a query-generation mitigation, not a guarantee:
it needs fresh first-attempt live answers and generated-query inspection before calling reliability fixed.
For stronger instruction or example controls, configure AI Instructions or Verified Answers in the semantic
model's **Prep data for AI** experience; do not assume agent-side `fewshots.json` provides that control.
The exact portal recipe is [M7 - Prep for AI](manual/M7-prep-for-ai.md). `--ask` carries over portal-only
model parts (`keep_portal_parts`) before `updateDefinition`; check this against a post-portal export before relying on it.

MCP endpoint: `https://api.fabric.microsoft.com/v1/mcp/workspaces/{ws}/dataagents/{agent}/agent`
(tool `DataAgent_da_contoso_moravia`, argument `userQuestion`). The client uses MCP tasks
(`tools/call` with `task.ttl`, then `tasks/get` / `tasks/result`) because long synchronous calls
intermittently returned JSON-RPC -32603.

## Fabric behaviour found live
- Ontology: only one static (NonTimeSeries) data binding per entity type, so stock and supplier
  performance are separate entities. Omit `sourceSchema` for a lakehouse without schemas, or the graph
  refresh fails with PathNotFound on `Tables/dbo/...`.
- Ontology create/update also creates `<name>_lh_<id>` (Lakehouse + SQL endpoint) and
  `<name>_graph_<id>` (GraphModel) and starts a graph refresh job.
- Data agent datasource type `ontology` is accepted and kept in the published definition.
- A Direct Lake model must be framed (Power BI dataset refresh `{"type":"full"}`) after each
  create/update, otherwise DAX fails with "Failed to resolve name".
- The model culture must be `en-US`: with `cs-CZ` the agent's NL2DAX failed. Culture cannot be
  changed by `updateDefinition` (the model must be deleted and recreated).
- Alternative suppliers have no component link; the `Alternativní dodavatelé` measure ignores the
  component filter so a question about K-200 still returns them.

## Verification status (admin token)
- DAX via Power BI `executeQueries` returns 6 orders / 21 620 000 Kč / 5 days / 9 600 ks shortage /
  Tailwind OTIF 96 %, 9.20 EUR and Litware 9.80 EUR (incl. air freight).
- Re-run: all steps `updated`, framing `Completed`, the same ids, and no duplicate items.
- Agent answers are **not deterministic**. In the last rounds, 2 of 3 and 1 of 3 asks contained every
  fact (6 orders tied to "objednávek", 21,62 mil. Kč, #4711, 5 days, Tailwind 96 % / 9,20, Litware 9,80).
  Failing answers left out the count or said no alternatives exist. An agent with only the semantic model
  behaved the same, and an ontology-only agent gave wrong totals, so numbers come from the semantic model.
- Residue: the first failed ontology left `onto_contoso_moravia_lh_a0031175…` (Lakehouse + SQL endpoint)
  and `onto_contoso_moravia_graph_a0031175…` (GraphModel). DELETE returns HTTP 400.
- As Jana (`--config-dir ~/.azure-365-jana`): after her first Fabric portal sign-in, the MCP ask **passed on the first
  attempt** (az: jana.kralova@…, tenant a7b1484c…, token audience `api.fabric.microsoft.com`, no missing facts).
  `PowerBIUserAccessTokenNotFoundError` is cleared, and MCP did not need a separate Power BI-audience token. Playground is not verified.
- Trace diagnosis (run steps via `.../dataagents/{id}/aiassistant/openai`, assistants API `2024-05-01-preview`;
  runs must be sequential because there is one thread per user): in a failing run the planner reworded the question as "posun
  o 21 dní". NL2DAX then made up `termin_dodani <= TODAY()+21` instead of the measure, so the answer was 0 orders.
  Dates were returned as serial numbers and converted wrongly. 6cde110 added semantic-model instructions, a "21 dní"
  fewshot and a FORMAT date fewshot.
- F8 run (2026-11-11, capacity temporarily scaled F2→F8 10:37-10:58, then restored to F2): throttling cleared and
  6cde110 was deployed once (all `updated`, framing `Completed`). First-attempt canonical asks:
  v1 admin pass, v2 admin pass, v3 Jana pass, v4 admin **fail** (alternatives "not in the data for K-200"),
  v5 Jana **fail** (#4711 due date 11. 1. 2027 instead of 12. 12. 2026). That is 3 of 5, so **#7 is not accepted**.
  A run-steps trace (trace9) shows NL2DAX still returns `termin_dodani` as serial 46368 despite the FORMAT
  instruction. This matches Microsoft Learn (semantic-model best practices): NL2DAX ignores agent-level and
  data-source instructions and relies on the semantic model's metadata and Prep for AI (AI instructions,
  verified answers). More instruction tuning is therefore not a supported fix; the next step is Prep for AI
  set up in the semantic model.
- Second F8 run (2026-11-11, F2→F8 11:03-11:21, then restored to F2): only the semantic model was updated
  (a09c3d2 descriptions; `updated`, framing `Completed`, all item ids unchanged; ontology and agent not touched).
  First-attempt canonical asks: w1 admin pass, w2 Jana pass, w3 admin **fail** (total 22,64 instead of 21,62 mil. Kč,
  although the listed orders and dates are correct), w4 Jana **fail** (#4711 due 30. 10. 2026 instead of 12. 12. 2026),
  w5 admin pass. That is 3 of 5 again, so **#7 is not accepted**. Diagnostic trace10 (pass) shows NL2DAX now uses the
  at-risk measures, `FORMAT(termin_dodani, "d. m. yyyy")` and `[Alternativní dodavatelé]`, and copies the
  description text into a DAX comment. So the descriptions are read, but not applied in every run.
  MCP gives no per-run trace, so the w3 total error cannot be traced to the DAX or the summary; the w4 date
  error matches the serial-date mis-conversion seen in trace9.
- Third run after portal Prep for AI (2026-11-11, F8 from 12:24, kept on F8 by user approval; no redeploy,
  `--ask-only`; the culture part with the AI instructions was confirmed present beforehand). First-attempt canonical asks:
  p1 admin pass, p2 Jana pass, p3 admin pass, p4 Jana **fail**, p5 admin pass. That is **4 of 5**, so **#7 is not accepted**.
  p4 had the correct count, total, #4711 and dates, and 5 days of stock, but the alternatives were cross-joined: both
  Tailwind and Litware were given "OTIF 96 %, 9,20 a 9,80 EUR/ks". MCP returns no per-run DAX, so the exact cause
  is unknown. Not using the measure alone does not explain it: passing trace10 read OTIF and price from the same
  `vykonnost_dodavatelu` row through `RELATED(dodavatele[nazev])`. The serial-date and wrong-total failures seen in runs 1-2 did not recur.
- Fourth run after adding a verified answer (2026-11-11, F8 kept; no redeploy, `--ask-only`). The verified answer is on
  report `rpt_contoso_moravia` (3341c956-c7d0-4abc-b71f-e5644d1a4391): one Table visual with only the
  `Alternativní dodavatelé` measure and three Czech alternatives phrases (see [M7 §3](manual/M7-prep-for-ai.md)).
  First-attempt canonical asks: q1 admin **fail**, q2 Jana pass, q3 admin pass, q4 Jana pass, q5 admin **fail**.
  That is **3 of 5**, so **#7 is not accepted**. q1 and q5 had the correct count, total, #4711 and date, and stock,
  but cross-joined the alternatives: both Litware and Tailwind were given "OTIF 96 %, 9,20 EUR/ks" plus 9,80 EUR/ks.
  The checker first passed q1 and q5. It now also fails an alternative that is given another supplier's
  OTIF or price. Re-scored offline, run 3 is still 4 of 5. So the verified answer did not make alternatives reliable over MCP.
- Fifth run after switching the data agent to the **Preview runtime** (2026-11-11 14:02, F8, no model/report/VA/ontology
  change). Microsoft says a published agent keeps the runtime selected at publish time
  ([data agent runtime](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-runtime)).
  The switch used the public API that fabric-data-agent-sdk calls for `enable_preview_runtime`:
  1. Before: staging and published `settings` had only `aiInstructions`, so the Standard runtime was in use.
  2. `PATCH .../dataAgents/{id}/staging/settings` with `{"experimental": {"enableExperimentalFeatures": true}}`.
  3. `POST .../staging/publish` on the same agent. Draft and published were identical beforehand, so only the runtime changed.
  4. After: both `stage_config.json` parts carry the flag. The service also re-serialized the ontology source as
     `ontologies/onto_contoso_moravia/ontology.json`.
  First-attempt canonical asks with the strict cross-attribution checker: r1 admin, r2 Jana, r3 admin, r4 Jana and
  r5 admin all **pass (5 of 5)**. Each answer has 6 orders, 21,62 mil. Kč, every order with its correct due date
  (#4711 12. 12. 2026), 5 days of stock, Tailwind OTIF 96 %/9,20 € and Litware "OTIF v datech chybí"/9,80 € with the
  air-freight note. `data_agent_definition` now writes the same flag, so a redeploy keeps the Preview runtime.
  Earlier runs on the Standard runtime scored 3/5, 3/5, 4/5 and 3/5. This is evidence for a preview feature,
  not a guarantee: AI answers can still vary. The Fabric Playground was not tested.
- The checker also verifies a stated #4711 due date and accepts "objednávky: - Počet: 6".
- The F2 capacity throttles under repeated agent runs (HTTP 429, "Fabric compute capacity has exceeded its limits").
  This adds to the 500s but is not the cause of the wrong answers (v4/v5 failed on F8).

# Karel v1: Fabric data agent as a Foundry tool (issue #8)

Run with the operator profile (`AZURE_CONFIG_DIR=$HOME/.azure-365`, `PYTHONPATH=src`) from the checkout that holds the azd env:

```
python3 -m miq_demo.connections                       # project connection `fabric-data-agent` (idempotent)
python3 -m miq_demo.agents --versions v0 v1           # karel-v1 = karel-v0 + the Fabric MCP tool
python3 -m miq_demo.warmup [--azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…]   # one data-agent call
python3 -m miq_demo.smoke --versions v0 v1 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@… [--json]
```

- **Connection** (ARM `2025-06-01`, same pattern as the #5 Work IQ spike): `authType: UserEntraToken`,
  `audience: https://analysis.windows.net/powerbi/api` (spec #1 and the BRK240 reference), `category: RemoteTool`,
  `group: GenericProtocol`, `metadata.type: custom_MCP`, `target` = the published agent's MCP endpoint. The target is
  taken from `FABRIC_WORKSPACE_ID`/`FABRIC_DATA_AGENT_ID` if set, otherwise looked up read-only by the #7 display
  names. The stage only creates/updates the Foundry connection; it never touches Fabric items.
- **Agent tool**: `{"type": "mcp", "server_label": "fabric", "server_url": <connection target>,
  "project_connection_id": "fabric-data-agent", "require_approval": "never"}`. The agents stage reads the
  target from the deployed connection and refuses if it is missing. Instructions and model are unchanged from v0.
- **Warm-up**: exactly one MCP call to the data agent with the caller's token for the connection audience; it
  succeeds when an answer comes back. No facts are checked and nothing is retried; the smoke test is the gate.
- **Smoke v1** (expected values derived from the scenario model): 21,62, #4711, 5 days of stock, 9 600 ks
  shortage, Tailwind, Litware and the 📊 icon. The trace must contain at least one `fabric` `mcp_call`, no
  other tool and no tool error. v0 must still not state the shortage or alternatives.

Offline tests (`tests/test_connections.py`, `tests/test_smoke.py`) fake the HTTP boundary. They prove the request
bodies and checks, not live behaviour.

## Live evidence (2026-11-11, F8, Preview runtime agent unchanged)
- `connections` → `created`, re-run → `unchanged`. `agents --versions v0 v1` → v0 `unchanged`, v1 `created`.
- Warm-up as Jana: `ok`, 80 s, a 643-character answer. A Power BI-audience token from Jana's profile is accepted by the MCP endpoint.
- Smoke as Jana, first attempt: v0 PASS (35.6 s, no tools); v1 PASS (166 s, trace `['fabric', 'fabric']`:
  two Fabric output items, which passed the required-`mcp_call` check, and no other tool). A second independent v1 run as Jana also passed (148 s, same trace). Both answers carried
  6 orders, 21,62 mil. Kč, #4711 (12. 12. 2026), 5 days, 9 600 ks, Tailwind (OTIF 96 %, 9,20 €) and Litware (9,80 € incl. air freight).
- Not verified: Jana's Entra sign-in-log row for the Foundry → Fabric OBO hop (the admin Graph token hit a CAE
  re-auth challenge). The call had only Jana's Responses token to exchange, so it ran as Jana by construction of
  `UserEntraToken`, but that is not a captured log. Playground as Jana remains manual (#17).
- Caveats at fbf28e3 (both addressed below): Karel cited invented CSV-like source names (e.g.
  `k200_dopady_northwind_21dni.csv`), and one answer flagged the Fabric notice timestamp (25. 11. 2026) as
  inconsistent with the run date. Two passes are evidence, not a guarantee.

## Answer-quality follow-up: citations and scenario date
- **Citations, root cause.** One direct MCP call to the data agent as Jana ended with
  ``Zdroj: `k200_ohrozene_objednavky_a_alternativy.json` ``. The data agent names a working file of its own; no
  such file or table exists (real tables: `fabric_data.TABLES`), and the data-agent instructions do not ask for it.
  Karel echoed that pattern.
- **Citations, fix (Karel side only, no Fabric change).** The shared rule 3 in `karel_instructions.cs.md` now says:
  cite only provenance a tool actually returned, never invent file, table, document or URL names, never cite a
  tool's working files (.csv/.json) as a source, and otherwise cite the tool itself, e.g. „📊 Fabric IQ (datový
  agent)“. It adds no facts. The smoke check now fails any cited `*.csv/.json/.parquet/.xls(x)` whose stem is not a
  Fabric table (`invented_data_files`). Re-scoring the saved fbf28e3 answers with it flags both v1 runs
  (`podklady_K200_20260319.csv`, `k200_dopady_northwind_21dni.csv`), so the regression catches the observed defect.
  This is offline evidence; the live result is listed next.
- **Live after the fix (2026-11-11, first attempt, no retry).** `agents --versions v0 v1` → both `updated`.
  Smoke as Jana: v0 PASS (36.3 s, no tools); v1 PASS (122 s, trace `['fabric', 'fabric']`, no failures). Every v1
  📊 fact cites „Fabric IQ (datový agent)“ or „výpočet z dat Fabric IQ“; no file names. One run is evidence, not a guarantee.
- **Scenario date: honest warning, not suppressed.** Fabric data are generated for `default_demo_date =
  "2026-11-26"` (`scenario.toml`); the notice is `sent_day_offset = -1` at 22:14, i.e. 25. 11. 2026. Rehearsing on
  another day therefore shows a future-dated notice. Karel's remark was an accurate observation of real data, not a
  fabricated date, so the instructions do not hide it. Seeding data for the actual demo day (the demo-day prep
  ticket) removes it. No date was injected into instructions.
- **Recommendation for the #7 owner (not done here):** tell the data agent not to name output files as sources.
  That needs a data-agent redeploy, which #8 must not do.
