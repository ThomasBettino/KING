# Brief dei prossimi script

Lo riscrive l'Architetto a ogni ciclo. Ogni script va in `growth/scripts/ID.json`, sul modello di uno dello stesso format; poi `python3 -m pipelines.validate ID`. Ogni cifra ha una fonte aperta e controllata, oppure un calcolo in `data.checks`.

## Prima di scrivere

**Da ripetere**

- Giudicare un format su tre test, mai su un video: su TikTok l'1% dei video raccoglie il 67% delle views, quindi un flop singolo non dice niente e un colpo fortunato nemmeno. *(1.500 video pubblici, ricalcolati da noi)*
- Costruire ogni video attorno a una persona a cui mandarlo: le condivisioni pesano il 40% del kill switch e la metà dei video pubblici su TikTok non arriva allo 0,2% delle views.
- Scrivere la cifra già sul primo fotogramma, alta almeno 55 pixel: chi guarda senza audio capisce il tema prima della voce. *(controllato a ogni render)*
- Mettere una parola fra due cifre vicine: a orecchio «1.000 euro, 50» diventa «uno virgola cinquanta». *(riconoscitore vocale su 148 frasi)*
- Dire i numeri grandi in una frase tutta loro: «2.100» in mezzo a una battuta è stato capito «210».
- Chiudere con una domanda che si risponde in cinque secondi: una cifra, un oggetto, una regola di casa.
- Usare al massimo 5 hashtag: sopra gli 8 le views mediane dei video pubblici scendono.

**Da non rifare**

- Gioco d'azzardo, lotterie e scommesse: hook fortissimi, ma TikTok li toglie dal Per te. Nicchia esclusa, biglietti della lotteria solo su Instagram e YouTube.
- Chiedere «tagga un amico» o «commenta sì»: Meta lo declassa e il validatore lo blocca.
- Mettere cifre o titoli sotto i comandi delle app: nella prima versione grafica quattro elementi finivano coperti. Ora `tools/safezone.py` ferma il render.
- Allungare un video per riempire: nei dati pubblici la durata sposta poco le views, un secondo morto dopo il payoff costa completamento.
- Svelare nell'hook o in didascalia il numero finale: toglie il motivo per restare.
- Pubblicare lo stesso file su tre piattaforme: ognuna riceve un hook diverso e una didascalia scritta per lei.

## Ossature

**SM, Su 1.000** (18-34 s): hook 1,8-3,4 s, setup 2,0-3,8 s, stage 1,6-3,5 s (da 2 a 5), note 1,6-3,3 s (da 0 a 2), payoff 3,2-5,0 s, cta 2,4-3,8 s. Mille puntini che si spengono: chi guarda ne sceglie uno e resta per sapere se si salva.

**QR, Quanto resta** (18-36 s): hook 2,0-3,4 s, setup 2,0-3,4 s, drop 1,6-3,8 s (da 2 a 6), note 1,6-3,4 s (da 0 a 1), payoff 2,8-5,2 s, cta 1,8-4,2 s. Una cifra che scende: si resta per vedere il saldo.

**CR, Chi ha ragione?** (18-38 s): hook 2,0-3,4 s, conflict 2,8-3,8 s, side_a 1,6-3,3 s, side_b 1,6-3,3 s, numbers 3,6-4,5 s (da 0 a 1), twist 2,6-4,1 s, payoff 4,6-5,4 s, cta 1,8-2,6 s. Due persone, una cifra, un torto. Si resta per il fatto nuovo che ribalta la lite.

## SM-023: 1.000 pensionati sotto i 1.000 €

Esce venerdì 8 gennaio, slot 1.
**Perché adesso:** Prima pensione dell'anno, rivalutazione provvisoria del 3,2%. Ne parlano nonni, figli e nipoti nella stessa casa.

**Angolo:** Si spengono sopra soglia, resta la fetta più discussa.

