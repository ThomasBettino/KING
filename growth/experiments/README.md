# Test A/B e kill switch

`registry.json` tiene ogni test dal piano al verdetto. Lo aggiorna il Critico durante `python3 -m agents`, solo con dati veri.

## Come funziona un test

Un test è un format per una settimana: circa 4 video e 12 post, una variabile sola cambiata rispetto al test prima. Gli hook A, B e C ruotano fra le piattaforme, così ogni apertura passa da tutte e tre.

1. **`PLANNED`**, con l'ipotesi e il numero che la può smentire già scritti prima di uscire.
2. **Lettura** 72 ore dopo l'ultimo post, nel giorno indicato da `readout`.
3. **`WIN`, `ITERATE`, `KILL`** oppure `INSUFFICIENT` se i post o le persone sono troppo pochi. Le soglie sono in [goals.md](../goals.md#quando-si-chiude-e-quando-si-raddoppia).
4. **Il format cambia stato:** tre `KILL` di fila lo portano a `DEPRECATED`, e i suoi slot futuri passano al format con il segnale migliore. Due `WIN` negli ultimi tre lo portano a `SCALE`, con un video in più al giorno dal diciottesimo giorno.

Se chiudono tutti e tre, il kill switch indica la prima nicchia di riserva.

## I campi di un test

| Campo | Significato |
|---|---|
| `variable`, `change` | che cosa cambia rispetto a prima, e solo quello |
| `hypothesis` | che cosa ci aspettiamo |
| `rule` | la modifica scritta in modo che la controlli il codice (durata massima di una parte, secondo in cui comincia, ordine dei cali…). C'è solo dove si può misurare |
| `check` | il numero che decide: metrica, rispetto a quale test, in che direzione, di quanto |
| `from`, `to`, `readout` | uscite e giorno della lettura |
| `status`, `result` | verdetto, indice, esito dell'ipotesi, dettaglio per piattaforma |

Una prova vale solo se i video la applicano. `python3 -m pipelines.validate` avvisa quando uno script esce in una settimana di prova e non rispetta `rule`, la fabbrica lo ricontrolla sui tempi veri del montaggio, e nel confronto finale quei post restano fuori.

`formats` e `niches` tengono la serie di fallimenti, `log` i cambi di stato con la data, `proposed` i test che la diagnosi propone.

## Dove abbiamo sbagliato

```bash
python3 -m pipelines.diagnose              # causa probabile di ogni video sotto la mediana, e prossimi test
python3 -m pipelines.kill_switch --prova   # i verdetti di oggi, senza scrivere niente
python3 -m pipelines.kill_switch --simula  # quante volte sbaglierebbe
```

La causa è il primo passaggio che cede: idoneità, distribuzione, hook, ritmo, payoff, conflitto, condivisione. Le regole di partenza sono quelle di `pipelines/diagnostic_rules.json`, lasciate com'erano; quattro aggiunte stanno in `pipelines/diagnostic_rules_extra.json`, ognuna con il motivo, e si spengono con `--solo-base`.

Report e post-mortem veri finiscono in `reports/`, fuori da git. In `mock/` c'è lo stesso motore sui dati finti: [diagnosi](mock/diagnosi_MOCK_ONLY.md) e [verdetti](mock/verdetti_MOCK_ONLY.md).

## Quanto sbaglia

Su 3.000 format simulati, con numeri da account piccolo: uno nella media viene chiuso per sbaglio nello 0,5% dei casi; uno che rende il 60% della media viene chiuso nell'88%; uno al 75% soltanto nel 41%. È prudente: preferisce un test in più a chiudere un format buono.
