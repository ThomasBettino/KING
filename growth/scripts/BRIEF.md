# Brief dei prossimi script

Lo riscrive l'Architetto a ogni ciclo. Ogni script va in `growth/scripts/ID.json`, sul modello di uno dello stesso format; poi `python3 -m pipelines.validate ID`. Ogni cifra ha una fonte aperta e controllata, oppure un calcolo in `data.checks`.

## Prima di scrivere

**Da ripetere**

- Giudicare un format su tre test, mai su un video: su TikTok l'1% dei video raccoglie il 67% delle views, quindi un flop singolo non dice niente e un colpo fortunato nemmeno. *(1.500 video pubblici, ricalcolati da noi)*
- Costruire ogni video attorno a una persona a cui mandarlo: le condivisioni pesano il 40% del kill switch e la metà dei video pubblici su TikTok non arriva allo 0,2% delle views.
- Scrivere la cifra già sul primo fotogramma, alta almeno 55 pixel: chi guarda senza audio capisce il tema prima della voce. *(controllato a ogni render)*
- Dire subito perché la cifra cambia: «poi i prezzi salgono», e solo dopo «ne hai persi 311». Ogni apertura deve portare allo stesso punto di partenza, perché il corpo è lo stesso. *(controllato dal validatore, campo `clear`)*
- Mettere una parola fra due cifre vicine: a orecchio «1.000 euro, 50» diventa «uno virgola cinquanta». *(riconoscitore vocale su 282 frasi)*
- Dare aria alla cifra, a fine frase o dopo una virgola: «Altre 109» è diventato «19». Prima di dare la colpa alla voce, rallentare l'audio: il riconoscitore scrive «210» anche quando si sente bene «duemilacento».
- Rileggere a orecchio le parole ripetute: in «paghi 40 o paghi il tuo?» la voce inciampava, «paghi 40 o solo il tuo?» esce pulita. *(riconoscitore vocale su tutte le frasi già lette)*
- Parlare spediti, mai di corsa: ogni frase fra 6 e 6,8 sillabe al secondo, con un respiro fra l'una e l'altra. A 7,4 di media, con punte di 9,7 e le pause tagliate, il primo video con la voce nuova non si riusciva a seguire. Se una frase è lunga si accorcia il testo, non si accelera la voce. *(il montaggio non fa passare niente di più veloce)*
- Raccontare il caso come a un amico, prima dei numeri: chi, che cosa succede, quanto c'è in ballo. Nei dilemmi si finisce sempre con «Chi ha ragione, Giulia o Marco?», e accanto a ogni nome si legge che cosa vuole. *(controllato dal validatore, campi `stake` e `wants`)*
- Chiudere con una domanda che basta da sola: di che cosa, rispetto a quando, per colpa di che cosa, oppure due posizioni fra cui scegliere. «Cosa paghi di più oggi?» non l'ha capita nemmeno chi aveva appena visto il video; «che cosa paghi il doppio rispetto al 2021, per colpa dell'inflazione?» sì. Poi si dice dove rispondere, con un commento d'esempio a schermo. *(controllato dal validatore, `cta`)*
- Calcolare le durate sulla voce vera, mai a occhio: con la prima stima i video duravano 3 secondi in più e un'apertura su quattro superava il limite. *(105 frasi lette dalle voci di adesso: l'errore medio è di due decimi di secondo a frase, perché recitano)*
- Usare al massimo 5 hashtag: sopra gli 8 le views mediane dei video pubblici scendono.

**Da non rifare**

- Gioco d'azzardo, lotterie e scommesse: hook fortissimi, ma TikTok li toglie dal Per te. Nicchia esclusa, biglietti della lotteria solo su Instagram e YouTube.
- Chiedere «tagga un amico» o «commenta sì»: Meta lo declassa e il validatore lo blocca.
- Mettere cifre o titoli sotto i comandi delle app: nella prima versione grafica quattro elementi finivano coperti. Ora `tools/safezone.py` ferma il render.
- Allungare un video per riempire: nei dati pubblici la durata sposta poco le views, un secondo morto dopo il payoff costa completamento.
- Dare per scontato quello che sa solo chi ha scritto lo script: nel primo video di prova 10.000 euro diventavano 8.065 senza che nessuno dicesse «prezzi», e la prima persona che l'ha visto non ha capito né il senso né che cosa fare. Lo stesso difetto era in 16 script su 29.
- Dare compiti a chi guarda: la scheda «Fai così» e le frasi «calcola» e «fai la somma» sono state provate e tolte lo stesso giorno. I conti li fa il video, chi guarda dice da che parte sta. *(bloccato dal validatore)*
- Usare a voce una sigla che a orecchio si perde: «TAEG» è stato capito «tag». La sigla va a schermo, a voce si dice «il tasso vero».
- Svelare nell'hook o in didascalia il numero finale: toglie il motivo per restare.
- Mettere in prova una modifica che i video di confronto hanno già, o giudicarla con un numero che non la può vedere: cinque prove su quindici erano così, riscritte prima di partire.
- Pubblicare lo stesso file su tre piattaforme: ognuna riceve un hook diverso e una didascalia scritta per lei.

