# Obiettivo a 30 giorni

<!-- AUTO:periodo -->
Dal 31 dicembre al 29 gennaio 2027.
<!-- /AUTO:periodo -->

**Sapere con numeri nostri quale dei tre format merita il raddoppio, e raccogliere i primi 80 contatti di proprietà.**

I follower qui non compaiono: a 30 giorni dipendono da uno o due video fortunati e non dicono che cosa fare il giorno dopo. Il conto verso il milione sta in [roadmap_1m.md](roadmap_1m.md).

Le tre tabelle le scrive `growth/analytics/okr.py --scrivi` a partire da `growth/thresholds.json`, che è l'unica fonte delle soglie: la leggono anche la diagnosi e il kill switch.

## I risultati chiave

<!-- AUTO:obiettivi -->
| Risultato chiave | Entro il 29 gennaio | A metà strada |
|---|---|---|
| Video diversi pubblicati | 60 | 30 |
| Post pubblicati | 120 | 60 |
| Views | 250.000 | 125.000 |
| Views del post migliore | 50.000 |  |
| Clic sul calcolatore | 250 | 125 |
| Contatti | 80 | 40 |
| Incassi | 100 € | 50 € |
<!-- /AUTO:obiettivi -->

Ogni giorno escono 2 video diversi su TikTok e Instagram, quindi 4 post: YouTube è in pausa finché il canale non è collegato, poi diventano 6. Dal diciottesimo giorno c'è un terzo video, ma solo se un format è in `SCALE`.

Come sta in piedi il conto dei soldi, che è un'ipotesi: un clic ogni 1.000 views, un contatto ogni tre clic, tre o quattro affiliazioni da 26-36 € dai link dentro il calcolatore. Dalle piattaforme sono previsti zero euro: TikTok non paga le views in Italia, YouTube chiede 1.000 iscritti e 10 milioni di views in 90 giorni, che dal 1° febbraio diventano 20.

## Le soglie per piattaforma

<!-- AUTO:soglie -->
| Mediana a 14 giorni | TikTok | Instagram Reels | YouTube Shorts |
|---|---|---|---|
| Scorrono via nei primi 3 secondi | al massimo 35%, allarme sopra 55% | al massimo 50%, allarme sopra 67% | al massimo 30%, allarme sopra 50% |
| Quota di video guardata | almeno 60%, allarme sotto 40% | almeno 50%, allarme sotto 30% | almeno 75%, allarme sotto 50% |
| Arrivano alla fine | almeno 30%, allarme sotto 15% | almeno 25%, allarme sotto 12% | almeno 45%, allarme sotto 25% |
| Commenti per persona raggiunta | almeno 0,30%, allarme sotto 0,07% | almeno 0,25%, allarme sotto 0,06% | almeno 0,15%, allarme sotto 0,04% |
| Condivisioni per persona raggiunta | almeno 0,80%, allarme sotto 0,30% | almeno 0,80%, allarme sotto 0,30% | almeno 0,30%, allarme sotto 0,10% |
<!-- /AUTO:soglie -->

Quanto sono solide:

- **Hook.** Instagram e YouTube si appoggiano a medie pubbliche: 65,5% di scorrimento sugli account da 1.000 a 5.000 follower, 50% di «visto» medio sugli Shorts. Per TikTok non ho trovato un dato affidabile: è un'ipotesi.
- **Condivisioni e commenti.** Su TikTok l'obiettivo delle condivisioni sta fra il 25% e il 10% migliore del campione pubblico in `market_intel/benchmarks.json`, quello dei commenti appena sotto il 25% migliore. Su Instagram e YouTube le condivisioni sono un'ipotesi.
- **Quota guardata e arrivo alla fine.** Ipotesi: le fonti si contraddicono, dal 18% al 65% per la stessa misura.
- **Salvataggi.** Si registrano ma non hanno una soglia: nessuna fonte regge. La si fissa sui primi 30 post nostri.

Sopra o sotto l'allarme il difetto è certo e la diagnosi lo segnala da sola, anche se tutto l'account va male uguale. Gli obiettivi si possono correggere una volta sola, il quattordicesimo giorno, con una riga nel registro dei test.

## Quando si chiude e quando si raddoppia

L'indice è 0,6 × quota guardata + 0,4 × condivisioni per persona raggiunta, ognuna divisa per la mediana dell'account negli ultimi 14 giorni. Uno è la media nostra. Un test è un format per una settimana, circa 4 video, 8 post su due piattaforme o 12 su tre; si legge 72 ore dopo l'ultimo.

