# Istruzioni per chi scrive contenuti qui dentro

Vale per Claude Code e per chiunque aggiunga script in `growth/`.

1. **Prima di tutto leggi [learnings.md](learnings.md):** che cosa ha funzionato e che cosa ha fallito. Poi [scripts/BRIEF.md](scripts/BRIEF.md), che dice quali script servono, in che ordine, con quali aperture.
2. Uno script è un file `scripts/ID.json`, fatto come uno dello stesso format. Le ossature sono in `library/structures.json`. Le durate non si scrivono: si calcolano dal testo, con i coefficienti misurati sulla voce della fabbrica.
3. **Ogni cifra sopra 12 ha un'origine:** una fonte in `facts`, aperta e controllata, oppure un calcolo in `data.checks`. Se la pagina non si apre, o il dato può cambiare, `"recheck": true`. Mai una cifra a memoria.
4. Tre aperture diverse, massimo 12 parole e 4 secondi. Il numero finale non compare né nelle aperture né nelle didascalie.
5. **Chi vede il video una volta sola, senza aver letto niente, deve capirlo.** In `clear` scrivi due parole: `about`, di che cosa si parla, che si sente entro la prima frase del corpo con tutte e tre le aperture; `why`, perché la cifra cambia, che si sente entro il primo calo (nei dilemmi non serve). Il validatore controlla che la voce le dica. Il caso si racconta come a un amico, in frasi intere: chi, che cosa succede, quanto c'è in ballo.
6. **Il video punta ai commenti: chi guarda scrive da che parte sta.** La domanda finale si capisce da sola, con il confronto e il motivo («che cosa paghi il doppio rispetto al 2021, per colpa dell'inflazione?») o con due posizioni difendibili, poi «Scrivilo nei commenti.» e un commento d'esempio in `cta.example`. Nei dilemmi è sempre «Chi ha ragione, X o Y? Scrivi nei commenti con chi stai, e perché.», e `cast.a.wants` e `cast.b.wants` dicono che cosa vuole ognuno; un nonno o una nonna hanno anche `"age": "anziano"`, che cambia faccia e tono di voce. Mai compiti: né «calcola», né «fai la somma», né «fai così».
7. Niente scommesse, consigli d'investimento, «tagga un amico», dati intimi. Una storia inventata si dichiara. Niente «domani», «da oggi», «questa settimana»: il giorno di uscita può spostarsi.
8. Finisci con `python3 -m pipelines.validate ID`, che avvisa anche se lo script non applica la prova della settimana in cui esce, poi `python3 -m agents --senza-video`: calendario, pagine e dashboard si aggiornano da soli.
9. Le tabelle fra i segni `AUTO` e le pagine `LOTTO-NN.md` si generano: si cambia il JSON, non la pagina.
10. **Il repository è pubblico.** Niente chiavi, niente numeri veri dell'account, niente nomi o commenti riconducibili a una persona. Non mettere mai `DRY_RUN=false` di tua iniziativa.
