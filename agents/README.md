# I sette agenti

```bash
python3 -m agents                       # tutti, in fila
python3 -m agents --senza-video         # salta la produzione dei video: qualche secondo invece di qualche minuto
python3 -m agents --solo scout,critic   # soltanto alcuni
python3 -m agents --giorno domani       # prova generale di un giorno preciso, anche AAAA-MM-GG
python3 -m agents --stato               # com'è finito l'ultimo giro
```

L'ordine è quello del mandato, Scout → Architect → Factory → Critic, con Distributor e Community prima del Critic e Monetization in fondo. Le due tabelle le riscrive ogni giro; i valori di oggi sono nella dashboard, `apps/dashboard.html`.

<!-- AUTO:compiti -->
| Agente | Unico compito | Legge | Scrive |
|---|---|---|---|
| ScoutAgent | Trova che cosa esplode fuori: temi, aperture, canzoni, date in cui se ne parla. | market_intel/watchlist.json, market_intel/events.json, market_intel/comment_ideas.json, analytics/data/trend.csv | market_intel/radar.md |
| ArchitectAgent | Decide che cosa si dice e quando, e quali tre aperture si provano. | learnings.md, market_intel/radar.md, scripts/backlog.json, library/structures.json, library/hooks.json | calendar/, scripts/BRIEF.md, scripts/ con ANTHROPIC_MODEL |
| FactoryAgent | Trasforma gli script in video verticali finiti, con copertina e controllo qualità. | scripts/, calendar/, library/presets.json | media_ready/ |
| DistributorAgent | Tiene la coda, gli orari di picco e le storie, senza doppioni fra le piattaforme. | calendar/, media_ready/ | pipelines/state/queue.json |
| CommunityAgent | Tiene viva la conversazione e ne ricava i prossimi script. | commenti di YouTube e Instagram, market_intel/cities.json | market_intel/comment_ideas.json, scripts/, scripts/backlog.json |
| CriticAgent | Trova dove abbiamo sbagliato, chiude i format morti dopo tre flop, scrive le lezioni. | analytics/data/, experiments/registry.json, thresholds.json | experiments/, calendar/, library/hooks.json, learnings.md |
| MonetizationAgent | Trasforma l'attenzione in contatti e incassi, un'offerta alla volta. | monetization/offers.json, analytics/data/business.csv | offerte da aprire |
<!-- /AUTO:compiti -->

## I traguardi

<!-- AUTO:traguardi -->
| Agente | Indicatore | Traguardo |
|---|---|---|
| ScoutAgent | fonti attive | almeno 4 |
|  | video esplosi trovati in 21 giorni | almeno 20 |
|  | argomenti in archivio con un segnale da fuori | almeno 25% |
|  | eventi vicini con un argomento pronto | 100% |
| ArchitectAgent | giorni di fila con tutti gli script pronti | almeno 7 |
|  | script validi | 100% |
|  | aperture diverse in prova | almeno 5 |
|  | eventi vicini con un video nella finestra giusta | almeno 80% |
| FactoryAgent | video pronti per la giornata in prova | 100% |
|  | video senza difetti tecnici | almeno 95% |
|  | ritmo medio | almeno 85 su 100 |
|  | secondi di calcolo per secondo di video | al massimo 2 s |
| DistributorAgent | uscite pronte nella giornata in prova | 100% |
|  | storie al giorno, il giorno più scarso | almeno 3 |
|  | video identici su due piattaforme | 0 |
|  | uscite entro 10 minuti dallo slot | almeno 95% |
|  | post non riusciti | al massimo 2% |
| CommunityAgent | minuti fino alla risposta, mediana | al massimo 60 min |
|  | commenti a cui serviva una risposta e l'hanno avuta | almeno 85% |
|  | commenti ogni 1.000 views | almeno 2,30 |
|  | script nati dai commenti | almeno 4 |
| CriticAgent | test letti alla scadenza | 100% |
|  | post deboli con una causa trovata | almeno 90% |
|  | ultimi sette giorni contro i sette prima | almeno 1,05 volte |
|  | format in SCALE | almeno 1 |
| MonetizationAgent | ricavi ogni 1.000 views | almeno 0,40 € |
|  | clic ogni 1.000 views | almeno 1 |
|  | contatti in 30 giorni | almeno 80 |
|  | incassi in 30 giorni | almeno 100 € |
<!-- /AUTO:traguardi -->

Alcuni traguardi seguono `growth/thresholds.json`: cambiando là cambiano anche qui.

## Le regole che valgono per tutti

- **Nessun agente pubblica o risponde.** Il Distributor fa la prova generale; a mandare fuori è solo `python3 -m pipelines.autoposter tick`, e solo con `DRY_RUN=false`.
- **Un agente rotto non ferma gli altri.** L'errore finisce in `pipelines/state/agents.log` con le chiavi oscurate, e il comando termina con un errore.
- **Senza dati veri il Critico si allena su quelli finti** e lo scrive. In quel caso registro, calendario, libreria e lezioni non cambiano.
- **L'Architetto si ferma se manca `growth/learnings.md`:** prima di scrivere si legge che cosa ha funzionato.
- **Quello che può fare solo una persona** esce in fondo al giro come elenco numerato: prima ciò che blocca le uscite.

## Chi usa un modello di Claude

Di base nessuno: gli agenti sono codice, girano in locale e non costano niente. Con `ANTHROPIC_MODEL` nel file `.env` l'Architetto cerca i dati sul web e scrive fino a `SCRIPTS_PER_DAY` script al giorno, e la community risponde ai commenti con un modello più leggero se c'è `ANTHROPIC_MODEL_LIGHT`. Ogni script passa comunque dal validatore, e ogni dato trovato dal modello resta da confermare a mano prima di andare in onda.

```bash
pip install anthropic
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

## Aggiungere un agente

Un file in `agents/` con una funzione che riceve il contesto e ritorna un `Result` (indicatori, cose fatte, cose che spettano a una persona), una costante `AGENT`, e il suo posto in `ORDER` dentro `agents/cycle.py`. La dashboard e questa pagina lo mostrano da sole.
