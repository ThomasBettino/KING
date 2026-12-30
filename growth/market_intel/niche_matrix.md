# Nicchie: voti e scelta

**Si parte con tre coppie nicchia + format, tutte sui soldi di chi vive di stipendio in Italia:**

| | Nicchia | Format | Che cosa si vede | La leva |
|---|---|---|---|---|
| 1 | Soldi e lavoro | **Quanto resta** | un saldo che scende voce dopo voce | si resta per il numero finale |
| 2 | Statistica sociale | **Su 1.000** | mille puntini che si spengono; ne hai scelto uno | si resta per vedere se il proprio sopravvive |
| 3 | Dilemmi di soldi | **Chi ha ragione?** | due voci litigano, a metà arriva un fatto che ribalta | si commenta per schierarsi |

## La matrice

Voti da 1 a 10, più alto è meglio. «Spazio libero» è la saturazione a rovescio: 10 vuol dire poca concorrenza.

<!-- AUTO:matrice -->
| Nicchia | Hook (20%) | Retention e loop (20%) | Commenti intelligenti (20%) | Facilità di produzione (10%) | Monetizzazione (20%) | Spazio libero (10%) | Totale | Regole |
|---|---|---|---|---|---|---|---|---|
| **Soldi e lavoro in Italia** | 9 | 8 | 8 | 8 | 9 | 5 | **81** | passa |
| **Dilemmi di soldi** | 8 | 8 | 10 | 9 | 6 | 6 | **79** | passa |
| **Statistica sociale** | 9 | 9 | 7 | 8 | 6 | 8 | **78** | passa |
| Matematica dell'azzardo | 9 | 9 | 8 | 9 | 3 | 8 | **75** | **esclusa** |
| Calcio in numeri | 8 | 6 | 10 | 5 | 5 | 2 | **65** | a rischio |
| Strumenti di intelligenza artificiale | 7 | 6 | 6 | 6 | 8 | 2 | **62** | passa |
| Quiz visivi e illusioni | 8 | 7 | 8 | 9 | 2 | 3 | **62** | passa |
| Cronaca nera | 8 | 8 | 7 | 3 | 4 | 3 | **60** | a rischio |
| Video rilassanti e di lavorazioni | 7 | 9 | 4 | 7 | 2 | 2 | **53** | passa |
<!-- /AUTO:matrice -->

I voti sono giudizi motivati, non misure: le ragioni stanno in fondo, una per voto, e dove c'è un dato è scritto. Pesi e voti si cambiano in `niche_scores.json`; le tabelle le rifà `python3 growth/market_intel/score_niches.py --scrivi`.

## Perché queste tre insieme

1. **Un account, un solo pubblico.** Le piattaforme decidono a chi mostrare un video anche da chi ha guardato i precedenti. Tre temi lontani si rubano il pubblico a vicenda; questi tre parlano alla stessa persona. È anche la bandiera `topic_mismatch` delle regole di diagnosi.
2. **Tre segnali diversi, così un fallimento dice qualcosa.** «Quanto resta» si gioca sulla quota guardata, «Su 1.000» sui primi tre secondi e sul loop, «Chi ha ragione?» su commenti e condivisioni. Se cade uno sappiamo quale leva manca; con tre format simili no.
3. **La nicchia che rende paga le altre due.** Solo la prima ha qualcosa di utile da vendere a chi guarda. Le altre portano pubblico allo stesso calcolatore.
4. **Nessuna ripresa.** Tutte e tre nascono da numeri e testo: due video al giorno, sei file, tre minuti di calcolo.

## Quanto rendono davvero

<!-- AUTO:soldi -->
| Nicchia | Ogni 100.000 views | Ogni milione | Con che cosa |
|---|---|---|---|
| **Soldi e lavoro in Italia** | 62-270 € | 620-2.700 € | luce e gas, conto, sim, assicurazione |
| **Dilemmi di soldi** | 16-120 € | 160-1.200 € | gli stessi link, ma chi guarda pensa alla lite |
| **Statistica sociale** | 16-120 € | 160-1.200 € | gli stessi link, ma il tema porta altrove |
| Matematica dell'azzardo | 0 € | 0 € | affiliazioni vietate |
| Calcio in numeri | 0 € | 0 € | affiliazioni con le scommesse vietate, resta lo sponsor |
| Strumenti di intelligenza artificiale | 10-120 € | 100-1.200 € | abbonamenti software, forbice larga perché non ho trovato dati italiani |
| Quiz visivi e illusioni | 0-5 € | 0-50 € | nessun prodotto adatto trovato |
| Cronaca nera | 0-10 € | 0-100 € | libri e podcast, commissioni piccole |
| Video rilassanti e di lavorazioni | 0-5 € | 0-50 € | nessun prodotto adatto trovato |
<!-- /AUTO:soldi -->

Il conto: views × clic sul link × conversioni × valore di un contatto (26-36 €, da una fonte sola e debole). Clic e conversioni sono ipotesi. Le piattaforme non entrano perché per i primi mesi valgono zero:

