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
| `udalosti_dodavatelu[cas_udalosti]` | A date that is not needed. It invites relative-date filters. |

Keep all seven tables and these measures:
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
- Nikdy nefiltruj podle TODAY(), NOW() ani podle termínu dodání; ohrožení na datu nezávisí.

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

## 4. Keep the configuration (important)

`python3 -m miq_demo.fabric_iq --ask` and the session-local `sm_only.py` call `updateDefinition` with our generated TMDL.
That replaces the whole definition and **may remove the portal Prep for AI settings**. After the portal step:
- Run only `--ask-only` (it asks the agent and does not deploy).
- When the capacity is not throttled, export the definition read-only and compare it with the baseline:
  `files/ask-traces/sm_export.py` (this repo's #7 session). The baseline export failed because of throttling.
  Then make `fabric_iq` keep the persisted Prep parts (tested) before any later model deploy.

## 5. Verify

Report back "Prep for AI applied", plus any portal error. Then the coordinator can schedule one bounded run of
first-attempt canonical asks, using `--ask-only` and the strict checker, with no retries. Whether data agent's
standard NL2DAX reads these settings for MCP calls has to be shown in that run; Microsoft documents it, but it is
not verified here.
A separate lever (not done): the agent's preview runtime ("advanced DAX generation") also uses Prep for AI.
