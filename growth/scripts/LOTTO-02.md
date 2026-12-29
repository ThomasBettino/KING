# Lotto 02, 14 script

Lo scrive `python3 -m pipelines.pages` dai file JSON di questa cartella: le correzioni si fanno là. I secondi sono quelli con l'hook A; nel video li fissa la voce, frase per frase. Fatti da riaprire prima di pubblicare: 26, si confermano con `python3 -m pipelines.autoposter fatti ID --ok`.

| Script | Titolo | Format | Durata |
|---|---|---|---|
| [QR-006](#qr-006-1000--di-tredicesima-dove-sono-finiti) | 1.000 € di tredicesima: dove sono finiti | Quanto resta | 20,4 s |
| [SM-023](#sm-023-1000-pensionati-quanti-sotto-i-1000-euro) | 1.000 pensionati: quanti sotto i 1.000 euro | Su 1.000 | 24,5 s |
| [CR-014](#cr-014-lidraulico-500--con-la-fattura-400-senza) | L'idraulico: 500 € con la fattura, 400 senza | Chi ha ragione? | 19,1 s |
| [SM-018](#sm-018-1000-ore-di-lavoro-quante-sono-tue) | 1.000 ore di lavoro: quante sono tue | Su 1.000 | 21,2 s |
| [CR-005](#cr-005-il-figlio-di-28-anni-in-casa-deve-pagare) | Il figlio di 28 anni in casa: deve pagare? | Chi ha ragione? | 18,7 s |
| [QR-014](#qr-014-il-divano-a-tasso-zero-quanto-lo-paghi) | Il divano a tasso zero: quanto lo paghi | Quanto resta | 20,6 s |
| [QR-011](#qr-011-10-ore-di-straordinario-quanto-resta) | 10 ore di straordinario: quanto resta | Quanto resta | 20,8 s |
| [SM-007](#sm-007-1000-matrimoni-quanti-reggono-dieci-anni) | 1.000 matrimoni: quanti reggono dieci anni | Su 1.000 | 21,1 s |
| [CR-006](#cr-006-la-busta-agli-sposi-100--bastano) | La busta agli sposi: 100 € bastano? | Chi ha ragione? | 19,4 s |
| [SM-008](#sm-008-1000-matricole-quante-si-laureano-in-tre-anni) | 1.000 matricole: quante si laureano in tre anni | Su 1.000 | 20,5 s |
| [CR-007](#cr-007-500--prestati-a-un-amico) | 500 € prestati a un amico | Chi ha ragione? | 18,7 s |
| [QR-010](#qr-010-2000--fatturati-quanti-sono-tuoi) | 2.000 € fatturati: quanti sono tuoi | Quanto resta | 21,5 s |
| [QR-012](#qr-012-130--di-carrello-che-cosa-lasci-giù) | 130 € di carrello: che cosa lasci giù | Quanto resta | 18,9 s |
| [SM-014](#sm-014-1000-giorni-tuoi-quanti-li-passi-online) | 1.000 giorni tuoi: quanti li passi online | Su 1.000 | 21,9 s |

## QR-006. 1.000 € di tredicesima: dove sono finiti

«Quanto resta», 20,4 secondi. Esce venerdì 8 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Meno 380. Meno 302. Era la tredicesima. | LA TREDICESIMA / SE NE VA COSÌ | `CONTO_IN_CORSO` |
| B | 1.000 euro di tredicesima. Guarda dove sono finiti. | 1.000 € DI TREDICESIMA / DOVE SONO FINITI? | `NUMERO_SHOCK` |
| C | La tredicesima non l'hai spesa in regali. | LA TREDICESIMA? / NON L'HAI SPESA IN REGALI | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,4-6,4 | premessa | Su 1.000 euro di tredicesima, a dicembre va così. | OGNI 1.000 € DI TREDICESIMA |
| 6,4-8,4 | calo | Casa e famiglia: 380. |  |
| 8,4-10,2 | calo | Mutuo e arretrati: 302. |  |
| 10,2-12,2 | nota | E non hai ancora fatto un regalo. | E ANCORA NESSUN REGALO |
| 12,2-13,9 | calo | I regali: 143. |  |
| 13,9-18,2 | finale | Restano 175 euro. I regali erano la voce più piccola. | RESTANO 175 € / I REGALI: LA VOCE PIÙ PICCOLA |
| 18,2-20,4 | domanda | La tua è ancora lì o è già finita? | ANCORA LÌ O GIÀ FINITA? |

- **Loop.** Arriva un'altra tredicesima: il contatore risale a 1.000 e dicembre ricomincia.
- **Commenti.** La tua è ancora lì o è già finita? (`CONFESSIONE`). Primo commento: Qual è la voce che si è mangiata la tua: casa, rate o regali?
- **A chi si manda.** Chi ha detto «quest'anno la metto da parte»: arriva l'8 gennaio, quando il conto è già chiaro.
- **TikTok.** Tredicesima: su 1.000 euro quanti sono finiti in casa, rate e regali. Stima Confesercenti. #tredicesima #soldi #natale #stipendio
- **Instagram Reels.** Non sono i regali a mangiarsi la tredicesima. Stima Confesercenti di dicembre 2026, riportata a 1.000 euro. La voce più grande è la solita: la casa. #tredicesima #soldi #risparmio #casa
- **YouTube Shorts.** 1.000 € di tredicesima: dove sono finiti? — Casa, mutui, conti in sospeso e regali: come se ne va la tredicesima degli italiani, riportata a 1.000 euro. Fonte: Confesercenti, stima di dicembre 2026.
- **Numeri e fonti.**
  - Tredicesime 2026: 54,6 miliardi netti. Il 38% va a casa e famiglia, bollette comprese, 16,5 miliardi a mutui e conti in sospeso, il 14,3% ai regali ([Confesercenti, stima di dicembre 2026 (via Avvenire)](https://www.avvenire.it/attualita/la-tredicesima-vale-piu-di-54-miliardi-ma-un-terzo-se-ne-va-gia-in-mutui-bollette-e-spese-fisse_116936), 2026-12) **da ricontrollare**
  - Il 17,5% delle tredicesime 2026 va a risparmio e investimenti ([Confesercenti, stima di dicembre 2026 (via Avvenire)](https://www.avvenire.it/attualita/la-tredicesima-vale-piu-di-54-miliardi-ma-un-terzo-se-ne-va-gia-in-mutui-bollette-e-spese-fisse_116936), 2026-12) **da ricontrollare**

## SM-023. 1.000 pensionati: quanti sotto i 1.000 euro

«Su 1.000», 24,5 secondi. Esce venerdì 8 gennaio: TikTok 12:45 con l'hook C, Instagram 13:15 con l'hook A, YouTube 13:00 con l'hook B. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Metà dei pensionati prende meno di 1.000 euro.» Non è così. | «METÀ SOTTO I 1.000 €» / NON È COSÌ | `SMENTITA` |
| B | 1.000 pensionati. Guarda quanti prendono meno di 1.000 euro. | 1.000 PENSIONATI / QUANTI SOTTO I 1.000 €? | `NUMERO_SHOCK` |
| C | Sotto i 1.000 euro: un pensionato su due o su quattro? | PENSIONE SOTTO I 1.000 € / 1 SU 2 O 1 SU 4? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,3-7,0 | premessa | I primi 29 a spegnersi prendono più di 5.000 euro. | 1 PUNTINO = 1 PENSIONATO / VIA 29: OLTRE 5.000 € |
| 7,0-10,3 | passaggio | Altri 521 stanno sopra i 1.500. |  |
| 10,3-12,3 | nota | Scegline uno. È ancora acceso? | SCEGLINE UNO: È ACCESO? |
| 12,3-14,8 | passaggio | Altri 175 passano i 1.000. |  |
| 14,8-18,1 | nota | La metà sono gli assegni. Ma uno su tre ne prende più di uno. | SOTTO I 1.000 €: METÀ DEGLI ASSEGNI / MA 1 SU 3 NE PRENDE PIÙ DI UNO |
| 18,1-22,1 | finale | Restano 275: poco più di uno su quattro, non la metà. | POCO PIÙ DI 1 SU 4 / NON 1 SU 2 |
| 22,1-24,5 | domanda | Tu ci conti sulla pensione? | TU CI CONTI SULLA PENSIONE? |

- **Loop.** I puntini si riaccendono tutti: altri mille pensionati, stessa domanda.
- **Commenti.** Tu ci conti sulla pensione? (`SCHIERAMENTO`). Primo commento: Sono importi lordi e contano tutti gli assegni di una persona. Chi non è ancora in pensione: quanto pensi di prendere?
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

«Chi ha ragione?», 19,1 secondi. Esce sabato 9 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C, YouTube 13:00 con l'hook A. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Sono 500 con la fattura.» «E senza?» | «500 CON LA FATTURA» / «E SENZA?» | `CONFLITTO_DIRETTO` |
| B | Se paghi senza fattura, non hai fatto questo conto. | SENZA FATTURA? / NON HAI FATTO QUESTO CONTO | `ACCUSA_DIRETTA` |
| C | Idraulico: 500 con la fattura o 400 senza? | 500 € CON FATTURA / O 400 € SENZA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,3-5,1 | la lite | Rifai i tubi del bagno. Il prezzo ha due versioni. | TUBI DEL BAGNO DA RIFARE / STESSO LAVORO, DUE PREZZI |
| 5,1-6,7 | parla uno | Senza, ti faccio 400. | SENZA: 400 € |
| 6,7-8,7 | parla l'altro | Cento euro in meno: affare fatto. | 100 € IN MENO: AFFARE FATTO |
| 8,7-12,0 | colpo di scena | Però con la fattura il fisco te ne ridà 250. | CON LA FATTURA / IL FISCO TE NE RIDÀ 250 |
| 12,0-17,3 | finale | 25 euro l'anno per dieci anni: alla fine ne paghi 250, non 400. | 25 € L'ANNO PER 10 ANNI / ALLA FINE PAGHI 250 €, NON 400 |
| 17,3-19,1 | domanda | Tu cosa scegli, fattura o sconto? | FATTURA O SCONTO? |

- **Loop.** Suona il campanello: altro idraulico, stessa domanda.
- **Commenti.** Tu cosa scegli, fattura o sconto? (`SCHIERAMENTO`). Primo commento: Vale per la prima casa, se rifai l'impianto, paghi con bonifico e hai abbastanza Irpef da scalare. A te quante volte hanno chiesto «con o senza»?
- **A chi si manda.** Chi sta rifacendo il bagno: gli fa rifare il conto prima di dire sì allo sconto.
- **TikTok.** L'idraulico ti fa lo sconto senza fattura: conviene davvero? Il conto con la detrazione 2027. #casa #bagno #ristrutturazione #bonuscasa
- **Instagram Reels.** «Con la fattura sono 500, senza faccio 400.» La frase che abbiamo sentito tutti. Poi c'è la detrazione: 50% sulla prima casa, in dieci anni, se rifai l'impianto e paghi con bonifico. Senza fattura non c'è neanche una garanzia da far valere. Storia inventata, conti veri. #casa #ristrutturazione #bonuscasa #soldi
- **YouTube Shorts.** Idraulico: 500 € con fattura o 400 € senza? Il conto vero — Sconto senza fattura o detrazione in dieci anni: quanto si paga davvero per rifare le tubature del bagno. Detrazione del 50% sulla prima casa, legge di bilancio 2027. Storia inventata, conti veri.
- **Numeri e fonti.**
  - Ristrutturazioni 2027: detrazione Irpef del 50% sull'abitazione principale e del 36% sulle altre case, fino a 96.000 € di spesa, in dieci rate annuali ([Legge di bilancio 2027 (via Ingenio)](https://www.ingenio-web.it/articoli/legge-di-bilancio-2027-confermati-bonus-ristrutturazioni-ed-ecobonus-al-50-per-le-prime-case/), 2026-12) **da ricontrollare**
- **Attenzione.** Non deve sembrare un invito a pagare in nero: il payoff dà ragione alla fattura.
- **Attenzione.** Vale per la manutenzione straordinaria (rifare le tubature), non per riparare un rubinetto: lo dice il commento fissato.

## SM-018. 1.000 ore di lavoro: quante sono tue

«Su 1.000», 21,2 secondi. Esce sabato 9 gennaio: TikTok 19:15 con l'hook A, Instagram 20:00 con l'hook B, YouTube 17:30 con l'hook C. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Sei mesi l'anno li lavori per lo Stato.» Non proprio. | «6 MESI L'ANNO PER LO STATO» / NON PROPRIO | `SMENTITA` |
| B | 1.000 ore di lavoro. Guarda quante restano tue. | 1.000 ORE DI LAVORO / QUANTE SONO TUE? | `NUMERO_SHOCK` |
| C | Da che mese lavori per te: marzo o giugno? | DA CHE MESE LAVORI PER TE? / MARZO O GIUGNO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,8-6,3 | premessa | Le prime 241 vanno nei contributi dell'azienda. | 1 PUNTINO = 1 ORA / CONTRIBUTI DELL'AZIENDA: 241 |
| 6,3-8,1 | passaggio | I contributi tuoi: altre 70. |  |
| 8,1-10,4 | nota | Qui dentro c'è soprattutto la tua pensione. | SOPRATTUTTO PENSIONE: LA TUA |
| 10,4-12,7 | passaggio | Allo Stato, in Irpef: 147. |  |
| 12,7-14,5 | nota | Adesso mettile sul calendario. | METTILE SUL CALENDARIO |
| 14,5-18,8 | finale | Fino al 16 giugno lavori per tasse e contributi. Dal 17 per te. | FINO AL 16 GIUGNO: TASSE E CONTRIBUTI / DAL 17 GIUGNO: PER TE |
| 18,8-21,2 | domanda | Per te quale sarebbe la data giusta? | QUALE SAREBBE LA DATA GIUSTA? |

- **Loop.** Riparte l'anno: primo gennaio, mille ore da rifare.
- **Commenti.** Per te quale sarebbe la data giusta? (`STIMA_PERSONALE`). Primo commento: Nelle 311 ore di contributi c'è soprattutto la pensione, nell'Irpef scuole e ospedali. Tu che cosa lasceresti così e che cosa no?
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

«Chi ha ragione?», 18,7 secondi. Esce domenica 10 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Da oggi paghi 300 euro.» «Ma sono tuo figlio!» | «DA OGGI PAGHI 300 €» / «MA SONO TUO FIGLIO!» | `CONFLITTO_DIRETTO` |
| B | A 28 anni vivi dai tuoi e non paghi niente? | 28 ANNI, DAI TUOI / E NON PAGHI NIENTE? | `ACCUSA_DIRETTA` |
| C | A 28 anni dai tuoi: l'affitto si paga, sì o no? | 28 ANNI, A CASA DEI TUOI / SI PAGA, SÌ O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,7-5,7 | la lite | Guadagna 1.600 euro. A casa non mette niente. | GUADAGNA 1.600 € AL MESE / A CASA METTE ZERO |
| 5,7-7,7 | parla uno | Luce, gas e spesa: ne voglio 300. | LUCE, GAS, SPESA: 300 € |
| 7,7-9,4 | parla l'altro | Ma allora vado in affitto! | ALLORA VADO IN AFFITTO! |
| 9,4-12,1 | colpo di scena | Però quei 300 li mette su un libretto per lui. | LEI LI METTE DA PARTE / SU UN LIBRETTO. PER LUI |
| 12,1-16,7 | finale | In due anni sono 7.200 euro: la caparra di casa sua. Lui non lo sa. | IN 2 ANNI: 7.200 € / LUI NON LO SA |
| 16,7-18,7 | domanda | Doveva dirglielo o ha fatto bene? | DOVEVA DIRGLIELO? |

- **Loop.** Un'altra cena, un altro mese: «Da oggi paghi...».
- **Commenti.** Doveva dirglielo o ha fatto bene? (`SCHIERAMENTO`). Primo commento: In Italia si esce di casa in media a 30,2 anni. A casa vostra chi lavora versa qualcosa?
- **A chi si manda.** Chi ha 28 anni e vive coi suoi: apre il discorso che a tavola non fa nessuno.
- **TikTok.** Lavori e vivi ancora dai tuoi: è giusto dare qualcosa in casa ogni mese? #genitori #figli #famiglia #soldi
- **Instagram Reels.** A casa dei suoi non ha mai pagato niente. Poi una sera sua madre gli chiede 300 euro. Lui si offende. Lei non gli dice il perché. In Italia si esce di casa in media a 30,2 anni (Eurostat, 2025). Storia inventata, conti veri. #famiglia #genitori #convivenza #soldi
- **YouTube Shorts.** 28 anni, lavora e vive coi suoi: deve pagare l'affitto? — La madre gli chiede 300 euro al mese, lui minaccia di andarsene. Quello che non sa cambia tutto. Storia inventata, conti veri.
- **Numeri e fonti.**
  - Nel 2025 si esce di casa in media a 30,2 anni in Italia e a 26,3 nella Ue ([Eurostat, settembre 2026 (via Open)](https://www.open.online/2026/09/22/eta-giovani-lasciare-casa-italia-eurostat/), 2025) **da ricontrollare**

## QR-014. Il divano a tasso zero: quanto lo paghi

«Quanto resta», 20,6 secondi. Esce domenica 10 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Meno 48, meno 16. E lo chiamano tasso zero. | DIVANO A TASSO ZERO / IN 12 RATE | `CONTO_IN_CORSO` |
| B | Divano a tasso zero. Ma paghi 67 euro in più. | DIVANO A TASSO ZERO / MA PAGHI 67 € IN PIÙ | `NUMERO_SHOCK` |
| C | Hai firmato a tasso zero? Allora perché paghi di più? | HAI FIRMATO A TASSO ZERO? / E PERCHÉ PAGHI DI PIÙ? | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,3-6,7 | premessa | In 12 rate paghi 2.567 euro. | 12 RATE, INTERESSI ZERO / IN TUTTO: 2.567 € |
| 6,7-8,5 | calo | Incasso delle rate: 48. |  |
| 8,5-10,2 | nota | Il tasso è zero. Le spese no. | IL TASSO È ZERO. LE SPESE NO |
| 10,2-11,8 | calo | Imposta di bollo: 16. |  |
| 11,8-13,4 | calo | E tre di comunicazioni. |  |
| 13,4-18,6 | finale | Costava 2.500. Con 67 euro di spese, il tasso vero è il 5%. | IL DIVANO COSTAVA 2.500 € / TASSO VERO (TAEG): 5% |
| 18,6-20,6 | domanda | Leggi mai il TAEG prima di firmare? | LEGGI MAI IL TAEG? |

- **Loop.** Nuovo cartello in vetrina, stesso zero gigante: si ricomincia.
- **Commenti.** Leggi mai il TAEG prima di firmare? (`CONFESSIONE`). Primo commento: Il tasso zero vero esiste: TAN e TAEG tutti e due a zero. Qual è l'ultima cosa che hai preso a rate?
- **A chi si manda.** Chi sta per firmare un finanziamento: gli dice quale riga guardare prima di firmare.
- **TikTok.** Tasso zero: perché alla fine paghi più del prezzo? La riga da guardare prima di firmare. #tassozero #rate #finanziamento #soldi
- **Instagram Reels.** Zero interessi non vuol dire zero spese. Esempio con le condizioni di un'offerta reale del 2026: 12 rate, incasso, bollo, comunicazioni. La riga che le somma tutte si chiama TAEG. #tassozero #rate #casa #soldi
- **YouTube Shorts.** Divano a tasso zero: quanto paghi davvero? — Interessi zero, ma incasso rata, imposta di bollo e comunicazioni si pagano: il conto di un finanziamento in 12 rate e la differenza fra TAN e TAEG. Esempio con le condizioni di un'offerta reale del 2026.
- **Numeri e fonti.**
  - Offerta 2026 a TAN 0%: 2.500 € in 12 rate da 208,34 €, più 4 € d'incasso a rata e 16 € di imposta di bollo; totale dovuto 2.567,28 €, TAEG 5,07% ([Fiditalia, esempio rappresentativo di un'offerta 2026](https://www.fiditalia.it/pdf/piazzetta_2026.pdf), 2026) **da ricontrollare**
- **Attenzione.** Non nominare il marchio dell'offerta a schermo né nelle didascalie.

## QR-011. 10 ore di straordinario: quanto resta

«Quanto resta», 20,8 secondi. Esce lunedì 11 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Meno 18. Meno 60. Erano i tuoi straordinari. | I TUOI STRAORDINARI / 10 ORE, 200 € LORDI | `CONTO_IN_CORSO` |
| B | 10 ore in più, 200 euro. Lordi, però. | 10 ORE IN PIÙ: 200 € / LORDI, PERÒ | `NUMERO_SHOCK` |
| C | Dici sempre sì agli straordinari? Guarda la busta. | SEMPRE SÌ AGLI STRAORDINARI? / GUARDA LA BUSTA PAGA | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,3-6,6 | premessa | Reddito da 30.000 euro, 10 ore a 20 l'una. | IMPONIBILE: 30.000 € / 10 ORE A 20 € = 200 € |
| 6,6-8,2 | calo | Contributi: 18. |  |
| 8,2-9,8 | calo | L'Irpef ne prende 60. |  |
| 9,8-12,0 | nota | Perché si somma in cima al tuo reddito. | SI SOMMA IN CIMA AL REDDITO |
| 12,0-13,8 | calo | La detrazione che cala: 16. |  |
| 13,8-15,4 | calo | Comune e regione: 4. |  |
| 15,4-18,6 | finale | In tasca 102 euro su 200. Dieci euro l'ora. | IN TASCA: 102 € / 10 € L'ORA, NON 20 € |
| 18,6-20,8 | domanda | Un'ora in più: a quanto diresti di sì? | UN'ORA IN PIÙ: A QUANTO? |

- **Loop.** Il capo si affaccia alla porta: «Ti fermi un'altra ora?».
- **Commenti.** Un'ora in più: a quanto diresti di sì? (`STIMA_PERSONALE`). Primo commento: Conto senza figli e senza bonus. Su notte, festivi e turni c'è un'imposta ridotta al 15%: lì resta di più. Tu a quanto l'ora diresti di sì?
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

«Su 1.000», 21,1 secondi. Esce lunedì 11 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C, YouTube 13:00 con l'hook A. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Un matrimonio su due finisce.» Non è vero. | «UN MATRIMONIO SU 2 FINISCE» / NON È VERO | `SMENTITA` |
| B | 1.000 coppie dicono sì. Dieci anni dopo, guarda. | 1.000 COPPIE DICONO SÌ / DIECI ANNI DOPO... | `NUMERO_SHOCK` |
| C | Dopo dieci anni si separa una coppia su due? | 10 ANNI DI MATRIMONIO / 1 COPPIA SU 2 SI SEPARA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,3-6,1 | premessa | Sposate nel 2005. In sette anni se ne separano 93. | 1 PUNTINO = 1 COPPIA / IN 7 ANNI: VIA 93 |
| 6,1-8,6 | nota | La crisi del settimo anno. Adesso crollano. | CRISI DEL SETTIMO ANNO? |
| 8,6-11,4 | passaggio | Invece no. Tre anni dopo, solo altre 17. |  |
| 11,4-14,7 | nota | Quel conto mescola separazioni e nozze di coppie diverse. | SEPARAZIONI DI OGGI, NOZZE DI OGGI / NON SONO LE STESSE COPPIE |
| 14,7-18,7 | finale | Dopo dieci anni ne restano 890. Quasi nove su dieci. | DOPO 10 ANNI: 890 SU 1.000 / QUASI 9 SU 10 |
| 18,7-21,1 | domanda | Secondo te qual è l'anno più difficile? | L'ANNO PIÙ DIFFICILE? |

- **Loop.** Mille coppie nuove davanti all'altare: tutti i puntini accesi, stessa domanda.
- **Commenti.** Secondo te qual è l'anno più difficile? (`STIMA_PERSONALE`). Primo commento: La frase nasce da qui: nel 2024, 75.014 separazioni e 173.272 nozze. Ma non sono le stesse coppie. Voi da quanti anni state insieme?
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

«Chi ha ragione?», 19,4 secondi. Esce martedì 12 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Solo cento euro in busta?» «È un regalo, non un biglietto.» | «SOLO 100 € IN BUSTA?» / «È UN REGALO, NON UN BIGLIETTO» | `CONFLITTO_DIRETTO` |
| B | Agli sposi costi 238 euro. Tu ne dai 100. | AGLI SPOSI COSTI 238 € / TU NE DAI 100 | `ACCUSA_DIRETTA` |
| C | Nella busta degli sposi: 100 euro o quanto gli costi? | NELLA BUSTA: 100 € / O QUANTO GLI COSTI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,2-6,2 | la lite | Ogni invitato è costato 238 euro. | 238 € A INVITATO / 100 € NELLA BUSTA |
| 6,2-8,2 | parla uno | Ci rimettiamo 138 euro. | CI RIMETTIAMO 138 € |
| 8,2-9,8 | parla l'altro | E il viaggio? E l'albergo? | E IL VIAGGIO? E L'ALBERGO? |
| 9,8-12,8 | colpo di scena | Però il posto l'hanno scelto loro: il più caro dei tre. | IL POSTO L'HANNO SCELTO LORO / IL PIÙ CARO DEI TRE |
| 12,8-17,6 | finale | Se la busta copre il conto, tre matrimoni in due fanno 1.428 euro. | SE LA BUSTA COPRE IL CONTO / 3 MATRIMONI IN DUE: 1.428 € |
| 17,6-19,4 | domanda | Quanto si mette nella busta? | QUANTO SI METTE? |

- **Loop.** Arriva un altro invito nella buca delle lettere: stessa busta, stessa domanda.
- **Commenti.** Quanto si mette nella busta? (`REGOLA_DI_CASA`). Primo commento: Dall'altra parte: con 100 euro a testa, su 100 invitati agli sposi ne mancano 13.800. Da voi la busta copre il posto o è un regalo?
- **A chi si manda.** Chi ha tre matrimoni quest'estate: gli fa vedere il conto dell'estate prima che cominci.
- **TikTok.** Busta al matrimonio: deve coprire il posto a tavola o è un regalo? #matrimonio #sposi #invitati #soldi
- **Instagram Reels.** Nessuno te lo dice, tutti ci pensano: quanto si mette nella busta? Un invitato costa in media 238 euro (rapporto Matrimonio.com 2026). Ma il posto l'hanno scelto gli sposi. Storia inventata, conti veri. #matrimonio #sposi #nozze #soldi
- **YouTube Shorts.** Busta al matrimonio: 100 € bastano? — Gli sposi spendono in media 238 euro a invitato, lui ne mette 100 nella busta. Chi ha ragione? Storia inventata, costo medio dal rapporto Matrimonio.com 2026.
- **Numeri e fonti.**
  - Costo medio di un matrimonio in Italia: 238 € a invitato, il 6% in più dell'anno prima ([Matrimonio.com, Rapporto 2026 (via DiLei)](https://dilei.it/matrimonio/quanto-costa-sposarsi-italia-2026/2218856/), 2026) **da ricontrollare**

## SM-008. 1.000 matricole: quante si laureano in tre anni

«Su 1.000», 20,5 secondi. Esce martedì 12 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-SM-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «La triennale dura tre anni.» Sulla carta. | «LA TRIENNALE DURA 3 ANNI» / SULLA CARTA | `SMENTITA` |
| B | 1.000 matricole, primo giorno. Quante si laureano in tempo? | 1.000 MATRICOLE / QUANTE IN TEMPO? | `NUMERO_SHOCK` |
| C | Laurea in tre anni: una matricola su tre o su due? | LAUREA IN 3 ANNI / 1 SU 3 O 1 SU 2? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,2-5,9 | premessa | In sei anni 264 hanno lasciato. Una su quattro. | 1 PUNTINO = 1 MATRICOLA / HANNO LASCIATO: 264 |
| 5,9-9,1 | passaggio | Altre 109 dopo sei anni sono ancora iscritte. |  |
| 9,1-11,6 | nota | Le altre ce l'hanno fatta. Ma in quanto tempo? | LAUREA PRESA. IN QUANTO TEMPO? |
| 11,6-13,9 | passaggio | In tre anni precisi: 362. |  |
| 13,9-18,1 | finale | Poco più di una su tre. Altre 265 ci hanno messo di più. | IN 3 ANNI: 1 SU 3 / ALTRE 265: CI È VOLUTO DI PIÙ |
| 18,1-20,5 | domanda | Tu sei in corso o fuori corso? | IN CORSO O FUORI CORSO? |

- **Loop.** Primo giorno, aula piena: i mille puntini si riaccendono.
- **Commenti.** Tu sei in corso o fuori corso? (`AUTO_COLLOCAZIONE`). Primo commento: «In tre anni» vuol dire entro la durata normale del corso. A te quanto ci è voluto, o quanto manca?
- **A chi si manda.** Chi ha l'esame a gennaio: gli toglie un peso: il ritardo è la normalità.
- **TikTok.** Università: quante matricole finiscono la triennale in tre anni precisi? Dati ANVUR 2026. #università #studenti #laurea #esami
- **Instagram Reels.** Se sei fuori corso, prima di sentirti in ritardo guarda i puntini. Dati ANVUR 2026: matricole 2018/19 delle triennali, seguite per sei anni. #università #fuoricorso #laurea #studenti
- **YouTube Shorts.** Laurea in tre anni: su 1.000 matricole, quante ce la fanno? — Mille matricole del 2018 seguite per sei anni, un puntino l'una: chi lascia, chi è ancora iscritto, chi si laurea in tempo. Fonte: ANVUR, Rapporto 2026.
- **Numeri e fonti.**
  - Matricole 2018/19 delle triennali: dopo sei anni il 62,7% è laureato, il 26,4% ha lasciato, il 10,9% è ancora iscritto ([ANVUR, Rapporto sul sistema della formazione superiore 2026](https://www.anvur.it/sites/default/files/2026-03/Rapporto-sul-sistema-della-formazione-superiore-e-della-ricerca-2026-web.pdf), 2025) **da ricontrollare**
  - Laurea entro tre anni: il 36,2% delle matricole 2018/19, il 32,1% di quelle 2020/21 ([ANVUR, Rapporto 2026 (via Italpress)](https://www.italpress.com/?p=663388), 2025) **da ricontrollare**
- **Attenzione.** Non far sentire in colpa chi è fuori corso: il dato serve a togliere un peso.

## CR-007. 500 € prestati a un amico

«Chi ha ragione?», 18,7 secondi. Esce mercoledì 13 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-CR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «E i miei 500 euro?» «Appena torno dalla neve.» | «E I MIEI 500 EURO?» / «APPENA TORNO DALLA NEVE» | `CONFLITTO_DIRETTO` |
| B | Hai prestato 500 euro e non osi richiederli. | HAI PRESTATO 500 € / E NON OSI RICHIEDERLI | `ACCUSA_DIRETTA` |
| C | Presti 500 euro a un amico: li rivedi, sì o no? | 500 € A UN AMICO / LI RIVEDI, SÌ O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,0-5,8 | la lite | Tre mesi di silenzio. Poi, le foto dalla neve. | 3 MESI DI SILENZIO / POI LE FOTO DALLA NEVE |
| 5,8-7,4 | parla uno | Per la neve i soldi li hai. | PER LA NEVE I SOLDI LI HAI |
| 7,4-9,0 | parla l'altro | Dai, te li ridò. Con calma. | TE LI RIDÒ. CON CALMA |
| 9,0-12,2 | colpo di scena | Però la settimana bianca gliel'ha regalata la ragazza. | LA SETTIMANA BIANCA? / GLIEL'HA REGALATA LA RAGAZZA |
| 12,2-16,9 | finale | A 50 euro al mese te li ridà in dieci mesi. Nessuno dei due l'ha proposto. | 50 € AL MESE: 10 MESI / NESSUNO DEI DUE L'HA PROPOSTO |
| 16,9-18,7 | domanda | Glieli chiedi o lasci perdere? | GLIELI CHIEDI / O LASCI PERDERE? |

- **Loop.** Arriva un altro messaggio: «Mi presti qualcosa?».
- **Commenti.** Glieli chiedi o lasci perdere? (`SCHIERAMENTO`). Primo commento: Il messaggio che sblocca tutto: «Facciamo 50 euro al mese, cominciamo da febbraio?» Voi l'avete mai mandato?
- **A chi si manda.** Chi ti deve ancora qualcosa: dice la cosa al posto tuo, senza litigare.
- **TikTok.** Hai prestato soldi a un amico e non te li ridà: glieli chiedi o lasci perdere? #amici #soldi #prestito #amicizia
- **Instagram Reels.** Prestare 500 euro a un amico è facile. Il difficile comincia il mese dopo. C'è una frase che di solito sblocca tutto, e non la dice nessuno dei due. Storia inventata, conti veri. #amici #amicizia #soldi #settimanabianca
- **YouTube Shorts.** 500 € prestati a un amico: li chiedi indietro o no? — Tre mesi di silenzio, poi le foto in settimana bianca. Chi ha ragione, e qual è la proposta che nessuno dei due fa? Storia inventata, conti veri.
- **Numeri e fonti.**
  - Il diritto a farsi restituire un prestito si prescrive in dieci anni ([Codice civile, art. 2946](https://brocardi.it/codice-civile/libro-sesto/titolo-v/capo-i/sezione-iv/art2946.html), 2026)

## QR-010. 2.000 € fatturati: quanti sono tuoi

«Quanto resta», 21,5 secondi. Esce mercoledì 13 gennaio: TikTok 12:45 con l'hook C, Instagram 13:15 con l'hook A, YouTube 13:00 con l'hook B. Test T-QR-2.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Meno 407. Meno 173. Non sono tuoi. | LA TUA FATTURA / NON È TUTTA TUA | `CONTO_IN_CORSO` |
| B | 2.000 euro fatturati. Fermo: quanti sono tuoi? | 2.000 € FATTURATI / QUANTI SONO TUOI? | `NUMERO_SHOCK` |
| C | Se hai la partita IVA, non guadagni quello che fatturi. | HAI LA PARTITA IVA? / NON GUADAGNI QUELLO CHE FATTURI | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,3-6,1 | premessa | Forfettario, 2.000 euro fatturati in un mese. | REGIME FORFETTARIO / 2.000 € FATTURATI IN UN MESE |
| 6,1-7,9 | calo | Contributi Inps: 407. |  |
| 7,9-9,5 | calo | Imposta: 173. |  |
| 9,5-11,7 | nota | E se ad agosto ti fermi, non fatturi. | AD AGOSTO TI FERMI? NON FATTURI |
| 11,7-13,5 | calo | Un mese di ferie: 118. |  |
| 13,5-18,0 | finale | Restano 1.302. Senza tredicesima, ferie pagate e liquidazione. | RESTANO 1.302 € / SENZA TREDICESIMA, FERIE, LIQUIDAZIONE |
| 18,0-21,5 | domanda | Dipendente a 1.400 o partita IVA a 2.000? | DIPENDENTE A 1.400 € / O PARTITA IVA A 2.000 €? |

- **Loop.** Nuova fattura, di nuovo 2.000: il contatore risale e il mese ricomincia.
- **Commenti.** Dipendente a 1.400 o partita IVA a 2.000? (`SCHIERAMENTO`). Primo commento: Professionista in gestione separata INPS. Nei primi cinque anni l'imposta può scendere al 5%. Voi quanto mettete via di ogni fattura?
- **A chi si manda.** Chi sta per aprire la partita IVA: gli dice quanto mettere via prima di spendere.
- **TikTok.** Partita IVA forfettaria: di 2.000 euro fatturati, quanti sono tuoi? Contributi, imposta e un mese di ferie. #partitaiva #forfettario #freelance #tasse
- **Instagram Reels.** Il bonifico dice 2.000. Il conto vero arriva dopo. Esempio: professionista in regime forfettario, gestione separata INPS, imposta al 15%. Nei primi cinque anni l'imposta può scendere al 5%. #partitaiva #freelance #lavoro #soldi
- **YouTube Shorts.** Partita IVA: di 2.000 € fatturati quanti sono tuoi? — Contributi INPS, imposta sostitutiva e un mese senza fatture: quanto resta a un professionista in regime forfettario. Esempio con le aliquote 2026.
- **Numeri e fonti.**
  - Gestione separata INPS 2026: contributi al 26,07% per i professionisti senza un'altra cassa ([INPS, aliquote contributive 2026](https://www.inps.it/it/it/inps-comunica/notizie/dettaglio-news-page.news.2026.02.gestione-separata-le-aliquote-contributive-per-il-2026.html), 2026) **da ricontrollare**
  - Regime forfettario: imposta del 15%, 5% nei primi cinque anni, sul 78% dei compensi dei professionisti ([Fiscomania, coefficienti di redditività](https://fiscomania.com/coefficiente-di-redditivita/), 2026) **da ricontrollare**
- **Attenzione.** Non consigliare né sconsigliare di aprire la partita IVA.

## QR-012. 130 € di carrello: che cosa lasci giù

«Quanto resta», 18,9 secondi. Esce giovedì 14 gennaio: TikTok 19:15 con l'hook A, Instagram 20:00 con l'hook B, YouTube 17:30 con l'hook C. Test T-QR-3.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Via il caffè, meno 18. Via l'olio, meno 7. | IL TUO CARRELLO / NON CI STA TUTTO | `CONTO_IN_CORSO` |
| B | 130 euro di carrello. Guarda cosa devi lasciare. | 130 € DI CARRELLO / CHE COSA LASCI GIÙ? | `NUMERO_SHOCK` |
| C | La tua spesa è la stessa. Lo scontrino no. | STESSA SPESA / ALTRO SCONTRINO | `ACCUSA_DIRETTA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,8-5,6 | premessa | Alla cassa fanno 130 euro. Togli qualcosa. | ALLA CASSA: 130 € / TOGLI QUALCOSA |
| 5,6-8,6 | calo | Un chilo di caffè: costava 12, adesso 18. |  |
| 8,6-10,9 | calo | Un litro d'olio: da 5 a 7 euro. |  |
| 10,9-12,9 | calo | Mancano altri 5 euro: scegli tu. |  |
| 12,9-17,1 | finale | Adesso sono 100. Nel 2021 con 100 euro portavi via tutto. | ADESSO SONO 100 € / NEL 2021 BASTAVANO PER TUTTO |
| 17,1-18,9 | domanda | Che cosa hai smesso di comprare? | CHE COSA HAI SMESSO DI COMPRARE? |

- **Loop.** Nuovo carrello, stessa cassa: il conto risale a 130.
- **Commenti.** Che cosa hai smesso di comprare? (`CONFESSIONE`). Primo commento: Sono 29,50 euro in più a settimana, 1.534 in un anno. Voi che cosa avete cambiato: il supermercato, la marca o il carrello?
- **A chi si manda.** Chi fa la spesa per tutta la casa: mette in cifre quello che vede ogni settimana sullo scontrino.
- **TikTok.** Carrello della spesa: quello che pagavi nel 2021 e quello che paghi oggi, prodotto per prodotto. #spesa #supermercato #inflazione #prezzi
- **Instagram Reels.** Stesso carrello, cinque anni dopo. Trentuno prodotti per una coppia con un figlio, prezzi medi di luglio 2021 e luglio 2026 (Il Sole 24 Ore). Per spendere come allora, qualcosa resta sullo scaffale. #spesa #supermercato #costodellavita #prezzi
- **YouTube Shorts.** Stessa spesa del 2021: quanto costa oggi? — Trentuno prodotti, lo stesso carrello, cinque anni di prezzi: che cosa bisogna togliere per spendere come nel 2021. Dati: Il Sole 24 Ore, agosto 2026.
- **Numeri e fonti.**
  - Spesa settimanale di 31 prodotti per una coppia con un figlio: da 100 € a luglio 2021 a 129,50 € a luglio 2026 (+29,5%) ([Il Sole 24 Ore, agosto 2026 (via Soldionline)](https://www.soldionline.it/notizie/macroeconomia/carrello-della-spesa-295-in-5-anni-i-prodotti-che-pesano-di-piu), 2026-07) **da ricontrollare**
  - Prezzi medi, luglio 2021 e luglio 2026: caffè da 11,64 a 17,55 € al chilo, olio extravergine da 4,73 a 6,97 € al litro ([Il Sole 24 Ore, agosto 2026 (via Money.it)](https://www.money.it/zucchine-caffe-fragole-i-20-prodotti-che-sono-aumentati-di-piu-in-5-anni), 2026-07) **da ricontrollare**

## SM-014. 1.000 giorni tuoi: quanti li passi online

«Su 1.000», 21,9 secondi. Esce giovedì 14 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-SM-3.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «Cinque minuti e metto via il telefono.» Sì, certo. | «5 MINUTI E LO METTO VIA» / SÌ, CERTO | `SMENTITA` |
| B | 1.000 giorni tuoi. Guarda quanti ne passi online. | 1.000 GIORNI TUOI / QUANTI ONLINE? | `NUMERO_SHOCK` |
| C | Su 1.000 giorni, online ne passi 50 o più di 100? | SU 1.000 GIORNI, ONLINE / 50 O PIÙ DI 100? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,8-5,5 | premessa | Ogni puntino è un giorno dei tuoi. Scegline uno. | 1 PUNTINO = 1 GIORNO TUO / SCEGLINE UNO |
| 5,5-7,7 | passaggio | Via quelli in cui dormi: 333. |  |
| 7,7-9,9 | passaggio | Via il lavoro: altri 238. |  |
| 9,9-12,2 | nota | Quelli accesi sono il tuo tempo libero. | QUESTO È IL TUO TEMPO LIBERO |
| 12,2-14,7 | passaggio | Adesso togli quelli online: 115. |  |
| 14,7-19,5 | finale | Più di un giorno libero su quattro lo passi così. Per tutto il resto: 314. | ONLINE: PIÙ DI 1 GIORNO LIBERO SU 4 / PER TUTTO IL RESTO: 314 |
| 19,5-21,9 | domanda | Quante ore ti segna il telefono? | QUANTE ORE TI SEGNA IL TELEFONO? |

- **Loop.** I mille giorni si riaccendono: da oggi, altri mille.
- **Commenti.** Quante ore ti segna il telefono? (`AUTO_COLLOCAZIONE`). Primo commento: Dentro c'è anche chi è online per lavoro. Impostazioni, tempo di utilizzo: a te che numero esce?
- **A chi si manda.** Chi hai a fianco sul divano: basta girargli lo schermo e confrontare i numeri.
- **TikTok.** Quanto tempo passi online? La media italiana riportata a 1.000 giorni della tua vita. #telefono #tempo #scroll #statistica
- **Instagram Reels.** Conta i puntini accesi: sono i giorni che ti restano davvero. Media di chi va online in Italia: 2 ore e 46 minuti al giorno (Audicom, giugno 2026). Sonno 8 ore, lavoro 40 ore a settimana: sono un esempio, metti i tuoi. #telefono #tempolibero #abitudini #statistica
- **YouTube Shorts.** 1.000 giorni della tua vita: quanti li passi online? — Sonno, lavoro, schermo: mille giorni, un puntino per giorno. Tempo medio online: Audicom, giugno 2026. Sonno e lavoro sono un esempio.
- **Numeri e fonti.**
  - Giugno 2026: chi va online ci passa in media 2 ore e 46 minuti al giorno, fra telefono e computer ([Audicom (via Affaritaliani)](https://www.affaritaliani.it/mediatech/quanto-tempo-passiamo-online-dati-audicom.html), 2026-06) **da ricontrollare**
- **Attenzione.** Nessun tono da predica: chi guarda è online anche adesso.