- **TikTok** non include l'Italia nel programma che paga le views.
- **YouTube** divide gli incassi solo sopra 1.000 iscritti e 10 milioni di views in 90 giorni, 20 milioni dal 1° febbraio 2027. Dopo, 11-16 € ogni 100.000 views, uguali per quasi tutte le nicchie.
- **Instagram** non ha un pagamento per views aperto a tutti.

Uno sponsor paga i follower, non le views: 100-300 € a post sotto i 10.000, 300-1.500 € fra 10.000 e 100.000.

## Quanto è solida la scelta

Rifatta 10.000 volte, ogni volta con pesi diversi fino alla metà e con ogni voto sbagliato a caso. Quante volte ogni nicchia resta fra le prime tre:

<!-- AUTO:tenuta -->
| Nicchia | voti sbagliati di un punto | di due punti |
|---|---|---|
| Soldi e lavoro in Italia | 100% | 95% |
| Dilemmi di soldi | 100% | 91% |
| Statistica sociale | 99% | 89% |
| Calcio in numeri | 1% | 9% |
| Strumenti di intelligenza artificiale | 0% | 6% |
| Quiz visivi e illusioni | 0% | 6% |
| Cronaca nera | 0% | 3% |
<!-- /AUTO:tenuta -->

Questo dice che la scelta non dipende da un voto messo male. Non dice che i voti siano giusti: se ho torto sul motivo per cui un saldo che scende trattiene, ho torto su tutta la riga. Lo decide il primo verdetto, dopo dieci giorni.

## Le escluse che facevano gola

- **Matematica dell'azzardo**, 75 punti. Sarebbe quarta, e gli hook sono i migliori di tutti. Ma TikTok toglie dal Per te i contenuti su giochi e lotterie anche quando li criticano, e in Italia le affiliazioni sono vietate. Un terzo della distribuzione e tutti i ricavi persi in partenza.
- **Calcio**, 65 punti. Commenti infiniti, ma senza immagini proprie e con le scommesse fuori legge resta poco su cui costruire.
- **Riserva:** intelligenza artificiale, ma non come recensioni di app, dove lo spazio è già pieno. Entra come «IA e lavoro» dentro gli stessi tre format, così l'account resta nello stesso giro di interessi e cambia una cosa sola, l'argomento. I 18 argomenti sono già in [backlog.json](../scripts/backlog.json), sei per format.
  - Entra da sola in due casi: tutti i format chiusi, oppure nessuna vittoria dopo tre verdetti e views sotto il passo. Nel secondo caso prende il posto dell'argomento del format ultimo in classifica.
  - I quiz visivi vengono dopo: hanno un punteggio, non ancora gli argomenti.

## Che cosa smentirebbe la scelta

| Se succede | Vuol dire | Si fa |
|---|---|---|
| Al primo verdetto «Quanto resta» ha la quota guardata peggiore dei tre | il contatore non tiene, il voto 8 era sbagliato | si accorciano i cali a 2,5 secondi: è già il test della settimana dopo |
| «Chi ha ragione?» prende meno commenti di «Quanto resta» | si litiga sui numeri, non sulle persone | i dilemmi passano dentro i conti, con una cifra in gioco |
| Il radar trova in 21 giorni più di 20 video esplosi con un saldo a schermo | lo spazio libero non c'è | si cambia forma, non tema |
| TikTok limita un video sui soldi | la regola è più larga di come l'ho letta | quel tema resta su Instagram e YouTube, come per la lotteria di CR-002 |

## Le ragioni, voto per voto

<!-- AUTO:motivi -->
<details><summary>Soldi e lavoro in Italia, 81 punti</summary>

- Hook 9: Una cifra che uno riconosce come propria ferma il pollice: affitto, busta paga, pieno.
- Retention e loop 8: Un saldo che scende lascia aperta una domanda sola, «quanto resta», fino all'ultimo secondo.
- Commenti intelligenti 8: Ognuno ha il suo conto e pensa che quello del video sia sbagliato.
- Facilità di produzione 8: Tutto da numeri pubblici: 6 video al giorno prodotti in 3 minuti di calcolo. *(dato)*
- Monetizzazione 9: È l'unica nicchia con affiliazioni utili a chi guarda: 26-36 € a contatto su luce, conto, assicurazione (fonte debole). *(dato)*
- Spazio libero 5: Molti creator di finanza già affermati. Il conto che scende a schermo sembra libero, ma da qui non ho potuto aprire i profili per controllare.
- Regole: Solo conti e prezzi, mai consigli di investimento: quelli li vigila Consob.

</details>
<details><summary>Dilemmi di soldi, 79 punti</summary>

- Hook 8: Si entra a lite iniziata: bastano due battute per avere un'opinione.
- Retention e loop 8: Un colpo di scena a metà ribalta chi aveva già scelto.
- Commenti intelligenti 10: È il solo format in cui il commento è il contenuto: ci si schiera, si racconta la propria regola.
- Facilità di produzione 9: Due carte, due voci, nessuna ripresa e pochissimi dati da verificare.
- Monetizzazione 6: Vende poco direttamente; regge prodotti propri e sponsor leggeri.
- Spazio libero 6: Le storie di coppia abbondano, quelle con un conto o una legge in fondo sono poche.
- Regole: Niente nomi né casi riconoscibili. I biglietti della lotteria solo su Instagram e YouTube.