## Ossature

**SM, Su 1.000** (18-36 s): hook 2,1-4,0 s, setup 2,1-6,6 s, stage 1,9-4,0 s (da 2 a 5), note 1,7-4,2 s (da 0 a 2), payoff 4,0-6,6 s, cta 3,0-7,2 s. Mille puntini che si spengono: chi guarda ne sceglie uno e resta per sapere se si salva.

**CR, Chi ha ragione?** (18-38 s): hook 2,4-4,0 s, conflict 2,8-6,0 s, side_a 1,4-4,0 s, side_b 1,4-4,0 s, numbers 3,0-6,6 s (da 0 a 1), twist 2,8-5,0 s, payoff 4,0-7,2 s, cta 3,0-6,4 s. Due persone, una cifra, un torto. Si resta per il fatto nuovo che ribalta la lite.

**QR, Quanto resta** (18-36 s): hook 2,2-4,0 s, setup 3,0-6,6 s, drop 1,4-4,0 s (da 2 a 5), note 1,9-4,0 s (da 0 a 1), payoff 3,5-6,6 s, cta 3,0-7,2 s. Una cifra che scende: si resta per vedere il saldo.

## SM-017: 1.000 under 35: chi ha comprato casa

Esce giovedì 14 gennaio, slot 2.
**Angolo:** Restano accesi i proprietari, poi quelli senza aiuto dei genitori.

**Dati da trovare:** Banca d'Italia o Istat: proprietà per età del capofamiglia

**Hook A, SMENTITA:** «[frase fatta].» [Smentita secca]. Primo fotogramma: la frase fatta tra virgolette sulla prima riga, barrata in rosso entro 1 secondo. Sotto, la smentita.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «1.000 under 35. Chi ha comprato casa?»

**Domanda finale:** «Aiuto dei genitori: sì o no?» **Da mandare a:** il gruppo delle superiori

**Prova della settimana, T-SM-3:** Solo argomenti in cui chi guarda può contarsi.

## CR-009: L'eredità e la sorella

Esce venerdì 15 gennaio, slot 2.
**Angolo:** Tre fratelli, parti uguali. Una ha smesso di lavorare per accudire la madre. Colpo di scena: aveva già avuto la casa al mare.

**Dati da trovare:** Quote di legge per i figli (Codice civile, art. 566)

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A].» «[battuta di B].» Ognuno con la sua voce, senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande. La seconda entra quando l'altro risponde.

**Hook B, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Eredità in tre parti uguali. Una non ci sta.»

**Domanda finale:** «Uguale vuol dire giusto?» **Da mandare a:** i fratelli, con prudenza

**Prova della settimana, T-CR-3:** Prima battuta alla posizione meno difendibile.

## SM-011: 1.000 famiglie: chi ha 10.000 € da parte

Esce sabato 16 gennaio, slot 1.
**Angolo:** Restano accese quelle che potrebbero pagare un imprevisto senza prestiti.

**Dati da trovare:** Banca d'Italia, Indagine sui bilanci delle famiglie

**Hook A, SMENTITA:** «[frase fatta].» [Smentita secca]. Primo fotogramma: la frase fatta tra virgolette sulla prima riga, barrata in rosso entro 1 secondo. Sotto, la smentita.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «1.000 famiglie. Arriva un conto da 10.000 euro.»

**Domanda finale:** «Quale cifra ti toglierebbe il sonno?» **Da mandare a:** nessuno in particolare: è da storie

**Prova della settimana, T-SM-3:** Solo argomenti in cui chi guarda può contarsi.

## QR-019: Il TFR dopo 10 anni

Esce sabato 16 gennaio, slot 2.
**Perché adesso:** Istat pubblica l'inflazione di dicembre. Il numero ufficiale del 2026 aggiorna affitti e TFR.

**Angolo:** Cresce ogni anno, poi il contatore scende con la tassazione. Cosa arriva davvero.

**Dati da trovare:** Regola di rivalutazione 1,5% + 75% FOI e tassazione separata

**Hook A, CONTO_IN_CORSO:** Meno [calo]. Meno [calo]. [Dove siamo, in quattro parole]. Primo fotogramma: il contatore scende già sul primo fotogramma, a ogni cifra detta. Poi si riavvolge e il conto riparte da capo.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «10 anni nella stessa azienda. Ti spetta questo.»

**Domanda finale:** «L'hai lasciato in azienda o no?» **Da mandare a:** chi sta per dare le dimissioni

