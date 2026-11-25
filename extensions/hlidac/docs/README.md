# Karel – hlídač dodávek: offline nácvik

**SIMULATION — pouze offline.** Tento samostatný doplněk pro [#22](https://github.com/michalmar/microsoft-iq-demo/issues/22)
ukazuje deterministické chování z [#21](https://github.com/michalmar/microsoft-iq-demo/issues/21),
ne živé doručení, identitu ani oprávnění v Teams. Není to v5 ani další úroveň IQ.
Karel v0–v4, jeho model, nástroje, identity, UI, nasazení, původní fixture data
a standardní seed/reset zůstávají nezměněné a na doplňku nezávislé.

## Spuštění bez účtu

Z kořene repozitáře, s Pythonem 3.11+ a pouze standardní knihovnou:

```sh
python3 -m extensions.hlidac.simulate
```

Přehrávač zavolá skutečnou obsluhu `handle_activity` z `extensions/hlidac/handler.py`
pro oba příklady v `extensions/hlidac/fixtures/`:

- `signal.json`: syntetický Lukáš, lidská zpráva bez `@mention`, právě jedno upozornění.
- `ordinary.json`: běžná komunikace, žádná odpověď.

Výstup je JSON s `"mode": "SIMULATION"`, `"live_teams_verified": false` a
`results`. Každý výsledek obsahuje název příkladu a skutečně zaznamenané
`messages` simulovaného transportu (`chat_id`, `text`). Pozitivní příklad:

```json
{
  "chat_id": "19:hlidac-simulation@thread.v2",
  "text": "Northwind posouvá dodávky K-200 o 21 dní. Jano, pro vyhodnocení dopadu a podklady na poradu otevři existujícího Karla v4."
}
```

Negativní příklad má `"messages": []`. Každé spuštění dává stejný výsledek,
nepřihlašuje se, nečte konfiguraci připraveného dema a nic neodesílá do sítě.
ID chatu, událostí i osoby jsou smyšlená, nejde o tenantové identifikátory.

Další negativní nácviky (oba příklady mají nulový počet výstupních zpráv):

```sh
python3 -m extensions.hlidac.simulate --allowed-chat-id ''
python3 -m extensions.hlidac.simulate --allowed-chat-id '19:other@thread.v2'
python3 -m extensions.hlidac.simulate --sender-kind bot
python3 -m extensions.hlidac.simulate --sender-kind unknown
```

Výchozí povolený chat existuje **jen v simulátoru**. Produkční obsluha žádný
výchozí chat ani povoleného člověka nemá. `--sender-kind` představuje simulované
rozhodnutí důvěryhodné vstupní hranice, nikoli autentizaci; není to vlastnost
načítaná z těla zprávy.

## Strukturovaný syntetický signál

Lukášova zpráva je obyčejný text Activity, bez zmínky, příkazu či volného
jazykového parsování. Do `text` patří následující JSON objekt (bez Markdown ohraničení):

```json
{"incident_id":"UD-001","supplier":"Northwind","part":"K-200","delay_days":21}
```

Úplný obal Activity je v `../fixtures/signal.json`. Obsluha vyžaduje
`type: message`, `channelId: msteams`, `conversation.conversationType: groupChat`
a přesnou shodu `conversation.id` s explicitně povoleným chatem.
Výstup míří pouze do tohoto zdrojového chatu, nikoli na ID z textu zprávy.

Povoleny jsou právě tyto čtyři klíče a přesné uvedené hodnoty, s ASCII pomlčkou
v `K-200`. Pořadí klíčů a běžné JSON mezery nejsou významné.
`delay_days` musí být celé číslo `21`, ne řetězec, desetinné číslo ani boolean.
21 dní je hodnota této fixture, **nikoli obecné nákupní pravidlo**.
Běžný text, chybějící či další pole, duplicitní klíče, jiné hodnoty,
neplatný JSON a text delší než 1024 znaků nemají viditelnou odezvu.
Chybné typy v dekódované Activity i vnořených polích se odmítají bez odpovědi.

Jediným výstupem je uvedené české upozornění, sestavené z ověřených polí signálu.
Jana si **ručně** otevře již existujícího Karla v4 pod vlastní identitou a položí
stávající otázku. Neproběhne analýza, automatické volání v4 ani předání kontextu.

## Hranice pro budoucí schválený hosted adaptér

Veřejná obsluha a transportní rozhraní jsou:

```python
handle_activity(
    activity,                  # dekódovaný, stále nedůvěryhodný JSON objekt
    allowed_chat_id=chat_id,    # explicitní přesný allowlist jednoho vyhrazeného chatu
    transport=transport,       # ChatTransport.send(chat_id: str, text: str) -> None
    sender_is_human=False,     # bezpečný výchozí stav
)
```

Simulátor používá právě tuto obsluhu a injektovaný `SimulatedTransport`.
Budoucí adaptér má znovu použít tutéž funkci, nikoli kopii rozpoznávací logiky.
Obsluha neimportuje původní demo ani SDK. Nemá klienta pro model, Graph, IQ,
historii, Janina data nebo v4; transport zpřístupňuje pouze odeslání upozornění.
Výjimka transportu se propaguje, obsluha ji neopakuje ani nepředstírá úspěch.

**`from.role` v JSON není důvěryhodná autentizační hranice.** Budoucí SDK
adaptér musí nejprve ověřit požadavek službou podporovanou autentizací včetně
zamýšleného tenantu/audience a získat důvěryhodnou klasifikaci původu odesílatele.
Pouhé ověření service tokenu samo o sobě neznamená, že je odesílatel člověk.
Teprve pro prokazatelně lidský původ smí předat `sender_is_human=True` a
normalizovat `from` na neprázdné `id` a `role: user`. Bot, agent, aplikace či
neznámý původ musí zůstat `False`; pokud SDK nedává dostatečný důkaz, neodpovídat.
Hodnota se nesmí odvodit jen z `from.role`, jména ani jiného tvrzení v těle.
Obsluha navíc odmítá `from.role` jiné než `user`, i když příznak dorazí jako `True`.
Adaptér musí navázat transport na ověřený Teams kontext, nikoli slepě používat
například neověřené `serviceUrl`. Zde není HTTP endpoint ani živý adaptér.

Žádné SDK, cloudové prostředky, přihlašovací údaje, Graph oprávnění nebo Teams
instalace se v #22 nevytvářejí. Před případným pilotem je samostatně nutné
schválit blueprint a vlastní identitu/instanci, manažera, licenci/Frontier,
hosting, instalaci a chatově omezený consent (případně `ChatMessage.Read.Chat`)
i souhlas účastníků vyhrazeného chatu. Bez takového schválení a doložené živé
zkoušky zůstává stav výhradně **SIMULATION**, ne živě akceptovaný pilot.
Tyto kroky nejsou součástí tohoto offline ticketu.

## Rozsah a testy

Jeden platný vstup vyvolá jedno volání transportu. **Deduplikace není v #22**:
opakované či souběžné volání může poslat další upozornění. Stav přežívající
restart, souběh, reposty a nejistý výsledek doručení patří do #23; žádná
in-memory náhražka zde netvrdí záruku „jednou na incident“. Před živým pilotem
je nutné tuto návaznost dokončit. Neprovádět reset původního dema kvůli hlídači.

```sh
PYTHONPATH=src python3 -m unittest tests.test_hlidac -v
```

Testy pozorují počet, obsah a cíl zpráv v injektovaném transportu na vstupu
Activity, včetně neplatných typů, botů, nedůvěryhodného původu a scope chatu.
CLI testy spouštějí pozitivní i negativní nácvik bez přihlašovacího prostředí
a ověřují opakovatelnost i označení simulace. Nejde pouze o test formátovacího
řetězce ani o důkaz identity/doručení v Teams. Stávající regrese původního dema
se spouštějí beze změny:

```sh
PYTHONPATH=src python3 -m pytest -q tests/test_agent_definition.py tests/test_webapp.py tests/test_run_context.py tests/test_workiq_seed.py
```

Pro tento poslední příkaz použijte stávající validační prostředí s pytest;
samotný doplněk a jeho unittest testy žádné externí balíčky nepotřebují.

### Doložený postup TDD pro #22

První test byl spuštěn před implementací chování proti prázdné obsluze:

```sh
PYTHONPATH=src python3 -m unittest tests.test_hlidac.ActivityHandlerTest.test_human_signal_without_mention_sends_one_czech_alert_to_source_chat -v
```

Výsledek **FAIL**, transport zaznamenal `[]` místo jediné očekávané zprávy
do `19:hlidac-simulation@thread.v2`. Po implementaci stejného chování **OK**.
Následovaly samostatné vertikální red → green cykly, nikoli všechny testy
napsané předem:

| Test (ve `tests.test_hlidac`) | Pozorovaný red výsledek | Green |
| --- | --- | --- |
| `ActivityHandlerTest.test_only_a_message_from_the_exact_configured_teams_group_chat_can_send` | 20 failures, 9 errors | OK |
| `ActivityHandlerTest.test_only_a_boundary_verified_human_can_send_not_a_self_declared_user_or_bot` | 18 failures | OK |
| `ActivityHandlerTest.test_ordinary_incomplete_invalid_or_ambiguous_signals_have_no_visible_effect` | 27 failures, 21 errors | OK |
| `OfflineSimulatorTest.test_cli_replays_positive_and_negative_fixtures_without_login_reproducibly` | FAIL, chybějící modul přehrávače | OK |
| `OfflineSimulatorTest.test_cli_can_rehearse_missing_config_wrong_chat_and_untrusted_sender` | 4 failures, nesprávně zůstávalo upozornění | OK |

Každý jednotlivý red test se spouštěl příkazem
`PYTHONPATH=src python3 -m unittest tests.test_hlidac.<jméno testu>`.
Po každém minimálním doplnění implementace se spustilo
`PYTHONPATH=src python3 -m unittest tests.test_hlidac -v`; závěrem **6 tests, OK**.
Výše uvedené stávající regrese společně s `tests/test_hlidac.py` prošly
v existujícím validačním prostředí: **65 passed, 103 subtests passed**.
