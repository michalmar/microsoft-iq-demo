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
`/update` probe returns 400. It stays a manual M3 item
([checklist](manual/M3-fabric-settings.md)); #7 must confirm data agent creation.

## Not verified
Jana's first-use sign-in (M2) and queries with her own token; access rests on her
workspace Member role.