**Dati da trovare:** INPS, osservatorio pensioni, distribuzione per classe di importo

**Hook A, SMENTITA:** Tutti dicono [frase fatta]. È falso. Primo fotogramma: la frase fatta tra virgolette, poi barrata entro 1 secondo.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Spunto per l'hook:** «1.000 pensioni. Quante sotto i 1.000 euro?»

**Domanda finale:** «Tu ci conti sulla pensione?» **Da mandare a:** chi dice «tanto non la vedremo»

**Prova della settimana, T-SM-2:** Via il beat «scegli un puntino» dall'inizio: arriva dopo il primo spegnimento.

## QR-006: La tredicesima al 7 gennaio

Esce venerdì 8 gennaio, slot 2.
**Perché adesso:** Finite le feste, si guarda il conto. È il giorno in cui la tredicesima è già finita.

**Angolo:** Contatore da 1.400 €: regali, viaggio, cenone, bollo. Il payoff è il giorno esatto in cui torna a zero.

**Dati da trovare:** Tredicesima media netta e spesa media per le feste (Confcommercio, dicembre 2026)

**Hook A, CONTO_IN_CORSO:** Si parte con il contatore già in movimento, nessuna premessa. Primo fotogramma: contatore a metà corsa.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Spunto per l'hook:** «1.400 euro di tredicesima. È il 7 gennaio.»

**Domanda finale:** «A te che giorno è finita?» **Da mandare a:** chi ha detto «quest'anno la metto da parte»

**Prova della settimana, T-QR-2:** Cali da 2,0 s al massimo, una sola frase per calo.

## CR-014: L'idraulico: 500 con fattura, 400 senza

Esce sabato 9 gennaio, slot 1.
**Perché adesso:** Entra in vigore la legge di bilancio 2027. Prima busta paga con le regole nuove: tutti cercano quanto cambia in tasca.

**Angolo:** Lui sceglie 400. Colpo di scena: con la detrazione pagava meno.

**Dati da trovare:** Detrazione ristrutturazioni 2027: aliquota e limiti

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A]» / «[battuta di B]», senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «500 con la fattura, 400 senza.»

**Domanda finale:** «Tu cosa scegli?» **Da mandare a:** chi sta rifacendo il bagno

**Prova della settimana, T-CR-2:** Colpo di scena al secondo 8-10, una battuta in meno prima.

## SM-018: 1.000 ore di lavoro: per chi

Esce sabato 9 gennaio, slot 2.
**Perché adesso:** Entra in vigore la legge di bilancio 2027. Prima busta paga con le regole nuove: tutti cercano quanto cambia in tasca.

**Angolo:** 458 ore vanno in tasse e contributi. Il payoff è la data in cui inizi a lavorare per te.

**Dati da trovare:** OCSE, cuneo fiscale 45,8% (già in QR-002), da ricontrollare

**Hook A, SMENTITA:** Tutti dicono [frase fatta]. È falso. Primo fotogramma: la frase fatta tra virgolette, poi barrata entro 1 secondo.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «1.000 ore di lavoro. Queste non sono tue.»

**Domanda finale:** «Che giorno è il tuo?» **Da mandare a:** chi conta i giorni alle ferie

**Prova della settimana, T-SM-2:** Via il beat «scegli un puntino» dall'inizio: arriva dopo il primo spegnimento.

## QR-014: Il divano a «tasso zero»

Esce domenica 10 gennaio, slot 1.
**Perché adesso:** Saldi invernali in quasi tutte le regioni. Il cartellino barrato è davanti agli occhi di tutti.

**Angolo:** Istruttoria, bollo, spese d'incasso: il contatore sale invece di scendere.

**Dati da trovare:** Un'offerta reale con TAEG pubblicato e tassi soglia Banca d'Italia

**Hook A, CONTO_IN_CORSO:** Si parte con il contatore già in movimento, nessuna premessa. Primo fotogramma: contatore a metà corsa.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «Tasso zero. Allora perché paghi di più?»

