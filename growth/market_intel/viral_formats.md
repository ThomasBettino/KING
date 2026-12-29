# Format virali: come tengono, dove cedono, che cosa ne abbiamo preso

Qui un format è una promessa con una forma riconoscibile al primo fotogramma, non un argomento. Le valutazioni senza fonte sono nostre e aspettano i nostri numeri.

## Dieci famiglie a confronto

| Famiglia | Perché si resta | Dove si perde pubblico | Serve girare? | Decisione |
|---|---|---|---|---|
| Saldo che scende | c'è una sola domanda aperta, quanto resta | se un passaggio dura più di quattro secondi | no | **preso: «Quanto resta»** |
| Selezione a eliminazione | si tifa per un puntino scelto da sé | se la scelta arriva prima di capire la posta | no | **preso: «Su 1.000»** |
| Lite con ribaltamento | si prende parte, poi un fatto cambia le carte | se una delle due parti ha palesemente torto | no | **preso: «Chi ha ragione?»** |
| Smentita di una frase fatta | si vuole sapere dov'era l'errore | se la frase non la dice nessuno | no | preso come apertura |
| Risposta a un commento | la lite è già cominciata sotto un altro video | se il commento è banale | no | preso come apertura, dal secondo lotto |
| Classifica | si aspetta il primo posto | dal terzo in poi si salta alla fine | no | scartato: si guarda e non si commenta |
| Quiz visivo | si cerca la soluzione | trovata quella, il video è finito | no | di riserva |
| Intervista per strada | la risposta vera di uno sconosciuto | montaggio lungo prima della prima risposta | sì, con liberatorie | dalla fase 2 |
| «Ci ho provato per 30 giorni» | si vuole il risultato | la preparazione | sì, e un mese a video | scartato: due video al giorno non li regge |
| Persona che parla in camera | la fiducia nella persona | i primi due secondi senza un'azione | sì, e una faccia | dalla fase 2, con un creator |

## Come passano i filtri delle piattaforme

Ogni piattaforma prova un video su poche persone e allarga solo se i segnali reggono. L'ordine conta: chi scorre via non lascia nessuno dei segnali dopo.

| Filtro | La misura | «Quanto resta» | «Su 1.000» | «Chi ha ragione?» |
|---|---|---|---|---|
| Primi tre secondi | `skip_rate_3s` | una cifra che sembra la propria, già scritta al fotogramma zero | mille puntini accesi, uno è tuo | una battuta a lite iniziata |
| Quota guardata | `retention` | il contatore non resta mai fermo più di quattro secondi | ogni passaggio elimina qualcuno | il fatto che ribalta arriva a metà |
| Arrivare in fondo | `completion_rate` | il saldo si vede solo nel finale | idem, quanti restano | l'ultima parola è una regola o un conto |
| Riguardare | la curva sale sopra il 100% | il contatore torna pieno sulla prima parola | i puntini si riaccendono insieme | la prima battuta, dopo, suona diversa |
| Mandare a qualcuno | `shares_per_reach` | «ecco perché non metti via niente» | «tu in quale gruppo sei?» | a chi ha litigato per la stessa cosa |
| Commentare | `comments_per_reach` | la voce che manca | dove ti sei spento | da che parte stai, e come si fa a casa tua |

## Le ossature dei tre format

Le legge la fabbrica e le controlla il validatore. Stanno in [structures.json](../library/structures.json).

<!-- AUTO:ossature -->
**Quanto resta** (`QR`, 18-36 secondi). Una cifra che scende: si resta per vedere il saldo. 100 banconote in griglia: a ogni calo quelle perse diventano rosse e cadono in un mucchio che cresce fino alla fine.