**Prova della settimana, T-QR-3:** Prima il calo maggiore, poi gli altri in ordine.

## CR-010: La fidanzata del coinquilino

Esce domenica 17 gennaio, slot 1.
**Angolo:** Dorme lì cinque notti su sette. Affitto 900 € in due. Colpo di scena: la spesa la fa lei.

**Dati da trovare:** Nessuno: conti su bollette e notti

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A].» «[battuta di B].» Ognuno con la sua voce, senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande. La seconda entra quando l'altro risponde.

**Hook B, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Dorme qui cinque notti su sette. Gratis.»

**Domanda finale:** «Da quante notti si paga?» **Da mandare a:** il coinquilino, senza parole

**Prova della settimana, T-CR-3:** Prima battuta alla posizione meno difendibile.

## SM-019: 1.000 dipendenti: chi cambia lavoro

Esce domenica 17 gennaio, slot 2.
**Perché adesso:** Blue Monday, il lunedì in cui si vorrebbe cambiare lavoro. È una trovata pubblicitaria, ma i giornali ne scrivono ogni terzo lunedì di gennaio.

**Angolo:** In un anno se ne spostano pochi. Chi resta dice perché.

**Dati da trovare:** Banca d'Italia e Ministero del Lavoro, dimissioni e nuove assunzioni

**Hook A, SMENTITA:** «[frase fatta].» [Smentita secca]. Primo fotogramma: la frase fatta tra virgolette sulla prima riga, barrata in rosso entro 1 secondo. Sotto, la smentita.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «1.000 persone con un lavoro. Un anno dopo.»

**Domanda finale:** «Resti per scelta o per paura?» **Da mandare a:** chi si lamenta da tre anni

**Prova della settimana, T-SM-3:** Solo argomenti in cui chi guarda può contarsi.

## QR-023: Il pendolare da 1.400 €

Esce lunedì 18 gennaio, slot 1.
**Perché adesso:** Blue Monday, il lunedì in cui si vorrebbe cambiare lavoro. È una trovata pubblicitaria, ma i giornali ne scrivono ogni terzo lunedì di gennaio.

**Angolo:** Treno, parcheggio, pranzo e ore: il payoff è la paga oraria vera.

**Dati da trovare:** Abbonamento regionale medio e tempo medio di viaggio (Istat)

**Hook A, CONTO_IN_CORSO:** Meno [calo]. Meno [calo]. [Dove siamo, in quattro parole]. Primo fotogramma: il contatore scende già sul primo fotogramma, a ogni cifra detta. Poi si riavvolge e il conto riparte da capo.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «1.400 euro. Prima però prendi il treno.»

**Domanda finale:** «Quante ore al giorno passi in viaggio?» **Da mandare a:** chi prende il treno delle 7

**Prova della settimana, T-QR-3:** Prima il calo maggiore, poi gli altri in ordine.

## CR-015: Il capo scrive alle 22

Esce lunedì 18 gennaio, slot 2.
**Perché adesso:** Blue Monday, il lunedì in cui si vorrebbe cambiare lavoro. È una trovata pubblicitaria, ma i giornali ne scrivono ogni terzo lunedì di gennaio.

**Angolo:** Rispondi o no? Colpo di scena: era per dirti di restare a casa domani.

**Dati da trovare:** Diritto alla disconnessione: solo se nel contratto

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A].» «[battuta di B].» Ognuno con la sua voce, senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande. La seconda entra quando l'altro risponde.

**Hook B, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Ore 22. Ti scrive il capo.»

**Domanda finale:** «Rispondi o domani?» **Da mandare a:** il collega sempre online

**Prova della settimana, T-CR-3:** Prima battuta alla posizione meno difendibile.

## SM-012: Il test che sbaglia una volta su 100

Esce martedì 19 gennaio, slot 1.
**Angolo:** Malattia rara, test preciso al 99%: fra i positivi quasi tutti sono sani. Si calcola, non serve fonte.

**Dati da trovare:** Nessuno: calcolo di Bayes con prevalenza 1 su 1.000, dichiarata

**Hook A, SMENTITA:** «[frase fatta].» [Smentita secca]. Primo fotogramma: la frase fatta tra virgolette sulla prima riga, barrata in rosso entro 1 secondo. Sotto, la smentita.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Test preciso al 99%. Sei positivo.»

**Domanda finale:** «Avresti detto più o meno di 50?» **Da mandare a:** chi cerca i sintomi su internet

**Prova della settimana, T-SM-4:** Il payoff si rivolge a chi guarda («se ci vai ancora, sei uno di questi 40»), senza dargli niente da fare.

## QR-008: Un pacchetto al giorno per 10 anni

Esce martedì 19 gennaio, slot 2.
**Angolo:** Il contatore scende di un anno alla volta partendo da un'auto nuova.