**Domanda finale:** «Leggi mai il TAEG prima di firmare?» **Da mandare a:** chi sta per firmare un finanziamento

**Prova della settimana, T-QR-2:** Cali da 2,0 s al massimo, una sola frase per calo.

## CR-005: Il figlio di 28 anni in casa

Esce domenica 10 gennaio, slot 2.
**Angolo:** Guadagna 1.600 € e non versa niente. La madre chiede 300 €. Colpo di scena: lei li mette da parte per lui.

**Dati da trovare:** Età media di uscita di casa: Italia 30,1, Ue 26,2 (Eurostat)

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A]» / «[battuta di B]», senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Guadagna 1.600 euro. Vive ancora dai suoi.»

**Domanda finale:** «Doveva dirglielo?» **Da mandare a:** chi ha 28 anni e vive coi suoi

**Prova della settimana, T-CR-2:** Colpo di scena al secondo 8-10, una battuta in meno prima.

## SM-007: 1.000 coppie sposate

Esce lunedì 11 gennaio, slot 1.
**Angolo:** Anno dopo anno se ne spengono alcune. Il payoff è l'anno in cui succede di più.

**Dati da trovare:** Istat, separazioni e divorzi per durata del matrimonio

**Hook A, SMENTITA:** Tutti dicono [frase fatta]. È falso. Primo fotogramma: la frase fatta tra virgolette, poi barrata entro 1 secondo.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Spunto per l'hook:** «Queste 1.000 coppie si sposano oggi.»

**Domanda finale:** «Qual è l'anno più difficile?» **Da mandare a:** gli sposi dell'estate scorsa

**Prova della settimana, T-SM-2:** Via il beat «scegli un puntino» dall'inizio: arriva dopo il primo spegnimento.

## QR-011: Un'ora di straordinario

Esce lunedì 11 gennaio, slot 2.
**Perché adesso:** Entra in vigore la legge di bilancio 2027. Prima busta paga con le regole nuove: tutti cercano quanto cambia in tasca.

**Angolo:** Da quanto costa all'azienda a quanto arriva netto, un prelievo alla volta.

**Dati da trovare:** Cuneo marginale per un single in Italia: aprire la tabella OCSE Taxing Wages 2026 prima di scrivere

**Hook A, CONTO_IN_CORSO:** Si parte con il contatore già in movimento, nessuna premessa. Primo fotogramma: contatore a metà corsa.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Spunto per l'hook:** «Resti un'ora in più. Guarda quanto ne arriva.»

**Domanda finale:** «A quanto diresti di sì?» **Da mandare a:** il collega che non dice mai di no

**Prova della settimana, T-QR-2:** Cali da 2,0 s al massimo, una sola frase per calo.

## CR-006: La busta del matrimonio

Esce martedì 12 gennaio, slot 1.
**Angolo:** Lui mette 100 €, il posto ne costa 238. Colpo di scena: gli sposi hanno scelto il posto più caro.

**Dati da trovare:** Costo per invitato (Matrimonio.com)

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A]» / «[battuta di B]», senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «Busta da 100 euro. Il tuo piatto ne costa 238.»

**Domanda finale:** «Quanto si mette nella busta?» **Da mandare a:** chi ha tre matrimoni quest'estate

**Prova della settimana, T-CR-2:** Colpo di scena al secondo 8-10, una battuta in meno prima.

## SM-008: 1.000 matricole

Esce martedì 12 gennaio, slot 2.
**Angolo:** Quante si laureano, quante in corso, quante lasciano al primo anno.

**Dati da trovare:** ANVUR o AlmaLaurea: laureati in corso e abbandoni al primo anno

**Hook A, SMENTITA:** Tutti dicono [frase fatta]. È falso. Primo fotogramma: la frase fatta tra virgolette, poi barrata entro 1 secondo.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Primo giorno di università. Sono in 1.000.»

