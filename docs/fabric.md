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
201 as admin without it, so the M3 item ([checklist](manual/M3-fabric-settings.md)) does
not block creation. No manual Fabric tenant setting remains for #7 (#18 is not needed).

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
  Dates were returned as serial numbers and converted wrongly. Fix (not yet verified live): the instructions say that "at risk" does
  not depend on the delivery date or TODAY(); a fewshot for the "21 dní" wording uses the measures; dates use `FORMAT(..., "d. m. yyyy")`.
- The F2 capacity throttles under repeated agent runs (HTTP 429, "Fabric compute capacity has exceeded its limits"),
  which probably also adds to the flaky and 500 answers. Keep asks few and spaced out.
