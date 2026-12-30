# Cosa abbiamo imparato

Si legge prima di scrivere qualunque contenuto: l'Architetto copia le due liste qui sotto in ogni brief e si ferma se questo file manca.

Le righe a mano restano finché un dato nostro non le smentisce. Il blocco in fondo lo riscrive il Critico a ogni ciclo, solo con dati veri.

## Da ripetere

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

## Da non rifare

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

## Ancora da dimostrare

- Che un contatore che scende trattenga più della media: è l'ipotesi di partenza dei primi tre test.
- Che i dilemmi portino più commenti dei conti.
- Che la voce sintetica non costi retention. Quella gratuita non è piaciuta alla prima persona che ha ascoltato un video: adesso è Adriatico di ElevenLabs, e su un pubblico vero non l'ha ancora sentita nessuno.

<!-- AUTO:verdetti -->
Nessun dato vero ancora: il Critico scrive qui dopo i primi verdetti, 72 ore dopo l'ultimo post di ogni test.
<!-- /AUTO:verdetti -->
