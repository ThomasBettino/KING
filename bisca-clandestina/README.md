# ♠ I Ludopatici

PWA mobile-first per le serate di poker tra amici (React + Vite + Tailwind + Lucide).
Funziona **subito offline con localStorage** (+ export/import JSON) e, se vuoi, si **sincronizza in tempo reale con Supabase** così tutti vedono gli stessi dati.

## Avvio

```bash
npm install
npm run dev        # http://localhost:5173 (anche dal telefono in rete locale)
npm run build      # produce dist/ (statico, deployabile ovunque)
npm test           # test di logica: saldi, bonifici, merge
```

Prova rapida: ⚙️ → **Carica dati demo**.

## Funzioni

Quattro schede:

- **Serata**: biglietto con data/ora, host + bottone Google Maps, buy-in, rebuy, posti; **Ci sono / Pacco** live, lista confermati/paccari/silenziosi, checklist "chi porta cosa", **biglietto d'ingresso** da mandare su WhatsApp.
- **Classifica**: ordinabile per **Saldo €** o **Punti** (N − posizione + 1, +2 al vincitore); serate, vittorie, podii, ultimi posti, Re del Rebuy, pacchi, storico modificabile. Ogni giocatore ha il tasto **Gufa** (trash talk + pioggia di emoji + WhatsApp). Da qui si inseriscono i **risultati serata**: partecipanti, rebuy, incasso, posizione (automatica dall'incasso o a mano), preset di spartizione del piatto, controllo che i conti quadrino.
- **Poker**: Texas Hold'em online tra amici, ognuno dal suo telefono (vedi *Poker online* qui sotto).
- **Timer**: bui configurabili, anello di avanzamento, suono a cambio livello (cash, gallo, drammatico…), schermo sempre acceso, continua anche in background.

**Biglietto d'ingresso**: appena si crea la prossima serata si apre il biglietto da mandare al gruppo (si riapre dal tasto **Biglietto** sulla serata). **Manda su WhatsApp** prepara un'immagine 1080×1350 con titolo, data, ora, casa, indirizzo, buy-in e rebuy, più un messaggio con tutti i dettagli e il link all'app: si sceglie il gruppo e si invia. Dove il telefono non condivide immagini (es. dal computer) l'immagine si scarica e WhatsApp si apre con il testo. Da quel momento chi apre l'app trova il pop-up **"C'è un biglietto per te!"** con il suo biglietto personale (nome e numero) e i tasti Ci sono / Pacco; il pop-up compare una volta sola per serata. All'ingresso ogni persona **strappa il biglietto**: tira giù la parte di sotto oppure preme **Strappa: sono qui!**. Si può anche segnare l'arrivo di qualcun altro toccando il suo nome nella lista **Da strappare**. A tutti compare l'avviso "Marco ha strappato il biglietto: è alla serata!". I biglietti strappati restano nel profilo, nella collezione **I tuoi biglietti**, e in classifica si vede quanti ne ha ognuno. Un biglietto strappato per sbaglio si rimette a posto.

**Registrazione al primo avvio**: chi apre l'app per la prima volta trova una schermata a tutto schermo che chiede **nome** e poi **foto**. Se nel gruppo ci sono già dei nomi si parte da **"Chi sei?"** e basta toccare il proprio. Chi è nuovo scrive il nome: se c'è già, l'app lo segnala e si può toccare **Sono io**. Poi si sceglie un'immagine qualsiasi dal telefono e la si sistema: si trascina per spostarla, si pizzica o si usa la barra per ingrandirla. La foto si può saltare (*Salta, la metto dopo*); a chi è registrato senza foto l'app la chiede una volta. Se l'app si apre senza link d'invito, il primo passo chiede di incollarlo, oppure c'è *Non ho un link: organizzo io*. Se il collegamento non va compaiono **Riprova** e **Incolla un altro link**. L'ultima schermata porta anche alla guida per mettere l'app sulla Home.

**Foto profilo**: la foto diventa il tuo avatar ovunque: classifica, presenze, chi porta cosa, gufate. Per cambiarla o toglierla tocca la tua faccina in alto a destra (lì puoi anche scegliere un'emoji o cambiare nome). Chi organizza può mettere la foto anche agli amici da ⚙️ → *Giocatori*, toccando la faccina. Le foto vengono ritagliate e compresse sul telefono (160×160, pochi KB) e le vede tutto il gruppo.

**Guida**: al primo avvio, dopo la registrazione, si apre un tutorial a schede: profilo e foto, Ci sono / Pacco, il biglietto d'ingresso, chi porta cosa, classifica e gufate, timer, poker online, cosa fa chi organizza. Si riapre dal riquadro **Come funziona l'app** in fondo alla scheda Serata o da ⚙️.

**Novità**: dopo ogni aggiornamento, chi apre l'app trova un pop-up con le novità che non ha ancora visto (una volta sola). Se l'app era già aperta, ad esempio ripresa dalla Home dell'iPhone, compare il pulsante **"C'è un aggiornamento"**: l'app confronta la sua versione con `version.json`, generato a ogni build. Tutte le novità sono in ⚙️ → **Novità**. Per annunciare una funzione nuova basta aggiungere una voce in cima a `src/lib/changelog.js`.

## Poker online

Texas Hold'em **No Limit**, torneo *sit & go*, giocato ognuno dal suo telefono. Serve la sincronizzazione con Supabase e, **una volta sola**, lo script `supabase/poker.sql` (vedi sotto): finché manca, la scheda Poker mostra i passaggi con il tasto per copiarlo.

- **Apri un tavolo**: nome, **ingresso in euro** (anche gratis), posti (2–9), velocità dei bui (5, 8 o 12 minuti a livello), tempo per decidere (20, 30 o 45 secondi), premi (vince tutto, 70/30, 60/30/10), rebuy nei primi 2 o 4 livelli. Chi apre il tavolo sceglie anche le **fiches a testa**: 2.000, 5.000 (quella proposta), 10.000, 20.000 o un numero scritto a mano (a multipli di 100, da 1.000 in su); il riquadro dice a quanti grandi bui corrispondono e se sarà una partita lampo, media o lunga. Le fiches di partenza sono scritte nelle regole del tavolo (i tavoli aperti prima del 22/12/2026 restano a 10.000); bui da 50/100; il rebuy ridà le fiches di partenza.
- **Sala d'attesa**: ci si siede (l'ingresso finisce nel saldo), ci si alza (torna indietro), **Invita su WhatsApp** manda un link che apre l'app dritta sul tavolo. Chi ha l'app aperta vede l'avviso del tavolo nuovo. Chi l'ha aperto preme **Inizia la partita** (almeno 2 giocatori) o lo annulla.
- **Al tavolo**: mazziere che gira, piccolo e grande buio, preflop, flop, turn, river e showdown; **Lascia / Check / Chiama / Punta / Rilancia / All-in**: si punta toccando le **fiches**, come quelle vere del gruppo (bianca coi bordi blu 100, rossa 500, blu 1.000, verde 5.000, nera 10.000; una fiche più grande di quello che resta mette tutto; il tasto ↶ toglie l'ultima) o coi tasti veloci **Raise** (il doppio del buio grande, o il rilancio minimo se qualcuno ha già rilanciato di più), **3-bet** (tre volte il piatto) e **All-in** (con l'effetto sonoro per tutto il tavolo e l'avviso «🔥 Marco va all-in!»), poi si conferma. Puntate e piatto si vedono sul panno come pile di fiches (più piccole col tavolo pieno; quello che avanza sotto le 100, come il piccolo buio da 50, si vede come una bianca in più, e l'importo esatto è scritto accanto). Regola del rilancio minimo, piatti laterali, piatto diviso, fiche dispari al primo a sinistra del mazziere, carte di chi vince evidenziate. Il tempo per decidere si vede sull'anello; se scade il banco fa check o lascia e ti mette in pausa finché non tocchi **Sono qui!**. A fine mano, chi ha vinto senza showdown può **mostrare** le carte. Chi resta senza fiches nei livelli con rebuy ha 30 secondi per **rientrare** (paga di nuovo l'ingresso).
- **Fammi vedere**: nei tavoli aperti dopo l'aggiornamento dello script (versione 2), quando una mano finisce senza showdown chi era in mano ha 40 secondi per **chiedere a chi ha vinto di mostrare le carte**. Chi ha vinto le mostra (restano scoperte 2 secondi, poi la mano nuova parte da sola, senza tasti) o no (si riparte subito). Finché non le ha mostrate c'è **Passa alla mano successiva**: quando l'hanno toccato tutti quelli in mano si riparte; se lo tocca chi ha vinto vuol dire «non le mostro». Chi è in pausa non si aspetta. Le carte scoperte degli avversari si vedono grandi sul tavolo, le tue sono grandi nel pannello in basso.
- **Fine partita**: classifica finale con i premi; il montepremi (ingressi + rebuy) va ai primi secondo la ripartizione scelta (se i giocatori sono pochi si pagano meno posti).
- **Chi deve a chi**: nei tavoli a soldi finiti dopo l'aggiornamento (dal 21/12/2026), a fine partita chi ha vinto vede «Hai vinto 20€» e chi gli deve mandare quanto; chi ha perso vede chi ha vinto, quanto ha guadagnato e quanto deve mandare e a chi (con meno pagamenti possibile: prima le coppie che si pareggiano esatte, poi il debito più grande al credito più grande). I soldi se li passano i giocatori; chi li manda tocca **Li ho mandati**, chi li riceve **Ricevuti** (e si può togliere il segno). Nella scheda Poker la sezione **Chi deve a chi** riassume quanto devi mandare e quanto ti devono, con i conti aperti delle partite degli ultimi 30 giorni.
- **Saldo**: nella scheda Poker e nel profilo si vedono partite, vittorie e saldo in euro, con ogni movimento (ingresso, rebuy, rimborso, premio) e il **saldo prima → dopo**. Tutti partono con un **regalo di 20€** (anche chi non ha ancora giocato): l'ingresso si scala da lì. I regali sono in `GIFTS` (`src/lib/poker/ledger.js`): per farne un altro si aggiunge una riga. C'è anche la **classifica online**. I soldi veri non passano dall'app.
- **Cambio telefono**: chi apre il tavolo da un altro telefono tocca **Gioca da qui**: il telefono vecchio smette di valere (e al tavolo lo vedono tutti).
- **Bar**: dal tasto 🍸 al tavolo (o nella scheda Poker) si ordina birra, vino, coca, acqua o tè. La bibita compare disegnata al proprio posto, sul panno davanti a sé, e accanto alla faccina per gli altri; chi è al tavolo vede l'avviso «Marco si stappa una birra». Resta 4 ore, poi sparisce.
- **Chiamata del tavolo**: dal tasto 📞 in alto al tavolo (anche in sala d'attesa e per chi guarda) si apre una **telefonata di gruppo dal vivo**: chi è allo stesso tavolo entra, parla e sente tutti mentre gioca (al massimo 10 persone). Il tasto diventa verde col numero di chi è dentro, e a chi non è ancora entrato arriva l'avviso «📞 Thomas ha aperto la chiamata del tavolo: entra!». Al tavolo chi è in chiamata ha le cuffie accanto al nome e **chi parla si illumina di verde**; il microfono accanto al proprio nome mette il **muto**. Uscendo dal tavolo la chiamata resta accesa: la **barra verde** sopra le schede riporta al tavolo, mette il muto o fa **riattaccare**. Un solo telefono per persona: se entri da un altro, il primo esce da solo. Durante la chiamata i vocali della chat non si registrano (il microfono è già acceso).
- **Chat del tavolo**: dal tasto 💬 in alto al tavolo (anche in sala d'attesa e per chi guarda) si scrive agli altri, si toccano le **frasi pronte** («Muoviti! ⏰», «Che culo! 🍀»…) o si manda un **vocale** (microfono, fino a 30 secondi). Chi ha la chat chiusa vede l'avviso in alto (toccandolo si apre la chat) e il numero dei messaggi non letti sul tasto. I vocali si ascoltano con un tocco, anche col telefono in silenzioso.

**Come funziona**: ogni tavolo è un registro di mosse numerate (`poker_log`, leggibile da tutti) che ogni telefono rigioca con le stesse regole (`src/lib/poker/engine.js`), usando l'ora del server: tutti vedono la stessa identica partita. Una mossa entra solo se ha il numero giusto, quindi due telefoni che scrivono insieme non si pestano i piedi. I mazzi li mescola il server con l'algoritmo di Fisher–Yates (`poker__shuffle`: numeri casuali sicuri da `gen_random_uuid`, 32 bit alla volta, scartando quelli che sbilancerebbero il risultato, così ognuno dei 52! ordini è ugualmente probabile; `supabase/verifica-mescolata.sql` lo controlla su 60.000 mazzi) e restano in una tabella che dall'app non si legge (`poker_deck`): ognuno riceve solo le sue due carte, con una chiave segreta che il suo telefono sceglie quando si siede; carte in tavola e showdown escono solo al momento giusto. Le mosse automatiche (nuova mano, carte in tavola, tempo scaduto, fine partita) le scrive il primo telefono al tavolo che se ne accorge. Se qualcuno scopre carte fuori tempo la mano si annulla, le fiches tornano a tutti e compare un avviso. I tavoli finiti vengono rigiocati per intero prima di entrare nel saldo.

**Attivazione (una volta)**: Supabase → il progetto del gruppo → **SQL Editor** → **New query** → incolla `supabase/poker.sql` → **Run**. Lo script si può rieseguire senza perdere le partite e non tocca la tabella delle serate. **Aggiornamento (dicembre 2026, versione 2)**: per il mazzo mescolato da manuale e «Chiedi di mostrare le carte» va rieseguito una volta lo stesso script; finché non si fa, la scheda Poker mostra il riquadro «Aggiorna il poker su Supabase» con i passaggi e i tavoli nuovi funzionano come prima. Test: `npm test` prova anche il motore (mani a scenario e centinaia di tornei a caso con controllo di fiches e soldi).

**Come funziona la chat** (`src/lib/chat.js`, `src/lib/voice.js`): un messaggio è una riga della tabella `rooms`, con id `<codice gruppo>~chat~<tavolo>~<messaggio>`; l'audio di un vocale sta in una riga a parte (`~voce~`), così la chat si legge senza scaricare l'audio e un vocale si scarica solo quando qualcuno preme play. L'ora è quella del server e a ogni giro (ogni 2,5 secondi con la chat aperta, 5 con la chat chiusa) si leggono solo i messaggi nuovi. I vocali non usano i formati dei telefoni (iPhone e Android registrano in modi diversi): l'app prende il suono dal microfono, lo porta a 16 kHz e lo comprime da sola (IMA ADPCM, circa 8 KB al secondo); chi ascolta lo decodifica e lo suona come WAV. Dopo 30 giorni l'audio dei vocali viene svuotato (la tabella non permette di cancellare righe), il testo resta. **Non serve nessuno script SQL in più.**

**Come funziona la chiamata** (`src/lib/call.js`, `src/components/poker/Call.jsx`): la voce va direttamente da un telefono all'altro con **WebRTC** (Opus, cancellazione dell'eco e del rumore del telefono), ognuno collegato con ognuno. Supabase serve solo per presentarsi, sempre nella tabella `rooms`: `<codice gruppo>~chat~!call~<tavolo>~in~<giocatore>` dice «sono in chiamata» (con un battito ogni 10 secondi: chi non batte da 32 secondi è uscito) e `<codice gruppo>~chat~!call~<tavolo>~to~<a>~<da>~<msg>` porta l'offerta e la risposta WebRTC tra due telefoni (chi entra dopo chiama chi c'è già). Le righe stanno sotto `chat~` apposta: con lo script alla versione 3 il server fa scrivere le righe della chat solo col proprio giocatore, e l'app scarta quelle col nome nell'id diverso da chi le ha scritte, quindi nessuno entra in chiamata o si collega col nome di un altro; chi non è del gruppo non vede niente. In chiamata si controlla ogni secondo mentre qualcuno si collega, poi ogni 2,5 secondi; fuori, chi è dentro si guarda ogni 6 secondi. Le offerte vecchie di più di un giorno si svuotano. Per trovarsi i telefoni usano i server STUN pubblici di Google e Cloudflare. **Nessuno script SQL in più.**

