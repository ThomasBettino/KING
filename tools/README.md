# Attrezzi e app

Tutto gira in locale, senza chiavi. La fabbrica dei video e gli agenti li usano già da soli: i comandi servono per controllare un file, provare un'idea o lavorare su un video girato a mano.

## Attrezzi

| Che cosa fa | Comando |
|---|---|
| **Copertine.** Tre modelli ad alto contrasto per ogni video, con un voto di leggibilità alla grandezza vera della griglia | `python3 -m tools.thumbnails QR-001 --hook A` |
| **Ritmo.** Silenzi, momenti fermi, tagli, partenza. Con `--taglia` salva una copia senza i silenzi lunghi | `python3 -m tools.pacing clip.mp4 --taglia pulito.mp4` |
| **Durate.** Rimisura quanto dura una frase quando cambia la voce, così il validatore giudica gli script con i tempi giusti | `python3 -m tools.calibrate --scrivi` |
| **Zone sicure.** Trova i testi che finiscono sotto i comandi di TikTok, Reels e Shorts | `python3 -m tools.safezone` oppure `--video file.mp4` |
| **Export.** Legge i file di YouTube Studio, Meta Business Suite e TikTok Studio, abbina i post e li porta fra le metriche | `python3 -m tools.exports export.csv --importa`; con l'elenco dei post preso da Buffer segna anche quelli usciti |
| **Proiezione.** Quanto dista il milione e quali leve contano | `python3 -m tools.projection` |

Quanto fidarsi:

- **Copertine:** il voto misura se si legge, non quanti clic farà. I modelli che passano la soglia ruotano fra i video, e i clic veri, dagli export di YouTube Studio, diranno quale tenere.
- **Zone sicure:** le app non pubblicano misure ufficiali per i post organici. Quelle in `growth/library/presets.json` vengono da modelli aperti e le fonti non coincidono al pixel.
- **Export:** i nomi delle colonne cambiano con la lingua dell'account. Se una non viene riconosciuta, si aggiunge a `growth/analytics/export_columns.json`.
- **Proiezione:** usa numeri pubblici, quasi tutti americani, finché non ci sono i nostri. Non è una previsione.

## App

| App | Che cos'è | Come si rifà |
|---|---|---|
| `apps/dashboard.html` | Il pannello di controllo: agenti, coda dei video, calendario, curve di retention, test, obiettivo, strada verso il milione. Si apre con un doppio clic, senza server | `python3 -m apps.dashboard` (lo fa già ogni giro) |
| `apps/calcolatore.html` | «Quanto ti resta?»: la pagina pubblica da mettere in bio, che trasforma le views in contatti | `python3 -m apps.calculator` |
| `apps/anteprima/` | I video in partenza, da guardare prima di dire «vai»: una storia per riquadro, con orari, testi e primo commento, in copie leggere per il telefono. Resta fuori da git e si può pubblicare come pagina privata | `python3 -m apps.preview 2027-01-01 2027-01-05` |

Con dati veri la dashboard esce come `apps/dashboard_reale.html`, che resta fuori da git. Il calcolatore si configura in `growth/monetization/site.json`: nome, indirizzo, modulo della newsletter, link affiliati.