**Domanda finale:** «Tu eri fra quelli in corso?» **Da mandare a:** chi ha l'esame a gennaio

**Prova della settimana, T-SM-2:** Via il beat «scegli un puntino» dall'inizio: arriva dopo il primo spegnimento.

## QR-010: 2.000 € fatturati in partita IVA

Esce mercoledì 13 gennaio, slot 1.
**Perché adesso:** Entra in vigore la legge di bilancio 2027. Prima busta paga con le regole nuove: tutti cercano quanto cambia in tasca.

**Angolo:** Forfettario al 15%: coefficiente, contributi, imposta. Il payoff è quante ore di lavoro restano pagate.

**Dati da trovare:** Aliquota gestione separata 2027, coefficiente di redditività 78%, imposta sostitutiva 15%

**Hook A, CONTO_IN_CORSO:** Si parte con il contatore già in movimento, nessuna premessa. Primo fotogramma: contatore a metà corsa.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «Hai fatturato 2.000 euro. Fermo, non sono tuoi.»

**Domanda finale:** «Dipendente a 1.400 o partita IVA a 2.000?» **Da mandare a:** chi sta per aprire la partita IVA

**Prova della settimana, T-QR-2:** Cali da 2,0 s al massimo, una sola frase per calo.

## CR-007: 500 € prestati a un amico

Esce mercoledì 13 gennaio, slot 2.
**Angolo:** Tre mesi di silenzio, poi posta le foto da Ibiza. Colpo di scena: il viaggio era pagato dalla ragazza.

**Dati da trovare:** Nessuno: storia inventata

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A]» / «[battuta di B]», senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Ti deve 500 euro. È a Ibiza.»

**Domanda finale:** «Glieli chiedi o lasci perdere?» **Da mandare a:** chi ti deve ancora qualcosa

**Prova della settimana, T-CR-2:** Colpo di scena al secondo 8-10, una battuta in meno prima.

## SM-009: 1.000 curriculum per un posto

Esce giovedì 14 gennaio, slot 1.
**Angolo:** Filtro automatico, prima lettura, colloquio: quanti restano a ogni passaggio.

**Dati da trovare:** Un dato con campione dichiarato sui passaggi di selezione in Italia

**Hook A, SMENTITA:** Tutti dicono [frase fatta]. È falso. Primo fotogramma: la frase fatta tra virgolette, poi barrata entro 1 secondo.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Spunto per l'hook:** «1.000 curriculum. Un posto solo.»

**Domanda finale:** «Quanti ne hai mandati prima del sì?» **Da mandare a:** chi cerca lavoro da mesi

**Prova della settimana, T-SM-3:** Solo argomenti in cui chi guarda può contarsi.

## QR-012: 100 € di spesa del 2021, oggi

Esce giovedì 14 gennaio, slot 2.
**Perché adesso:** Istat pubblica l'inflazione di dicembre. Il numero ufficiale del 2026 aggiorna affitti e TFR.

**Angolo:** Il carrello resta uguale, il contatore dice quanti prodotti restano fuori.

**Dati da trovare:** Indici Istat per olio, pasta, caffè, latte: gennaio 2021 e ultimo mese

**Hook A, CONTO_IN_CORSO:** Si parte con il contatore già in movimento, nessuna premessa. Primo fotogramma: contatore a metà corsa.

**Hook B, COMMENTO_IN_FACCIA:** Un commento reale, letto a voce, senza nome dell'autore. Primo fotogramma: il commento tra virgolette, massimo 60 caratteri.

**Hook C, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Spunto per l'hook:** «Stessi 100 euro, stesso carrello. Guarda cosa resta fuori.»

**Domanda finale:** «Che cosa hai smesso di comprare?» **Da mandare a:** chi fa la spesa per tutta la casa

**Prova della settimana, T-QR-3:** Prima il calo maggiore, poi gli altri in ordine.