</details>
<details><summary>Statistica sociale, 78 punti</summary>

- Hook 9: «Su 1.000 persone» più un colore: si capisce senza audio in meno di un secondo.
- Retention e loop 9: Si sceglie un puntino e si resta per vedere se sopravvive; il finale si riaggancia all'inizio.
- Commenti intelligenti 7: Si commenta per dire da che parte si è finiti, meno per litigare.
- Facilità di produzione 8: Grafica generata; il lavoro è trovare la fonte giusta.
- Monetizzazione 6: Serve a far crescere il canale, rende di riflesso sulle offerte delle altre due.
- Spazio libero 8: Non ho trovato in italiano chi racconti un dato come una selezione in diretta: lo confermerà o smentirà il radar.
- Regole: Solo dati aggregati con fonte; mai su salute o gruppi deboli.

</details>
<details><summary>Matematica dell'azzardo, 75 punti</summary>

- Hook 9: «Quante volte devi giocare per vincere»: curiosità immediata.
- Retention e loop 9: Una simulazione che va avanti fino alla vincita non si interrompe.
- Commenti intelligenti 8: Chi gioca difende il proprio metodo.
- Facilità di produzione 9: È tutta simulazione.
- Monetizzazione 3: Le uniche affiliazioni ricche sono illegali. *(dato)*
- Spazio libero 8: Pochi la fanno, proprio per il divieto.
- Regole: TikTok toglie dal Per te i contenuti su giochi e lotterie, anche se li criticano; la pubblicità di scommesse in Italia è vietata.

</details>
<details><summary>Calcio in numeri, 65 punti</summary>

- Hook 8: Un nome famoso basta.
- Retention e loop 6: Senza le immagini della partita la tensione cala.
- Commenti intelligenti 10: Il tifo litiga da solo.
- Facilità di produzione 5: Va inseguita la cronaca, ogni giorno, e senza filmati propri.
- Monetizzazione 5: Resta solo lo sponsor: le scommesse sono fuori legge. *(dato)*
- Spazio libero 2: Fra le più affollate in Italia.
- Regole: Immagini e loghi hanno un proprietario; le affiliazioni con le scommesse sono vietate.

</details>
<details><summary>Strumenti di intelligenza artificiale, 62 punti</summary>

- Hook 7: Funziona quando mostra un risultato, ma ormai li mostrano tutti.
- Retention e loop 6: Una volta capito il trucco si va via.
- Commenti intelligenti 6: «Come si chiama?» e poco altro.
- Facilità di produzione 6: Ogni strumento va provato e registrato, e invecchia in un mese.
- Monetizzazione 8: Affiliazioni ricorrenti sui software.
- Spazio libero 2: Satura in tutte le lingue.
- Regole: Riserva numero uno. I voti sono per le recensioni di app; se entra, entra come «IA e lavoro» dentro i nostri format, con 18 argomenti già pronti.

</details>
<details><summary>Quiz visivi e illusioni, 62 punti</summary>

- Hook 8: «Lo vedi?» funziona in ogni lingua.
- Retention e loop 7: Si resta per la soluzione, poi il video è finito.
- Commenti intelligenti 8: Ognuno scrive la propria risposta.
- Facilità di produzione 9: Si genera a ripetizione.
- Monetizzazione 2: Pubblico generico: non c'è niente da vendergli.
- Spazio libero 3: Migliaia di canali identici, e YouTube penalizza proprio quelli.
- Regole: Riserva numero due: solo il punteggio, gli argomenti sono da scrivere.

</details>
<details><summary>Cronaca nera, 60 punti</summary>

- Hook 8: Un mistero apre da solo.
- Retention e loop 8: La storia tiene, ma rende di più lunga.
- Commenti intelligenti 7: Teorie, a volte contro persone vere.
- Facilità di produzione 3: Ogni caso chiede ore di verifica.
- Monetizzazione 4: Gli inserzionisti la evitano.
- Spazio libero 3: Podcast e canali già affermati.
- Regole: Persone reali, famiglie, diffamazione; limiti di età e di pubblicità.

</details>
<details><summary>Video rilassanti e di lavorazioni, 53 punti</summary>

- Hook 7: Il gesto ipnotizza, la prima immagine è tutto.
- Retention e loop 9: Loop perfetto per natura.
- Commenti intelligenti 4: Si guarda in silenzio.
- Facilità di produzione 7: Facile da ripetere, solo se si gira il materiale.
- Monetizzazione 2: Un pubblico mondiale che non compra niente.
- Spazio libero 2: Satura e piena di copie.
- Regole: Con immagini di altri diventa contenuto riutilizzato.

</details>
<!-- /AUTO:motivi -->

Fonti in [sources.md](sources.md).
