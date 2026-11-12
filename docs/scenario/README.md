# Scenario: „Karel a dodávka, která nedorazí“

Contoso Moravia a.s. (Zlín) loses 3 weeks of K-200 connectors from Northwind after a fire.
Operations director Jana Králová asks Karel the same question five times, each time with one more kind of context.

> „Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“

## Single source of truth

- `src/miq_demo/scenario.toml` is the **only** place story facts are defined (money as decimal strings, dates as day offsets from `DEMO_DATE`).
- `src/miq_demo/scenario.py` loads it (`load_scenario(demo_date)`), resolves dates and exposes derived facts
  (`at_risk_total_czk`, `shortage_units`, `penalty_cap_czk`, `single_source_option`, `split_option`, `notice_deadline`, …).
  Generators and later stages must read facts from this model, never duplicate them.
- `src/miq_demo/validate.py` asserts every fact against literals from this README; each failure names the fact.
- `DEMO_DATE` defaults to `2026-11-26` (Thursday) and must be a Mon–Fri working day (the 14:00 meeting).
  The notice is always at D-1 22:14 (a Monday demo gets a Sunday notice), the deadline is today 22:14.

```
uv run python -m miq_demo.validate                    # default date
uv run python -m miq_demo.validate --date 2026-12-01  # or DEMO_DATE=2026-12-01
uv run python -m unittest                             # unit tests (stdlib only)
```

(If your global uv config uses an index key your uv does not understand, add `--no-config`.)

Tailwind's December capacity (6 000 ks) lives only in the `[workiq]` section (Lukáš's Teams message).
`Scenario.fabric_data` is the view allowed in Fabric tables, and the validator fails
`tailwind-capacity-only-in-workiq` if the capacity appears there.

## Expected answer per version (default DEMO_DATE)

| Version | Adds | Expected answer |
|---|---|---|
| v0 | — | Generic advice only: contact Northwind, look for alternatives, inform customers. No numbers. |
| v1 | 📊 Fabric IQ | 6 at-risk orders worth **21,62 mil. Kč**; order **#4711 = 8,9 mil. Kč, due 12. 12.**; stock covers **5 days**, shortage **≈ 9 600 ks**; alternatives Tailwind (OTIF **96 %**, **9,20 €/ks**) and Litware (**9,80 €/ks** incl. air freight). Does **not** know Tailwind's December capacity. |
| v2 | 📚 Foundry IQ | Notify Fabrikam by **today 22:14** (24 h notice, Northwind notice came D-1 22:14); penalty **0,5 %/day, max 10 % = 890 tis. Kč** (44 500 Kč/day); Tailwind is an approved second source; purchases over **2 mil. Kč need CFO approval**; Northwind owes force-majeure proof within **48 h** (D+1 22:14). |
| v3 | 🌐 Web IQ | Today's ČNB rate: **10 000 × 9,20 € = 92 000 €** is over the CFO limit (threshold **21,7 Kč/€**, any realistic rate exceeds it); weather/transport alerts on the route. |
| v4 | 👥 Work IQ | Lukáš (Teams): Tailwind can deliver **at most 6 000 ks** in December; Martina (CFO) is on leave, **Pavel approves**; Klaus (Fabrikam): „December is critical“. Recommendation: **6 000 × 9,20 € + 4 000 × 9,80 € = 94 400 €** (CFO threshold **21,19 Kč/€**), **call Klaus first**; prepare drafts only: Outlook to Klaus, Teams message to Pavel, meeting invite. Nothing is sent. |

## Facts checked by the validator

| Fact | Value |
|---|---|
| At-risk orders | 6 = 21 620 000 Kč |
| Order #4711 | 8 900 000 Kč, due D+16 (12. 12.) |
| K-200 stock / shortage | 3 000 ks, 600 ks/day → 5 days; 21-day delay → 9 600 ks |
| Penalty | 0,5 %/day of #4711 = 44 500 Kč/day; cap 10 % = 890 000 Kč |
| CFO approval | above 2 000 000 Kč |
| Single source | 10 000 × 9,20 = 92 000 €; threshold 2 000 000 / 92 000 ≈ 21,7 Kč/€ |
| Split | 6 000 × 9,20 + 4 000 × 9,80 = 94 400 €; threshold ≈ 21,19 Kč/€ |
| Deadlines | notice D-1 22:14; Fabrikam notice due today 22:14; force-majeure proof D+1 22:14; meeting today 14:00 |
