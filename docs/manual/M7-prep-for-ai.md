# M7 - Prep for AI on `sm_contoso_moravia` (manual, Power BI service)

Why: the data agent's DAX generation for a semantic model uses only model metadata and the model's
**Prep data for AI** settings. It ignores data-agent instructions, data-source instructions and example queries
([semantic model best practices](https://learn.microsoft.com/en-us/fabric/data-science/semantic-model-best-practices),
[data source support](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-add-datasources)).
The TMDL descriptions (a09c3d2) are read but not applied in every run: two bounded F8 runs both scored 3 of 5 (#7).
Microsoft documents the Prep for AI settings only through the UI, and the SDK cannot write them, so this is a manual step.
AI instructions are "unstructured guidance ... no guarantee it follows them exactly", so this is an experiment, not a fix.

## Before you start

| Check | State (2026-11-11 11:35) |
|---|---|
| Who | Fabric admin (workspace admin, model owner). Jana is not needed. |
| Copilot / Azure OpenAI tenant setting | Enabled (#6, M3) |
| Q&A on the model | On by default for Direct Lake. If the Prep tabs are greyed out, choose **Turn on Q&A** in the dialog. |
| Capacity `fabmiqwpztnyltbku34` | **F2 and throttled.** A read-only `getDefinition` failed with `PFE_FABRIC_THROTTLED` at 11:35. The dialog may fail to load or save until the throttle clears. Do not scale up for this step without coordinator approval. |
| Item | Workspace `Contoso Moravia - Karel Demo` (`1f683c76-8a8d-4ef5-bece-256b6f39c17a`), semantic model `sm_contoso_moravia` (`80341e22-a3d6-4bc6-b2bc-7be6d6788e82`). No report exists. |

Link (standard Power BI URL pattern; the API does not return a portal link):
https://app.powerbi.com/groups/1f683c76-8a8d-4ef5-bece-256b6f39c17a/datasets/80341e22-a3d6-4bc6-b2bc-7be6d6788e82/details
Open it, then select **Prep data for AI** on the semantic model ribbon.

## 1. Simplify data schema

On the **Simplify data schema** tab, keep everything the story and its measures depend on, and clear only these fields
(relationships still apply after you clear a field):

| Clear | Why |
|---|---|
| `zasoby[datum_stavu]` | A date that is not needed. NL2DAX used it as a "today" anchor. |
| `zasoby[pokryti_dnu]` | Duplicates the `Pokrytí zásob (dny)` measure. Leaving one source avoids ambiguity. |

Keep `udalosti_dodavatelu[cas_udalosti]` in the schema: spec #10 needs Northwind's D-1 22:14 notice timestamp
to work out the 24-hour contract deadline. Keep all seven tables and these measures:
- `Počet ohrožených objednávek`
- `Hodnota ohrožených objednávek (Kč)`
- `Pokrytí zásob (dny)`
- `Nedostatek (ks)`
- `Alternativní dodavatelé`

Select **Apply**.

## 2. Add AI instructions

Paste the text below on the **Add AI instructions** tab, then select **Apply**. It contains no expected answer
values; the agent must still query them.

```text
## Ohrožené objednávky
- Ohrožená objednávka = objednaný výrobek obsahuje komponentu zasaženou událostí v udalosti_dodavatelu (vazba přes kusovnik).
- Počet a celkovou hodnotu ohrožených objednávek počítej VŽDY měrami [Počet ohrožených objednávek] a [Hodnota ohrožených objednávek (Kč)].
  Celkovou hodnotu nesčítej z řádků ani ze spojení s kusovnikem; vrať hodnotu měry.
- Seznam ohrožených objednávek: SUMMARIZECOLUMNS přes objednavky_zakazniku[cislo_objednavky], [zakaznik] a [termin_dodani] s měrou [Hodnota ohrožených objednávek (Kč)]; prázdné řádky vypadnou samy.
- Při určení ohrožených objednávek nefiltruj podle TODAY(), NOW() ani podle termínu dodání; ohrožení na datu nezávisí.
- Čas oznámení události je udalosti_dodavatelu[cas_udalosti]; použij ho pro otázky na čas oznámení a lhůty od oznámení, ne pro výběr ohrožených objednávek.

## Data a formát
- Datum vracej jako text: FORMAT(objednavky_zakazniku[termin_dodani], "d. m. yyyy"). Nevracej číselné sériové datum.

## Zásoby
- Na kolik dní vystačí zásoba komponenty: měra [Pokrytí zásob (dny)] filtrovaná na komponenty[komponenta_id].

## Alternativní dodavatelé
- Alternativy = dodavatele[role] = "alternativa". Použij měru [Alternativní dodavatelé] (obsahuje OTIF a cenu).
- komponenty[dodavatel_id] je jen současný dodavatel; alternativy přes něj nehledej.
```

## 3. Verified answers (optional, only if steps 1-2 are not enough)

A verified answer needs a report visual. No report exists, so this step creates a new report item.
Data agent does not return the visual; it reuses the visual's fields and filters to shape the generated DAX.
That does not force `FORMAT` dates or a measure total in the final answer text.

1. On the model, choose **Create a report** > blank. Add a **Table** with `cislo_objednavky`, `zakaznik`,
   `termin_dodani` and the `Hodnota ohrožených objednávek (Kč)` measure. Title it "Ohrožené zákaznické objednávky".
   Do not use hidden fields, and do not set hard-coded value filters.
2. Save the report as `rpt_contoso_moravia`. In edit mode, open the visual's **...** menu, choose **Set up a verified answer**,
   and add these triggers:
   - Které zákaznické objednávky jsou ohrožené?
   - Jaká je celková hodnota ohrožených objednávek?
   - Ukaž ohrožené objednávky kvůli zpoždění komponenty
   - Které objednávky ohrožuje zpoždění dodávek K-200?
   - Seznam ohrožených objednávek se zákazníkem a termínem
3. Optionally add a second Table or Card with the `Alternativní dodavatelé` measure, with triggers like
   "Jací jsou alternativní dodavatelé (OTIF, cena)?".

**Configured 2026-11-11 (alternatives only).** Report `rpt_contoso_moravia`, id
`3341c956-c7d0-4abc-b71f-e5644d1a4391`, page `3b0b2edeac3446a6980c`. One Table visual with only
`vykonnost_dodavatelu[Alternativní dodavatelé]`, with no value filters. It shows Tailwind OTIF 96 %/9,20 € and
Litware OTIF not stated/9,80 €. One verified answer has three phrases:
- Jací jsou alternativní dodavatelé a jaké mají OTIF a ceny?
- Jaké alternativní dodavatele máme pro komponentu K-200?
- Porovnej Tailwind Components a Litware Supply podle OTIF a ceny.

The verified answer is **not in any exportable definition**: the model getDefinition is byte-identical to the export
taken before it was added, and none of the 8 report definition parts contains the phrases. It is stored service-side,
so `keep_portal_parts` cannot preserve it. Whether it survives a model `updateDefinition` is unknown. Re-check it in
**Prep data for AI > Verified answers** after any deploy. Over MCP it did not prevent cross-joined alternatives
(trial: 3 of 5, see docs/fabric.md).

The data agent itself runs on the **Preview runtime**. This, not the verified answer, is what fixed supplier
attribution: 5 of 5 first attempts passed (see docs/fabric.md). The deploy code sets it in `stage_config.json`.

## 4. Keep the configuration (important)

Applied in the portal on 2026-11-11 (F8 window 11:37-11:47, then restored to F2). Both Apply steps were reopened and checked:
- the 1,664-character instruction block is intact
- only `zasoby[datum_stavu]` and `zasoby[pokryti_dnu]` are deselected
- `cas_udalosti` stays selected
- all seven tables and five measures are kept
- no verified answers or report were created

Entering portal model editing also converted the model to the large storage format.

Persisted format (from a `getDefinition` export compared with the baseline before Prep for AI):
- New part `definition/cultures/en-US.tmdl`: `cultureInfo en-US` > `linguisticMetadata` JSON with `Version` 4.2.0,
  `Entities` / `Relationships`, `Agents`, `CustomInstructions` (the instruction text), and per-field
  `"Visibility": {"Value": "Hidden", "State": "Authored"}` for the deselected AI-schema fields; then `contentType: json`.
- `definition/model.tmdl` gains `ref cultureInfo en-US` and `annotation PBI_ProTooling = [...]`.
- The other 12 parts are unchanged.

`updateDefinition` replaces the whole definition, so `fabric_iq` (`--ask`) reads the deployed definition first and
carries these over (`keep_portal_parts`):
- portal-only parts such as `definition/cultures/*` or `Copilot/*`
- `ref cultureInfo` lines in `model.tmdl`
- model annotations that are not generated

It does not carry over stale table parts or `.platform`. Offline, merging the generated definition with the real
export reproduces every deployed part: the culture part is byte-identical, and the other parts have the same lines.
A live update round-trip has not been run.
Do not edit the culture JSON by hand; change Prep for AI in the portal.

## 5. Verify

Report back "Prep for AI applied", plus any portal error. Then the coordinator can schedule one bounded run of
first-attempt canonical asks, using `--ask-only` and the strict checker, with no retries. Whether data agent's
standard NL2DAX reads these settings for MCP calls has to be shown in that run; Microsoft documents it, but it is
not verified here.
A separate lever (not done): the agent's preview runtime ("advanced DAX generation") also uses Prep for AI.
