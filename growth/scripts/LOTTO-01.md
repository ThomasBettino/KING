# Lotto 01, 16 script

Lo scrive `python3 -m pipelines.pages` dai file JSON di questa cartella: le correzioni si fanno là. I secondi sono quelli con l'hook A; nel video li fissa la voce, frase per frase. Fatti da riaprire prima di pubblicare: 1, si confermano con `python3 -m pipelines.autoposter fatti ID --ok`.

| Script | Titolo | Format | Durata |
|---|---|---|---|
| [CR-001](#cr-001-affitto-di-coppia-metà-e-metà-o-in-base-allo-stipendio) | Affitto di coppia: metà e metà o in base allo stipendio? | Chi ha ragione? | 36,4 s |
| [CR-003](#cr-003-conto-alla-romana-18--mangiati-40--pagati) | Conto alla romana: 18 € mangiati, 40 € pagati | Chi ha ragione? | 35,3 s |
| [QR-001](#qr-001-10000--fermi-sul-conto-dal-2021) | 10.000 € fermi sul conto dal 2021 | Quanto resta | 30,1 s |
| [QR-005](#qr-005-mutuo-da-200000--quanto-devi-ancora-dopo-10-anni) | Mutuo da 200.000 €: quanto devi ancora dopo 10 anni | Quanto resta | 28,2 s |
| [SM-001](#sm-001-1000-iscritti-in-palestra-quanti-durano-un-anno) | 1.000 iscritti in palestra: quanti durano un anno | Su 1.000 | 27,2 s |
| [QR-002](#qr-002-1000--che-lazienda-spende-per-te) | 1.000 € che l'azienda spende per te | Quanto resta | 32,0 s |
| [SM-004](#sm-004-compleanni-uguali-1000-uffici-da-23-persone) | Compleanni uguali: 1.000 uffici da 23 persone | Su 1.000 | 35,2 s |
| [CR-004](#cr-004-il-collega-prende-300--in-più) | Il collega prende 300 € in più | Chi ha ragione? | 29,3 s |
| [SM-002](#sm-002-1000-contribuenti-quanti-dichiarano-più-di-te) | 1.000 contribuenti: quanti dichiarano più di te | Su 1.000 | 34,1 s |
| [QR-004](#qr-004-1500--al-mese-a-milano-quanto-resta) | 1.500 € al mese a Milano: quanto resta | Quanto resta | 34,3 s |
| [SM-003](#sm-003-1000-imprese-nate-nel-2017-quante-sono-vive) | 1.000 imprese nate nel 2017: quante sono vive | Su 1.000 | 29,4 s |
| [CR-002](#cr-002-il-biglietto-regalato-vince-5-milioni) | Il biglietto regalato vince 5 milioni | Chi ha ragione? | 31,1 s |
| [CR-002T](#cr-002t-restituisci-1000--trovati-ti-spetta-qualcosa) | Restituisci 1.000 € trovati: ti spetta qualcosa? | Chi ha ragione? | 28,5 s |
| [QR-003](#qr-003-saldi-al-50-quanto-risparmi-davvero) | Saldi al −50%: quanto risparmi davvero | Quanto resta | 27,4 s |
| [CR-018](#cr-018-il-nonno-100--a-un-nipote-50-allaltra) | Il nonno: 100 € a un nipote, 50 all'altra | Chi ha ragione? | 32,1 s |
| [SM-005](#sm-005-1000--di-benzina-quanti-sono-tasse) | 1.000 € di benzina: quanti sono tasse | Su 1.000 | 30,3 s |

## CR-001. Affitto di coppia: metà e metà o in base allo stipendio?

«Chi ha ragione?», 36,4 secondi. Esce giovedì 31 dicembre: TikTok 21:30 con l'hook A, Instagram 21:45 con l'hook B. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Lei guadagna il doppio di lui. L'affitto si divide a metà? | LEI GUADAGNA IL DOPPIO / AFFITTO A METÀ? | `NUMERO_SHOCK` |
| B | Dividete l'affitto a metà? Uno dei due ci rimette. | AFFITTO A METÀ? / UNO DEI DUE CI RIMETTE | `ACCUSA_DIRETTA` |
| C | Affitto in coppia: a metà o in base allo stipendio? | METÀ E METÀ / O IN BASE ALLO STIPENDIO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 4,0-8,7 | la lite | Giulia e Marco prendono casa insieme: 1.000 euro al mese di affitto. | PRENDONO CASA INSIEME / AFFITTO: 1.000 € AL MESE |
| 8,7-12,3 | parla uno | Viviamo nella stessa casa: 500 euro a testa. | STESSA CASA: 500 € A TESTA |
| 12,3-16,2 | parla l'altro | Ma a me restano 800 euro, a te 2.100. | A ME RESTANO 800 €, A TE 2.100 |
| 16,2-22,6 | il conto | Lui vuole pagare in base allo stipendio: lei 667 euro, lui 333. | IN BASE ALLO STIPENDIO: / LEI 667 €, LUI 333 € |
| 22,6-25,6 | colpo di scena | Però la spesa e le bollette le paga già Giulia. | MA SPESA E BOLLETTE / LE PAGA GIÀ GIULIA |
| 25,6-30,7 | finale | A metà pagano uguale. In base allo stipendio, pesa uguale. | A METÀ: PAGANO UGUALE / IN BASE ALLO STIPENDIO: PESA UGUALE |
| 30,7-36,4 | domanda | Chi ha ragione, Giulia o Marco? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Giulia: «metà per uno». Marco: «in base allo stipendio».
- **Loop.** Le due carte si riaccendono mentre riparte la prima frase: la domanda resta aperta.
- **Commenti.** Chi ha ragione, Giulia o Marco? (`SCHIERAMENTO`). Primo commento: E se la casa da 1.000 euro l'ha voluta Giulia, e Marco ne aveva trovata una da 800? Cambia qualcosa?
- **A chi si manda.** La persona con cui stai per andare a vivere: apre la discussione al posto tuo.
- **TikTok.** Come dividere l'affitto in coppia se uno guadagna il doppio: a metà o in base allo stipendio? Con chi state? #coppia #affitto #convivenza #soldi
- **Instagram Reels.** Stessa casa, due stipendi diversi. Giulia vuole fare a metà, Marco in base allo stipendio. Però la spesa la paga già lei. Storia inventata, conti veri. #coppia #convivenza #affitto #soldi
- **YouTube Shorts.** Affitto in coppia: metà e metà o in base allo stipendio? — Lei guadagna il doppio di lui e l'affitto è di 1.000 euro: a metà, o in base allo stipendio? Due ragioni, una lite sola. Storia inventata, conti veri.
- **Numeri e fonti.**

## CR-003. Conto alla romana: 18 € mangiati, 40 € pagati

«Chi ha ragione?», 35,3 secondi. Esce giovedì 31 dicembre: TikTok 18:00 con l'hook B, Instagram 18:30 con l'hook C. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Hai mangiato per 18 euro. Te ne chiedono 40. | HAI MANGIATO PER 18 € / TE NE CHIEDONO 40 | `NUMERO_SHOCK` |
| B | Chi ti dice «dividiamo» ha preso la tagliata. | CHI DICE «DIVIDIAMO» / HA PRESO LA TAGLIATA | `ACCUSA_DIRETTA` |
| C | Conto alla romana: paghi 40 o solo il tuo? | ALLA ROMANA / O OGNUNO IL SUO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,6-9,3 | la lite | Sei amici a cena, conto da 240 euro. Diviso fa 40 a testa. | 6 AMICI A CENA, CONTO DA 240 € / DIVISO: 40 € A TESTA |
| 9,3-13,1 | parla uno | Io ho preso una margherita e l'acqua: 18 euro. | MARGHERITA E ACQUA: 18 € |
| 13,1-16,0 | parla l'altro | Dai, non fare i conti. Siamo amici. | DAI, SIAMO AMICI |
| 16,0-20,0 | il conto | Chiara paga 22 euro in più, per la tagliata degli altri. | CHIARA PAGA 22 € IN PIÙ / PER LA TAGLIATA DEGLI ALTRI |
| 20,0-23,5 | colpo di scena | Però l'ultima volta la tagliata l'aveva presa lei. | PERÒ L'ULTIMA VOLTA / LA TAGLIATA ERA SUA |
| 23,5-29,3 | finale | Ognuno il suo: nessuno ci rimette. Alla romana: nessuno fa i conti. | OGNUNO IL SUO: NESSUNO CI RIMETTE / ALLA ROMANA: NESSUNO FA I CONTI |
| 29,3-35,3 | domanda | Chi ha ragione, Chiara o gli amici? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Chiara: «ognuno paga il suo». Gli amici: «si divide in parti uguali».
- **Loop.** Arriva un altro conto sul tavolo: stessa frase, stessa faccia.
- **Commenti.** Chi ha ragione, Chiara o gli amici? (`SCHIERAMENTO`). Primo commento: Dichiarate: tagliata o margherita?
- **A chi si manda.** La chat della compagnia, il giorno della cena: ognuno riconosce l'amico della tagliata.
- **TikTok.** Conto alla romana quando hai preso solo una margherita: è giusto pagare uguale? #pizza #amici #ristorante #soldi
- **Instagram Reels.** In ogni gruppo c'è chi prende la tagliata e propone di dividere. Il conto cambia quando guardi anche l'ultima cena. Storia inventata, conti veri. #pizza #amici #cena #soldi
- **YouTube Shorts.** Conto alla romana: hai speso 18 €, te ne chiedono 40 — Sei amici, 240 euro di conto e una margherita. Dividere alla romana conviene a chi? Storia inventata, conti veri.
- **Numeri e fonti.**

## QR-001. 10.000 € fermi sul conto dal 2021

«Quanto resta», 30,1 secondi. Esce giovedì 31 dicembre: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 10.000 euro fermi sul conto? Ogni anno valgono meno. | 10.000 € FERMI SUL CONTO? / OGNI ANNO VALGONO MENO | `NUMERO_SHOCK` |
| B | Tieni i soldi fermi sul conto? Ne perdi ogni anno. | SOLDI FERMI SUL CONTO? / NE PERDI OGNI ANNO | `ACCUSA_DIRETTA` |
| C | Quanto valgono oggi 10.000 euro del 2021? | 10.000 € DEL 2021 / QUANTO VALGONO OGGI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 4,0-10,0 | premessa | Nel 2021 hai 10.000 euro sul conto. Poi i prezzi salgono: è l'inflazione. | NEL 2021 HAI 10.000 € / SUL CONTO / POI I PREZZI SALGONO: / È L'INFLAZIONE |
| 10,0-13,3 | calo | In due anni perdi 1.294 euro. |  |
| 13,3-17,2 | calo | Dal 2023 a oggi, altri 641. |  |
| 17,2-23,2 | finale | In banca leggi ancora 10.000 euro. Ma oggi valgono 8.065. | IN BANCA LEGGI 10.000 € / MA OGGI VALGONO 8.065 |
| 23,2-30,1 | domanda | Che cosa paghi il doppio rispetto a sei anni fa, per colpa dell'inflazione? Scrivilo nei commenti. | COSA PAGHI IL DOPPIO RISPETTO A 6 ANNI FA / PER COLPA DELL'INFLAZIONE? |

- **Commento d'esempio, a schermo.** «Il gelato. E le palline sono più piccole»
- **Loop.** Il contatore risale di scatto da 8.065 a 10.000 e ricade sulla prima frase dell'hook.
- **Commenti.** Che cosa paghi il doppio rispetto a sei anni fa, per colpa dell'inflazione? (`STIMA_PERSONALE`). Primo commento: E c'è qualcosa che costa ancora come sei anni fa? Se esiste, scrivetelo qui.
- **A chi si manda.** Chi dice «io non rischio, li tengo sul conto»: mostra il costo di non fare niente, senza consigliargli niente.
- **TikTok.** Quanto valgono oggi 10.000 euro lasciati sul conto dal 2021. Calcolo con l'indice Istat dei prezzi. #inflazione #risparmio #soldi #contocorrente
- **Instagram Reels.** Si chiama inflazione: il saldo non si muove, quello che ci compri sì. Calcolo: indice Istat FOI, da gennaio 2021 a novembre 2026, conto senza interessi. Che cosa paghi il doppio rispetto a sei anni fa? #inflazione #risparmio #finanzapersonale #soldi
- **YouTube Shorts.** 10.000 € fermi sul conto dal 2021: quanto valgono oggi? — Il potere d'acquisto di 10.000 euro lasciati su un conto senza interessi da gennaio 2021 a novembre 2026. Fonte: Istat, indice FOI senza tabacchi. Contenuto informativo, non è un consiglio d'investimento.
- **Numeri e fonti.**
  - Indice FOI senza tabacchi, gennaio 2021: 102,9 (base 2015) ([Camera di commercio di Genova su dati Istat](https://www.ge.camcom.gov.it/it/tutela/prezzi-e-tariffe/foi/gennaio-2021.pdf), 2021-01)
  - Indice FOI: 106,2 a dicembre 2021 e 118,2 a dicembre 2022 ([ANCE su dati Istat](https://ance.it/2023/01/legge-29-maggio-1982-n-297-tfr-indice-istat-relativo-al-mese-di-dicembre-2022), 2022-12)
  - Indice FOI: 105,1 a novembre 2026 (base 2025), raccordo con la base 2015 pari a 1,214 ([Rivaluta.it su dati Istat](https://www.rivaluta.it/inflazione-novembre-2026-dati-definitivi/), 2026-11)
- **Attenzione.** Non suggerire investimenti: si mostra solo la perdita di potere d'acquisto.

## QR-005. Mutuo da 200.000 €: quanto devi ancora dopo 10 anni

«Quanto resta», 28,2 secondi. Esce venerdì 1° gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Mutuo da 200.000 euro. Guarda dopo dieci anni. | MUTUO DA 200.000 € / 10 ANNI DOPO | `NUMERO_SHOCK` |
| B | Hai un mutuo? Il debito scende molto piano. | HAI UN MUTUO? / IL DEBITO SCENDE PIANO | `ACCUSA_DIRETTA` |
| C | Paghi il mutuo da dieci anni: quanto ti manca? | 10 ANNI DI MUTUO / QUANTO TI MANCA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,6-9,3 | premessa | Hai chiesto 200.000 euro. Ma all'inizio le rate pagano soprattutto gli interessi. | 917 € AL MESE PER 30 ANNI / ALL'INIZIO SOPRATTUTTO INTERESSI |
| 9,3-13,0 | calo | Dopo un anno devi ancora 196.000 euro. | PAGATI: 11.006 € |
| 13,0-15,8 | calo | Dopo cinque anni, 180.000. | PAGATI: 55.031 € |
| 15,8-17,7 | calo | E dopo dieci anni di rate? | PAGATI: 110.061 € |
| 17,7-23,6 | finale | Devi ancora 156.000 euro. E ne hai già pagati 110.000. | DEVI ANCORA 155.788 € / E NE HAI GIÀ PAGATI 110.061 |
| 23,6-28,2 | domanda | Per te è meglio il mutuo o l'affitto? Scrivilo nei commenti. | PER TE È MEGLIO / IL MUTUO O L'AFFITTO? |

- **Commento d'esempio, a schermo.** «Mutuo. Almeno alla fine la casa è mia»
- **Loop.** Il debito torna a 200.000 con lo stesso suono dell'apertura: nuova firma, si ricomincia.
- **Commenti.** Per te è meglio il mutuo o l'affitto? (`SCHIERAMENTO`). Primo commento: A 20 anni la rata sale a 1.177 €, ma in tutto paghi 47.591 € in meno. Cambia la tua risposta?
- **A chi si manda.** La coppia che sta guardando case: è la prima domanda da fare in banca.
- **TikTok.** Mutuo da 200.000 euro a 30 anni: quanto devi ancora dopo 10 anni di rate. Il conto completo. #mutuo #casa #affitto #tassi
- **Instagram Reels.** Dieci anni di rate, e il debito è ancora lì. Calcolo: 200.000 €, 30 anni, tasso fisso 3,67% (media ABI, ottobre 2026), senza spese accessorie. Non è un consiglio: è il piano di ammortamento letto ad alta voce. #mutuo #casa #affitto #finanzapersonale
- **YouTube Shorts.** Mutuo da 200.000 €: quanto devi ancora dopo 10 anni? — Il debito residuo di un mutuo trentennale a tasso fisso 3,67% dopo 1, 5 e 10 anni di rate. Calcolo con ammortamento alla francese. Tasso medio: ABI, ottobre 2026.
- **Numeri e fonti.**
  - Tasso medio sui nuovi mutui per la casa: 3,67% (ottobre 2026) ([ABI, rapporto mensile di novembre 2026](https://www.abi.it/wp-content/uploads/2026/11/Comunicato-stampa-novembre-2026.pdf), 2026-10)
  - Ammortamento alla francese, rata costante, senza spese accessorie ([Calcolo nel repository (common.rata, common.residuo)](../../pipelines/common.py), 2026-12)
- **Attenzione.** Non consigliare di comprare o affittare: la risposta resta a chi commenta.

## SM-001. 1.000 iscritti in palestra: quanti durano un anno

«Su 1.000», 27,2 secondi. Esce venerdì 1° gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Questi 1.000 si sono iscritti in palestra oggi. | 1.000 ISCRITTI IN PALESTRA / TUTTI OGGI | `NUMERO_SHOCK` |
| B | A marzo tu in palestra non ci vai più. | A MARZO TU IN PALESTRA / NON CI VAI PIÙ | `ACCUSA_DIRETTA` |
| C | 1.000 iscritti in palestra: quanti durano un anno? | 1.000 ISCRITTI IN PALESTRA / QUANTI DURANO UN ANNO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,0-8,4 | premessa | Ogni puntino è un iscritto: se smette, si spegne. Scegline uno: sei tu. | 1 PUNTINO = 1 ISCRITTO / SE SMETTE, SI SPEGNE / SCEGLINE UNO: SEI TU |
| 8,4-11,4 | passaggio | Dopo tre mesi hanno già smesso in 630. |  |
| 11,4-13,2 | nota | Il tuo è ancora acceso? | IL TUO È ANCORA ACCESO? |
| 13,2-15,3 | passaggio | Adesso arriviamo a un anno. |  |
| 15,3-20,2 | finale | Dopo un anno ne restano meno di 40. Quasi tutti hanno smesso. | NE RESTANO MENO DI 40 / SU 1.000 |
| 20,2-27,2 | domanda | Iscriversi in palestra a gennaio: buona idea, o soldi buttati? Scrivilo nei commenti. | LA PALESTRA A GENNAIO: / BUONA IDEA O SOLDI BUTTATI? |

- **Commento d'esempio, a schermo.** «Buona idea. Almeno per i primi dieci giorni»
- **Loop.** I puntini si riaccendono tutti insieme: chi ha perso il suo ne sceglie un altro e riguarda.
- **Commenti.** Iscriversi in palestra a gennaio: buona idea, o soldi buttati? (`SCHIERAMENTO`). Primo commento: Se hai superato i 12 mesi: cosa ti ha fatto restare?
- **A chi si manda.** L'amico che si è appena iscritto: è una presa in giro affettuosa con un numero dentro.
- **TikTok.** Iscrizione in palestra a gennaio: quanti arrivano a dicembre? Uno studio su 5.240 iscritti. #palestra #buonipropositi #2027 #statistica
- **Instagram Reels.** Ogni puntino è una persona che si è iscritta in palestra. Dati: Sperandei e altri, 2016, 5.240 iscritti di una palestra di Rio de Janeiro. Per chi ha appena firmato. #palestra #buonipropositi #statistica #gennaio
- **YouTube Shorts.** 1.000 iscritti in palestra: quanti durano un anno? — Scegli un puntino e guarda se resta acceso. Dati: Sperandei e altri, 2016, studio su 5.240 iscritti di una palestra di Rio de Janeiro.
- **Numeri e fonti.**
  - Il 63% degli iscritti smette prima del terzo mese, meno del 4% resta oltre 12 mesi (5.240 iscritti di una palestra di Rio de Janeiro) ([Sperandei, Vieira, Reis, 2016](https://researchers.westernsydney.edu.au/en/publications/adherence-to-physical-activity-in-an-unsupervised-setting-the-cas/), 2016)

## QR-002. 1.000 € che l'azienda spende per te

«Quanto resta», 32,0 secondi. Esce sabato 2 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | L'azienda paga 1.000 euro per te. Quanti ne arrivano? | L'AZIENDA PAGA 1.000 € / QUANTI TE NE ARRIVANO? | `NUMERO_SHOCK` |
| B | All'azienda costi quasi il doppio di quello che prendi. | ALL'AZIENDA COSTI QUASI / IL DOPPIO DI QUELLO CHE PRENDI | `ACCUSA_DIRETTA` |
| C | Su 1.000 euro che costi all'azienda, quanti ne prendi? | COSTI 1.000 € / QUANTI NE PRENDI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,8-9,4 | premessa | Di 1.000 euro che l'azienda paga, una parte va in tasse e una nella tua pensione. | UNA PARTE VA IN TASSE / UNA NELLA TUA PENSIONE |
| 9,4-12,9 | calo | L'azienda versa 240 euro di contributi. |  |
| 12,9-16,4 | nota | Restano 760: il tuo stipendio lordo. | 760 €: IL TUO STIPENDIO LORDO |
| 16,4-19,9 | calo | Poi tasse e contributi tuoi: altri 218. |  |
| 19,9-25,2 | finale | In tasca ti arrivano 542 euro: poco più della metà. | IN TASCA: 542 € / POCO PIÙ DELLA METÀ |
| 25,2-32,0 | domanda | Quasi metà va in tasse e pensione: per te è giusto, o è troppo? Scrivilo nei commenti. | QUASI METÀ IN TASSE E PENSIONE: / È GIUSTO O È TROPPO? |

- **Commento d'esempio, a schermo.** «Giusto… se poi la pensione arriva»
- **Loop.** Il contatore torna a 1.000 mentre parte di nuovo l'hook: il netto diventa il lordo del giro dopo.
- **Commenti.** Quasi metà va in tasse e pensione: per te è giusto, o è troppo? (`SCHIERAMENTO`). Primo commento: Nel conto manca una voce: l'IVA su quello che compri con quei 542. Secondo te quanto resta dopo?
- **A chi si manda.** Il collega che si lamenta della busta paga: gli dà il numero che non trova scritto da nessuna parte.
- **TikTok.** Stipendio lordo e netto: su 1.000 euro di costo per l'azienda, quanti arrivano a te. Dati OCSE. #stipendio #bustapaga #lavoro #tasse
- **Instagram Reels.** Quello che leggi come lordo è già il secondo passaggio. Dati OCSE 2026: lavoratore single, retribuzione media. I contributi diventano pensione, le tasse servizi: per te l'equilibrio è giusto? #stipendio #bustapaga #lavoro #cuneofiscale
- **YouTube Shorts.** 1.000 € per il tuo lavoro: quanti ne arrivano davvero a te? — Dal costo per l'azienda al netto in tasca, per un lavoratore single con retribuzione media. Fonte: OCSE, Taxing Wages 2026.
- **Numeri e fonti.**
  - Italia 2025, lavoratore single con retribuzione media, in percentuale del costo del lavoro: contributi dell'azienda 24,0%, contributi del lavoratore 7,2%, imposta sul reddito 14,5%; in tutto 45,8% ([OCSE, Taxing Wages 2026, tabella 1.2](https://www.oecd.org/en/publications/taxing-wages-2026_3a5169ef-en/full-report/effective-tax-rates-on-labour-income-in-2025_b7bb1854.html), 2025)
  - Tasse e contributi del lavoratore: 28,6% della retribuzione lorda media ([OCSE, Taxing Wages 2026, scheda Italia](https://www.oecd.org/content/dam/oecd/en/publications/reports/2026/04/taxing-wages-2026-country-notes_491a0e97/italy_cac3ab59/80db66e3-en.pdf), 2025)
- **Attenzione.** Tema fiscale: tenere entrambe le letture (pensione e servizi), nessuno slogan politico.

## SM-004. Compleanni uguali: 1.000 uffici da 23 persone

«Su 1.000», 35,2 secondi. Esce sabato 2 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Su 1.000 uffici, quanti con due compleanni uguali? | 1.000 UFFICI / QUANTI CON 2 COMPLEANNI UGUALI? | `NUMERO_SHOCK` |
| B | Due compleanni uguali in ufficio? Pensi che sia raro. | 2 COMPLEANNI UGUALI? / PENSI CHE SIA RARO | `ACCUSA_DIRETTA` |
| C | 23 persone: due compleanni uguali, sì o no? | 23 PERSONE / DUE COMPLEANNI UGUALI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,5-9,9 | premessa | Ogni puntino è un ufficio con 23 persone. Si accende se due compiono gli anni lo stesso giorno. | 1 PUNTINO = 1 UFFICIO DA 23 / SI ACCENDE CON 2 COMPLEANNI UGUALI |
| 9,9-13,8 | passaggio | Succede in 507 uffici: più di uno su due. |  |
| 13,8-16,2 | nota | Contano le coppie, non le persone. | CONTANO LE COPPIE, NON LE PERSONE |
| 16,2-19,7 | nota | Con 23 persone le coppie sono 253. | 23 PERSONE = 253 COPPIE |
| 19,7-22,1 | passaggio | Con 60 persone, quasi sempre. |  |
| 22,1-28,1 | finale | Se siete in 23, è testa o croce. Se siete in 60, è quasi certo. | IN 23: TESTA O CROCE / IN 60: QUASI CERTO |
| 28,1-35,2 | domanda | In ufficio o in classe, ti è mai capitato un compleanno uguale al tuo? Scrivilo nei commenti. | UN COMPLEANNO UGUALE AL TUO: / TI È MAI CAPITATO? |

- **Commento d'esempio, a schermo.** «Sì, con il capo. E offro sempre io»
- **Loop.** Tutti gli uffici si spengono e la domanda riparte da zero.
- **Commenti.** In ufficio o in classe, ti è mai capitato un compleanno uguale al tuo? (`AUTO_COLLOCAZIONE`). Primo commento: E in famiglia? C'è chi festeggia lo stesso giorno di un altro?
- **A chi si manda.** La chat dell'ufficio o della classe: si può provare subito, in gruppo.
- **TikTok.** Paradosso del compleanno: quante persone servono perché due siano nate lo stesso giorno? Meno di quante pensi. #matematica #compleanno #probabilita #curiosita
- **Instagram Reels.** Mille uffici, 23 persone ciascuno. Si accendono quelli con due compleanni uguali. Calcolo: 365 giorni equiprobabili. La cosa strana è perché succede, non quanto. #matematica #compleanno #curiosita #probabilita
- **YouTube Shorts.** 23 persone, due compleanni uguali: quanto è probabile? — Il paradosso del compleanno spiegato con 1.000 uffici da 23 persone. Calcolo con 365 giorni equiprobabili.
- **Numeri e fonti.**
  - Probabilità calcolate con 365 giorni equiprobabili, senza il 29 febbraio ([Calcolo nel repository (common.compleanno)](../../pipelines/common.py), 2026-12)
- **Attenzione.** Non si chiede a nessuno la data di nascita: nei commenti si parla di coincidenze, non di dati personali.

## CR-004. Il collega prende 300 € in più

«Chi ha ragione?», 29,3 secondi. Esce domenica 3 gennaio: TikTok 19:15 con l'hook A, Instagram 20:00 con l'hook B. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Stesso lavoro. Al collega 300 euro in più. | STESSO LAVORO / AL COLLEGA: +300 € AL MESE | `NUMERO_SHOCK` |
| B | Il tuo collega guadagna più di te e non te lo dice. | IL TUO COLLEGA / GUADAGNA PIÙ DI TE | `ACCUSA_DIRETTA` |
| C | Prendi 300 euro in meno del collega: parli o no? | 300 € IN MENO DI LUI / PARLI O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,2-8,6 | la lite | Laura e un collega fanno lo stesso lavoro. Lui prende 300 euro in più al mese. | LAURA E UN COLLEGA: STESSO LAVORO / LUI PRENDE 300 € IN PIÙ AL MESE |
| 8,6-11,5 | parla uno | Faccio le stesse cose. Voglio la stessa cifra. | VOGLIO LA STESSA CIFRA |
| 11,5-13,9 | parla l'altro | Lui l'aumento l'ha chiesto. Tu no. | LUI L'HA CHIESTO. TU NO |
| 13,9-17,6 | colpo di scena | Però il collega a Laura l'aveva detto in confidenza. | PERÒ IL COLLEGA GLIEL'AVEVA DETTO / IN CONFIDENZA |
| 17,6-23,4 | finale | Per legge Laura può chiedere la paga media di chi fa il suo lavoro. Senza fare nomi. | PER LEGGE PUÒ CHIEDERE LA PAGA MEDIA / SENZA FARE NOMI |
| 23,4-29,3 | domanda | Chi ha ragione, Laura o il capo? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Laura: «stesso lavoro, stessa paga». Il capo: «pago di più chi lo chiede».
- **Loop.** La porta dell'ufficio si chiude e riparte: «Stesso lavoro...».
- **Commenti.** Chi ha ragione, Laura o il capo? (`SCHIERAMENTO`). Primo commento: La media che ti danno è divisa per sesso e riguarda chi fa lo stesso lavoro. Nella tua azienda lo sapevate?
- **A chi si manda.** Il collega con cui parli di stipendi a bassa voce: gli dà un diritto nuovo da usare lunedì.
- **TikTok.** Stipendi: il collega prende più di te? Cosa puoi chiedere per iscritto con la legge del 2026. #stipendio #lavoro #colleghi #dirittideilavoratori
- **Instagram Reels.** Stesso lavoro, 300 euro di differenza. Dal 7 giugno 2026 si può chiedere per iscritto la paga media di chi fa lo stesso lavoro, divisa per sesso (D.Lgs. 96/2026). Senza fare nomi. Storia inventata, conti veri. #stipendio #lavoro #trasparenzasalariale #colleghi
- **YouTube Shorts.** Il collega prende 300 € in più: cosa puoi chiedere per legge — Stesso lavoro, paga diversa: cosa prevede il D.Lgs. 96/2026 sulla trasparenza degli stipendi. Storia inventata, conti veri.
- **Numeri e fonti.**
  - Dal 7 giugno 2026 chi lavora può chiedere per iscritto i livelli retributivi medi, divisi per sesso, di chi fa lo stesso lavoro o uno di pari valore; risposta entro due mesi ([D.Lgs. 96/2026, art. 7 (via IPSOA)](https://www.ipsoa.it/documents/quotidiano/2026/06/03/trasparenza-retributiva-parita-nuove-regole-vigore-7-giugno), 2026-06)

## SM-002. 1.000 contribuenti: quanti dichiarano più di te

«Su 1.000», 34,1 secondi. Esce domenica 3 gennaio: TikTok 12:45 con l'hook C, Instagram 13:15 con l'hook A. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Quanti italiani guadagnano più di 35.000 euro? | PIÙ DI 35.000 € L'ANNO: / QUANTI ITALIANI? | `NUMERO_SHOCK` |
| B | Pensi di guadagnare poco? Guarda dove sei. | PENSI DI GUADAGNARE POCO? / GUARDA DOVE SEI | `ACCUSA_DIRETTA` |
| C | Su 1.000 italiani, quanti guadagnano più di te? | SU 1.000 ITALIANI / QUANTI GUADAGNANO PIÙ DI TE? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,7-9,0 | premessa | Ogni puntino è un contribuente. Alzo il reddito: chi dichiara meno si spegne. | 1 PUNTINO = 1 CONTRIBUENTE / CHI DICHIARA MENO SI SPEGNE |
| 9,0-12,5 | passaggio | Sopra i 15.000 euro lordi: quasi due su tre. |  |
| 12,5-16,2 | passaggio | Sopra i 26.000 euro: poco più di uno su tre. |  |
| 16,2-19,7 | passaggio | Sopra i 35.000: meno di uno su cinque. |  |
| 19,7-22,6 | passaggio | Sopra i 50.000: uno su tredici. |  |
| 22,6-27,5 | finale | Con 35.000 euro lordi sei davanti a otto persone su dieci. | CON 35.000 € LORDI L'ANNO / SEI DAVANTI A 8 SU 10 |
| 27,5-34,1 | domanda | Secondo te gli italiani guadagnano poco, o dichiarano poco? Scrivilo nei commenti. | GLI ITALIANI GUADAGNANO POCO / O DICHIARANO POCO? |

- **Commento d'esempio, a schermo.** «Dichiarano poco. Vedo certe macchine…»
- **Loop.** Si riaccendono tutti e il primo filtro riparte: chi non ha seguito il suo puntino riguarda.
- **Commenti.** Secondo te gli italiani guadagnano poco, o dichiarano poco? (`SCHIERAMENTO`). Primo commento: Sono redditi lordi di un anno, quelli dichiarati nel 2025. Il tuo puntino a che cifra si è spento?
- **A chi si manda.** Chi dice «io sono ceto medio»: di solito scopre di essere più in alto di quanto pensa.
- **TikTok.** Quanti italiani guadagnano più di te? Redditi dichiarati, dati del Ministero dell'economia. #stipendio #redditi #italia #statistica
- **Instagram Reels.** Resta acceso chi dichiara più della cifra sullo schermo. Dati: MEF, redditi 2024, 42,8 milioni di contribuenti. Lordi, dichiarati. Il tuo puntino a che cifra si è spento? #stipendio #redditi #italia #statistica
- **YouTube Shorts.** Su 1.000 italiani, quanti guadagnano più di te? — La distribuzione dei redditi dichiarati in Italia, un puntino per contribuente. Fonte: MEF, anno d'imposta 2024, 42,8 milioni di contribuenti.
- **Numeri e fonti.**
  - 42.837.963 contribuenti; classi di reddito dell'anno d'imposta 2024 ([MEF, Dipartimento delle finanze](https://www1.finanze.gov.it/finanze/analisi_stat/public/index.php?tree=2025AAPFTOT0106), 2024)
  - Il 18,78% dichiara più di 35.000 € (188 su 1.000); circa il 7,6% più di 50.000 € (76 su 1.000) ([Itinerari previdenziali / CIDA, indagine sull'Irpef](https://www.cida.it/wp-content/uploads/2026/09/Slide-Prof.-Brambilla-Tredicesima-indagine-IRPEF.pdf), 2024)
- **Attenzione.** Si parla di redditi dichiarati: nessuna categoria va accusata di evasione.

## QR-004. 1.500 € al mese a Milano: quanto resta

«Quanto resta», 34,3 secondi. Esce lunedì 4 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.500 euro al mese a Milano. Quanto resta? | 1.500 € AL MESE A MILANO / QUANTO RESTA? | `NUMERO_SHOCK` |
| B | Vivi a Milano? Non sei tu che spendi troppo. | VIVI A MILANO? / NON SEI TU CHE SPENDI TROPPO | `ACCUSA_DIRETTA` |
| C | Vivere a Milano con 1.500 euro: si può? | MILANO CON 1.500 € / SI PUÒ? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,8-9,1 | premessa | Vivi a Milano e prendi 1.500 euro netti al mese. Ecco dove vanno. | 1.500 € NETTI AL MESE / ECCO DOVE VANNO |
| 9,1-12,6 | calo | L'affitto di una stanza: 704 euro. |  |
| 12,6-14,9 | calo | I mezzi pubblici: 39. |  |
| 14,9-18,4 | calo | La spesa al supermercato: 344. |  |
| 18,4-21,5 | calo | Cene fuori e weekend: 175. |  |
| 21,5-27,3 | finale | Restano 238 euro. E mancano bollette, telefono e vestiti. | RESTANO 238 € / MANCANO BOLLETTE, TELEFONO, VESTITI |
| 27,3-34,3 | domanda | Con 1.500 euro a Milano ci resteresti, o te ne andresti? Scrivilo nei commenti. | CON 1.500 € A MILANO / CI RESTERESTI O TE NE ANDRESTI? |

- **Commento d'esempio, a schermo.** «Resto. Ma il ristorante è la mia cucina»
- **Loop.** Arriva il nuovo stipendio: il contatore risale a 1.500 e ricomincia il mese.
- **Commenti.** Con 1.500 euro al mese a Milano ci resteresti, o te ne andresti? (`SCHIERAMENTO`). Primo commento: Nella tua città quanto costa una stanza? La città della prossima puntata la scegliamo fra le vostre.
- **A chi si manda.** Chi si è trasferito o sta per farlo: gli dà ragione con i numeri davanti a chi dice «basta risparmiare».
- **TikTok.** Vivere a Milano con 1.500 euro al mese: affitto, spesa, mezzi. Quanto resta davvero. #milano #affitto #costodellavita #stipendio
- **Instagram Reels.** Una stanza, non una casa. Ed è solo la prima riga del conto. Dati: Immobiliare.it Insights (agosto 2026), Istat 2025, tariffa ATM. La spesa alimentare è la media italiana: a Milano è probabilmente più alta. #milano #affitto #costodellavita #fuorisede
- **YouTube Shorts.** Vivere a Milano con 1.500 € al mese: quanto resta? — Stanza singola, trasporti, spesa e qualche cena: il conto di un mese a Milano con 1.500 euro netti. Fonti: Immobiliare.it Insights, Istat, ATM.
- **Numeri e fonti.**
  - Stanza singola a Milano: 704 € al mese in media ([Immobiliare.it Insights (via Wikimilano)](https://www.wikimilano.it/desk/articolo/affitti-in-calo-a-milano-ma-resta-la-citta-piu-cara-ditalia-stanza-singola-a-704-euro-al-mese/), 2026-08)
  - Abbonamento mensile ATM urbano: 39 € ([ATM Milano, abbonamenti urbani](http://www.atm-mi.it/IT/VIAGGIACONNOI/ABBONAMENTI/Pagine/Abbonamentiurbani.aspx), 2026-12)
  - Persona sola 18-34 anni: 344 € al mese di spesa alimentare e 175 € di ristorazione e alloggio ([Istat, Spese per consumi 2025](https://www.istat.it/wp-content/uploads/2026/10/REPORT_Spese-per-consumi-2025.docx.pdf), 2025)

## SM-003. 1.000 imprese nate nel 2017: quante sono vive

«Su 1.000», 29,4 secondi. Esce lunedì 4 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 imprese aprono lo stesso anno. Guarda dopo cinque. | 1.000 IMPRESE NUOVE / GUARDA DOPO 5 ANNI | `NUMERO_SHOCK` |
| B | Vuoi metterti in proprio? Ti hanno detto una bugia. | VUOI METTERTI IN PROPRIO? / TI HANNO DETTO UNA BUGIA | `ACCUSA_DIRETTA` |
| C | Su 1.000 nuove imprese, quante arrivano a 5 anni? | 1.000 NUOVE IMPRESE / QUANTE DURANO 5 ANNI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,8-9,9 | premessa | Ogni puntino è un'impresa: se chiude, si spegne. Dicono che ne chiudono nove su dieci. | 1 PUNTINO = 1 IMPRESA / SE CHIUDE, SI SPEGNE / «NE CHIUDONO 9 SU 10» |
| 9,9-12,9 | passaggio | Dopo un anno ne restano 812. |  |
| 12,9-15,4 | nota | E in mezzo c'è stata una pandemia. | CON UNA PANDEMIA IN MEZZO |
| 15,4-18,4 | passaggio | Cinque anni dopo: 472. |  |
| 18,4-22,6 | finale | Quasi una su due è ancora aperta. Non una su dieci. | QUASI 1 SU 2 È ANCORA APERTA / NON 1 SU 10 |
| 22,6-29,4 | domanda | Oggi in Italia apriresti un'impresa tua, o meglio il posto fisso? Scrivilo nei commenti. | UN'IMPRESA TUA / O MEGLIO IL POSTO FISSO? |

- **Commento d'esempio, a schermo.** «Apro. Meglio rischiare che timbrare»
- **Loop.** Riaprono tutte: nuovo anno, altre mille serrande.
- **Commenti.** Oggi in Italia apriresti un'impresa tua, o meglio il posto fisso? (`SCHIERAMENTO`). Primo commento: 528 hanno chiuso in 5 anni. Se tu hai aperto o chiuso: qual è stato il costo che non avevi previsto?
- **A chi si manda.** Chi ha un'idea e aspetta il momento giusto: smonta la scusa più usata con un dato Istat.
- **TikTok.** Aprire un'attività in Italia: quante imprese sono vive dopo 5 anni. Dati Istat. #impresa #partitaiva #lavoro #statistica
- **Instagram Reels.** «Nove su dieci chiudono» è la frase più ripetuta a chi vuole mettersi in proprio. Dati Istat: imprese nate nel 2017, seguite per 5 anni, Covid compreso. #impresa #partitaiva #startup #statistica
- **YouTube Shorts.** Su 1.000 nuove imprese, quante sono vive dopo 5 anni? — Le imprese italiane nate nel 2017 seguite per cinque anni, un puntino per impresa. Fonte: Istat.
- **Numeri e fonti.**
  - Imprese nate nel 2017: 81,2% ancora attive a fine 2018 ([Istat, Annuario statistico, capitolo 14](https://www.istat.it/wp-content/uploads/2020/12/C14.pdf), 2018)
  - Imprese nate nel 2017: 47,2% ancora attive dopo 5 anni ([Istat, Noi Italia in breve 2025](https://noi-italia.istat.it/documenti/Noi-Italia-in-breve-2025.pdf), 2022)

## CR-002. Il biglietto regalato vince 5 milioni

«Chi ha ragione?», 31,1 secondi. Esce martedì 5 gennaio: Instagram 20:00 con l'hook A. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Regali un biglietto da 5 euro. Vince 5 milioni. | REGALI UN BIGLIETTO DA 5 € / VINCE 5 MILIONI | `NUMERO_SHOCK` |
| B | Me l'hai regalato tu: la vincita è mia. | ME L'HAI REGALATO. / È TUTTO MIO | `ACCUSA_DIRETTA` |
| C | Biglietto regalato vince 5 milioni: dividi o no? | 5 MILIONI VINTI / DIVIDI O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,8-8,6 | la lite | Luca regala a Sara un biglietto della lotteria. Lei vince 5 milioni. | LUCA REGALA IL BIGLIETTO A SARA / LEI VINCE 5 MILIONI |
| 8,6-11,7 | parla l'altro | Senza di me avevi zero. Facciamo a metà. | SENZA DI ME AVEVI ZERO: A METÀ |
| 11,7-15,5 | parla uno | Un regalo è un regalo. Se perdeva te lo riportavo? | SE PERDEVA TE LO RIPORTAVO? |
| 15,5-19,8 | colpo di scena | Però quella sera lei gli aveva detto: «Se vinco, dividiamo». | PERÒ LEI GLI AVEVA DETTO: / «SE VINCO, DIVIDIAMO» |
| 19,8-25,4 | finale | Di norma, per la legge, la vincita è di Sara. Ma l'aveva promesso. | PER LA LEGGE, DI NORMA, È DI SARA / MA L'AVEVA PROMESSO |
| 25,4-31,1 | domanda | Chi ha ragione, Sara o Luca? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Sara: «è un regalo: è mio». Luca: «l'ha promesso: a metà».
- **Loop.** Dalla domanda si torna al regalo: «Regali un biglietto…».
- **Commenti.** Chi ha ragione, Sara o Luca? (`SCHIERAMENTO`). Primo commento: L'anno scorso i biglietti vincenti sono stati 306 su 9.616.109. Ma una promessa a voce, con 5 milioni in tasca, vale ancora?
- **A chi si manda.** L'amico che ti regala sempre il biglietto a Natale: è una domanda a cui ognuno ha già la risposta.
- **Instagram Reels.** Il biglietto della Lotteria Italia era un regalo. Lui l'ha comprato, lei l'ha trovato nel pacchetto e ha detto una frase di troppo. Di chi sono i soldi? Storia inventata, conti veri. #lotteriaitalia #regali #amici #dilemma
- **YouTube Shorts.** Ti regalano il biglietto e vinci 5 milioni: dividi? — Il biglietto della Lotteria Italia era un regalo, la vincita è di 5 milioni. Di chi sono i soldi? Storia inventata, conti veri.
- **Numeri e fonti.**
  - Lotteria Italia 2026: primo premio 5 milioni, biglietto da 5 €, estrazione il 6 gennaio 2027 ([Lotteria Italia](https://www.lotteria-italia.it/), 2026-12)
  - Edizione 2025: 306 biglietti vincenti su 9.616.109 venduti ([Agenzia dogane e monopoli, comunicato del 6 gennaio 2026](https://www.adm.gov.it/portale/documents/20182/240822083/CS20260106-LOTTERIAITALIA-1.pdf/739b584b-51eb-3168-7ee5-3d308c35c6bd), 2026-01)
  - Il biglietto regalato è di norma una donazione di modico valore (art. 783 c.c.): la vincita va a chi lo ha ricevuto ([Diritto.it](https://www.diritto.it/gratta-e-vinci-regalato-errore-alea-sorte-vincita/), 2025)
- **Attenzione.** Lotterie: TikTok le esclude dal Per te e le limita ai maggiorenni. Su TikTok va CR-002T.
- **Attenzione.** Nessun invito a giocare.

## CR-002T. Restituisci 1.000 € trovati: ti spetta qualcosa?

«Chi ha ragione?», 28,5 secondi. Esce martedì 5 gennaio: TikTok 19:15 con l'hook C. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Trovi 1.000 euro e li restituisci. Lui dice: grazie. | RESTITUISCI 1.000 € / E LUI: «GRAZIE» | `NUMERO_SHOCK` |
| B | Se restituisci un portafoglio, ti devono dei soldi. | HAI RESTITUITO UN PORTAFOGLIO? / TI DEVONO DEI SOLDI | `ACCUSA_DIRETTA` |
| C | Restituisci 1.000 euro: ti spetta una ricompensa? | 1.000 € RESTITUITI / TI SPETTA QUALCOSA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,7-8,1 | la lite | Anna trova un portafoglio con 1.000 euro e lo riporta al proprietario. | ANNA TROVA UN PORTAFOGLIO / E LO RIPORTA AL PROPRIETARIO |
| 8,1-11,0 | parla uno | Ho perso mezza giornata. Un grazie e basta? | MEZZA GIORNATA PERSA PER UN GRAZIE? |
| 11,0-13,7 | parla l'altro | Era il tuo dovere, non un lavoro. | ERA IL TUO DOVERE |
| 13,7-17,0 | colpo di scena | Però quei soldi erano la pensione della madre di lui. | PERÒ QUEI SOLDI ERANO / LA PENSIONE DELLA MADRE DI LUI |
| 17,0-22,3 | finale | Per la legge, se Anna lo chiede, le spetta un premio: 50 euro. | PER LA LEGGE, SE LO CHIEDE: / UN PREMIO DI 50 € |
| 22,3-28,5 | domanda | Chi ha ragione, Anna o il proprietario? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Anna: «mi spetta un premio». Il proprietario: «basta un grazie».
- **Loop.** Dalla domanda si torna al portafoglio per terra.
- **Commenti.** Chi ha ragione, Anna o il proprietario? (`SCHIERAMENTO`). Primo commento: Il premio c'è solo se lo chiedi. Tu lo chiederesti, sapendo che erano la pensione di sua madre?
- **A chi si manda.** L'amico troppo onesto e quello che no: ognuno dei due ha una risposta pronta.
- **TikTok.** Hai trovato un portafoglio con 1.000 euro: la ricompensa è obbligatoria? Lo dice il codice civile. #portafoglio #legge #dilemma #soldi
- **Numeri e fonti.**
  - Art. 930 codice civile: il premio al ritrovatore è un decimo fino a 5,16 € e un ventesimo sul di più, se lo chiede ([Codice civile, art. 930 (via Legge in chiaro e Brocardi)](https://leggeinchiaro.it/articolo-930-codice-civile/), 2026)

## QR-003. Saldi al −50%: quanto risparmi davvero

«Quanto resta», 27,4 secondi. Esce martedì 5 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Saldi, meno 50 per cento. Quanto risparmi davvero? | SALDI: −50% / QUANTO RISPARMI DAVVERO? | `NUMERO_SHOCK` |
| B | Quel meno 50 in vetrina prova a fregarti. | QUEL −50% IN VETRINA / PROVA A FREGARTI | `ACCUSA_DIRETTA` |
| C | Questo saldo del 50 per cento è vero o falso? | SALDO DEL 50% / VERO O FALSO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,9-9,7 | premessa | Una giacca da 120 euro, in saldo a 60: sembra che ne risparmi 60. | GIACCA DA 120 €, IN SALDO A 60 / SEMBRA CHE NE RISPARMI 60 |
| 9,7-13,0 | calo | Ma un mese prima il prezzo era 79 euro. |  |
| 13,0-15,4 | nota | Per legge, lo sconto si conta da lì. | PER LEGGE SI CONTA DA LÌ |
| 15,4-17,7 | calo | E poi paghi 6 euro di spedizione. |  |
| 17,7-21,8 | finale | Il risparmio vero è di 13 euro. Non di 60. | RISPARMIO VERO: 13 € / NON 60 |
| 21,8-27,4 | domanda | Per te i saldi sono un affare o una fregatura? Scrivilo nei commenti. | PER TE I SALDI SONO / UN AFFARE O UNA FREGATURA? |

- **Commento d'esempio, a schermo.** «Fregatura. Stesso prezzo di ottobre»
- **Loop.** Il risparmio torna a 60 euro e il cartello in vetrina si riaccende sulla prima frase.
- **Commenti.** Per te i saldi sono un affare o una fregatura? (`SCHIERAMENTO`). Primo commento: Il cartello deve riportare il prezzo più basso dei 30 giorni prima. In negozio l'hai visto scritto?
- **A chi si manda.** Chi sta per uscire a fare i saldi: è un controllo da fare in negozio, vale il giorno stesso.
- **TikTok.** Saldi 2027: come capire se uno sconto del 50% è vero. La regola dei 30 giorni con un esempio. #saldi #saldi2027 #sconti #shopping
- **Instagram Reels.** Il −50% si conta dal prezzo giusto. Per legge il prezzo barrato è il più basso dei 30 giorni prima (art. 17-bis Codice del consumo). Prezzi di esempio, regola vera. #saldi #saldi2027 #shopping #risparmio
- **YouTube Shorts.** Saldi 2027: con il −50% quanto risparmi davvero? — Come leggere uno sconto del 50% con la regola del prezzo più basso nei 30 giorni precedenti (art. 17-bis Codice del consumo). I prezzi sono un esempio.
- **Numeri e fonti.**
  - Negli annunci di sconto il prezzo precedente è il più basso applicato nei 30 giorni prima; vale anche per i saldi ([Art. 17-bis Codice del consumo (FAQ del Ministero delle imprese)](https://www.mimit.gov.it/it/assistenza/domande-frequenti/annunci-di-riduzione-di-prezzo-domande-frequenti-faq), 2023-07)
  - I saldi invernali 2027 partono il 5 gennaio quasi ovunque (Valle d'Aosta il 2) ([Sky TG24](https://tg24.sky.it/economia/2026/12/27/saldi-2027-calendario-date), 2026-12)
- **Attenzione.** Prezzi inventati e dichiarati come esempio: non nominare negozi.

## CR-018. Il nonno: 100 € a un nipote, 50 all'altra

«Chi ha ragione?», 32,1 secondi. Esce mercoledì 6 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | «A lui 100 euro e a me 50?» «Tu lavori, lui no.» | «A LUI 100 € E A ME 50?» / «TU LAVORI, LUI NO» | `CONFLITTO_DIRETTO` |
| B | Il nonno ha un nipote preferito. E non sei tu. | IL NONNO HA UN PREFERITO / E NON SEI TU | `ACCUSA_DIRETTA` |
| C | Ai nipoti la stessa cifra, o di più a chi studia? | AI NIPOTI LA STESSA CIFRA / O DI PIÙ A CHI STUDIA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,9-9,9 | la lite | Per la Befana il nonno dà 100 euro al nipote che studia, 50 ad Alice che lavora. | 100 € AL NIPOTE CHE STUDIA / 50 € AD ALICE, CHE LAVORA |
| 9,9-12,5 | parla uno | Nonno, siamo tutti e due tuoi nipoti! | SIAMO TUTTI E DUE TUOI NIPOTI! |
| 12,5-15,4 | parla l'altro | Tu lo stipendio ce l'hai. Lui studia ancora. | TU HAI LO STIPENDIO. LUI STUDIA |
| 15,4-18,9 | colpo di scena | Però ogni settimana la spesa al nonno la fa Alice. | PERÒ OGNI SETTIMANA / LA SPESA AL NONNO LA FA ALICE |
| 18,9-26,1 | finale | Tre feste l'anno, per cinque anni: 750 euro in meno. Ma i soldi sono del nonno. | 3 FESTE L'ANNO, 5 ANNI: 750 € IN MENO / MA I SOLDI SONO DEL NONNO |
| 26,1-32,1 | domanda | Chi ha ragione, Alice o il nonno? Scrivi nei commenti con chi stai, e perché. | CHI HA RAGIONE? / SCRIVILO NEI COMMENTI |

- **Le due posizioni.** Alice: «la stessa cifra a tutti». Il nonno: «di più a chi studia».
- **Loop.** Il nonno tira fuori un'altra busta, con un altro nome sopra.
- **Commenti.** Chi ha ragione, Alice o il nonno? (`SCHIERAMENTO`). Primo commento: E se la spesa al nonno la facesse il fratello, sarebbe giusto dare di più a lui?
- **A chi si manda.** Il fratello che prendeva sempre di più: lo sa benissimo anche lui.
- **TikTok.** Il nonno dà 100 euro al nipote che studia e 50 a quella che lavora: è giusto o deve dare a tutti la stessa cifra? #nonni #nipoti #befana #famiglia
- **Instagram Reels.** Due nipoti, due buste diverse. Uno studia, l'altra lavora. Però c'è una cosa che Alice fa ogni settimana, e nella busta non si vede. Storia inventata, conti veri. #nonni #befana #famiglia #nipoti
- **YouTube Shorts.** 100 € a un nipote e 50 all'altra: il nonno fa bene? — Per la Befana il nonno dà di più al nipote che studia e meno a quella che lavora. Regali uguali per tutti, o secondo il bisogno? Storia inventata, conti veri.
- **Numeri e fonti.**
  - I regali che si fanno di solito per le feste non sono donazioni: non serve un atto e non entrano nei conti dell'eredità ([Codice civile, art. 770, secondo comma, e art. 742](https://brocardi.it/codice-civile/libro-secondo/titolo-v/capo-i/art770.html), 2026)

## SM-005. 1.000 € di benzina: quanti sono tasse

«Su 1.000», 30,3 secondi. Esce mercoledì 6 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 euro di benzina: guarda quanti sono tasse. | 1.000 € DI BENZINA / GUARDA QUANTI SONO TASSE | `NUMERO_SHOCK` |
| B | Il pieno non lo paghi al benzinaio. | IL PIENO / NON LO PAGHI AL BENZINAIO | `ACCUSA_DIRETTA` |
| C | Su 1.000 euro di benzina, quanti sono tasse? | 1.000 € DI BENZINA / QUANTI SONO TASSE? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,3-8,5 | premessa | Mille puntini, mille euro di benzina. Quelli che vanno in tasse si spengono. | 1 PUNTINO = 1 € DI BENZINA / SE VA IN TASSE, SI SPEGNE |
| 8,5-12,3 | passaggio | Le accise, la tassa sul pieno: 362. |  |
| 12,3-14,7 | passaggio | Poi l'Iva: altri 180. |  |
| 14,7-18,4 | nota | 80 sono Iva sulle accise: tassa sulla tassa. | 80 €: IVA SULLE ACCISE / TASSA SULLA TASSA |
| 18,4-23,8 | finale | Più di metà sono tasse. La benzina vera vale 458 euro. | 542 € SONO TASSE / 458 € DI BENZINA VERA |
| 23,8-30,3 | domanda | Tu taglieresti le tasse sulla benzina, anche con meno servizi? Scrivilo nei commenti. | MENO TASSE SULLA BENZINA / E MENO SERVIZI: SÌ O NO? |

- **Commento d'esempio, a schermo.** «Sì, ma prima ditemi quali servizi»
- **Loop.** Nuovo pieno: i 1.000 euro si riaccendono.
- **Commenti.** Tu taglieresti le tasse sulla benzina, anche con meno servizi? (`SCHIERAMENTO`). Primo commento: Le accise pagano una parte della spesa pubblica. Se decidessi tu, quale taglio accetteresti per averle più basse?
- **A chi si manda.** Chi si lamenta a ogni pieno: gli dà la cifra esatta da citare alla prossima lite.
- **TikTok.** Prezzo della benzina: su 1.000 euro di pieni, quanti sono accise e Iva. Dati del Ministero. #benzina #accise #carburanti #tasse
- **Instagram Reels.** Ogni puntino è un euro lasciato alla pompa. Dati: MASE, prezzi medi della settimana 20-26 dicembre 2026. La domanda scomoda non è quanto pesano. È chi le sostituisce. #benzina #accise #auto #tasse
- **YouTube Shorts.** 1.000 € di benzina: quanti sono tasse? — Accise, Iva e prezzo industriale della benzina, un puntino per euro. Fonte: MASE, prezzi settimanali dei carburanti, 20-26 dicembre 2026.
- **Numeri e fonti.**
  - Benzina, settimana 20-26 dicembre 2026: 1.860,46 € per 1.000 litri, di cui 672,90 accisa e 335,49 Iva ([Ministero dell'ambiente e della sicurezza energetica](https://sisen.mase.gov.it/dgsaie/prezzi-settimanali-carburanti), 2026-12-26) **da ricontrollare**
- **Attenzione.** Le accise finanziano spesa pubblica: la domanda deve restare aperta.
