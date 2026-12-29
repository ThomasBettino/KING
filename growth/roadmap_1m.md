# Verso 1.000.000 di follower

Somma di Instagram, TikTok e YouTube. Si cambia fase solo quando tutti i cancelli della fase sono aperti con dati veri. I due blocchi con i numeri li riscrive `python3 -m agents` a ogni ciclo; soglie e allarmi stanno in `growth/phases.json`.

## Quanto è lontano

<!-- AUTO:proiezione -->
Base: solo numeri pubblici: nessun dato nostro ancora. Per arrivare a 1.000.000 servono circa 1.111 milioni di views, cioè una media di 257.201 views a post se si vuole farcela in 24 mesi, 171.467 in 36.

| Scenario | Follower a 24 mesi (caso di mezzo) | 1M entro 12 mesi | entro 24 | entro 36 |
|---|---|---|---|---|
| Così com'è: 2 video al giorno, resa media | 103.428 | 0,5% | 4,5% | 11% |
| Video che rendono il doppio della mediana | 227.858 | 2,5% | 14% | 25% |
| Video che rendono quattro volte la mediana | 480.555 | 8,5% | 29% | 44% |
| Tre video al giorno invece di due | 177.449 | 1,7% | 11% | 20% |
| Il doppio dei follower a parità di views (serie, invito a seguire, profilo) | 256.625 | 3,8% | 17% | 29% |
| Un secondo canale in un'altra lingua dal mese 13, stessa resa | 143.876 | 0,5% | 7,0% | 18% |
| Tre leve insieme: resa doppia, tre video al giorno, il doppio dei follower a parità di views | 952.159 | 22% | 49% | 65% |
<!-- /AUTO:proiezione -->

Non è una previsione: sono 2.000 account simulati con numeri pubblici, quasi tutti americani. Serve a vedere quali leve contano, e dice tre cose:

1. **Due video al giorno di resa media non bastano.** La resa per video sposta più del numero di video: per questo il lavoro della fase 1 è trovare il format, non riempire il calendario.
2. **Nessuna leva basta da sola.** Resa doppia, tre video al giorno e il doppio dei follower a parità di views, insieme, portano a circa una probabilità su due in 24 mesi.
3. **La leva meno costosa è la conversione.** Una serie riconoscibile e un motivo per seguire valgono quanto un video in più al giorno, e più.

## I cancelli

<!-- AUTO:cancelli -->
| Fase | Cancello | Serve | Oggi |  |
|---|---|---|---|---|
| 1. Validazione | follower combinati | 10.000 | da misurare | chiuso |
| 1. Validazione | format in SCALE (2 WIN in 3 test, poi mai un KILL) | 1 | 0 | chiuso |
| 1. Validazione | views mediane per post a 14 giorni, sulla piattaforma migliore | 3.000 | da misurare | chiuso |
| 1. Validazione | retention mediana diviso il target, sulla piattaforma migliore | 1,0 | da misurare | chiuso |
| 1. Validazione | nuovi follower ogni 1.000 views | 1,0 | da misurare | chiuso |
| 2. Raddoppio | follower combinati | 100.000 | da misurare | chiuso |
| 2. Raddoppio | format in SCALE | 2 | 0 | chiuso |
| 2. Raddoppio | views mediane per post a 14 giorni, sulla piattaforma migliore | 15.000 | da misurare | chiuso |
| 2. Raddoppio | condivisioni diviso il target, sulla piattaforma migliore | 1,0 | da misurare | chiuso |
| 2. Raddoppio | euro incassati negli ultimi 30 giorni | 1.000 | da misurare | chiuso |
| 3. Industrializzazione | follower combinati | 1.000.000 | da misurare | chiuso |
| 3. Industrializzazione | views mediane per post a 14 giorni, sulla piattaforma migliore | 60.000 | da misurare | chiuso |
| 3. Industrializzazione | euro ogni 1.000 views | 1,0 | da misurare | chiuso |
| 3. Industrializzazione | euro incassati negli ultimi 30 giorni | 10.000 | da misurare | chiuso |
<!-- /AUTO:cancelli -->

## Fase 1. Validazione, da 0 a 10.000

**Una domanda sola:** quale format trattiene più della mediana, tre volte su tre?

- Volume: 2 video diversi al giorno su 3 piattaforme, 6 post. Ogni piattaforma riceve un hook diverso, quindi ogni settimana prova 42 combinazioni.
- Decide il kill switch: 3 test persi di fila e il format si chiude, 2 vinti su 3 e raddoppia. Nessun format resta perché piace.
- Follower: la bio dice in una riga che cosa si trova qui, il commento fissato invita alla puntata dopo, le storie rimandano al Reel del giorno.
- Soldi: il calcolatore raccoglie contatti; dopo 50.000 views in un mese ci entra un link affiliato per voce di spesa. Nei video non si vende niente.

**Allarme:** 540 post usciti e meno di 2.000 follower. Allora si aprono le nicchie di riserva e si rifanno nome, bio e copertine prima di pubblicare altro.

## Fase 2. Raddoppio, da 10.000 a 100.000

**Una domanda sola:** quanto rende il format vincente quando gli si dà tutto lo spazio?

- Il format in SCALE prende il terzo slot giornaliero, poi quello del format più debole.
- Ogni format vincente diventa una serie con un appuntamento: la stessa città ogni lunedì, la lite del venerdì, il conto chiesto nei commenti.
- I commenti scrivono gli episodi: una città chiesta da 5 persone o un dilemma con 100 voti diventa uno script da solo.
- Soldi: il foglio dei conti ai contatti raccolti, affiliazioni su più voci di spesa, i primi sponsor a pacchetti di tre video.

**Allarme:** 2.700 post e meno di 20.000 follower. Allora si taglia il format più debole anche se non è ancora chiuso.

## Fase 3. Industrializzazione, da 100.000 a 1.000.000

**Una domanda sola:** ogni euro speso in un canale nuovo torna indietro?

- Un secondo canale nasce da un format in SCALE, mai da un'idea nuova. L'altra lingua si apre solo se quello italiano è in utile: la fabbrica cambia voce e dati, ma le fonti vanno rifatte Paese per Paese.
- Formati derivati: puntate lunghe su YouTube, dove una visualizzazione rende molto più che negli Shorts.
- Soldi su più livelli: sponsor di serie, prodotti propri, programma partner, la fabbrica data in uso ad altri.
- Persone: qualcuno che risponda ai commenti difficili e controlli le fonti. È il primo collo di bottiglia che le macchine non tolgono.

**Allarme:** 6.480 post e meno di 250.000 follower. Allora si vende la tecnologia invece di inseguire il numero.

## Che cosa può fermarci

| Rischio | Segnale | Contromossa |
|---|---|---|
| YouTube giudica i video «contenuto non autentico»: voce sintetica e modelli fissi | programma partner rifiutato, limiti alla distribuzione | dati verificati con la fonte in ogni video, storie diverse, voce umana registrata per i format vincenti (`growth/scripts/vo/`) |
| Le views vengono da pochissimi video | mediana ferma e media che sale | si decide sulla mediana e su tre test, mai su un colpo fortunato |
| Una cifra sbagliata nei commenti | critiche con la fonte | ogni numero ha fonte e data, si corregge nel commento fissato |
| Un account bloccato | errore dell'API o copertura a zero | tre piattaforme, mail raccolte dal calcolatore, file originali sempre in casa |
| Finiscono gli script | meno di 7 giorni coperti | l'Architetto lo segnala e prepara il brief; con una chiave API li scrive |