<!-- AUTO:esiti -->
| Esito di un test | Quando | Che cosa succede |
|---|---|---|
| KILL | indice sotto 0,85, oppure quota guardata sotto il limite su 2 piattaforme (una, se le altre non danno numeri) | 3 di fila chiudono format e nicchia (`DEPRECATED`): gli slot vanno al format con il segnale migliore |
| ITERATE | indice fra 0,85 e 1,15 | si cambia una variabile sola e si riprova; 5 test senza un WIN chiudono il format, se un altro ha già vinto |
| WIN | indice da 1,15 in su | 2 in 3 test portano il format in `SCALE`: prende il terzo video al giorno, finché non perde una prova |
| INSUFFICIENT | meno di 3 post, di 1.000 persone raggiunte o di 2 piattaforme (una, se le altre non danno numeri) | non conta e non azzera la serie |
<!-- /AUTO:esiti -->

**Quanto sbaglia.** Simulato 3.000 volte con le views sparse come nei dati pubblici:

| Un format le cui condivisioni valgono, rispetto alla media | viene chiuso dopo 3 test | è in `SCALE` al quinto |
|---|---|---|
| 0,60 volte | 87,7% | 0% |
| 0,75 volte | 41,0% | 0% |
| 1,00, cioè nella media | 0,5% | 7,8% |
| 1,30 volte | 0% | 74,9% |
| 1,50 volte | 0% | 96,8% |

Quindi quasi mai uccide un format buono, ma uno mediocre può sopravvivere a tre test. Per questo dopo cinque senza vittorie un format chiude comunque, se un altro ha già vinto: i voti sono relativi alla media dell'account, e tre format buoni uguali fra loro stanno tutti intorno a 1. Per lo stesso motivo chi arriva in `SCALE` ci resta finché non perde una prova: quando ha la maggior parte degli slot, la media è la sua. Si rifà con `python3 -m pipelines.kill_switch --simula`.

## Settimana per settimana

I giorni si contano dal primo del piano. Finché non è uscito niente, `python3 -m pipelines.launch AAAA-MM-GG` lo sposta insieme a calendario, prove e obiettivi.

| Giorni | Che cosa si prova | Che cosa si decide |
|---|---|---|
| 1-7 | I tre format così come sono, con tre famiglie di hook a rotazione. Il calcolatore è in bio | Giorno 10: primo verdetto e mediana dell'account |
| 8-13 | Una variabile per format: durata dei cali, partenza, posizione del colpo di scena | Giorno 14: unica revisione degli obiettivi. Giorno 16: secondo verdetto |
| 14-19 | Ordine dei cali, vicinanza del dato, chi parla per primo | Giorno 18: terzo video al giorno se c'è un format in `SCALE`. Giorno 22: terzo verdetto, qui un format può chiudere |
| 20-25 | Domanda finale, loop, tipo di payoff | Giorno 28: quarto verdetto |
| 26-31 | Durata totale, numero di passaggi, verdetto o finale aperto | Giorno 34: quinto verdetto |
| Dal 32 | Le prove nascono da sole, dieci giorni prima: per ogni format, il difetto che gli è costato di più in due settimane | Un verdetto ogni sei giorni |

## Se va male, che cosa succede

Deciso adesso, prima di vedere i numeri:

- **Nessun WIN al terzo verdetto, giorno 22, e views sotto il passo.** Il format ultimo in classifica cambia argomento e riparte: entra «IA e lavoro», la riserva. Lo fa il kill switch da solo, e il brief chiede subito gli script nuovi.
- **Resta un solo format.** Il migliore dei chiusi riparte con l'argomento di riserva: senza qualcuno con cui confrontarlo, l'indice di chi è rimasto vale sempre 1.
- **Tutti e tre i format chiusi.** Ripartono i due con il segnale migliore, con lo stesso argomento di riserva.
- **Scorrimento o quota guardata oltre l'allarme su tutte le piattaforme, mediana di due settimane.** Non è un format, è quello che i video hanno in comune. Il Critico lo scrive fra le cose da fare: prima la voce registrata, poi primo fotogramma e copertine.
- **Meno di 48 video usciti.** Il collo di bottiglia è la scrittura. Si scende a un video al giorno, meglio uno finito che due tirati via: `python3 -m pipelines.build_calendar --ritmo 1`. Le prove durano il doppio, così hanno sempre abbastanza video.
- **Meno di 100 clic.** Il problema è la bio o il calcolatore, non i video: si cambia la riga in bio e si rimisura per una settimana.

**Il rischio più grande** è che la voce sintetica e la grafica sempre uguale facciano scorrere via al primo secondo. Si vede già al primo verdetto, dalla prima riga delle soglie, e la contromossa è pronta: la fabbrica accetta una voce umana registrata al posto di quella generata, frase per frase.

## Dove si legge

```
python3 growth/analytics/okr.py          questa pagina con i numeri veri e il passo atteso
python3 -m pipelines.diagnose            perché un video è andato male
python3 -m pipelines.kill_switch         verdetti dei test
python3 -m agents                        tutto insieme, più la dashboard in apps/
```

I nostri numeri restano sul computer che lancia i comandi: il repository è pubblico.
