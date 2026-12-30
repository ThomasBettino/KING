# Lotto 02, 14 script

Lo scrive `python3 -m pipelines.pages` dai file JSON di questa cartella: le correzioni si fanno là. I secondi sono quelli con l'hook A; nel video li fissa la voce, frase per frase. Fatti da riaprire prima di pubblicare: 26, si confermano con `python3 -m pipelines.autoposter fatti ID --ok`.

| Script | Titolo | Format | Durata |
|---|---|---|---|
| [QR-006](#qr-006-1000--di-tredicesima-dove-sono-finiti) | 1.000 € di tredicesima: dove sono finiti | Quanto resta | 29,9 s |
| [SM-023](#sm-023-1000-pensionati-quanti-sotto-i-1000-euro) | 1.000 pensionati: quanti sotto i 1.000 euro | Su 1.000 | 28,9 s |
| [CR-014](#cr-014-lidraulico-500--con-la-fattura-400-senza) | L'idraulico: 500 € con la fattura, 400 senza | Chi ha ragione? | 30,9 s |
| [SM-018](#sm-018-1000-ore-di-lavoro-quante-sono-tue) | 1.000 ore di lavoro: quante sono tue | Su 1.000 | 30,8 s |
| [CR-005](#cr-005-il-figlio-di-28-anni-in-casa-deve-pagare) | Il figlio di 28 anni in casa: deve pagare? | Chi ha ragione? | 29,7 s |
| [QR-014](#qr-014-il-divano-a-tasso-zero-quanto-lo-paghi) | Il divano a tasso zero: quanto lo paghi | Quanto resta | 27,4 s |
| [QR-011](#qr-011-10-ore-di-straordinario-quanto-resta) | 10 ore di straordinario: quanto resta | Quanto resta | 29,5 s |
| [SM-007](#sm-007-1000-matrimoni-quanti-reggono-dieci-anni) | 1.000 matrimoni: quanti reggono dieci anni | Su 1.000 | 26,8 s |
| [CR-006](#cr-006-la-busta-agli-sposi-100--bastano) | La busta agli sposi: 100 € bastano? | Chi ha ragione? | 31,1 s |
| [SM-008](#sm-008-1000-matricole-quante-si-laureano-in-tre-anni) | 1.000 matricole: quante si laureano in tre anni | Su 1.000 | 29,4 s |
| [CR-007](#cr-007-500--prestati-a-un-amico) | 500 € prestati a un amico | Chi ha ragione? | 29,0 s |
| [QR-010](#qr-010-2000--fatturati-quanti-sono-tuoi) | 2.000 € fatturati: quanti sono tuoi | Quanto resta | 30,4 s |
| [QR-012](#qr-012-130--di-carrello-che-cosa-lasci-giù) | 130 € di carrello: che cosa lasci giù | Quanto resta | 28,4 s |
| [SM-014](#sm-014-1000-giorni-tuoi-quanti-li-passi-online) | 1.000 giorni tuoi: quanti li passi online | Su 1.000 | 29,6 s |

## QR-006. 1.000 € di tredicesima: dove sono finiti

«Quanto resta», 29,9 secondi. Esce venerdì 8 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Tredicesima: meno 380 di casa. E poi? | LA TREDICESIMA / SE NE VA COSÌ | `CONTO_IN_CORSO` |
| B | 1.000 euro di tredicesima. Dove sono finiti? | 1.000 € DI TREDICESIMA / DOVE SONO FINITI? | `NUMERO_SHOCK` |
| C | La tredicesima non l'hai spesa in regali. | LA TREDICESIMA? / NON L'HAI SPESA IN REGALI | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,9-9,0 | premessa | Su 1.000 euro di tredicesima, ecco le spese degli italiani a dicembre. | SU 1.000 € DI TREDICESIMA / ECCO LE SPESE DEGLI ITALIANI |
| 9,0-11,4 | calo | Spese di casa: 380. |  |
| 11,4-13,8 | calo | Mutuo e arretrati: 302. |  |
| 13,8-16,1 | nota | E non hai ancora fatto un regalo. | E ANCORA NESSUN REGALO |
| 16,1-18,4 | calo | I regali: 143. |  |
| 18,4-23,9 | finale | Restano 175 euro. I regali erano la spesa più piccola. | RESTANO 175 € / I REGALI: LA SPESA PIÙ PICCOLA |
| 23,9-29,9 | domanda | La tua tredicesima l'hai spesa, o l'hai messa da parte? Scrivilo nei commenti. | LA TUA TREDICESIMA: / SPESA O MESSA DA PARTE? |

- **Commento d'esempio, a schermo.** «Spesa il giorno dopo. Grazie, caldaia»
- **Loop.** Arriva un'altra tredicesima: il contatore risale a 1.000 e dicembre ricomincia.
- **Commenti.** La tua tredicesima l'hai spesa, o l'hai messa da parte? (`CONFESSIONE`). Primo commento: Qual è la voce che si è mangiata la tua: casa, rate o regali?
- **A chi si manda.** Chi ha detto «quest'anno la metto da parte»: arriva a feste finite, quando il conto è già chiaro.
- **TikTok.** Tredicesima: su 1.000 euro quanti sono finiti in casa, rate e regali. Stima Confesercenti. #tredicesima #soldi #natale #stipendio
- **Instagram Reels.** Non sono i regali a mangiarsi la tredicesima. Stima Confesercenti di dicembre 2026, riportata a 1.000 euro. La voce più grande è la solita: la casa. #tredicesima #soldi #risparmio #casa
- **YouTube Shorts.** 1.000 € di tredicesima: dove sono finiti? — Casa, mutui, conti in sospeso e regali: come se ne va la tredicesima degli italiani, riportata a 1.000 euro. Fonte: Confesercenti, stima di dicembre 2026.
- **Numeri e fonti.**
  - Tredicesime 2026: 54,6 miliardi netti. Il 38% va a casa e famiglia, bollette comprese, 16,5 miliardi a mutui e conti in sospeso, il 14,3% ai regali ([Confesercenti, stima di dicembre 2026 (via Avvenire)](https://www.avvenire.it/attualita/la-tredicesima-vale-piu-di-54-miliardi-ma-un-terzo-se-ne-va-gia-in-mutui-bollette-e-spese-fisse_116936), 2026-12) **da ricontrollare**
  - Il 17,5% delle tredicesime 2026 va a risparmio e investimenti ([Confesercenti, stima di dicembre 2026 (via Avvenire)](https://www.avvenire.it/attualita/la-tredicesima-vale-piu-di-54-miliardi-ma-un-terzo-se-ne-va-gia-in-mutui-bollette-e-spese-fisse_116936), 2026-12) **da ricontrollare**

## SM-023. 1.000 pensionati: quanti sotto i 1.000 euro

«Su 1.000», 28,9 secondi. Esce venerdì 8 gennaio: TikTok 12:45 con l'hook C, Instagram 13:15 con l'hook A, YouTube 13:00 con l'hook B. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Metà dei pensionati sta sotto i 1.000 euro.» Non è così. | «METÀ SOTTO I 1.000 €» / NON È COSÌ | `SMENTITA` |
| B | 1.000 pensionati. Quanti stanno sotto i 1.000 euro? | 1.000 PENSIONATI / QUANTI SOTTO I 1.000 €? | `NUMERO_SHOCK` |
| C | Sotto i 1.000 euro: un pensionato su due o su quattro? | PENSIONE SOTTO I 1.000 € / 1 SU 2 O 1 SU 4? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,8-10,3 | premessa | Ogni puntino è un pensionato. Spengo chi supera i 1.500 euro: 550. | 1 PUNTINO = 1 PENSIONATO / SPENGO CHI SUPERA I 1.500 €: 550 |
| 10,3-13,3 | passaggio | Altri 175 superano i 1.000. |  |
| 13,3-17,4 | nota | Un assegno su due è sotto i 1.000, ma tanti ne prendono due. | 1 ASSEGNO SU 2: SOTTO I 1.000 € / MA TANTI NE PRENDONO DUE |
| 17,4-22,9 | finale | Restano 275: poco più di uno su quattro, non la metà. | POCO PIÙ DI 1 SU 4 / NON 1 SU 2 |
| 22,9-28,9 | domanda | Tu alla pensione ci credi, o ti metti i soldi da parte? Scrivilo nei commenti. | ALLA PENSIONE CI CREDI / O TI METTI I SOLDI DA PARTE? |

- **Commento d'esempio, a schermo.** «Metto da parte. Non si sa mai»
- **Loop.** I puntini si riaccendono tutti: altri mille pensionati, stessa domanda.
- **Commenti.** Tu alla pensione ci credi, o ti metti i soldi da parte? (`SCHIERAMENTO`). Primo commento: Sono importi lordi e contano tutti gli assegni di una persona. Chi non è ancora in pensione: quanto pensi di prendere?
- **A chi si manda.** Chi dice «tanto non la vedremo»: gli mette davanti i numeri al posto della frase fatta.
- **TikTok.** Quanti pensionati prendono meno di 1.000 euro al mese? Dati INPS 2025, un puntino per persona. #pensione #inps #soldi #statistica
- **Instagram Reels.** «Metà dei pensionati è sotto i 1.000 euro»: la frase gira da anni, i numeri dicono altro. Dati INPS 2025, importi lordi. La metà sono gli assegni, non le persone: uno su tre ne riceve più di uno. #pensione #pensionati #inps #soldi
- **YouTube Shorts.** 1.000 pensionati: quanti prendono meno di 1.000 € al mese? — Le pensioni italiane per fascia di importo, un puntino per pensionato. Fonte: INPS, Osservatorio sulle prestazioni pensionistiche, dati 2025, importi lordi.
- **Numeri e fonti.**
  - Nel 2025 i pensionati sono 16.405.073: il 27,5% ha redditi da pensione sotto i 1.000 € lordi al mese ([INPS, Osservatorio sulle prestazioni pensionistiche, dati 2025](https://www.inps.it/it/it/inps-comunica/notizie/dettaglio-news-page.news.2026.10.osservatorio-su-prestazioni-pensionistiche-e-beneficiari-i-dati-2025.html), 2025) **da ricontrollare**
  - Fra 1.000 e 1.500 € sono 2.871.778 pensionati (17,5%), da 5.000 € in su 477.654 (2,9%) ([INPS, dati 2025 (via Orizzonte Scuola)](https://www.orizzontescuola.it/pensioni-nel-2025-spesa-a-3724-miliardi-23-oltre-164-milioni-i-beneficiari-persiste-il-divario-di-genere-i-dati-inps/), 2025) **da ricontrollare**
  - Sotto i 1.000 € è il 53% delle singole pensioni; il 32% dei pensionati ne riceve due o più ([INPS, dati 2025 (via Focus Risparmio)](https://www.focusrisparmio.com/news/inps-pensioni-osservatorio-2025), 2025) **da ricontrollare**
- **Attenzione.** Tema sensibile: nessun giudizio su chi prende poco o tanto, nessuno slogan politico.

## CR-014. L'idraulico: 500 € con la fattura, 400 senza

«Chi ha ragione?», 30,9 secondi. Esce sabato 9 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C, YouTube 13:00 con l'hook A. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Senza fattura ci fa lo sconto!» «E le tasse chi le paga?» | «SENZA FATTURA: SCONTO!» / «E LE TASSE CHI LE PAGA?» | `CONFLITTO_DIRETTO` |
| B | Se paghi senza fattura, non hai fatto questo conto. | SENZA FATTURA? / NON HAI FATTO QUESTO CONTO | `ACCUSA_DIRETTA` |
| C | 500 con la fattura o 400 senza? | IDRAULICO: 500 € CON FATTURA / O 400 € SENZA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,6-9,2 | la lite | Franco e Marta rifanno i tubi: 500 euro con fattura, 400 senza. | RIFANNO I TUBI DEL BAGNO / 500 € CON FATTURA, 400 SENZA |
| 9,2-11,8 | parla uno | Cento euro in meno: affare fatto. | 100 € IN MENO: AFFARE FATTO |
| 11,8-14,6 | parla l'altro | E se si rompe di nuovo, a chi lo dici? | E SE SI ROMPE DI NUOVO? |
| 14,6-19,3 | colpo di scena | Però con la fattura il fisco ne ridà 250, in dieci anni. | PERÒ CON LA FATTURA / IL FISCO NE RIDÀ 250 IN 10 ANNI |
| 19,3-25,2 | finale | Con la fattura alla fine paghi 250 euro, ma ci vogliono dieci anni. | CON FATTURA: ALLA FINE 250 € / MA CI VOGLIONO 10 ANNI |
| 25,2-30,9 | domanda | Chi ha ragione, Franco o Marta? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Franco: «senza fattura: 100 € subito». Marta: «con fattura: 250 € indietro».
- **Loop.** Suona il campanello: altro idraulico, stessa domanda.
- **Commenti.** Chi ha ragione, Franco o Marta? (`SCHIERAMENTO`). Primo commento: Vale per la prima casa, se rifai l'impianto, paghi con bonifico e hai abbastanza Irpef da scalare. A te quante volte hanno chiesto «con o senza»?
- **A chi si manda.** Chi sta rifacendo il bagno: gli fa rifare il conto prima di dire sì allo sconto.
- **TikTok.** L'idraulico ti fa lo sconto senza fattura: conviene davvero? Il conto con la detrazione 2027. #casa #bagno #ristrutturazione #bonuscasa
- **Instagram Reels.** «Con la fattura sono 500, senza faccio 400.» La frase che abbiamo sentito tutti. Poi c'è la detrazione: 50% sulla prima casa, in dieci anni, se rifai l'impianto e paghi con bonifico. Senza fattura non c'è neanche una garanzia da far valere. Storia inventata, conti veri. #casa #ristrutturazione #bonuscasa #soldi
- **YouTube Shorts.** Idraulico: 500 € con fattura o 400 € senza? Il conto vero — Sconto senza fattura o detrazione in dieci anni: quanto si paga davvero per rifare le tubature del bagno. Detrazione del 50% sulla prima casa, legge di bilancio 2027. Storia inventata, conti veri.
- **Numeri e fonti.**
  - Ristrutturazioni 2027: detrazione Irpef del 50% sull'abitazione principale e del 36% sulle altre case, fino a 96.000 € di spesa, in dieci rate annuali ([Legge di bilancio 2027 (via Ingenio)](https://www.ingenio-web.it/articoli/legge-di-bilancio-2027-confermati-bonus-ristrutturazioni-ed-ecobonus-al-50-per-le-prime-case/), 2026-12) **da ricontrollare**
- **Attenzione.** Non deve sembrare un invito a pagare in nero: il payoff dà ragione alla fattura.
- **Attenzione.** Vale per la manutenzione straordinaria (rifare le tubature), non per riparare un rubinetto: lo dice il commento fissato.

## SM-018. 1.000 ore di lavoro: quante sono tue

«Su 1.000», 30,8 secondi. Esce sabato 9 gennaio: TikTok 19:15 con l'hook A, Instagram 20:00 con l'hook B, YouTube 17:30 con l'hook C. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Sei mesi l'anno li lavori per lo Stato.» Non proprio. | «6 MESI L'ANNO PER LO STATO» / NON PROPRIO | `SMENTITA` |
| B | 1.000 ore di lavoro. Guarda quante restano tue. | 1.000 ORE DI LAVORO / QUANTE SONO TUE? | `NUMERO_SHOCK` |
| C | Da che mese lavori per te: marzo o giugno? | DA CHE MESE LAVORI PER TE? / MARZO O GIUGNO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,4-9,3 | premessa | Ogni puntino è un'ora di lavoro. 241 vanno nei contributi dell'azienda. | 1 PUNTINO = 1 ORA DI LAVORO / CONTRIBUTI DELL'AZIENDA: 241 |
| 9,3-11,8 | passaggio | I contributi tuoi: altre 70. |  |
| 11,8-14,4 | nota | Qui dentro c'è soprattutto la tua pensione. | SOPRATTUTTO PENSIONE: LA TUA |
| 14,4-18,2 | passaggio | L'Irpef, la tassa sul reddito: 147. |  |
| 18,2-24,5 | finale | Te ne restano 542. È come lavorare per te solo dal 17 giugno. | PER TE: 542 ORE SU 1.000 / COME DIRE: DAL 17 GIUGNO |
| 24,5-30,8 | domanda | Meglio meno tasse sullo stipendio, o una pensione più alta? Scrivilo nei commenti. | MENO TASSE SULLO STIPENDIO / O UNA PENSIONE PIÙ ALTA? |

- **Commento d'esempio, a schermo.** «Meno tasse. Alla pensione ci penso io»
- **Loop.** Riparte l'anno: primo gennaio, mille ore da rifare.
- **Commenti.** Meglio meno tasse sullo stipendio, o una pensione più alta? (`SCHIERAMENTO`). Primo commento: Nelle 311 ore di contributi c'è soprattutto la pensione, nell'Irpef scuole e ospedali. Tu che cosa lasceresti così e che cosa no?
- **A chi si manda.** Chi conta i giorni alle ferie: gli dà una data da segnare sul calendario.
- **TikTok.** Fino a che giorno dell'anno lavori per tasse e contributi? Dati OCSE, un puntino per ora. #lavoro #stipendio #tasse #irpef
- **Instagram Reels.** «Sei mesi l'anno lavori per lo Stato» è una frase comoda, ma mette insieme due cose diverse. Dati OCSE 2026: lavoratore single, retribuzione media. I contributi diventano soprattutto pensione, l'Irpef paga scuole, ospedali, strade. #lavoro #stipendio #bustapaga #pensione
- **YouTube Shorts.** 1.000 ore di lavoro: da che giorno dell'anno lavori per te? — Contributi dell'azienda, contributi tuoi, Irpef: le ore che servono a pagarli, un puntino per ora. Lavoratore single con retribuzione media. Fonte: OCSE, Taxing Wages 2026.
- **Numeri e fonti.**
  - Cuneo fiscale 2025 di un lavoratore single senza figli con retribuzione media: 45,8% del costo del lavoro ([OCSE, Taxing Wages 2026 (via Assolombarda)](https://www.assolombarda.it/centro-studi/nel-2025-in-italia-si-riduce-il-cuneo-fiscale-45-8-la-stima-dell2019ocse-dal-47-1-del-2024-1), 2025)
  - Tasse e contributi del lavoratore: 28,6% della retribuzione lorda media ([OCSE, Taxing Wages 2026, scheda Italia](https://www.oecd.org/content/dam/oecd/en/publications/reports/2026/04/taxing-wages-2026-country-notes_491a0e97/italy_cac3ab59/80db66e3-en.pdf), 2025) **da ricontrollare**
  - Contributi previdenziali a carico del dipendente: 9,19% della retribuzione lorda ([INPS, aliquote 2026 (via Centro Fiscale)](https://centrofiscale.com/contributi-inps-busta-paga-2026/), 2026) **da ricontrollare**
- **Attenzione.** Tema fiscale: tenere entrambe le letture (pensione e servizi), nessuno slogan politico.

## CR-005. Il figlio di 28 anni in casa: deve pagare?

«Chi ha ragione?», 29,7 secondi. Esce domenica 10 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Da oggi paghi 300 euro.» «Ma sono tuo figlio!» | «DA OGGI PAGHI 300 €» / «MA SONO TUO FIGLIO!» | `CONFLITTO_DIRETTO` |
| B | A 28 anni vivi dai tuoi e non paghi niente? | 28 ANNI, DAI TUOI / E NON PAGHI NIENTE? | `ACCUSA_DIRETTA` |
| C | A 28 anni dai tuoi: l'affitto si paga o no? | 28 ANNI, A CASA DEI TUOI / SI PAGA, SÌ O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,2-8,6 | la lite | Il figlio ha 28 anni e guadagna 1.600 euro. In casa non mette niente. | 28 ANNI, GUADAGNA 1.600 € / IN CASA NON METTE NIENTE |
| 8,6-12,2 | parla uno | Luce, gas e spesa: voglio 300 euro al mese. | LUCE, GAS E SPESA: 300 € AL MESE |
| 12,2-14,2 | parla l'altro | Ma allora vado in affitto! | ALLORA VADO IN AFFITTO! |
| 14,2-17,2 | colpo di scena | Però quei soldi la madre li mette da parte per lui. | PERÒ LEI QUEI SOLDI / LI METTE DA PARTE PER LUI |
| 17,2-23,7 | finale | In due anni sono 7.200 euro: la caparra per una casa sua. Ma lui non lo sa. | IN 2 ANNI: 7.200 € PER LA SUA CASA / MA LUI NON LO SA |
| 23,7-29,7 | domanda | Chi ha ragione, la madre o il figlio? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** La madre: «chi lavora paga». Il figlio: «un figlio non paga».
- **Loop.** Un'altra cena, un altro mese: «Da oggi paghi...».
- **Commenti.** Chi ha ragione, la madre o il figlio? (`SCHIERAMENTO`). Primo commento: In Italia si esce di casa in media a 30,2 anni. A casa vostra chi lavora versa qualcosa?
- **A chi si manda.** Chi ha 28 anni e vive coi suoi: apre il discorso che a tavola non fa nessuno.
- **TikTok.** Lavori e vivi ancora dai tuoi: è giusto dare qualcosa in casa ogni mese? #genitori #figli #famiglia #soldi
- **Instagram Reels.** A casa dei suoi non ha mai pagato niente. Poi una sera sua madre gli chiede 300 euro. Lui si offende. Lei non gli dice il perché. In Italia si esce di casa in media a 30,2 anni (Eurostat, 2025). Storia inventata, conti veri. #famiglia #genitori #convivenza #soldi
- **YouTube Shorts.** 28 anni, lavora e vive coi suoi: deve pagare l'affitto? — La madre gli chiede 300 euro al mese, lui minaccia di andarsene. Quello che non sa cambia tutto. Storia inventata, conti veri.
- **Numeri e fonti.**
  - Nel 2025 si esce di casa in media a 30,2 anni in Italia e a 26,3 nella Ue ([Eurostat, settembre 2026 (via Open)](https://www.open.online/2026/09/22/eta-giovani-lasciare-casa-italia-eurostat/), 2025) **da ricontrollare**

## QR-014. Il divano a tasso zero: quanto lo paghi

«Quanto resta», 27,4 secondi. Esce domenica 10 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Compri a tasso zero? 48 euro sono di spese. | DIVANO A TASSO ZERO / IN 12 RATE | `CONTO_IN_CORSO` |
| B | Divano a tasso zero. Ma paghi 67 euro in più. | DIVANO A TASSO ZERO / MA PAGHI 67 € IN PIÙ | `NUMERO_SHOCK` |
| C | Hai firmato a tasso zero? Allora perché paghi di più? | HAI FIRMATO A TASSO ZERO? / E PERCHÉ PAGHI DI PIÙ? | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,6-9,5 | premessa | Il divano costa 2.500 euro, ma a rate ne paghi di più: sono le spese. | PREZZO: 2.500 €. A RATE: 2.567 € / SONO LE SPESE |
| 9,5-11,9 | calo | Quattro euro a rata: 48. |  |
| 11,9-14,0 | calo | Imposta di bollo: 16. |  |
| 14,0-15,8 | calo | Comunicazioni: 3. |  |
| 15,8-21,0 | finale | Il tasso è zero, ma le spese no. Il tasso vero è il 5 per cento. | IL TASSO È ZERO, LE SPESE NO / TASSO VERO (TAEG): 5% |
| 21,0-27,4 | domanda | Un divano lo compri a rate, o aspetti di avere i soldi? Scrivilo nei commenti. | UN DIVANO NUOVO: A RATE / O ASPETTI DI AVERE I SOLDI? |

- **Commento d'esempio, a schermo.** «Aspetto. Intanto mi siedo per terra»
- **Loop.** Nuovo cartello in vetrina, stesso zero gigante: si ricomincia.
- **Commenti.** Un divano lo compri a rate, o aspetti di avere i soldi? (`SCHIERAMENTO`). Primo commento: Il tasso zero vero esiste: TAN e TAEG tutti e due a zero. Qual è l'ultima cosa che hai preso a rate?
- **A chi si manda.** Chi sta per firmare un finanziamento: gli dice quale riga guardare prima di firmare.
- **TikTok.** Tasso zero: perché alla fine paghi più del prezzo? La riga da guardare prima di firmare. #tassozero #rate #finanziamento #soldi
- **Instagram Reels.** Zero interessi non vuol dire zero spese. Esempio con le condizioni di un'offerta reale del 2026: 12 rate, incasso, bollo, comunicazioni. La riga che le somma tutte si chiama TAEG. #tassozero #rate #casa #soldi
- **YouTube Shorts.** Divano a tasso zero: quanto paghi davvero? — Interessi zero, ma incasso rata, imposta di bollo e comunicazioni si pagano: il conto di un finanziamento in 12 rate e la differenza fra TAN e TAEG. Esempio con le condizioni di un'offerta reale del 2026.
- **Numeri e fonti.**
  - Offerta 2026 a TAN 0%: 2.500 € in 12 rate da 208,34 €, più 4 € d'incasso a rata e 16 € di imposta di bollo; totale dovuto 2.567,28 €, TAEG 5,07% ([Fiditalia, esempio rappresentativo di un'offerta 2026](https://www.fiditalia.it/pdf/piazzetta_2026.pdf), 2026) **da ricontrollare**
- **Attenzione.** Non nominare il marchio dell'offerta a schermo né nelle didascalie.

## QR-011. 10 ore di straordinario: quanto resta

«Quanto resta», 29,5 secondi. Esce lunedì 11 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Gli straordinari? 60 euro se ne vanno in Irpef. | I TUOI STRAORDINARI / 10 ORE, 200 € LORDI | `CONTO_IN_CORSO` |
| B | Straordinari, 200 euro. Lordi, però. | STRAORDINARI: 200 € / LORDI, PERÒ | `NUMERO_SHOCK` |
| C | Dici sempre sì agli straordinari? Guarda la busta paga. | SEMPRE SÌ AGLI STRAORDINARI? / GUARDA LA BUSTA PAGA | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,6-9,8 | premessa | Fai 10 ore in più a 20 euro lordi: sono 200 euro. Ma non arrivano tutti a te. | 10 ORE IN PIÙ A 20 € = 200 € / MA NON ARRIVANO TUTTI A TE |
| 9,8-12,1 | calo | I contributi: 18 euro. |  |
| 12,1-14,0 | calo | L'Irpef: 60 euro. |  |
| 14,0-16,6 | nota | Sulle ore in più le tasse pesano di più. | SULLE ORE IN PIÙ PESANO DI PIÙ |
| 16,6-18,4 | calo | E altre tasse: 20. |  |
| 18,4-23,1 | finale | In tasca ti restano 102 euro. Dieci l'ora, non 20. | IN TASCA: 102 € / 10 € L'ORA, NON 20 € |
| 23,1-29,5 | domanda | Per dieci euro l'ora, gli straordinari li fai o dici di no? Scrivilo nei commenti. | STRAORDINARI A 10 € L'ORA: / LI FAI O DICI DI NO? |

- **Commento d'esempio, a schermo.** «Dico di no. Il divano paga meglio»
- **Loop.** Il capo si affaccia alla porta: «Ti fermi un'altra ora?».
- **Commenti.** Per dieci euro l'ora, gli straordinari li fai o dici di no? (`SCHIERAMENTO`). Primo commento: Conto senza figli e senza bonus. Su notte, festivi e turni c'è un'imposta ridotta al 15%: lì resta di più. Tu a quanto l'ora diresti di sì?
- **A chi si manda.** Il collega che non dice mai di no: gli dice quanto vale davvero quella sera in più.
- **TikTok.** Straordinari: quanto ti resta davvero di 10 ore in più? Il conto con le aliquote 2027. #straordinari #bustapaga #stipendio #lavoro
- **Instagram Reels.** Quando ti chiedono un'ora in più, il conto lo fai sul lordo o sul netto? Esempio: imponibile di 30.000 euro, 10 ore a 20 euro, addizionali intorno al 2%. Maggiorazioni per notte, festivi e turni seguono regole diverse. #straordinari #lavoro #stipendio #colleghi
- **YouTube Shorts.** 10 ore di straordinario: quanto ti resta davvero? — Contributi, Irpef, detrazione che cala e addizionali: dove finiscono 200 euro lordi di straordinari con un imponibile di 30.000 euro. Regole Irpef 2027.
- **Numeri e fonti.**
  - Irpef 2027: 33% sulla parte di reddito fra 28.000 e 55.000 € ([Legge di bilancio 2027 (via QuiFinanza)](https://quifinanza.it/fisco-tasse/irpef-33-2027-fino-55000-euro/1029238/), 2027) **da ricontrollare**
  - Detrazione per lavoro dipendente fra 28.000 e 50.000 €: 1.910 × (50.000 − reddito) / 22.000 ([Fiscomania, detrazioni da lavoro dipendente](https://fiscomania.com/detrazioni-per-redditi-da-lavoro-dipendente/), 2026) **da ricontrollare**
  - Contributi previdenziali a carico del dipendente: 9,19% della retribuzione lorda ([INPS, aliquote 2026 (via Centro Fiscale)](https://centrofiscale.com/contributi-inps-busta-paga-2026/), 2026) **da ricontrollare**
  - Maggiorazioni per notte, festivi e turni: nel 2027 imposta sostitutiva del 15% fino a 1.500 € l'anno, con reddito fino a 40.000 € ([TiConsiglio, detassazione 2027](https://www.ticonsiglio.com/detassazione-straordinari-2027/), 2027) **da ricontrollare**
- **Attenzione.** Tema fiscale: il conto è un esempio, non vale per ogni busta paga.

## SM-007. 1.000 matrimoni: quanti reggono dieci anni

«Su 1.000», 26,8 secondi. Esce lunedì 11 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C, YouTube 13:00 con l'hook A. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Un matrimonio su due finisce.» Non è vero. | «UN MATRIMONIO SU 2 FINISCE» / NON È VERO | `SMENTITA` |
| B | 1.000 coppie dicono sì. Dieci anni dopo, guarda. | 1.000 COPPIE DICONO SÌ / DIECI ANNI DOPO... | `NUMERO_SHOCK` |
| C | Dopo dieci anni si separa una coppia su due? | 10 ANNI DI MATRIMONIO / 1 COPPIA SU 2 SI SEPARA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,9-9,1 | premessa | Ogni puntino è una coppia: se si separa, si spegne. In sette anni sono 93. | 1 PUNTINO = 1 COPPIA DEL 2005 / SE SI SEPARA, SI SPEGNE / IN 7 ANNI: 93 |
| 9,1-12,1 | nota | La crisi del settimo anno. Adesso crollano. | CRISI DEL SETTIMO ANNO? |
| 12,1-15,9 | passaggio | Invece no. Tre anni dopo, solo altre 17. |  |
| 15,9-21,1 | finale | Dopo dieci anni ne restano 890: quasi nove su dieci. | DOPO 10 ANNI: 890 SU 1.000 / QUASI 9 SU 10 |
| 21,1-26,8 | domanda | Per te è meglio il matrimonio, o basta convivere? Scrivilo nei commenti. | MEGLIO IL MATRIMONIO / O BASTA CONVIVERE? |

- **Commento d'esempio, a schermo.** «Convivere. La festa la facciamo uguale»
- **Loop.** Mille coppie nuove davanti all'altare: tutti i puntini accesi, stessa domanda.
- **Commenti.** Per te è meglio il matrimonio, o basta convivere? (`SCHIERAMENTO`). Primo commento: La frase nasce da qui: nel 2024, 75.014 separazioni e 173.272 nozze. Ma non sono le stesse coppie. Voi da quanti anni state insieme?
- **A chi si manda.** Gli sposi dell'estate scorsa: è una buona notizia, con i numeri Istat sotto.
- **TikTok.** È vero che un matrimonio su due finisce? 1.000 coppie sposate nel 2005, seguite per dieci anni. Dati Istat. #matrimonio #coppia #sposi #statistica
- **Instagram Reels.** La frase la dice sempre qualcuno, di solito al pranzo di nozze. Dati Istat: matrimoni del 2005, seguiti per dieci anni. Il conto sbagliato divide le separazioni di quest'anno per le nozze di quest'anno: non sono le stesse coppie. #matrimonio #sposi #coppia #nozze
- **YouTube Shorts.** È vero che un matrimonio su due finisce? — Mille coppie sposate nel 2005, un puntino per coppia: quante si separano dopo 7 e dopo 10 anni. Fonte: Istat.
- **Numeri e fonti.**
  - Matrimoni del 2005: il 9,3% si è interrotto con una separazione entro 7 anni, l'11% entro 10 ([Istat, Matrimoni, separazioni e divorzi, anno 2014](https://www.istat.it/comunicato-stampa/matrimoni-separazioni-e-divorzi-anno-2014/), 2015) **da ricontrollare**
  - Dopo dieci anni restano 914 matrimoni religiosi su 1.000 e 841 civili, sempre fra quelli del 2005 ([Istat, Matrimoni, separazioni e divorzi, anno 2015](https://www.istat.it/it/files//2016/11/matrimoni-separazioni-divorzi-2015.pdf), 2015) **da ricontrollare**
  - Nel 2024 in Italia 173.272 matrimoni e 75.014 separazioni ([Istat, Matrimoni, unioni civili, separazioni e divorzi, anno 2024](https://www.istat.it/wp-content/uploads/2026/01/MATRIMONI-UNIONI-SEPARAZIONI-DIVORZI_anno-2024.pdf), 2024) **da ricontrollare**
  - Nel 2014 le separazioni erano 319,5 ogni 1.000 matrimoni, contando tutte le durate ([Istat, Matrimoni, separazioni e divorzi, anno 2014](https://www.istat.it/it/files//2015/11/Matrimoni-separazioni-e-divorzi-2014.pdf), 2014) **da ricontrollare**
- **Attenzione.** Tema personale: nessun giudizio su chi si è separato.
- **Attenzione.** Dopo i dieci anni le separazioni continuano: va detto a chi lo chiede.

## CR-006. La busta agli sposi: 100 € bastano?

«Chi ha ragione?», 31,1 secondi. Esce martedì 12 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Solo cento euro in busta?» «È un regalo!» | «SOLO 100 € IN BUSTA?» / «È UN REGALO!» | `CONFLITTO_DIRETTO` |
| B | Agli sposi costi 238 euro. Ne dai 100. | AGLI SPOSI COSTI 238 € / TU NE DAI 100 | `ACCUSA_DIRETTA` |
| C | Nella busta degli sposi: 100 euro o quanto gli costi? | NELLA BUSTA: 100 € / O QUANTO GLI COSTI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,9-8,8 | la lite | Al matrimonio ogni invitato costa 238 euro. Nella busta lui ne mette 100. | OGNI INVITATO COSTA 238 € / LUI NELLA BUSTA NE METTE 100 |
| 8,8-11,1 | parla uno | Ci rimettiamo 138 euro. | CI RIMETTIAMO 138 € |
| 11,1-13,7 | parla l'altro | Il viaggio e l'albergo li ho pagati io. | VIAGGIO E ALBERGO LI HO PAGATI IO |
| 13,7-18,3 | colpo di scena | Però al matrimonio di lui, lei aveva messo 250 euro. | PERÒ AL MATRIMONIO DI LUI / LEI AVEVA MESSO 250 € |
| 18,3-24,7 | finale | Se ogni busta copre il posto, tre matrimoni in coppia fanno 1.428 euro. | SE LA BUSTA COPRE IL POSTO: / 3 MATRIMONI IN COPPIA, 1.428 € |
| 24,7-31,1 | domanda | Chi ha ragione, la sposa o l'invitato? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** La sposa: «la busta copre il posto». L'invitato: «è un regalo, non un conto».
- **Loop.** Arriva un altro invito nella buca delle lettere: stessa busta, stessa domanda.
- **Commenti.** Chi ha ragione, la sposa o l'invitato? (`SCHIERAMENTO`). Primo commento: Dall'altra parte: con 100 euro a testa, su 100 invitati agli sposi ne mancano 13.800. Da voi la busta copre il posto o è un regalo?
- **A chi si manda.** Chi ha tre matrimoni quest'estate: gli fa vedere il conto dell'estate prima che cominci.
- **TikTok.** Busta al matrimonio: deve coprire il posto a tavola o è un regalo? #matrimonio #sposi #invitati #soldi
- **Instagram Reels.** Nessuno te lo dice, tutti ci pensano: quanto si mette nella busta? Un invitato costa in media 238 euro (rapporto Matrimonio.com 2026). Lui ne mette 100, e il viaggio se l'è pagato. Storia inventata, conti veri. #matrimonio #sposi #nozze #soldi
- **YouTube Shorts.** Busta al matrimonio: 100 € bastano? — Gli sposi spendono in media 238 euro a invitato, lui ne mette 100 nella busta. Chi ha ragione? Storia inventata, costo medio dal rapporto Matrimonio.com 2026.
- **Numeri e fonti.**
  - Costo medio di un matrimonio in Italia: 238 € a invitato, il 6% in più dell'anno prima ([Matrimonio.com, Rapporto 2026 (via DiLei)](https://dilei.it/matrimonio/quanto-costa-sposarsi-italia-2026/2218856/), 2026) **da ricontrollare**

## SM-008. 1.000 matricole: quante si laureano in tre anni

«Su 1.000», 29,4 secondi. Esce martedì 12 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «La triennale dura tre anni.» Sulla carta. | «LA TRIENNALE DURA 3 ANNI» / SULLA CARTA | `SMENTITA` |
| B | 1.000 matricole. Quante si laureano in tempo? | 1.000 MATRICOLE / QUANTE IN TEMPO? | `NUMERO_SHOCK` |
| C | Laurea in tre anni: una matricola su tre o su due? | LAUREA IN 3 ANNI / 1 SU 3 O 1 SU 2? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,7-8,6 | premessa | Ogni puntino è una matricola. In sei anni, 264 hanno lasciato. | 1 PUNTINO = 1 MATRICOLA / IN 6 ANNI HANNO LASCIATO IN 264 |
| 8,6-11,2 | passaggio | Altre 109 sono ancora iscritte. |  |
| 11,2-14,3 | nota | Le altre ce l'hanno fatta. Ma in quanto tempo? | LAUREA PRESA. IN QUANTO TEMPO? |
| 14,3-17,2 | passaggio | In tre anni precisi: 362. |  |
| 17,2-22,5 | finale | In tempo ce la fa poco più di una su tre. Andare fuori corso è normale. | IN TEMPO: POCO PIÙ DI 1 SU 3 / FUORI CORSO È NORMALE |
| 22,5-29,4 | domanda | Laurearsi fuori corso: è colpa di chi studia, o dell'università? Scrivilo nei commenti. | FUORI CORSO: COLPA DI CHI STUDIA / O DELL'UNIVERSITÀ? |

- **Commento d'esempio, a schermo.** «Dell'università: esami tutti a giugno»
- **Loop.** Primo giorno, aula piena: i mille puntini si riaccendono.
- **Commenti.** Laurearsi fuori corso: è colpa di chi studia, o dell'università? (`SCHIERAMENTO`). Primo commento: «In tre anni» vuol dire entro la durata normale del corso. A te quanto ci è voluto, o quanto manca?
- **A chi si manda.** Chi ha un esame fra poco: gli toglie un peso: il ritardo è la normalità.
- **TikTok.** Università: quante matricole finiscono la triennale in tre anni precisi? Dati ANVUR 2026. #università #studenti #laurea #esami
- **Instagram Reels.** Se sei fuori corso, prima di sentirti in ritardo guarda i puntini. Dati ANVUR 2026: matricole 2018/19 delle triennali, seguite per sei anni. #università #fuoricorso #laurea #studenti
- **YouTube Shorts.** Laurea in tre anni: su 1.000 matricole, quante ce la fanno? — Mille matricole del 2018 seguite per sei anni, un puntino l'una: chi lascia, chi è ancora iscritto, chi si laurea in tempo. Fonte: ANVUR, Rapporto 2026.
- **Numeri e fonti.**
  - Matricole 2018/19 delle triennali: dopo sei anni il 62,7% è laureato, il 26,4% ha lasciato, il 10,9% è ancora iscritto ([ANVUR, Rapporto sul sistema della formazione superiore 2026](https://www.anvur.it/sites/default/files/2026-03/Rapporto-sul-sistema-della-formazione-superiore-e-della-ricerca-2026-web.pdf), 2025) **da ricontrollare**
  - Laurea entro tre anni: il 36,2% delle matricole 2018/19, il 32,1% di quelle 2020/21 ([ANVUR, Rapporto 2026 (via Italpress)](https://www.italpress.com/?p=663388), 2025) **da ricontrollare**
- **Attenzione.** Non far sentire in colpa chi è fuori corso: il dato serve a togliere un peso.

## CR-007. 500 € prestati a un amico

«Chi ha ragione?», 29,0 secondi. Esce mercoledì 13 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «E i miei 500 euro?» «Appena torno dalla neve.» | «E I MIEI 500 EURO?» / «APPENA TORNO DALLA NEVE» | `CONFLITTO_DIRETTO` |
| B | Hai prestato 500 euro e non osi richiederli. | HAI PRESTATO 500 € / E NON OSI RICHIEDERLI | `ACCUSA_DIRETTA` |
| C | 500 euro a un amico: li rivedi o no? | 500 € A UN AMICO / LI RIVEDI, SÌ O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,6-9,5 | la lite | Elena presta 500 euro a un amico. Tre mesi dopo vede le sue foto sulla neve. | ELENA PRESTA 500 € A UN AMICO / 3 MESI DOPO: LE FOTO SULLA NEVE |
| 9,5-11,2 | parla uno | Per la neve i soldi li hai. | PER LA NEVE I SOLDI LI HAI |
| 11,2-13,4 | parla l'altro | Dai, te li ridò. Con calma. | TE LI RIDÒ. CON CALMA |
| 13,4-16,9 | colpo di scena | Però la settimana bianca gliel'ha regalata la ragazza. | PERÒ LA SETTIMANA BIANCA / GLIEL'HA REGALATA LA RAGAZZA |
| 16,9-22,7 | finale | Con 50 euro al mese finiva in dieci mesi. Ma nessuno dei due l'ha proposto. | 50 € AL MESE: FINIVA IN 10 MESI / NESSUNO DEI DUE L'HA PROPOSTO |
| 22,7-29,0 | domanda | Chi ha ragione, Elena o l'amico? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Elena: «prima mi ridai i soldi». L'amico: «te li ridò con calma».
- **Loop.** Arriva un altro messaggio: «Mi presti qualcosa?».
- **Commenti.** Chi ha ragione, Elena o l'amico? (`SCHIERAMENTO`). Primo commento: Il messaggio che sblocca tutto: «Facciamo 50 euro al mese, cominciamo dal mese prossimo?» Voi l'avete mai mandato?
- **A chi si manda.** Chi ti deve ancora qualcosa: dice la cosa al posto tuo, senza litigare.
- **TikTok.** Hai prestato soldi a un amico e non te li ridà: glieli chiedi o lasci perdere? #amici #soldi #prestito #amicizia
- **Instagram Reels.** Prestare 500 euro a un amico è facile. Il difficile comincia il mese dopo. C'è una frase che di solito sblocca tutto, e non la dice nessuno dei due. Storia inventata, conti veri. #amici #amicizia #soldi #settimanabianca
- **YouTube Shorts.** 500 € prestati a un amico: li chiedi indietro o no? — Tre mesi di silenzio, poi le foto in settimana bianca. Chi ha ragione, e qual è la proposta che nessuno dei due fa? Storia inventata, conti veri.
- **Numeri e fonti.**
  - Il diritto a farsi restituire un prestito si prescrive in dieci anni ([Codice civile, art. 2946](https://brocardi.it/codice-civile/libro-sesto/titolo-v/capo-i/sezione-iv/art2946.html), 2026)

## QR-010. 2.000 € fatturati: quanti sono tuoi

«Quanto resta», 30,4 secondi. Esce mercoledì 13 gennaio: TikTok 12:45 con l'hook C, Instagram 13:15 con l'hook A, YouTube 13:00 con l'hook B. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Incassi una fattura? 407 euro non sono tuoi. | LA TUA FATTURA / NON È TUTTA TUA | `CONTO_IN_CORSO` |
| B | 2.000 euro fatturati in un mese. Quanti sono tuoi? | 2.000 € FATTURATI / QUANTI SONO TUOI? | `NUMERO_SHOCK` |
| C | Se hai la partita IVA, non guadagni quello che fatturi. | HAI LA PARTITA IVA? / NON GUADAGNI QUELLO CHE FATTURI | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 4,0-9,8 | premessa | Hai la partita IVA forfettaria e fatturi 2.000 euro in un mese. Ma non sono tutti tuoi. | FORFETTARIO: FATTURI 2.000 € / MA NON SONO TUTTI TUOI |
| 9,8-12,3 | calo | Contributi Inps: 407. |  |
| 12,3-14,3 | calo | Le tasse: 173. |  |
| 14,3-17,1 | nota | E se ad agosto ti fermi, non fatturi. | AD AGOSTO TI FERMI? NON FATTURI |
| 17,1-23,6 | finale | Ne restano 1.420. Senza ferie pagate, tredicesima e liquidazione. | NE RESTANO 1.420 € / SENZA FERIE PAGATE E TREDICESIMA |
| 23,6-30,4 | domanda | Meglio la partita IVA, o un posto fisso a 1.400 euro? Scrivilo nei commenti. | PARTITA IVA A 2.000 € / O POSTO FISSO A 1.400? |

- **Commento d'esempio, a schermo.** «Partita IVA. Nessuno mi dice l'orario»
- **Loop.** Nuova fattura, di nuovo 2.000: il contatore risale e il mese ricomincia.
- **Commenti.** Meglio la partita IVA a 2.000 euro, o un posto fisso a 1.400? (`SCHIERAMENTO`). Primo commento: Professionista in gestione separata INPS. Nei primi cinque anni l'imposta può scendere al 5%. Voi quanto mettete via di ogni fattura?
- **A chi si manda.** Chi sta per aprire la partita IVA: gli dice quanto mettere via prima di spendere.
- **TikTok.** Partita IVA forfettaria: di 2.000 euro fatturati, quanti sono tuoi? Contributi, imposta e ferie che nessuno ti paga. #partitaiva #forfettario #freelance #tasse
- **Instagram Reels.** Il bonifico dice 2.000. Il conto vero arriva dopo. Esempio: professionista in regime forfettario, gestione separata INPS, imposta al 15%. Nei primi cinque anni l'imposta può scendere al 5%. #partitaiva #freelance #lavoro #soldi
- **YouTube Shorts.** Partita IVA: di 2.000 € fatturati quanti sono tuoi? — Contributi INPS e imposta sostitutiva: quanto resta a un professionista in regime forfettario, senza ferie pagate né tredicesima. Esempio con le aliquote 2026.
- **Numeri e fonti.**
  - Gestione separata INPS 2026: contributi al 26,07% per i professionisti senza un'altra cassa ([INPS, aliquote contributive 2026](https://www.inps.it/it/it/inps-comunica/notizie/dettaglio-news-page.news.2026.02.gestione-separata-le-aliquote-contributive-per-il-2026.html), 2026) **da ricontrollare**
  - Regime forfettario: imposta del 15%, 5% nei primi cinque anni, sul 78% dei compensi dei professionisti ([Fiscomania, coefficienti di redditività](https://fiscomania.com/coefficiente-di-redditivita/), 2026) **da ricontrollare**
- **Attenzione.** Non consigliare né sconsigliare di aprire la partita IVA.

## QR-012. 130 € di carrello: che cosa lasci giù

«Quanto resta», 28,4 secondi. Esce giovedì 14 gennaio: TikTok 19:15 con l'hook A, Instagram 20:00 con l'hook B, YouTube 17:30 con l'hook C. Test T-QR-3.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Alla cassa lasci giù 18 euro di caffè. | IL TUO CARRELLO / NON CI STA TUTTO | `CONTO_IN_CORSO` |
| B | 130 euro di spesa. Prima costava molto meno. | 130 € DI SPESA / PRIMA COSTAVA MOLTO MENO | `NUMERO_SHOCK` |
| C | La tua spesa è la stessa. Lo scontrino no. | STESSA SPESA / ALTRO SCONTRINO | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,8-9,4 | premessa | Nel 2021 questa spesa costava 100 euro. Adesso costa 130, e tu ne hai 100. | NEL 2021: 100 €. ADESSO: 130 € / E TU NE HAI 100 |
| 9,4-12,9 | calo | Un chilo di caffè: 18 euro. Prima 12. |  |
| 12,9-15,8 | calo | Un litro d'olio: 7. Prima 5. |  |
| 15,8-17,9 | calo | E altri 5 euro li scegli tu. |  |
| 17,9-22,9 | finale | Adesso sono 100 euro. Nel 2021 bastavano per tutto. | ADESSO SONO 100 € / NEL 2021 BASTAVANO PER TUTTO |
| 22,9-28,4 | domanda | Che cosa hai tolto dalla spesa, per colpa dei prezzi? Scrivilo nei commenti. | COSA HAI TOLTO DALLA SPESA / PER COLPA DEI PREZZI? |

- **Commento d'esempio, a schermo.** «Le cialde: di nuovo moka per tutti»
- **Loop.** Nuovo carrello, stessa cassa: il conto risale a 130.
- **Commenti.** Che cosa hai tolto dalla spesa, per colpa dei prezzi? (`CONFESSIONE`). Primo commento: Sono 29,50 euro in più a settimana, 1.534 in un anno. Voi che cosa avete cambiato: il supermercato, la marca o il carrello?
- **A chi si manda.** Chi fa la spesa per tutta la casa: mette in cifre quello che vede ogni settimana sullo scontrino.
- **TikTok.** Carrello della spesa: quello che pagavi nel 2021 e quello che paghi oggi, prodotto per prodotto. #spesa #supermercato #inflazione #prezzi
- **Instagram Reels.** Stesso carrello, cinque anni dopo. Trentuno prodotti per una coppia con un figlio, prezzi medi di luglio 2021 e luglio 2026 (Il Sole 24 Ore). Per spendere come allora, qualcosa resta sullo scaffale. #spesa #supermercato #costodellavita #prezzi
- **YouTube Shorts.** Stessa spesa del 2021: quanto costa oggi? — Trentuno prodotti, lo stesso carrello, cinque anni di prezzi: che cosa bisogna togliere per spendere come nel 2021. Dati: Il Sole 24 Ore, agosto 2026.
- **Numeri e fonti.**
  - Spesa settimanale di 31 prodotti per una coppia con un figlio: da 100 € a luglio 2021 a 129,50 € a luglio 2026 (+29,5%) ([Il Sole 24 Ore, agosto 2026 (via Soldionline)](https://www.soldionline.it/notizie/macroeconomia/carrello-della-spesa-295-in-5-anni-i-prodotti-che-pesano-di-piu), 2026-07) **da ricontrollare**
  - Prezzi medi, luglio 2021 e luglio 2026: caffè da 11,64 a 17,55 € al chilo, olio extravergine da 4,73 a 6,97 € al litro ([Il Sole 24 Ore, agosto 2026 (via Money.it)](https://www.money.it/zucchine-caffe-fragole-i-20-prodotti-che-sono-aumentati-di-piu-in-5-anni), 2026-07) **da ricontrollare**

## SM-014. 1.000 giorni tuoi: quanti li passi online

«Su 1.000», 29,6 secondi. Esce giovedì 14 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-SM-3.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Cinque minuti e metto via il telefono.» Sì, certo. | «5 MINUTI E LO METTO VIA» / SÌ, CERTO | `SMENTITA` |
| B | 1.000 giorni tuoi. Guarda quanti ne passi online. | 1.000 GIORNI TUOI / QUANTI ONLINE? | `NUMERO_SHOCK` |
| C | Su 1.000 giorni, online ne passi più o meno di 100? | SU 1.000 GIORNI, ONLINE / PIÙ O MENO DI 100? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,7-8,8 | premessa | Ogni puntino è un giorno dei tuoi. Adesso spengo quelli in cui dormi e lavori. | 1 PUNTINO = 1 GIORNO TUO / SPENGO SONNO E LAVORO |
| 8,8-11,0 | passaggio | Via il sonno: 333. |  |
| 11,0-13,8 | passaggio | Via il lavoro: altri 238. |  |
| 13,8-16,4 | nota | Quelli accesi sono il tuo tempo libero. | QUESTO È IL TUO TEMPO LIBERO |
| 16,4-19,6 | passaggio | Adesso spengo quelli online: 115. |  |
| 19,6-24,1 | finale | Di ogni quattro giorni liberi, più di uno lo passi online. | OGNI 4 GIORNI LIBERI / PIÙ DI 1 È ONLINE |
| 24,1-29,6 | domanda | Il telefono ti rilassa, o ti ruba il tempo? Scrivilo nei commenti. | IL TELEFONO TI RILASSA / O TI RUBA IL TEMPO? |

- **Commento d'esempio, a schermo.** «Mi ruba il tempo. Infatti sono qui»
- **Loop.** I mille giorni si riaccendono: da oggi, altri mille.
- **Commenti.** Il telefono ti rilassa, o ti ruba il tempo? (`SCHIERAMENTO`). Primo commento: Dentro c'è anche chi è online per lavoro. Impostazioni, tempo di utilizzo: a te che numero esce?
- **A chi si manda.** Chi hai a fianco sul divano: basta girargli lo schermo e confrontare i numeri.
- **TikTok.** Quanto tempo passi online? La media italiana riportata a 1.000 giorni della tua vita. #telefono #tempo #scroll #statistica
- **Instagram Reels.** I puntini accesi alla fine sono i giorni che ti restano davvero. Media di chi va online in Italia: 2 ore e 46 minuti al giorno (Audicom, giugno 2026). Sonno 8 ore, lavoro 40 ore a settimana: sono un esempio. #telefono #tempolibero #abitudini #statistica
- **YouTube Shorts.** 1.000 giorni della tua vita: quanti li passi online? — Sonno, lavoro, schermo: mille giorni, un puntino per giorno. Tempo medio online: Audicom, giugno 2026. Sonno e lavoro sono un esempio.
- **Numeri e fonti.**
  - Giugno 2026: chi va online ci passa in media 2 ore e 46 minuti al giorno, fra telefono e computer ([Audicom (via Affaritaliani)](https://www.affaritaliani.it/mediatech/quanto-tempo-passiamo-online-dati-audicom.html), 2026-06) **da ricontrollare**
- **Attenzione.** Nessun tono da predica: chi guarda è online anche adesso.