| Parte | Durata | Quante | Che cosa deve fare |
|---|---|---|---|
| hook | 2,0-3,4 s | una volta | La cifra di partenza e chi la perde. Il saldo finale non si nomina. |
| premessa | 2,0-3,6 s | una volta | Di che cosa si parla e perché la cifra sta per scendere, in una frase che regge con qualunque apertura. |
| calo | 1,2-3,9 s | da 2 a 6 volte | Una spesa per volta, con nome e importo. Una sola frase per calo. Se il motivo è sempre lo stesso, lo ha già detto il setup. |
| nota | 1,6-3,4 s | facoltativa | Un colpo di scena fra due cali: qualcosa che chi guarda dava per scontato. |
| finale | 3,0-5,6 s | una volta | Il saldo, più il confronto che lo rende personale (giorni di lavoro, un'altra città). |
| domanda | 1,8-3,8 s | una volta | Una domanda che si risponde con una cifra o un oggetto, e che si capisce da sola. |

Loop: il contatore torna pieno e riparte dalla prima parola dell'hook.

**Su 1.000** (`SM`, 18-34 secondi). Mille puntini che si spengono: chi guarda ne sceglie uno e resta per sapere se si salva. Griglia di 1.000 puntini: quelli che si spengono cadono e fanno mucchio, il numero in alto scende con loro.

| Parte | Durata | Quante | Che cosa deve fare |
|---|---|---|---|
| hook | 1,8-3,4 s | una volta | Mille persone o cose, uguali a chi guarda. Il numero finale non si nomina. Con remain diverso dalla partenza i puntini cambiano dal primo fotogramma. |
| premessa | 1,8-4,0 s | una volta | Che cos'è un puntino, oppure la frase fatta da smentire. Regge con qualunque apertura. |
| passaggio | 1,6-3,5 s | da 2 a 5 volte | Un passaggio, una cifra, e che cosa è successo a chi si è spento. I puntini vanno sempre nello stesso verso. Se si spengono già nell'hook ne basta uno. |
| nota | 1,4-3,6 s | da 0 a 2 volte | Anticipa il pensiero di chi guarda e lo ribalta. |
| finale | 3,4-5,6 s | una volta | Quanti restano, detto anche in parole semplici: quasi uno su due. |
| domanda | 2,2-3,8 s | una volta | Tu dove ti saresti spento? Una soglia, mai un dato intimo. |

Loop: i puntini si riaccendono tutti insieme.

**Chi ha ragione?** (`CR`, 18-38 secondi). Due persone, una cifra, un torto. Si resta per il fatto nuovo che ribalta la lite. Due carte con i volti che parlano: chi ha la parola si accende, l'altro reagisce.

| Parte | Durata | Quante | Che cosa deve fare |
|---|---|---|---|
| hook | 2,0-3,4 s | una volta | La lite è già iniziata: una cifra e un'ingiustizia. |
| la lite | 2,4-4,0 s | una volta | I fatti, con i numeri, senza prendere parte. Chi arriva da qualunque apertura capisce che cosa c'è in ballo. |
| parla uno | 1,2-3,5 s | una volta | La battuta di chi si sente derubato. Frase che si direbbe davvero. |
| parla l'altro | 1,2-3,5 s | una volta | La battuta dell'altro. Deve reggere: se fa ridere e basta, il dilemma è morto. |
| il conto | 3,4-4,6 s | facoltativa | Il conto che nessuno dei due ha fatto. |
| colpo di scena | 2,4-4,2 s | una volta | Il fatto nuovo che sposta la ragione dall'altra parte. |
| finale | 4,2-5,8 s | una volta | Un numero, una legge o una terza soluzione. Mai «dipende». |
| domanda | 1,6-3,0 s | una volta | Le due posizioni, una per riga. Senza dire la nostra. |

Loop: arriva un altro conto: stessa frase, stessa faccia.
<!-- /AUTO:ossature -->

## Le aperture

Ogni video esce con tre aperture diverse, una per piattaforma, a rotazione. Così si misura lo schema e non la frase.

<!-- AUTO:aperture -->
| Schema | Perché ferma | Esempio | Quando fallisce | Allora |
|---|---|---|---|---|
| `NUMERO_SHOCK` | Una quantità precisa apre un conto: il cervello vuole vedere il saldo. | 10.000 euro fermi sul conto. Guarda quanto resta. | La cifra è astratta (miliardi, percentuali di PIL) o non riguarda chi guarda. | Dimezzare la cifra e legarla a un mese di vita: 1.500 € invece di 18.000 € l'anno. |
| `ACCUSA_DIRETTA` | Tocca l'identità: chi si sente chiamato in causa resta per difendersi, chi no resta per vedere l'altro. | Chi dice «dividiamo» ha sempre preso la tagliata. | Suona come una predica o generalizza su un gruppo debole. | Spostare l'accusa su un comportamento, mai su una categoria di persone. |
| `SFIDA_CHIUSA` | Costringe a scegliere prima di avere la risposta: si resta per sapere se si aveva ragione. | 23 persone: due con lo stesso compleanno, sì o no? | La risposta è ovvia o la domanda è aperta. | Togliere l'opzione debole e metterne una che chi guarda sceglierebbe davvero. |
| `SMENTITA` | Rompe una convinzione già pagata: si resta per capire dov'è l'errore. | «Un matrimonio su 2 finisce.» Non è vero. | La frase non è davvero diffusa. | Usare parole prese dai commenti: comment_ideas.json. |
| `CONTO_IN_CORSO` | Un'azione iniziata prima di te crea il dubbio di aver perso qualcosa. | Meno 456. Meno 360. Era la tua tredicesima. | Non si capisce che cosa sta scendendo, oppure i cali ci sono tutti e si vede già il finale. | Aggiungere una riga fissa con il soggetto. |
| `CONFLITTO_DIRETTO` | Entrare a lite iniziata: si prende posizione prima di avere i fatti. | «E i miei 500 euro?» «Appena torno dalla neve.» | Servono più di 2 secondi per capire chi parla. | Scrivere i ruoli sulle carte: TU, IL CAPO. |
| `COMMENTO_IN_FACCIA` | Prova sociale di un litigio già in corso. | «Con 1.500 euro a Milano ci vivi benissimo, basta non fare la bella vita.» | Il commento è un insulto o è riconoscibile chi l'ha scritto. | Usare il commento opposto più votato. |
<!-- /AUTO:aperture -->

## Che cosa fa commentare

Il commento nasce dal contenuto. Le richieste esplicite, «tagga un amico» o «commenta sì», Meta le declassa e il validatore le blocca.

<!-- AUTO:inneschi -->
| Innesco | Che cosa chiede | Esempio | Il rischio | La prova prima di usarlo |
|---|---|---|---|---|
| `SCHIERAMENTO` | Due posizioni entrambe difendibili, senza dare la nostra. | Affitto o mutuo? | Se una parte è ovvia, muore in 10 commenti. | Prima di pubblicare scrivere il miglior argomento per entrambe le parti: se una non arriva a 10 parole, cambiare dilemma. |
| `REGOLA_DI_CASA` | Chiede come si fa a casa di chi guarda. | E voi come dividete? | Risposte tutte uguali se la regola è unica. | Devono esistere almeno 3 regole diverse in giro. |
| `STIMA_PERSONALE` | Chiede una cifra o un oggetto, non un'opinione. | Qual è la cosa che oggi paghi il doppio? | Chiedere quanto si guadagna o si possiede blocca: si chiede il prezzo di una cosa. | Si risponde in meno di 5 secondi senza vergogna? |
| `AUTO_COLLOCAZIONE` | Chi guarda trova sé stesso nel grafico. | Il tuo puntino a che cifra si è spento? | Troppo intimo su salute o reddito esatto. | La risposta deve essere una soglia, mai un dato preciso su di sé. |
| `COSA_MANCA` | Errore controllato e dichiarato: nel conto manca una voce, e lo diciamo. | Quale voce ho dimenticato? | Mai sbagliare un dato vero per finta: chi corregge avrebbe ragione e il canale perde fiducia. | La voce mancante è dichiarata nel video o nel commento fissato. |
| `CONFESSIONE` | Ammettere una piccola debolezza comune. | Cosa hai comprato in saldo e mai usato? | Se fa sentire stupidi, si tace. | Lo racconteresti a cena? |
| `ESPERIMENTO_LIVE` | I commenti sono l'esperimento. | Tu quando compi gli anni? Aspetto il primo doppione. | Su Instagram chiedere un testo preciso è engagement bait: lì si chiede una previsione. | Il risultato si vede entro 50 commenti. |
| `PREVISIONE` | Si dice come finirà prima della parte 2. | Fra un mese quanto costerà? | Se la parte 2 non esce, si perde fiducia. | La parte 2 è già in calendario. |
<!-- /AUTO:inneschi -->

## Che cosa cambia da una piattaforma all'altra

| | TikTok | Instagram Reels | YouTube Shorts |
|---|---|---|---|
| Il segnale più severo | la quota guardata | l'invio in messaggio privato | quanti scelgono di guardare invece di scorrere |
| Hook | diverso, a rotazione | diverso, a rotazione | diverso, a rotazione |
| Testo | 150 caratteri visibili: la domanda sta lì | i primi 125 caratteri devono bastare da soli | titolo sotto i 70 caratteri, è quello che si cerca |
| Hashtag | al massimo 5 | al massimo 5 | parole chiave nei tag |
| Orari di partenza | 12:45, 19:15, 21:30 | 13:15, 20:00, 21:45 | 13:00, 17:30, 20:30 |
| Fuori portata | giochi e lotterie | adesivi interattivi nelle storie: si mettono a mano | video tutti uguali: rischio «contenuto non autentico» |
| Storie | no | tre al giorno: anteprima, sondaggio, domanda | no |

Gli orari sono una partenza presa da medie pubbliche. Dopo otto post allo stesso orario il Distributore li confronta con i nostri e propone quello migliore.

## Che cosa dicono i numeri pubblici

Da 1.500 video in inglese, cinque nicchie, nessuna sui soldi ([benchmarks.json](benchmarks.json)):

- **La media inganna.** Su TikTok la mediana è 2.818 views e la media 331.397: l'1% dei video raccoglie il 67% delle views. Per questo qui si decide sulla mediana e su tre test.
- **Mezzo pubblico non condivide.** La metà dei video su TikTok sta sotto lo 0,2% di condivisioni, il decimo migliore sopra l'1,1%.
- **La durata sposta poco**, gli hashtag oltre otto peggiorano la mediana.
- **YouTube parte più basso**: mediana 998, contro 2.818 e 3.068. Lì un video va giudicato con la sua mediana, mai con quella di TikTok.
