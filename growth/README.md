# Growth: dall'idea al video, dai numeri al video dopo

Tre format su soldi e vita in Italia, tre piattaforme, sette agenti e un comando:

```bash
python3 -m agents
```

Prepara i video del prossimo giorno in calendario, fa la prova generale delle uscite, legge i numeri, sposta gli slot sui format migliori e aggiorna la dashboard, `apps/dashboard.html`. Non pubblica niente e finisce con l'elenco di quello che puoi fare solo tu. Installazione e messa in onda: [pipelines/README.md](../pipelines/README.md).

## Dove guardare

| Domanda | Risposta |
|---|---|
| Su che cosa scommettiamo, e perché | [market_intel/niche_matrix.md](market_intel/niche_matrix.md) |
| Come sono fatti i format che funzionano | [market_intel/viral_formats.md](market_intel/viral_formats.md) |
| Che cosa vogliamo ottenere in 30 giorni | [goals.md](goals.md) |
| Quanto è lontano il milione | [roadmap_1m.md](roadmap_1m.md) |
| Che cosa esce, giorno per giorno | `calendar/`, un file al mese; più comodo nella dashboard |
| I testi dei video | [scripts/LOTTO-01.md](scripts/LOTTO-01.md) |
| Che cosa va scritto adesso | [scripts/BRIEF.md](scripts/BRIEF.md) |
| Quali format vincono e quali chiudono | [experiments/README.md](experiments/README.md) |
| Che numeri servono e da dove arrivano | [analytics/README.md](analytics/README.md) |
| Che cosa abbiamo imparato | [learnings.md](learnings.md) |
| I pezzi già pronti da riusare | [library/README.md](library/README.md) |
| Che cosa si vende, e quando | `monetization/offers.json` |
| Da dove vengono i dati | [market_intel/sources.md](market_intel/sources.md) |

## La settimana

- **Ogni cinque minuti, da solo:** `python3 -m pipelines.autoposter tick` pubblica ciò che è in orario, legge i commenti e risponde.
- **Ogni notte, da solo:** `python3 -m agents`.
- **Due volte a settimana, a mano:** i numeri di TikTok, che non li dà a nessun programma: [analytics/README.md](analytics/README.md#tiktok-a-mano).
- **Una volta a settimana, a mano:** gli script della settimana dopo, da `scripts/BRIEF.md`. I primi due lotti coprono le prime due settimane del piano; dal quindicesimo giorno il calendario ha gli argomenti ma non i testi. Con una chiave Claude ne scrive due al giorno l'Architetto.

## Che cosa si cambia a mano

I JSON comandano, le pagine seguono: ogni giro riscrive le tabelle fra i segni `AUTO`, quindi a mano si toccano i JSON.

| Vuoi cambiare | File |
|---|---|
| soglie, obiettivi, quanti video al giorno | `thresholds.json` |
| giorno in cui comincia il piano | nessun file: `python3 -m pipelines.launch AAAA-MM-GG` |
| orari, storie, alternanza dei format | `calendar/plan.json`, poi `python3 -m pipelines.build_calendar --mese 2027-02 --scrivi` |
| cancelli e allarmi delle tre fasi | `phases.json` |
| voti alle nicchie | `market_intel/niche_scores.json` |
| canali e ricerche che lo Scout tiene d'occhio | `market_intel/watchlist.json` |
| colori, ritmo, zone sicure, volume | `library/presets.json` |

## Dati veri e dati finti

I numeri finti servono a provare il motore: stanno in file con `MOCK_ONLY` nel nome o nel contenuto, non si mescolano mai con quelli veri e non spostano calendario, registro o lezioni. I numeri veri restano fuori da git, perché questo repository è pubblico.
