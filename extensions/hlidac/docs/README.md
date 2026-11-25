# Karel – hlídač dodávek: offline nácvik

Pro připravený samostatný native Activity adaptér, sdílený Azure Table store,
oddělené nasazení a dosud nesplněné živé schvalovací/akceptační brány viz
[hosted-pilot.md](hosted-pilot.md). Tento dokument nadále popisuje **offline**
nácvik #22/#23; jeho SQLite není živý sdílený store a simulace není Autopilot akceptace.

**SIMULATION — pouze offline.** Tento samostatný doplněk pro [#22](https://github.com/michalmar/microsoft-iq-demo/issues/22)
a [#23](https://github.com/michalmar/microsoft-iq-demo/issues/23)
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

Negativní příklad má `"messages": []`. Výchozí spuštění dává stejný výsledek,
protože pokaždé vytváří **nový izolovaný, efemérní nácvik**, nikoli opakované
doručení stejného incidentu. JSON jej výslovně označuje
`state.lifetime: ephemeral-isolated-rehearsal`. Dočasný SQLite soubor vzniká
v novém adresáři pod pracovním adresářem a po nácviku se odstraní; nesdílí stav
s žádným jiným během. Tento režim **neověřuje restart** a není konfigurací hostingu.
Přehrávač se nepřihlašuje, nečte konfiguraci připraveného dema a nic neodesílá do sítě.
ID chatu, událostí i osoby jsou smyšlená, nejde o tenantové identifikátory.

### Sdílený persistentní stav a nový izolovaný incident

Pro důkaz opakovaného doručení a restartu používejte **tentýž soubor i stejný
identifikátor nácviku** ve všech bězích. `--state-file` vyžaduje explicitní
neprázdný `--incident-instance`. Adresář musí již existovat:

```sh
mkdir -p out/hlidac
python3 -m extensions.hlidac.simulate --state-file out/hlidac/rehearsals.sqlite3 --incident-instance nacvik-20261125-a
# Stejný příkaz znovu: obě messages jsou [], status zůstává sent.
python3 -m extensions.hlidac.simulate --state-file out/hlidac/rehearsals.sqlite3 --incident-instance nacvik-20261125-a
# Nový izolovaný nácvik nad TÝMŽ souborem: znovu jedno upozornění.
python3 -m extensions.hlidac.simulate --state-file out/hlidac/rehearsals.sqlite3 --incident-instance nacvik-20261125-b
# Původní nácvik zůstává chráněný, opět žádné upozornění.
python3 -m extensions.hlidac.simulate --state-file out/hlidac/rehearsals.sqlite3 --incident-instance nacvik-20261125-a
```

Výstup označuje `state.lifetime: persistent-shared-file`, zvolený
`incident_instance` a minimální diagnostický `status`. Při dalším nácviku zvolte
nový identifikátor; **nemažte databázi ani původní záznamy**. Neexistuje příkaz
pro reset, vypršení claimu ani změna fixture. ID obchodního incidentu ve zprávě
zůstává `UD-001`; identifikátor izolovaného nácviku je důvěryhodná konfigurace
obsluhy, nikoli hodnota převzatá z Activity, ID zprávy nebo Foundry session.
Původní demo, jeho seed/reset ani živý chat se kvůli tomu nemění.

### Nejistý výsledek transportu

Pouze simulace: transport zaznamená pokus, ale ztratí potvrzení:

```sh
python3 -m extensions.hlidac.simulate --state-file out/hlidac/rehearsals.sqlite3 --incident-instance nacvik-20261125-unknown --simulate-unknown-delivery
# Exit 1, JSON status unknown; na stderr výslovná diagnostika bez textu výjimky transportu.
python3 -m extensions.hlidac.simulate --state-file out/hlidac/rehearsals.sqlite3 --incident-instance nacvik-20261125-unknown
# Exit 0 = bez nové chyby, nikoli potvrzení doručení. Status stále unknown, žádný nový pokus.
```

`messages` jsou v tomto režimu zaznamenané **pokusy simulovaného transportu**,
nikoli důkaz skutečného doručení. První běh skončí po nejasném výsledku;
nepřehrává další příklad ani potichu nepředstírá úspěch.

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
    store=store,               # IncidentStore: atomický a trvalý claim + výsledek
    incident_instance=instance, # stabilní konfigurace izolovaného incidentu
    sender_is_human=False,     # bezpečný výchozí stav
)
```

Simulátor používá právě tuto obsluhu a injektovaný `SimulatedTransport`.
Budoucí adaptér má znovu použít tutéž funkci, nikoli kopii rozpoznávací logiky.
Obsluha neimportuje původní demo ani SDK. Nemá klienta pro model, Graph, IQ,
historii, Janina data nebo v4; transport zpřístupňuje pouze odeslání upozornění.
Žádný skrytý in-memory fallback ani výchozí produkční úložiště neexistuje.

### Claim, diagnostika a záruky

`extensions/hlidac/state.py` definuje malý kontrakt `IncidentStore`:

- `claim(IncidentKey(chat_id, incident_id, incident_instance)) -> bool` musí
  atomicky zapsat a **potvrdit trvalý** stav `in_flight`, než jedinému vítězi
  vrátí `True`. Ostatní dostanou `False` bez ohledu na ID Activity nebo její repost.
  Chyba úložiště zabrání odeslání; žádný fallback ani retry se nespustí.
- `record_outcome(key, "sent" | "unknown")` dokončí stav, ale claim nikdy neuvolní.
  `sent` znamená, že `send` vrátil řízení, **nikoli důkaz doručení v Teams**.
  `unknown` znamená výjimku transportu; doručení mohlo i nemuselo proběhnout.
- Všechny tři stavy blokují další automatický pokus, bez timeoutu a automatické
  obnovy. Pád po claimu, před odesláním nebo po něm, zanechá `in_flight`.
  I chyba zápisu výsledku ponechá claim a vyvolá explicitní chybu.

Jde o **nejvýše jeden automatický pokus o odeslání na klíč**, ne „exactly-once“
doručení. Pád mezi claimem a transportem může úmyslně způsobit zmeškané upozornění.
`unknown` ani starý `in_flight` neopravňují k automatickému opakování.
Výjimka transportu se bezpečně přeloží na `AlertDeliveryUnknown` s diagnostikou
`hlidac send outcome unknown; automatic retry disabled` bez původního textu.
Chyba zápisu výsledku se také explicitně propaguje, bez původního textu chyby.

SQLite adaptér používá unikátní složený klíč a atomický INSERT v transakci,
potvrzené před transportem. Každé volání může použít nezávislou instanci adaptéru
a připojení. Uchovává **jen** tři položky klíče, `status`, `claimed_at` a
`updated_at` (UTC); žádné texty zpráv, historii, ID autora či Activity, tokeny
nebo texty chyb. `SQLiteIncidentStore.get(key)` čte pouze veřejnou diagnostiku
`AttemptState(status, claimed_at, updated_at)`, bez vytvoření či změny databáze.
Neplatné události projdou všemi kontrolami před prvním zápisem, nevytvářejí
databázi ani nespotřebují claim.

**Rozsah SQLite záruky je společný soubor na lokálním filesystému podporujícím
SQLite zámky. Není to sdílený stav mezi Foundry sandboxy.** Výchozí SDK
FoundryStorage je session-scoped a lokální soubor v každé session tuto záruku
nenahradí. V #24 musí hosted adaptér dodat skutečně sdílené atomické úložiště
pod stejným kontraktem (například schválený Azure Table insert-if-absent),
se stabilním klíčem napříč session a bez ukládání zpráv/tokenů.
Transportní adaptér musí **vypnout SDK/connector automatické retry**; jedno
volání `send` nesmí skrývat opakované odeslání po nejasném výsledku.
Tento ticket žádný takový cloudový adaptér ani SDK neinstaluje a neověřuje.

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
instalace se v tomto offline doplňku nevytvářejí. Před případným pilotem je samostatně nutné
schválit blueprint a vlastní identitu/instanci, manažera, licenci/Frontier,
hosting, instalaci a chatově omezený consent (případně `ChatMessage.Read.Chat`)
i souhlas účastníků vyhrazeného chatu. Bez takového schválení a doložené živé
zkoušky zůstává stav výhradně **SIMULATION**, ne živě akceptovaný pilot.
Tyto kroky nejsou součástí tohoto offline ticketu.

## Rozsah a testy

První platný vstup nad sdíleným stavem vyvolá nejvýše jeden automatický pokus
transportu. Opakovaná Activity, repost, souběžné nezávislé obsluhy i oddělené
OS procesy nad stejným souborem nepřidají druhý pokus. Stav přežije restart.
Živý pilot přesto vyžaduje samostatný hosted store, schválení a akceptaci z #24.
Neprovádět reset původního dema kvůli hlídači.

```sh
PYTHONPATH=src python3 -m unittest tests.test_hlidac -v
```

Testy pozorují počet, obsah a cíl zpráv v injektovaném transportu na vstupu
Activity, včetně neplatných typů, botů, nedůvěryhodného původu a scope chatu.
Testy spouštějí i osm souběžných nezávislých obsluh a čtyři nezávislé OS procesy
(`multiprocessing`/`spawn`), znovu vytvořenou obsluhu a restartovaný proces.
Skutečné ukončení procesu před i po zápisu simulovaného pokusu ověřuje trvalý
`in_flight` bez retry; nejasný transport i selhání zápisu výsledku mají diagnostiku.
CLI testy spouštějí pozitivní i negativní nácvik bez přihlašovacího prostředí
a ověřují persistentní repost, nový izolovaný incident, nejistý výsledek a označení simulace.
Nejde pouze o test formátovacího
řetězce ani o důkaz identity/doručení v Teams. Stávající regrese původního dema
se spouštějí beze změny:

```sh
PYTHONPATH=src python3 -m pytest -q tests/test_agent_definition.py tests/test_webapp.py tests/test_run_context.py tests/test_workiq_seed.py
```

Pro tento poslední příkaz použijte stávající validační prostředí s pytest;
samotný doplněk a jeho unittest testy žádné externí balíčky nepotřebují.

### Doložený postup TDD pro #23

Samostatné red → green řezy, přesné příkazy, výsledky regresí a zaznamenaný
výstup simulace jsou v [evidence/ticket-23.md](evidence/ticket-23.md).
Nejde o živou Teams akceptaci ani důkaz funkčního Foundry shared store.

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
