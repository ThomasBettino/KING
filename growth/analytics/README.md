# I numeri

Servono per rispondere a una domanda: quale format tiene la gente più a lungo e viene mandato di più, rispetto alla **nostra** mediana degli ultimi 14 giorni. Ogni colonna, con chi la usa e da dove arriva, è in [metrics_schema.json](metrics_schema.json); il foglio vuoto in `templates/metrics_template.csv`.

## Da dove arrivano

| Numero | YouTube | Instagram | TikTok |
|---|---|---|---|
| Views, like, commenti, condivisioni | da solo | da solo | a mano |
| Tempo medio guardato | da solo | da solo | a mano |
| Scorrono via nei primi 3 secondi | da solo, dalla curva | da solo | a mano, dalla curva dell'app |
| Arrivano alla fine | da solo, dalla curva | l'API non lo dà | a mano |
| Curva secondo per secondo | da solo | l'API non la dà | a mano, facoltativa |
| Persone raggiunte | non c'è: si usano le views | da solo | non c'è: si usano le views |
| Follower dell'account | da solo | da solo | a mano |

«Da solo» significa con le chiavi nel file `.env`: li scarica il Critico a ogni `python3 -m agents`, per i post usciti da 2 a 8 giorni prima. YouTube arriva con due o tre giorni di ritardo.

Su Instagram, senza la curva, la diagnosi non può indicare il secondo del crollo: lo fa su YouTube e, se la copi, su TikTok.

## TikTok a mano

L'API di TikTok non dà a nessuno il tempo guardato. Il giro prepara `growth/analytics/data/da_compilare.csv` con una riga per ogni post da completare:

1. si apre il file con Excel o Fogli Google e si copiano sette numeri dalle statistiche del video, nell'app;
2. «scorrono via» è 100 meno la percentuale che la curva segna al terzo secondo;
3. si salva e si rilancia `python3 growth/analytics/fetch_metrics.py`, che importa le righe piene e lascia le altre.

In alternativa si scarica l'export da TikTok Studio: `python3 -m tools.exports export.csv --importa`. Vale anche per YouTube Studio e Meta Business Suite.

Una volta a settimana i follower di TikTok: `python3 growth/analytics/followers.py tiktok 1240`.

## Clic, contatti, incassi

Le reti di affiliazione e le newsletter non sanno da quale video arriva una persona, quindi si segna il totale del giorno per fonte:

```bash
python3 growth/analytics/business.py calcolatore --clic 120 --contatti 9
python3 growth/analytics/business.py affiliazioni --vendite 2 --euro 52
```

## Leggere i risultati

```bash
python3 growth/analytics/compare_median.py    # ogni post contro la mediana
python3 growth/analytics/retention_drop.py    # il secondo in cui la gente se ne va, e che cosa si stava dicendo
python3 growth/analytics/okr.py               # a che punto è l'obiettivo dei 30 giorni
```

Con `--mock` i primi due girano sui numeri finti, `mock/metrics_MOCK_ONLY.csv`: servono a vedere il motore al lavoro e non dicono niente sul pubblico vero.

I numeri veri stanno in `data/`, fuori da git: il repository è pubblico. Conviene tenerne una copia altrove.
