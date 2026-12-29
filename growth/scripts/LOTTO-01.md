# Lotto 01, 15 script

Lo scrive `python3 -m pipelines.pages` dai file JSON di questa cartella: le correzioni si fanno là. I secondi sono quelli con l'hook A; nel video li fissa la voce, frase per frase. Fatti da riaprire prima di pubblicare: 9, si confermano con `python3 -m pipelines.autoposter fatti ID --ok`.

| Script | Titolo | Format | Durata |
|---|---|---|---|
| [QR-001](#qr-001-10000--fermi-sul-conto-dal-2021) | 10.000 € fermi sul conto dal 2021 | Quanto resta | 23,0 s |
| [SM-001](#sm-001-1000-iscritti-in-palestra-quanti-durano-un-anno) | 1.000 iscritti in palestra: quanti durano un anno | Su 1.000 | 20,5 s |
| [CR-001](#cr-001-affitto-di-coppia-metà-e-metà-o-in-base-allo-stipendio) | Affitto di coppia: metà e metà o in base allo stipendio? | Chi ha ragione? | 26,1 s |
| [SM-004](#sm-004-compleanni-uguali-1000-uffici-da-23-persone) | Compleanni uguali: 1.000 uffici da 23 persone | Su 1.000 | 26,7 s |
| [CR-003](#cr-003-conto-alla-romana-18--mangiati-40--pagati) | Conto alla romana: 18 € mangiati, 40 € pagati | Chi ha ragione? | 24,9 s |
| [QR-005](#qr-005-mutuo-da-200000--quanto-devi-ancora-dopo-10-anni) | Mutuo da 200.000 €: quanto devi ancora dopo 10 anni | Quanto resta | 23,7 s |
| [QR-002](#qr-002-1000--che-lazienda-spende-per-te) | 1.000 € che l'azienda spende per te | Quanto resta | 21,8 s |
| [SM-002](#sm-002-1000-contribuenti-quanti-dichiarano-più-di-te) | 1.000 contribuenti: quanti dichiarano più di te | Su 1.000 | 25,0 s |
| [CR-002](#cr-002-il-biglietto-regalato-vince-5-milioni) | Il biglietto regalato vince 5 milioni | Chi ha ragione? | 22,9 s |
| [CR-002T](#cr-002t-restituisci-1000--trovati-ti-spetta-qualcosa) | Restituisci 1.000 € trovati: ti spetta qualcosa? | Chi ha ragione? | 20,0 s |
| [QR-003](#qr-003-saldi-quanto-resta-di-un-50) | Saldi: quanto resta di un −50% | Quanto resta | 20,6 s |
| [QR-004](#qr-004-1500--al-mese-a-milano-da-solo) | 1.500 € al mese a Milano, da solo | Quanto resta | 22,1 s |
| [SM-003](#sm-003-1000-imprese-nate-nel-2017-quante-sono-vive) | 1.000 imprese nate nel 2017: quante sono vive | Su 1.000 | 21,0 s |
| [CR-004](#cr-004-il-collega-prende-300--in-più) | Il collega prende 300 € in più | Chi ha ragione? | 20,2 s |
| [SM-005](#sm-005-1000--di-benzina-quanti-sono-tasse) | 1.000 € di benzina: quanti sono tasse | Su 1.000 | 20,8 s |

## QR-001. 10.000 € fermi sul conto dal 2021

«Quanto resta», 23,0 secondi. Esce venerdì 1 gennaio: TikTok 19:15 con l'hook A, Instagram 20:00 con l'hook B, YouTube 17:30 con l'hook C. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 10.000 euro fermi sul conto. Guarda quanto resta. | 10.000 € / FERMI SUL CONTO | `NUMERO_SHOCK` |
| B | Se hai soldi fermi sul conto, li stai perdendo. | SOLDI FERMI SUL CONTO? / LI STAI PERDENDO | `ACCUSA_DIRETTA` |
| C | 10.000 euro del 2021: quanto valgono oggi? | 10.000 € DEL 2021 / OGGI QUANTO VALGONO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,6-5,4 | premessa | Gennaio 2021. Li lasci lì e non li tocchi. | GENNAIO 2021 |
| 5,4-7,3 | calo | Primo anno: meno 311. |  |
| 7,3-9,8 | calo | Secondo anno: meno 983. |  |
| 9,8-11,5 | calo | Poi si calma: meno 52. |  |
| 11,5-13,8 | calo | Altri due anni: meno 185. |  |
| 13,8-16,4 | calo | E nel 2026? Meno 404. |  |
| 16,4-20,6 | finale | Il saldo dice ancora 10.000. Ma vale 8.065. | IL SALDO DICE 10.000 € / MA VALE 8.065 € |
| 20,6-23,0 | domanda | Qual è la cosa che oggi paghi il doppio? | COSA PAGHI IL DOPPIO RISPETTO AL 2021? |

- **Loop.** Il contatore risale di scatto da 8.065 a 10.000 e ricade sulla prima frase dell'hook.
- **Commenti.** Qual è la cosa che oggi paghi il doppio rispetto al 2021? (`STIMA_PERSONALE`). Primo commento: Io dico l'olio d'oliva. Tu?
- **A chi si manda.** Chi dice «io non rischio, li tengo sul conto»: mostra il costo di non fare niente, senza consigliargli niente.
- **TikTok.** Quanto valgono oggi 10.000 euro lasciati sul conto dal 2021. Calcolo con l'indice Istat dei prezzi. #inflazione #risparmio #soldi #contocorrente
- **Instagram Reels.** Il saldo non si muove. Quello che ci compri sì. Calcolo: indice Istat FOI, da gennaio 2021 a novembre 2026, conto senza interessi. Quale prezzo ti ha dato più fastidio in questi anni? #inflazione #risparmio #finanzapersonale #soldi
- **YouTube Shorts.** 10.000 € fermi sul conto dal 2021: quanto valgono oggi? — Il potere d'acquisto di 10.000 euro lasciati su un conto senza interessi da gennaio 2021 a novembre 2026. Fonte: Istat, indice FOI senza tabacchi. Contenuto informativo, non è un consiglio d'investimento.
- **Numeri e fonti.**
  - Indice FOI senza tabacchi, gennaio 2021: 102,9 (base 2015) ([Camera di commercio di Genova su dati Istat](https://www.ge.camcom.gov.it/it/tutela/prezzi-e-tariffe/foi/gennaio-2021.pdf), 2021-01)
  - Indice FOI: 106,2 a dicembre 2021 e 118,2 a dicembre 2022 ([ANCE su dati Istat](https://ance.it/2023/01/legge-29-maggio-1982-n-297-tfr-indice-istat-relativo-al-mese-di-dicembre-2022), 2022-12)
  - Indice FOI: 118,9 a dicembre 2023 ([ANCE su dati Istat](https://ance.it/?p=241702), 2023-12)
  - Indice FOI: 121,5 a dicembre 2025 ([Euroconference Lavoro su dati Istat](https://www.ecnews.it/lavoro/rapporto-di-lavoro/gestione-del-rapporto/tfr-indice-rivalutazione-dicembre-2025/), 2025-12)
  - Indice FOI: 105,1 a novembre 2026 (base 2025), raccordo con la base 2015 pari a 1,214 ([Rivaluta.it su dati Istat](https://www.rivaluta.it/inflazione-novembre-2026-dati-definitivi/), 2026-11)
- **Attenzione.** Non suggerire investimenti: si mostra solo la perdita di potere d'acquisto.

## SM-001. 1.000 iscritti in palestra: quanti durano un anno

«Su 1.000», 20,5 secondi. Esce venerdì 1 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Questi 1.000 si sono iscritti in palestra oggi. | 1.000 / ISCRITTI OGGI | `NUMERO_SHOCK` |
| B | A marzo tu in palestra non ci vai più. | A MARZO / HAI GIÀ SMESSO | `ACCUSA_DIRETTA` |
| C | 1.000 iscritti in palestra: quanti durano un anno? | 1.000 ISCRITTI / QUANTI DURANO UN ANNO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,5-4,7 | premessa | Scegli un puntino. Quello sei tu. | SCEGLI UN PUNTINO |
| 4,7-7,9 | passaggio | Dopo tre mesi se ne spengono 630. |  |
| 7,9-9,8 | nota | Vuol dire sette persone al giorno. | 7 AL GIORNO SMETTONO |
| 9,8-11,4 | nota | Il tuo è ancora acceso? | IL TUO È ANCORA ACCESO? |
| 11,4-14,0 | passaggio | Adesso arriviamo a un anno. |  |
| 14,0-17,6 | finale | Ne restano meno di 40. Meno di uno su 25. | MENO DI 40 / SU 1.000 |
| 17,6-20,5 | domanda | Tu quanti mesi hai resistito l'ultima volta? | TU QUANTI MESI HAI RESISTITO? |

- **Loop.** I puntini si riaccendono tutti insieme: chi ha perso il suo ne sceglie un altro e riguarda.
- **Commenti.** Tu quanti mesi hai resistito l'ultima volta? (`CONFESSIONE`). Primo commento: Se hai superato i 12 mesi: cosa ti ha fatto restare?
- **A chi si manda.** L'amico che si è iscritto ieri: è una presa in giro affettuosa con un numero dentro.
- **TikTok.** Iscrizione in palestra a gennaio: quanti arrivano a dicembre? Uno studio su 5.240 iscritti. #palestra #buonipropositi #2027 #statistica
- **Instagram Reels.** Ogni puntino è una persona che si è iscritta in palestra. Dati: Sperandei e altri, 2016, 5.240 iscritti di una palestra di Rio de Janeiro. Per chi ha firmato ieri. #palestra #buonipropositi #statistica #gennaio
- **YouTube Shorts.** 1.000 iscritti in palestra: quanti durano un anno? — Scegli un puntino e guarda se resta acceso. Dati: Sperandei e altri, 2016, studio su 5.240 iscritti di una palestra di Rio de Janeiro.
- **Numeri e fonti.**
  - Il 63% degli iscritti smette prima del terzo mese, meno del 4% resta oltre 12 mesi (5.240 iscritti di una palestra di Rio de Janeiro) ([Sperandei, Vieira, Reis, 2016](https://www.researchgate.net/publication/288838848), 2016) **da ricontrollare**

## CR-001. Affitto di coppia: metà e metà o in base allo stipendio?

«Chi ha ragione?», 26,1 secondi. Esce sabato 2 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Lei 2.600, lui 1.300. Affitto a metà? | LEI 2.600 €, LUI 1.300 € / AFFITTO A METÀ? | `NUMERO_SHOCK` |
| B | Se dividete l'affitto a metà, uno dei due ci rimette. | AFFITTO A METÀ? / UNO DEI DUE CI RIMETTE | `ACCUSA_DIRETTA` |
| C | Affitto in coppia: metà e metà, o in base allo stipendio? | METÀ E METÀ / O IN BASE ALLO STIPENDIO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,9-5,8 | la lite | Affitto: 1.000 euro. Giulia dice: 500 a testa. | GIULIA: 500 € A TESTA |
| 5,8-7,8 | parla uno | Stessa casa, stesse stanze, stessa quota. | STESSA CASA, STESSA QUOTA |
| 7,8-11,0 | parla l'altro | Sì, ma a te restano 2.100 euro. A me 800. | A TE RESTANO 2.100 €. A ME 800 |
| 11,0-14,8 | il conto | In proporzione sarebbe: 667 lei, 333 lui. | IN PROPORZIONE: / 667 € LEI, 333 € LUI |
| 14,8-18,8 | colpo di scena | Però la casa l'ha scelta lei. Lui ne aveva trovata una da 800. | LA CASA L'HA SCELTA LEI. / LUI NE VOLEVA UNA DA 800 € |
| 18,8-23,7 | finale | Allora 400 a testa, e i 200 in più li mette lei. 600 e 400. | 400 € A TESTA / I 200 IN PIÙ A CHI LI HA VOLUTI / 600 € E 400 € |
| 23,7-26,1 | domanda | Chi ha ragione? E voi come dividete? | CHI HA RAGIONE? |

- **Loop.** Le due carte si riaccendono mentre riparte la prima frase: la domanda resta aperta.
- **Commenti.** Chi ha ragione? E voi come dividete? (`REGOLA_DI_CASA`). Primo commento: Terza regola: metà del necessario, e l'extra lo paga chi lo vuole. Dove non funziona?
- **A chi si manda.** La persona con cui stai per andare a vivere: apre la discussione al posto tuo.
- **TikTok.** Come dividere l'affitto in coppia se uno guadagna il doppio: metà e metà o in proporzione? #coppia #affitto #convivenza #soldi
- **Instagram Reels.** Stessa casa, due stipendi diversi. Metà e metà, in proporzione, o la terza strada che di solito nessuno propone. Storia inventata, conti veri. #coppia #convivenza #affitto #soldi
- **YouTube Shorts.** Affitto in coppia: metà e metà o in base allo stipendio? — Lei guadagna il doppio di lui e l'affitto è di 1.000 euro. Tre modi di dividerlo, un solo litigio. Storia inventata, conti veri.
- **Numeri e fonti.**

## SM-004. Compleanni uguali: 1.000 uffici da 23 persone

«Su 1.000», 26,7 secondi. Esce sabato 2 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 uffici da 23 persone. Stesso compleanno: quanti? | 1.000 UFFICI / 23 PERSONE L'UNO | `NUMERO_SHOCK` |
| B | Sui compleanni il tuo istinto sbaglia. | SUI COMPLEANNI / IL TUO ISTINTO SBAGLIA | `ACCUSA_DIRETTA` |
| C | 23 persone: due con lo stesso compleanno, sì o no? | 23 PERSONE / DUE COMPLEANNI UGUALI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,0-6,7 | premessa | 23 persone, 365 giorni. Sembra impossibile. | 23 PERSONE, 365 GIORNI |
| 6,7-10,1 | passaggio | Accendo gli uffici dove succede: 507. |  |
| 10,1-12,3 | nota | Non contare le persone: conta le coppie. | NON CONTARE LE PERSONE: CONTA LE COPPIE |
| 12,3-15,4 | nota | Con 23 persone le coppie sono 253. | 23 PERSONE = 253 COPPIE |
| 15,4-17,6 | passaggio | Con 41 persone: 903. |  |
| 17,6-19,8 | passaggio | Con 60: 994. |  |
| 19,8-23,5 | finale | Se siete in 60, due compleanni uguali sono quasi certi. | SE SIETE IN 60 / È QUASI CERTO |
| 23,5-26,7 | domanda | Qui sotto, dopo quanti commenti esce il primo doppione? | DOPO QUANTI COMMENTI ESCE IL PRIMO DOPPIONE? |

- **Loop.** Tutti gli uffici si spengono e la domanda riparte da zero.
- **Commenti.** Dopo quanti commenti esce il primo doppione? (`ESPERIMENTO_LIVE`). Primo commento: Esperimento: giorno e mese del compleanno, senza anno. Appena esce un doppione lo segno qui.
- **A chi si manda.** La chat dell'ufficio o della classe: si può provare subito, in gruppo.
- **TikTok.** Paradosso del compleanno: in quante persone servono due date uguali? L'esperimento è nei commenti. #matematica #compleanno #probabilita #curiosita
- **Instagram Reels.** Mille uffici, 23 persone ciascuno. Si accendono quelli con due compleanni uguali. Calcolo: 365 giorni equiprobabili. La cosa strana è perché succede, non quanto. #matematica #compleanno #curiosita #probabilita
- **YouTube Shorts.** 23 persone, due compleanni uguali: quanto è probabile? — Il paradosso del compleanno spiegato con 1.000 uffici da 23 persone. Calcolo con 365 giorni equiprobabili.
- **Numeri e fonti.**
  - Probabilità calcolate con 365 giorni equiprobabili, senza il 29 febbraio ([Calcolo nel repository (common.compleanno)](../../pipelines/common.py), 2026-12)
- **Attenzione.** Su Instagram non chiedere di scrivere la data: è una richiesta di commento specifico, penalizzata.

## CR-003. Conto alla romana: 18 € mangiati, 40 € pagati

«Chi ha ragione?», 24,9 secondi. Esce domenica 3 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Hai mangiato per 18 euro. Te ne chiedono 40. | HAI MANGIATO PER 18 € / TE NE CHIEDONO 40 | `NUMERO_SHOCK` |
| B | Chi ti dice «dividiamo» ha preso la tagliata. | CHI DICE «DIVIDIAMO» / HA PRESO LA TAGLIATA | `ACCUSA_DIRETTA` |
| C | Conto alla romana: paghi 40 o paghi il tuo? | ALLA ROMANA / O OGNUNO IL SUO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,8-6,2 | la lite | Sei amici, 240 euro di conto: 40 a testa. | 240 € IN 6 = 40 € A TESTA |
| 6,2-8,5 | parla uno | Io ho preso una margherita e l'acqua. | MARGHERITA E ACQUA: 18 € |
| 8,5-10,5 | parla l'altro | Dai, non fare i conti. Siamo amici. | DAI, SIAMO AMICI |
| 10,5-14,8 | il conto | Sono 22 euro in più. A cena ogni mese: 264 l'anno. | +22 € A CENA / 264 € L'ANNO |
| 14,8-17,9 | colpo di scena | Però l'ultima volta la tagliata l'avevi presa tu. | L'ULTIMA VOLTA / LA TAGLIATA ERA TUA |
| 17,9-22,8 | finale | Quella sera avevi risparmiato 15 euro. Su due cene ci perdi 7, non 22. | QUELLA SERA: 15 € RISPARMIATI / SU DUE CENE PERDI 7 €, NON 22 |
| 22,8-24,9 | domanda | Paghi e zitto, o ognuno il suo? | PAGHI E ZITTO / O OGNUNO IL SUO? |

- **Loop.** Arriva un altro conto sul tavolo: stessa frase, stessa faccia.
- **Commenti.** Paghi e zitto, o ognuno il suo? (`SCHIERAMENTO`). Primo commento: Dichiarate: tagliata o margherita?
- **A chi si manda.** La chat della compagnia, il giorno della cena: ognuno riconosce l'amico della tagliata.
- **TikTok.** Conto alla romana quando hai preso solo una margherita: è giusto pagare uguale? #pizza #amici #ristorante #soldi
- **Instagram Reels.** In ogni gruppo c'è chi prende la tagliata e propone di dividere. Il conto cambia quando guardi anche l'ultima cena. Storia inventata, conti veri. #pizza #amici #cena #soldi
- **YouTube Shorts.** Conto alla romana: hai speso 18 €, te ne chiedono 40 — Sei amici, 240 euro di conto e una margherita. Dividere alla romana conviene a chi? Storia inventata, conti veri.
- **Numeri e fonti.**

## QR-005. Mutuo da 200.000 €: quanto devi ancora dopo 10 anni

«Quanto resta», 23,7 secondi. Esce domenica 3 gennaio: TikTok 12:45 con l'hook B, Instagram 13:15 con l'hook C, YouTube 13:00 con l'hook A. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Mutuo da 200.000 euro. Guarda dopo dieci anni. | MUTUO DA 200.000 € / 10 ANNI DOPO | `NUMERO_SHOCK` |
| B | Hai un mutuo? All'inizio paghi soprattutto interessi. | HAI UN MUTUO? / STAI PAGANDO INTERESSI | `ACCUSA_DIRETTA` |
| C | Dopo dieci anni di mutuo, quanto devi ancora? | 10 ANNI DI MUTUO / QUANTO DEVI ANCORA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,8-6,0 | premessa | Trent'anni a tasso fisso. Rata: 917 euro. | 30 ANNI, TASSO FISSO 3,67% |
| 6,0-9,7 | calo | Primo anno: paghi 11.000 euro, ne togli 3.700. | PAGATI: 11.006 € |
| 9,7-12,3 | calo | Cinque anni: ne hai pagati 55.000. | PAGATI: 55.031 € |
| 12,3-14,0 | calo | Otto anni: 88.000. | PAGATI: 88.049 € |
| 14,0-16,5 | calo | Dieci anni: 110.000 euro pagati. | PAGATI: 110.061 € |
| 16,5-21,6 | finale | Devi ancora 156.000 euro. Quasi 66.000 erano interessi. | DEVI ANCORA 155.788 € / 65.849 € ERANO INTERESSI |
| 21,6-23,7 | domanda | Allora: affitto o mutuo? | AFFITTO O MUTUO? |

- **Loop.** Il debito torna a 200.000 con lo stesso suono dell'apertura: nuova firma, si ricomincia.
- **Commenti.** Affitto o mutuo? (`SCHIERAMENTO`). Primo commento: A 20 anni la rata sale a 1.177 €, ma in tutto paghi 47.591 € in meno. Cambia la tua risposta?
- **A chi si manda.** La coppia che sta guardando case: è la prima domanda da fare in banca.
- **TikTok.** Mutuo da 200.000 euro a 30 anni: quanto devi ancora dopo 10 anni di rate. Il conto completo. #mutuo #casa #affitto #tassi
- **Instagram Reels.** Dieci anni di rate, e il debito è ancora lì. Calcolo: 200.000 €, 30 anni, tasso fisso 3,67% (media ABI, ottobre 2026), senza spese accessorie. Non è un consiglio: è il piano di ammortamento letto ad alta voce. #mutuo #casa #affitto #finanzapersonale
- **YouTube Shorts.** Mutuo da 200.000 €: quanto devi ancora dopo 10 anni? — Il debito residuo di un mutuo trentennale a tasso fisso 3,67% dopo 1, 5, 8 e 10 anni di rate. Calcolo con ammortamento alla francese. Tasso medio: ABI, ottobre 2026.
- **Numeri e fonti.**
  - Tasso medio sui nuovi mutui per la casa: 3,67% (ottobre 2026) ([ABI (via Facile.it)](https://www.facile.it/mutui/news/mutui-media-tassi-dicembre-2026.html), 2026-10) **da ricontrollare**
  - Ammortamento alla francese, rata costante, senza spese accessorie ([Calcolo nel repository (common.rata, common.residuo)](../../pipelines/common.py), 2026-12)
- **Attenzione.** Non consigliare di comprare o affittare: la risposta resta a chi commenta.

## QR-002. 1.000 € che l'azienda spende per te

«Quanto resta», 21,8 secondi. Esce lunedì 4 gennaio: TikTok 12:45 con l'hook C, Instagram 13:15 con l'hook A, YouTube 13:00 con l'hook B. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 euro per il tuo lavoro. Guarda quanti ne arrivano. | 1.000 € PER IL TUO LAVORO / QUANTI NE ARRIVANO? | `NUMERO_SHOCK` |
| B | Il tuo stipendio vero non è quello che pensi. | IL TUO STIPENDIO VERO / NON È QUELLO CHE PENSI | `ACCUSA_DIRETTA` |
| C | Su 1.000 euro che costi, quanti ne prendi? | COSTI 1.000 € / QUANTI NE PRENDI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,9-5,2 | premessa | Questo è quello che l'azienda spende per te. | QUANTO COSTI ALL'AZIENDA |
| 5,2-8,3 | calo | Prima ancora della busta paga, via 241. |  |
| 8,3-11,4 | nota | Restano 759: è il famoso lordo. | 759 € = IL TUO LORDO |
| 11,4-14,0 | calo | Irpef e contributi tuoi: via 217. |  |
| 14,0-17,6 | finale | In tasca: 542. E non li hai ancora spesi. | IN TASCA: 542 € / E NON LI HAI ANCORA SPESI |
| 17,6-21,8 | domanda | I contributi sono pensione, le tasse servizi. Per te è giusto o è troppo? | PENSIONE E SERVIZI: / GIUSTO O TROPPO? |

- **Loop.** Il contatore torna a 1.000 mentre parte di nuovo l'hook: il netto diventa il lordo del giro dopo.
- **Commenti.** È giusto o è troppo? (`COSA_MANCA`). Primo commento: Nel conto manca una voce: l'IVA su quello che compri con quei 542. Secondo te quanto resta dopo?
- **A chi si manda.** Il collega che si lamenta della busta paga: gli dà il numero che non trova scritto da nessuna parte.
- **TikTok.** Stipendio lordo e netto: su 1.000 euro di costo per l'azienda, quanti arrivano a te. Dati OCSE. #stipendio #bustapaga #lavoro #tasse
- **Instagram Reels.** Quello che leggi come lordo è già il secondo passaggio. Dati OCSE 2026: lavoratore single, retribuzione media. I contributi diventano pensione, le tasse servizi: per te l'equilibrio è giusto? #stipendio #bustapaga #lavoro #cuneofiscale
- **YouTube Shorts.** 1.000 € per il tuo lavoro: quanti ne arrivano davvero a te? — Dal costo per l'azienda al netto in tasca, per un lavoratore single con retribuzione media. Fonte: OCSE, Taxing Wages 2026.
- **Numeri e fonti.**
  - Cuneo fiscale 2025 di un lavoratore single senza figli con retribuzione media: 45,8% del costo del lavoro ([OCSE, Taxing Wages 2026 (via Assolombarda)](https://www.assolombarda.it/centro-studi/nel-2025-in-italia-si-riduce-il-cuneo-fiscale-45-8-la-stima-dell2019ocse-dal-47-1-del-2024-1), 2025)
  - Tasse e contributi del lavoratore: 28,6% della retribuzione lorda media ([OCSE, Taxing Wages 2026, scheda Italia](https://www.oecd.org/content/dam/oecd/en/publications/reports/2026/04/taxing-wages-2026-country-notes_491a0e97/italy_cac3ab59/80db66e3-en.pdf), 2025) **da ricontrollare**
- **Attenzione.** Tema fiscale: tenere entrambe le letture (pensione e servizi), nessuno slogan politico.

## SM-002. 1.000 contribuenti: quanti dichiarano più di te

«Su 1.000», 25,0 secondi. Esce lunedì 4 gennaio: TikTok 19:15 con l'hook C, Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 italiani. Adesso alzo lo stipendio. | 1.000 ITALIANI / ALZO LO STIPENDIO | `NUMERO_SHOCK` |
| B | Pensi di guadagnare poco? Guarda dove sei. | PENSI DI GUADAGNARE POCO? / GUARDA DOVE SEI | `ACCUSA_DIRETTA` |
| C | Su 1.000 italiani, quanti guadagnano più di te? | SU 1.000 ITALIANI / QUANTI PIÙ DI TE? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,3-5,8 | premessa | Ogni puntino è un contribuente. Resta acceso chi dichiara di più. | RESTA ACCESO CHI DICHIARA DI PIÙ |
| 5,8-9,0 | passaggio | Più di 15.000 euro lordi l'anno: 640. |  |
| 9,0-11,3 | passaggio | Più di 26.000: 373. |  |
| 11,3-13,3 | passaggio | 35.000: 188. |  |
| 13,3-14,9 | passaggio | 50.000: 76. |  |
| 14,9-16,5 | passaggio | 100.000: 17. |  |
| 16,5-21,4 | finale | Con 35.000 euro lordi sei davanti a 812 persone su 1.000. | CON 35.000 € LORDI / SEI DAVANTI A 812 SU 1.000 |
| 21,4-25,0 | domanda | Redditi dichiarati, eh. Il tuo puntino a che cifra si è spento? | REDDITI DICHIARATI. / IL TUO A CHE CIFRA SI È SPENTO? |

- **Loop.** Si riaccendono tutti e il primo filtro riparte: chi non ha seguito il suo puntino riguarda.
- **Commenti.** Il tuo puntino a che cifra si è spento? (`AUTO_COLLOCAZIONE`). Primo commento: Sono i redditi dichiarati nel 2025. Secondo te quanti di quei puntini guadagnano più di quello che dichiarano?
- **A chi si manda.** Chi dice «io sono ceto medio»: di solito scopre di essere più in alto di quanto pensa.
- **TikTok.** Quanti italiani guadagnano più di te? Redditi dichiarati, dati del Ministero dell'economia. #stipendio #redditi #italia #statistica
- **Instagram Reels.** Resta acceso chi dichiara più della cifra sullo schermo. Dati: MEF, redditi 2024, 42,8 milioni di contribuenti. Lordi, dichiarati. A che punto ti sei perso? #stipendio #redditi #italia #statistica
- **YouTube Shorts.** Su 1.000 italiani, quanti guadagnano più di te? — La distribuzione dei redditi dichiarati in Italia, un puntino per contribuente. Fonte: MEF, anno d'imposta 2024, 42,8 milioni di contribuenti.
- **Numeri e fonti.**
  - 42.837.963 contribuenti; classi di reddito dell'anno d'imposta 2024 ([MEF, Dipartimento delle finanze](https://www1.finanze.gov.it/finanze/analisi_stat/public/index.php?tree=2025AAPFTOT0106), 2024)
  - Il 18,78% dichiara più di 35.000 € (188 su 1.000); circa il 7,6% più di 50.000 € (76 su 1.000) ([Itinerari previdenziali / CIDA, indagine sull'Irpef](https://www.cida.it/wp-content/uploads/2026/09/Slide-Prof.-Brambilla-Tredicesima-indagine-IRPEF.pdf), 2024) **da ricontrollare**

## CR-002. Il biglietto regalato vince 5 milioni

«Chi ha ragione?», 22,9 secondi. Esce martedì 5 gennaio: Instagram 20:00 con l'hook A, YouTube 17:30 con l'hook B. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Ti regalano un biglietto da 5 euro. Vinci 5 milioni. | REGALO DA 5 € / VINCI 5 MILIONI | `NUMERO_SHOCK` |
| B | Me l'hai regalato tu: la vincita è mia. | ME L'HAI REGALATO. / È TUTTO MIO | `ACCUSA_DIRETTA` |
| C | Biglietto regalato, 5 milioni vinti: dividi o no? | 5 MILIONI VINTI / DIVIDI O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,2-6,9 | la lite | Luca regala a Sara un biglietto della Lotteria Italia. Lei vince. | LUCA LO REGALA A SARA. / LEI VINCE |
| 6,9-9,8 | parla l'altro | Senza di me avevi zero. Un milione è il minimo. | SENZA DI ME AVEVI ZERO: 1 MILIONE |
| 9,8-12,9 | parla uno | Un regalo è un regalo. Se perdeva, te lo riportavo? | SE PERDEVA, TE LO RIPORTAVO? |
| 12,9-16,1 | colpo di scena | Però gliel'ha dato perché si era scordato il suo compleanno. | ERA UN RIPIEGO: / AVEVA SCORDATO IL COMPLEANNO |
| 16,1-21,0 | finale | Di norma incassa chi l'ha ricevuto. Luca ha speso 5 euro e chiede un milione. | DI NORMA INCASSA SARA / LUCA: SPESI 5 €, CHIESTO 1 MILIONE |
| 21,0-22,9 | domanda | Tu quanto gli daresti? | QUANTO GLI DARESTI? |

- **Loop.** Dal silenzio dopo la domanda si torna al regalo: «Ti regalano un biglietto...».
- **Commenti.** Tu quanto gli daresti? (`STIMA_PERSONALE`). Primo commento: L'anno scorso i biglietti vincenti sono stati 306 su 9.616.109. Se capita a te, quanto gli dai?
- **A chi si manda.** L'amico che ti regala sempre il biglietto a Natale: è una domanda vera la sera prima dell'estrazione.
- **Instagram Reels.** Domani sera c'è l'estrazione della Lotteria Italia. Lui l'ha comprato, lei l'ha trovato nel pacchetto. Di chi sono i soldi? Storia inventata, conti veri. #lotteriaitalia #epifania #amici #dilemma
- **YouTube Shorts.** Ti regalano il biglietto e vinci 5 milioni: dividi? — Il biglietto della Lotteria Italia era un regalo, la vincita è di 5 milioni. Di chi sono i soldi? Storia inventata, conti veri.
- **Numeri e fonti.**
  - Lotteria Italia 2026: primo premio 5 milioni, biglietto da 5 €, estrazione il 6 gennaio 2027 ([Lotteria Italia](https://www.lotteria-italia.it/), 2026-12)
  - Edizione 2025: 306 biglietti vincenti su 9.616.109 venduti ([Agenzia dogane e monopoli, comunicato del 6 gennaio 2026](https://www.adm.gov.it/portale/documents/20182/240822083/CS20260106-LOTTERIAITALIA-1.pdf/739b584b-51eb-3168-7ee5-3d308c35c6bd), 2026-01)
  - Il biglietto regalato è di norma una donazione di modico valore (art. 783 c.c.): la vincita va a chi lo ha ricevuto ([Diritto.it](https://www.diritto.it/gratta-e-vinci-regalato-errore-alea-sorte-vincita/), 2025) **da ricontrollare**
- **Attenzione.** Lotterie: TikTok le esclude dal Per te e le limita ai maggiorenni. Su TikTok va CR-002T.
- **Attenzione.** Nessun invito a giocare.

## CR-002T. Restituisci 1.000 € trovati: ti spetta qualcosa?

«Chi ha ragione?», 20,0 secondi. Esce martedì 5 gennaio: TikTok 19:15 con l'hook C. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Trovi 1.000 euro e li restituisci. Lui dice: grazie. | RESTITUISCI 1.000 € / E LUI: «GRAZIE» | `NUMERO_SHOCK` |
| B | Se restituisci un portafoglio, ti devono dei soldi. | HAI RESTITUITO UN PORTAFOGLIO? / TI DEVONO DEI SOLDI | `ACCUSA_DIRETTA` |
| C | Restituisci 1.000 euro: ti spetta una ricompensa? | 1.000 € RESTITUITI / TI SPETTA QUALCOSA? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,6-5,7 | la lite | Dentro ci sono 1.000 euro e un documento. Lo riporti. | 1.000 € E UN DOCUMENTO |
| 5,7-8,0 | parla uno | Ho perso mezza giornata. Un grazie e basta? | MEZZA GIORNATA PERSA PER UN GRAZIE? |
| 8,0-10,0 | parla l'altro | Era il tuo dovere, non un lavoro. | ERA IL TUO DOVERE |
| 10,0-13,4 | colpo di scena | Però l'hai tenuto in casa tre settimane prima di chiamare. | L'HAI TENUTO IN CASA / TRE SETTIMANE |
| 13,4-18,2 | finale | Il codice civile dice che, se lo chiedi, il premio ti spetta: su 1.000 euro, 50. | CODICE CIVILE, ART. 930 / SE LO CHIEDI: 50 € |
| 18,2-20,0 | domanda | Tu li chiederesti? | TU LI CHIEDERESTI? |

- **Loop.** Dal silenzio della domanda si torna al portafoglio per terra.
- **Commenti.** Tu li chiederesti? (`REGOLA_DI_CASA`). Primo commento: E se il portafoglio fosse stato di un pensionato?
- **A chi si manda.** L'amico troppo onesto e quello che no: ognuno dei due ha una risposta pronta.
- **TikTok.** Hai trovato un portafoglio con 1.000 euro: la ricompensa è obbligatoria? Lo dice il codice civile. #portafoglio #legge #dilemma #soldi
- **Numeri e fonti.**
  - Art. 930 codice civile: il premio al ritrovatore è un decimo fino a 5,16 € e un ventesimo sul di più, se lo chiede ([Filodiritto, codice civile](https://www.filodiritto.com/codici/codice-civile/capo-iii-dei-modi-di-acquisto-della-proprieta), 2026) **da ricontrollare**

## QR-003. Saldi: quanto resta di un −50%

«Quanto resta», 20,6 secondi. Esce martedì 5 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Meno 50 per cento. Guarda quanto sconto resta. | SCONTO 50% / QUANTO NE RESTA? | `NUMERO_SHOCK` |
| B | Da oggi quel meno 50 prova a fregarti. | QUEL −50% / PROVA A FREGARTI | `ACCUSA_DIRETTA` |
| C | Questo meno 50 è vero o è falso? | SCONTO 50% / VERO O FALSO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,5-5,6 | premessa | Esempio: giacca da 120 euro, in saldo a 60. | ESEMPIO: GIACCA DA 120 € A 60 € |
| 5,6-9,3 | calo | Per legge conta il prezzo più basso dei 30 giorni prima: 79. |  |
| 9,3-11,2 | calo | Aggiungi 6 euro di spedizione. |  |
| 11,2-13,4 | calo | E al Black Friday stava a 69. |  |
| 13,4-15,0 | calo | Se poi non ti serviva... |  |
| 15,0-18,0 | finale | Lo sconto è zero. E hai speso 66 euro. | SCONTO VERO: ZERO / SPESI: 66 € |
| 18,0-20,6 | domanda | Cosa hai comprato in saldo e mai usato? | COSA HAI COMPRATO IN SALDO E MAI USATO? |

- **Loop.** Lo sconto torna a 50% e il cartello si riaccende sulla prima frase.
- **Commenti.** Cosa hai comprato in saldo e mai usato? (`CONFESSIONE`). Primo commento: Il cartello deve riportare il prezzo più basso dei 30 giorni prima. Oggi in negozio l'hai visto scritto?
- **A chi si manda.** Chi sta per uscire a fare i saldi: è un controllo da fare in negozio, vale il giorno stesso.
- **TikTok.** Saldi 2027: come capire se uno sconto del 50% è vero. La regola dei 30 giorni con un esempio. #saldi #saldi2027 #sconti #shopping
- **Instagram Reels.** Oggi partono i saldi quasi ovunque. Per legge il prezzo barrato è il più basso dei 30 giorni prima (art. 17-bis Codice del consumo). Il resto lo fa il calcolo. Prezzi di esempio, regola vera. #saldi #saldi2027 #shopping #risparmio
- **YouTube Shorts.** Saldi 2027: quel −50% è vero? Il conto completo — Come leggere uno sconto del 50% con la regola del prezzo più basso nei 30 giorni precedenti (art. 17-bis Codice del consumo). I prezzi sono un esempio.
- **Numeri e fonti.**
  - Negli annunci di sconto il prezzo precedente è il più basso applicato nei 30 giorni prima; vale anche per i saldi ([Art. 17-bis Codice del consumo (FAQ del Ministero delle imprese)](https://www.mimit.gov.it/it/assistenza/domande-frequenti/annunci-di-riduzione-di-prezzo-domande-frequenti-faq), 2023-07)
  - I saldi invernali 2027 partono il 5 gennaio quasi ovunque (Valle d'Aosta il 2) ([Sky TG24](https://tg24.sky.it/economia/2026/12/27/saldi-2027-calendario-date), 2026-12)
- **Attenzione.** Prezzi inventati e dichiarati come esempio: non nominare negozi.

## QR-004. 1.500 € al mese a Milano, da solo

«Quanto resta», 22,1 secondi. Esce mercoledì 6 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-QR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.500 euro al mese a Milano. Guarda quanto resta. | 1.500 € A MILANO / QUANTO RESTA? | `NUMERO_SHOCK` |
| B | Con 1.500 euro a Milano non sei tu il problema. | 1.500 € A MILANO / NON SEI TU IL PROBLEMA | `ACCUSA_DIRETTA` |
| C | Vivere a Milano con 1.500 euro: si può? | MILANO CON 1.500 € / SI PUÒ? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 3,2-5,8 | premessa | Stipendio netto: 1.500. Vivi da solo. | STIPENDIO NETTO, VIVI DA SOLO |
| 5,8-9,0 | calo | Affitto. Di una stanza, non di una casa: 704. |  |
| 9,0-10,6 | calo | Metro e tram: 39. |  |
| 10,6-13,2 | calo | Spesa al supermercato: 344. |  |
| 13,2-15,4 | calo | Qualche cena fuori: 175. |  |
| 15,4-20,3 | finale | Restano 238 euro. E mancano bollette, telefono, vestiti e dentista. | RESTANO 238 € / MANCANO BOLLETTE, TELEFONO, VESTITI, DENTISTA |
| 20,3-22,1 | domanda | Tu cosa taglieresti? | TU COSA TAGLIERESTI? |

- **Loop.** Arriva il nuovo stipendio: il contatore risale a 1.500 e ricomincia il mese.
- **Commenti.** Tu cosa taglieresti? (`COSA_MANCA`). Primo commento: Nella tua città quanto costa una stanza? La prossima puntata la facciamo lì.
- **A chi si manda.** Chi si è trasferito o sta per farlo: gli dà ragione con i numeri davanti a chi dice «basta risparmiare».
- **TikTok.** Vivere a Milano con 1.500 euro al mese: affitto, spesa, mezzi. Quanto resta davvero. #milano #affitto #costodellavita #stipendio
- **Instagram Reels.** Una stanza, non una casa. E il mese è appena iniziato. Dati: Immobiliare.it Insights (agosto 2026), Istat 2025, tariffa ATM. La spesa alimentare è la media italiana: a Milano è probabilmente più alta. #milano #affitto #costodellavita #fuorisede
- **YouTube Shorts.** Vivere a Milano con 1.500 € al mese: quanto resta? — Stanza singola, trasporti, spesa e qualche cena: il conto di un mese a Milano con 1.500 euro netti. Fonti: Immobiliare.it Insights, Istat, ATM.
- **Numeri e fonti.**
  - Stanza singola a Milano: 704 € al mese in media ([Immobiliare.it Insights (via Wikimilano)](https://www.wikimilano.it/desk/articolo/affitti-in-calo-a-milano-ma-resta-la-citta-piu-cara-ditalia-stanza-singola-a-704-euro-al-mese/), 2026-08)
  - Abbonamento mensile ATM urbano: 39 € ([MilanoFree](https://www.milanofree.it/milano/trasporti/abbonamenti-atm-milano.html), 2026) **da ricontrollare**
  - Persona sola 18-34 anni: 344 € al mese di spesa alimentare e 175 € di ristorazione e alloggio ([Istat, Spese per consumi 2025](https://www.istat.it/wp-content/uploads/2026/10/REPORT_Spese-per-consumi-2025.docx.pdf), 2025)

## SM-003. 1.000 imprese nate nel 2017: quante sono vive

«Su 1.000», 21,0 secondi. Esce mercoledì 6 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 imprese aprono lo stesso anno. Guarda. | 1.000 IMPRESE / NATE LO STESSO ANNO | `NUMERO_SHOCK` |
| B | Vuoi metterti in proprio? Ti hanno detto una bugia. | VUOI METTERTI IN PROPRIO? / TI HANNO DETTO UNA BUGIA | `ACCUSA_DIRETTA` |
| C | Su 1.000 nuove imprese, quante arrivano a 5 anni? | 1.000 NUOVE IMPRESE / QUANTE DURANO 5 ANNI? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,3-4,5 | premessa | Dicono tutti: nove su dieci chiudono. | «9 SU 10 CHIUDONO» |
| 4,5-7,6 | passaggio | Dopo un anno ne restano 812. |  |
| 7,6-9,3 | nota | Ecco, dici: adesso crollano. | ADESSO CROLLANO? |
| 9,3-11,5 | nota | E in mezzo c'è stata una pandemia. | CON UNA PANDEMIA IN MEZZO |
| 11,5-14,6 | passaggio | Cinque anni dopo: 472. |  |
| 14,6-18,0 | finale | Quasi una su due è ancora aperta. Non una su dieci. | QUASI 1 SU 2 È APERTA / NON 1 SU 10 |
| 18,0-21,0 | domanda | Oggi in Italia tu l'apriresti un'attività? | TU L'APRIRESTI UN'ATTIVITÀ? |

- **Loop.** Riaprono tutte: nuovo anno, altre mille serrande.
- **Commenti.** Oggi in Italia tu l'apriresti un'attività? (`SCHIERAMENTO`). Primo commento: 528 hanno chiuso in 5 anni. Se tu hai aperto o chiuso: qual è stato il costo che non avevi previsto?
- **A chi si manda.** Chi ha un'idea e aspetta il momento giusto: smonta la scusa più usata con un dato Istat.
- **TikTok.** Aprire un'attività in Italia: quante imprese sono vive dopo 5 anni. Dati Istat. #impresa #partitaiva #lavoro #statistica
- **Instagram Reels.** «Nove su dieci chiudono» è la frase più ripetuta a chi vuole mettersi in proprio. Dati Istat: imprese nate nel 2017, seguite per 5 anni, Covid compreso. #impresa #partitaiva #startup #statistica
- **YouTube Shorts.** Su 1.000 nuove imprese, quante sono vive dopo 5 anni? — Le imprese italiane nate nel 2017 seguite per cinque anni, un puntino per impresa. Fonte: Istat.
- **Numeri e fonti.**
  - Imprese nate nel 2017: 81,2% ancora attive a fine 2018 ([Istat, Annuario statistico, capitolo 14](https://www.istat.it/wp-content/uploads/2020/12/C14.pdf), 2018)
  - Imprese nate nel 2017: 47,2% ancora attive dopo 5 anni ([Istat, Noi Italia in breve 2025](https://noi-italia.istat.it/documenti/Noi-Italia-in-breve-2025.pdf), 2022)

## CR-004. Il collega prende 300 € in più

«Chi ha ragione?», 20,2 secondi. Esce giovedì 7 gennaio: TikTok 12:45 con l'hook A, Instagram 13:15 con l'hook B, YouTube 13:00 con l'hook C. Test T-CR-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | Stesso lavoro. Il tuo collega prende 300 euro in più. | STESSO LAVORO / LUI: +300 € AL MESE | `NUMERO_SHOCK` |
| B | Il tuo collega guadagna più di te e non te lo dice. | IL TUO COLLEGA / GUADAGNA PIÙ DI TE | `ACCUSA_DIRETTA` |
| C | Scopri che prendi 300 euro in meno: parli o no? | 300 € IN MENO DI LUI / PARLI O NO? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,9-6,4 | la lite | Per 13 mensilità sono 3.900 euro l'anno. | 300 € × 13 = 3.900 € L'ANNO |
| 6,4-8,7 | parla uno | Faccio le stesse cose. Voglio la stessa cifra. | VOGLIO LA STESSA CIFRA |
| 8,7-10,3 | parla l'altro | Lui l'ha chiesto. Tu no. | LUI L'HA CHIESTO. TU NO |
| 10,3-13,1 | colpo di scena | E il collega te l'aveva detto in confidenza. | TE L'AVEVA DETTO / IN CONFIDENZA |
| 13,1-18,3 | finale | Non serve fare il suo nome: puoi chiedere per iscritto la paga media del tuo ruolo. Hanno due mesi. | NON SERVE FARE IL SUO NOME / CHIEDI PER ISCRITTO LA PAGA MEDIA / RISPOSTA ENTRO 2 MESI |
| 18,3-20,2 | domanda | Tu parli o stai zitto? | PARLI O STAI ZITTO? |

- **Loop.** La porta dell'ufficio si chiude e riparte: «Stesso lavoro...».
- **Commenti.** Tu parli o stai zitto? (`SCHIERAMENTO`). Primo commento: La media che ti danno è divisa per sesso e riguarda chi fa lo stesso lavoro. Nella tua azienda lo sapevate?
- **A chi si manda.** Il collega con cui parli di stipendi a bassa voce: gli dà un diritto nuovo da usare lunedì.
- **TikTok.** Stipendi: il collega prende più di te? Cosa puoi chiedere per iscritto con la legge del 2026. #stipendio #lavoro #colleghi #dirittideilavoratori
- **Instagram Reels.** Stesso lavoro, 300 euro di differenza. Dal 7 giugno 2026 si può chiedere per iscritto la paga media di chi fa lo stesso lavoro, divisa per sesso (D.Lgs. 96/2026). Senza fare nomi. Storia inventata, conti veri. #stipendio #lavoro #trasparenzasalariale #colleghi
- **YouTube Shorts.** Il collega prende 300 € in più: cosa puoi chiedere per legge — Stesso lavoro, paga diversa: cosa prevede il D.Lgs. 96/2026 sulla trasparenza degli stipendi. Storia inventata, conti veri.
- **Numeri e fonti.**
  - Dal 7 giugno 2026 chi lavora può chiedere per iscritto i livelli retributivi medi, divisi per sesso, di chi fa lo stesso lavoro o uno di pari valore; risposta entro due mesi ([D.Lgs. 96/2026, art. 7 (guida Direttiva trasparenza)](https://www.direttivatrasparenza.it/blog/dlgs-96-2026-testo-guida-articoli), 2026-06) **da ricontrollare**

## SM-005. 1.000 € di benzina: quanti sono tasse

«Su 1.000», 20,8 secondi. Esce giovedì 7 gennaio: TikTok 19:15 con l'hook B, Instagram 20:00 con l'hook C, YouTube 17:30 con l'hook A. Test T-SM-1.

| Hook | Voce | A schermo | Schema |
|---|---|---|---|
| A | 1.000 euro di benzina. Adesso spengo le tasse. | 1.000 € DI BENZINA / SPENGO LE TASSE | `NUMERO_SHOCK` |
| B | Il pieno non lo paghi al benzinaio. | IL PIENO / NON LO PAGHI AL BENZINAIO | `ACCUSA_DIRETTA` |
| C | Su 1.000 euro di benzina, quanti sono tasse? | 1.000 € DI BENZINA / QUANTI SONO TASSE? | `SFIDA_CHIUSA` |

| Secondi | Parte | Voce | A schermo |
|---|---|---|---|
| 2,5-5,1 | premessa | Ogni puntino è un euro che lasci alla pompa. | OGNI PUNTINO È 1 € |
| 5,1-7,8 | passaggio | Via le accise: 360 euro spenti. |  |
| 7,8-10,1 | passaggio | Via l'Iva: altri 180. |  |
| 10,1-13,3 | nota | 79 sono Iva sulle accise: tassa sulla tassa. | 79 €: TASSA SULLA TASSA |
| 13,3-18,2 | finale | Restano 460: petrolio, raffineria, trasporto e benzinaio. Tutti insieme. | 460 € DI BENZINA / 540 € DI TASSE |
| 18,2-20,8 | domanda | Via le accise: e quei soldi chi ce li mette? | VIA LE ACCISE? / E CHI PAGA AL POSTO LORO? |

- **Loop.** Nuovo pieno: i 1.000 euro si riaccendono.
- **Commenti.** Via le accise: e quei soldi chi ce li mette? (`SCHIERAMENTO`). Primo commento: Se decidessi tu: accise più basse e meno servizi, o così come sono?
- **A chi si manda.** Chi si lamenta a ogni pieno: gli dà la cifra esatta da citare alla prossima lite.
- **TikTok.** Prezzo della benzina: su 1.000 euro di pieni, quanti sono accise e Iva. Dati del Ministero. #benzina #accise #carburanti #tasse
- **Instagram Reels.** Ogni puntino è un euro lasciato alla pompa. Dati: MASE, prezzi medi della settimana 13-19 dicembre 2026. La domanda scomoda non è quanto pesano. È chi le sostituisce. #benzina #accise #auto #tasse
- **YouTube Shorts.** 1.000 € di benzina: quanti sono tasse? — Accise, Iva e prezzo industriale della benzina, un puntino per euro. Fonte: MASE, prezzi settimanali dei carburanti, 13-19 dicembre 2026.
- **Numeri e fonti.**
  - Benzina, settimana 13-19 dicembre 2026: 1.867,71 € per 1.000 litri, di cui 672,90 accisa e 336,80 Iva ([Ministero dell'ambiente e della sicurezza energetica](https://sisen.mase.gov.it/dgsaie/prezzi-settimanali-carburanti), 2026-12-19) **da ricontrollare**
- **Attenzione.** Le accise finanziano spesa pubblica: la domanda deve restare aperta.
