# Cosa abbiamo imparato

Si legge prima di scrivere qualunque contenuto: l'Architetto copia le due liste qui sotto in ogni brief e si ferma se questo file manca.

Le righe a mano restano finché un dato nostro non le smentisce. Il blocco in fondo lo riscrive il Critico a ogni ciclo, solo con dati veri.

## Da ripetere

- Giudicare un format su tre test, mai su un video: su TikTok l'1% dei video raccoglie il 67% delle views, quindi un flop singolo non dice niente e un colpo fortunato nemmeno. *(1.500 video pubblici, ricalcolati da noi)*
- Costruire ogni video attorno a una persona a cui mandarlo: le condivisioni pesano il 40% del kill switch e la metà dei video pubblici su TikTok non arriva allo 0,2% delle views.
- Scrivere la cifra già sul primo fotogramma, alta almeno 55 pixel: chi guarda senza audio capisce il tema prima della voce. *(controllato a ogni render)*
- Dire subito perché la cifra cambia: «poi i prezzi salgono», e solo dopo «ne hai persi 311». Ogni apertura deve portare allo stesso punto di partenza, perché il corpo è lo stesso. *(controllato dal validatore, campo `clear`)*
- Mettere una parola fra due cifre vicine: a orecchio «1.000 euro, 50» diventa «uno virgola cinquanta». *(riconoscitore vocale su 282 frasi)*
- Dare aria alla cifra, a fine frase o dopo una virgola: «Altre 109» è diventato «19». E riascoltarla quando cambia la voce: «a te restano 2.100» con quella di adesso si confonde con «200», e basta aggiungere «euro».
- Rileggere a orecchio le parole ripetute: in «paghi 40 o paghi il tuo?» la voce inciampava, «paghi 40 o solo il tuo?» esce pulita. *(riconoscitore su 98 frasi lette da Adriatico, Sara e Thomas: 92 alla lettera, tutte le cifre giuste)*
- Chiudere con una domanda che si risponde in cinque secondi: una cifra, un oggetto, una regola di casa.
- Calcolare le durate sulla voce vera, mai a occhio: con la vecchia stima i video duravano 3 secondi in più e 23 aperture su 87 superavano i 3,4 secondi. *(286 frasi sintetizzate; ora l'errore è di un decimo di secondo a frase)*
- Usare al massimo 5 hashtag: sopra gli 8 le views mediane dei video pubblici scendono.

## Da non rifare

- Gioco d'azzardo, lotterie e scommesse: hook fortissimi, ma TikTok li toglie dal Per te. Nicchia esclusa, biglietti della lotteria solo su Instagram e YouTube.
- Chiedere «tagga un amico» o «commenta sì»: Meta lo declassa e il validatore lo blocca.
- Mettere cifre o titoli sotto i comandi delle app: nella prima versione grafica quattro elementi finivano coperti. Ora `tools/safezone.py` ferma il render.
- Allungare un video per riempire: nei dati pubblici la durata sposta poco le views, un secondo morto dopo il payoff costa completamento.
- Dare per scontato quello che sa solo chi ha scritto lo script: nel primo video di prova 10.000 euro diventavano 8.065 senza che nessuno dicesse «prezzi», e la prima persona che l'ha visto non ha capito né il senso né che cosa fare. Lo stesso difetto era in 16 script su 29.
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