**Server di appoggio (TURN)**: quando due telefoni non trovano una strada diretta (ripetitori Wi-Fi in modalità router, dati del telefono con reti molto chiuse, Wi-Fi che isola i dispositivi: succede anche nella stessa casa) restano su «mi collego…»; dopo una decina di secondi la chiamata lo dice e propone di attivare il server di appoggio. Si imposta una volta per tutto il gruppo dalla chiamata (**Server di appoggio**): per esempio un account gratuito su [expressturn.com](https://www.expressturn.com/) (il piano gratuito dichiara 1 TB al mese), poi server (tipo `relay1.expressturn.com:3478`), utente e password; va bene anche un altro servizio TURN (si può incollare tutto il pezzo `iceServers` che dà il sito). L'app prova il server da quel telefono prima di salvarlo (**Salva e prova**). I dati stanno nella riga `<codice gruppo>~turn` di `rooms` (`{ servers: [{ urls, username, credential }], by, name, at }`): li legge solo chi è del gruppo e chi è in chiamata li riceve subito, senza riattaccare. La voce resta cifrata da telefono a telefono (DTLS-SRTP): il server la passa senza poterla ascoltare. Accanto a ogni persona in chiamata si vede se la voce va **diretta** o **via server**; quando non si collega, una riga piccola dice che strade ha ognuno («casa» = rete locale, «internet» = indirizzo pubblico, «server» = server di appoggio).

**Come funziona chi deve a chi** (`src/lib/poker/settle.js`): il conto si calcola sul telefono dal riassunto verificato del tavolo (quanto ha messo e vinto ognuno), uguale su tutti i telefoni. I segni «pagato» sono righe della tabella `rooms`, una per pagamento: id `<codice gruppo>~pagato~<tavolo>~<chi paga>~<chi riceve>`, dati `{ ok, by, at, amount }`; se due persone segnano insieme non si cancellano a vicenda. Si leggono solo quelle delle partite a schermo (ogni 6 secondi a fine partita, ogni 10 nella scheda Poker). **Anche qui niente SQL in più.**

## Account (email e password)

Con lo script `supabase/poker.sql` alla **versione 3** ognuno entra nel gruppo col suo account (Supabase Auth, email e password) e la prima volta sceglie **chi è**: il giocatore resta legato all'account (tabella `members`, uno a uno dentro ogni gruppo) e nessun altro può prenderlo.
Su ogni telefono nuovo l'app chiede di entrare; poi resta dentro finché non si esce dal profilo (il token si rinnova da solo).

- **Cosa protegge**: il server prende il tuo giocatore dall'account, non da quello che dice il telefono. Nessuno può sedersi ai tavoli, giocare (neanche con una chiave del tavolo rubata), cambiare telefono al posto tuo, scrivere la tua presenza o la tua chat, entrare in chiamata col tuo nome, o segnare pagamenti tra altri. Chi non è del gruppo non legge niente (`rooms` e `poker_log` hanno le regole RLS solo per chi è del gruppo).
- **Cosa resta come prima**: dentro il gruppo tutti vedono serate, classifica e saldi, e le serate si modificano come sempre.
- **Attivazione** (chi ha creato il progetto, una volta): rieseguire `supabase/poker.sql` (l'app lo spiega nel riquadro «Aggiorna il gruppo su Supabase») e in **Authentication → Sign In / Providers → Email** spegnere **«Confirm email»**: le email di Supabase senza un SMTP proprio arrivano solo a chi gestisce il progetto, quindi gli amici resterebbero bloccati. Finché lo script non è aggiornato l'app funziona come prima.
- **Password dimenticata o nome preso per sbaglio**: in **Authentication → Users** si cancella quell'account; il suo giocatore torna libero (partite e saldo restano) e la persona si registra di nuovo e lo riprende.
- **Gruppo nuovo**: chi lo crea entra, tocca «Sono nuovo» (diventa il primo giocatore) e poi il gruppo si salva.

## Chi è online

In alto, sotto «I Ludopatici», il **pallino verde** con quanti del gruppo hanno l'app aperta adesso («2 online adesso»); toccandolo si apre **Chi è online** (prima chi c'è, poi gli altri con «visto 5 min fa»). Il pallino c'è anche sulle faccine ai tavoli di poker e nella sala d'attesa, e la scheda Poker ha la riga **Online adesso**.

**Come funziona** (`src/lib/presence.js`): ogni telefono con l'app aperta scrive ogni 30 secondi una riga nella tabella `rooms`, la stessa delle serate, con id `<codice gruppo>~presenza~<id giocatore>` e dentro l'ora e la bibita; quando l'app va in secondo piano scrive che è uscito. **Non serve nessuno script SQL in più.** Chi legge non si fida degli orologi dei telefoni: conta online chi ha scritto qualcosa di nuovo negli ultimi 75 secondi.

## Sulla schermata Home

- **iPhone**: apri il link con Safari → tasto **Condividi** (il quadrato con la freccia; su iOS recenti può stare nel menu **···** accanto all'indirizzo) → **Aggiungi alla schermata Home** → **Aggiungi**.
- **Android**: Chrome → menu **⋮** → **Installa app** / **Aggiungi a schermata Home**. Quando Chrome lo permette, nella guida c'è direttamente il pulsante **Installa adesso**.

La guida passo passo si apre dal riquadro **Mettila sulla Home**, sempre in fondo alla scheda Serata, oppure da ⚙️ → **Sulla Home**. Ha due schede, **iPhone** e **Android**, e si apre già su quella del telefono in uso. Ogni passo ha una schermata disegnata con evidenziato il punto da toccare. In fondo c'è il tasto per copiare il link da mandare agli amici.

Sull'iPhone l'app sulla Home ha una memoria separata da Safari. Per questo il link d'invito resta nell'indirizzo (`#join=…`), così l'icona se lo porta dietro. Se un'app appena installata parte vuota, la registrazione chiede subito il link d'invito; c'è anche il riquadro **"Collega l'app al gruppo"** nella scheda Serata.

## Aspetto

⚙️ → **Aspetto** cambia tema: **Neon Notte** (default), **Velluto**, **Tavolo verde**. Ogni scheda ha il suo sfondo. I colori sono variabili CSS in `src/index.css`: per un tema nuovo basta aggiungere un blocco `[data-theme='...']` e una voce in `src/lib/theme.js`.

## Sincronizzazione con Supabase (5 minuti, gratis)

1. Crea un progetto su [supabase.com](https://supabase.com).
2. **SQL Editor** → incolla ed esegui `supabase/schema.sql` (e, per il poker online, anche `supabase/poker.sql`).
3. Copia l'URL del progetto (`https://xxxx.supabase.co`, in **Project Settings → Data API** o dal tasto **Connect**) e la chiave pubblica (**Project Settings → API Keys**: la *Publishable key* `sb_publishable_…`, oppure la vecchia *anon key*).
4. Nell'app: ⚙️ → *Sincronizzazione* → incolla URL e key, premi **Genera** per il codice stanza → **Salva e collega**.
5. Premi **Copia link invito** (oppure manda il **Biglietto** della serata, che contiene il link) e mandalo nel gruppo WhatsApp: chi lo apre è già collegato (il link contiene URL, chiave pubblica e codice stanza). Se qualcuno apre l'app senza il link (es. su iPhone dalla schermata Home), basta incollare il link in ⚙️ → *Hai ricevuto un link d'invito?*.

Nota: Supabase mette in pausa i progetti gratuiti dopo circa una settimana senza utilizzo; si riattivano dalla dashboard.

In alternativa pre-configura tutto con `.env` (vedi `.env.example`).

**Come gestisce i conflitti**: il documento è unico per stanza, ma l'app fa un merge per elemento (ultima modifica vince) a ogni sync (ogni 8s e a ogni modifica), quindi due persone che confermano la presenza insieme non si sovrascrivono. Le cancellazioni sono "soft".

**Traffico leggero**: ogni 8 secondi l'app chiede solo la data dell'ultima modifica della stanza (pochi byte) e riscarica i dati, foto comprese, solo quando qualcuno ha cambiato qualcosa.

**Sicurezza**: non c'è login; chi ha il link/codice stanza può leggere e scrivere. Va benissimo per un gruppo di amici, ma non pubblicare il link.

## Deploy e installazione

`dist/` è statico (base relativa): caricalo su Netlify, Vercel, Cloudflare Pages o GitHub Pages. Apri il link dal telefono → *Aggiungi a schermata Home* e diventa un'app (offline grazie al service worker).

## Struttura dati

```jsonc
{
  "players":  [{ "id", "name", "emoji", "photo"?, "t", "del"? }],   // photo = data URL WebP/JPEG 160×160
  "nextNight": { "id", "title", "date", "hostId", "address", "buyIn", "rebuyAllowed", "rebuyCost", "maxSeats",
                 "rsvp": { "<playerId>": { "v": "in|out", "t", "torn"?, "tornBy"? } },   // torn = ora dello strappo
                 "bring": [{ "id", "label", "by", "t", "del"? }], "ticketAt"?, "ticketBy"?, "closed" },
  "nights":   [{ "id", "title", "date", "host", "buyIn", "rebuyCost",
                 "entries": [{ "playerId", "rebuys", "payout", "position" }],
                 "pacchi": ["playerId"], "nextId"?, "address"?, "torn"?: { "<playerId>": ora }, "t", "del"? }]
}
```
Saldo di una serata = `payout − buyIn − rebuys × rebuyCost`. `t` è il timestamp dell'ultima modifica usato dal merge.

## Note

- I font (Anton, DM Sans) sono inclusi nel pacchetto: nessuna richiesta a server esterni.
- I suoni sono sintetizzati con WebAudio (nessun file): su iOS partono dopo il primo tocco.
- Rigenera le icone con `npm run icons` (richiede Playwright).