**Dati da trovare:** Prezzo medio di un pacchetto 2017-2026 (Agenzia Dogane e Monopoli)

**Hook A, CONTO_IN_CORSO:** Meno [calo]. Meno [calo]. [Dove siamo, in quattro parole]. Primo fotogramma: il contatore scende già sul primo fotogramma, a ogni cifra detta. Poi si riavvolge e il conto riparte da capo.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «Un pacchetto al giorno. Questa era un'auto.»

**Domanda finale:** «Tu con quei soldi cosa avresti preso?» **Da mandare a:** l'amico che «smette lunedì»

**Prova della settimana, T-QR-4:** La domanda finale chiede che cosa manca dal conto, detta per intero («Che cosa manca da questi 1.500 euro al mese a Milano?»), in tutto il lotto.

## CR-011: La colletta per il capo

Esce mercoledì 20 gennaio, slot 1.
**Angolo:** 20 € a testa, uno non li mette. Colpo di scena: è quello con lo stipendio più alto.

**Dati da trovare:** Nessuno: storia inventata

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A].» «[battuta di B].» Ognuno con la sua voce, senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande. La seconda entra quando l'altro risponde.

**Hook B, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «20 euro per il regalo del capo. Uno dice no.»

**Domanda finale:** «Tu li metti?» **Da mandare a:** il gruppo dell'ufficio

**Prova della settimana, T-CR-4:** Il payoff finisce con una battuta di uno dei due, fra «».

## SM-013: Il gioco delle tre porte

Esce mercoledì 20 gennaio, slot 2.
**Angolo:** 1.000 partite cambiando porta e 1.000 restando: 667 contro 333.

**Dati da trovare:** Nessuno: calcolo e simulazione

**Hook A, SMENTITA:** «[frase fatta].» [Smentita secca]. Primo fotogramma: la frase fatta tra virgolette sulla prima riga, barrata in rosso entro 1 secondo. Sotto, la smentita.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Tre porte, un premio. Cambi o resti?»

**Domanda finale:** «Tu cambieresti?» **Da mandare a:** chi dice «è 50 e 50»

**Prova della settimana, T-SM-4:** Il payoff si rivolge a chi guarda («se ci vai ancora, sei uno di questi 40»), senza dargli niente da fare.

## QR-009: L'auto ferma in garage

Esce giovedì 21 gennaio, slot 1.
**Angolo:** Costa anche spenta: assicurazione, bollo, svalutazione, revisione. Il contatore scende mentre non la usi.

**Dati da trovare:** RC auto media (IVASS), bollo, svalutazione annua (Quattroruote)

**Hook A, CONTO_IN_CORSO:** Meno [calo]. Meno [calo]. [Dove siamo, in quattro parole]. Primo fotogramma: il contatore scende già sul primo fotogramma, a ogni cifra detta. Poi si riavvolge e il conto riparte da capo.

**Hook B, NUMERO_SHOCK:** [cifra concreta] + [oggetto quotidiano]. Guarda quanto resta / quanti restano. Primo fotogramma: la cifra occupa almeno un terzo della larghezza.

**Hook C, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Spunto per l'hook:** «Non la usi da un mese. Ti è già costata questo.»

**Domanda finale:** «Quanti giorni a settimana la usi davvero?» **Da mandare a:** chi va in ufficio in bici ma tiene l'auto

**Prova della settimana, T-QR-4:** La domanda finale chiede che cosa manca dal conto, detta per intero («Che cosa manca da questi 1.500 euro al mese a Milano?»), in tutto il lotto.

## CR-012: «Quanto prendi adesso?»

Esce giovedì 21 gennaio, slot 2.
**Angolo:** Al colloquio chiedono lo stipendio attuale. Lui gonfia di 300 €. Colpo di scena: la domanda non si può più fare.

**Dati da trovare:** D.Lgs. 96/2026, divieto di chiedere la retribuzione attuale: aprire il testo

**Hook A, CONFLITTO_DIRETTO:** «[battuta di A].» «[battuta di B].» Ognuno con la sua voce, senza narratore. Primo fotogramma: due carte accese, la prima battuta in grande. La seconda entra quando l'altro risponde.

**Hook B, ACCUSA_DIRETTA:** Se [comportamento comune], [conseguenza sgradevole]. Primo fotogramma: la parola che accusa sta sulla seconda riga, la più grande.

**Hook C, SFIDA_CHIUSA:** [situazione]: [opzione 1] o [opzione 2]? Primo fotogramma: le due opzioni sono già scritte, una per riga.

**Spunto per l'hook:** «Al colloquio ti chiedono quanto prendi. Menti?»

**Domanda finale:** «Tu cosa rispondi?» **Da mandare a:** chi ha un colloquio questa settimana

**Prova della settimana, T-CR-4:** Il payoff finisce con una battuta di uno dei due, fra «».
