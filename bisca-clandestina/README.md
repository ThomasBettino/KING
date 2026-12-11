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

Tre schede:

- **Serata**: biglietto con data/ora, host + bottone Google Maps, buy-in, rebuy, posti; **Ci sono / Pacco** live, lista confermati/paccari/silenziosi, checklist "chi porta cosa", **biglietto d'ingresso** da mandare su WhatsApp.
- **Classifica**: ordinabile per **Saldo €** o **Punti** (N − posizione + 1, +2 al vincitore); serate, vittorie, podii, ultimi posti, Re del Rebuy, pacchi, storico modificabile. Ogni giocatore ha il tasto **Gufa** (trash talk + pioggia di emoji + WhatsApp). Da qui si inseriscono i **risultati serata**: partecipanti, rebuy, incasso, posizione (automatica dall'incasso o a mano), preset di spartizione del piatto, controllo che i conti quadrino.
- **Timer**: bui configurabili, anello di avanzamento, suono a cambio livello (cash, gallo, drammatico…), schermo sempre acceso, continua anche in background.

**Biglietto d'ingresso**: appena si crea la prossima serata si apre il biglietto da mandare al gruppo (si riapre dal tasto **Biglietto** sulla serata). **Manda su WhatsApp** prepara un'immagine 1080×1350 con titolo, data, ora, casa, indirizzo, buy-in e rebuy, più un messaggio con tutti i dettagli e il link all'app: si sceglie il gruppo e si invia. Dove il telefono non condivide immagini (es. dal computer) l'immagine si scarica e WhatsApp si apre con il testo. Da quel momento chi apre l'app trova il pop-up **"C'è un biglietto per te!"** con il suo biglietto personale (nome e numero) e i tasti Ci sono / Pacco; il pop-up compare una volta sola per serata. All'ingresso ogni persona **strappa il biglietto**: tira giù la parte di sotto oppure preme **Strappa: sono qui!**. Si può anche segnare l'arrivo di qualcun altro toccando il suo nome nella lista **Da strappare**. A tutti compare l'avviso "Marco ha strappato il biglietto: è alla serata!". I biglietti strappati restano nel profilo, nella collezione **I tuoi biglietti**, e in classifica si vede quanti ne ha ognuno. Un biglietto strappato per sbaglio si rimette a posto.

**Registrazione al primo avvio**: chi apre l'app per la prima volta trova una schermata a tutto schermo che chiede **nome** e poi **foto**. Se nel gruppo ci sono già dei nomi si parte da **"Chi sei?"** e basta toccare il proprio. Chi è nuovo scrive il nome: se c'è già, l'app lo segnala e si può toccare **Sono io**. Poi si sceglie un'immagine qualsiasi dal telefono e la si sistema: si trascina per spostarla, si pizzica o si usa la barra per ingrandirla. La foto si può saltare (*Salta, la metto dopo*); a chi è registrato senza foto l'app la chiede una volta. Se l'app si apre senza link d'invito, il primo passo chiede di incollarlo, oppure c'è *Non ho un link: organizzo io*. Se il collegamento non va compaiono **Riprova** e **Incolla un altro link**. L'ultima schermata porta anche alla guida per mettere l'app sulla Home.

**Foto profilo**: la foto diventa il tuo avatar ovunque: classifica, presenze, chi porta cosa, gufate. Per cambiarla o toglierla tocca la tua faccina in alto a destra (lì puoi anche scegliere un'emoji o cambiare nome). Chi organizza può mettere la foto anche agli amici da ⚙️ → *Giocatori*, toccando la faccina. Le foto vengono ritagliate e compresse sul telefono (160×160, pochi KB) e le vede tutto il gruppo.

**Guida**: al primo avvio, dopo la registrazione, si apre un tutorial a schede: profilo e foto, Ci sono / Pacco, il biglietto d'ingresso, chi porta cosa, classifica e gufate, timer, cosa fa chi organizza. Si riapre dal riquadro **Come funziona l'app** in fondo alla scheda Serata o da ⚙️.

**Novità**: dopo ogni aggiornamento, chi apre l'app trova un pop-up con le novità che non ha ancora visto (una volta sola). Se l'app era già aperta, ad esempio ripresa dalla Home dell'iPhone, compare il pulsante **"C'è un aggiornamento"**: l'app confronta la sua versione con `version.json`, generato a ogni build. Tutte le novità sono in ⚙️ → **Novità**. Per annunciare una funzione nuova basta aggiungere una voce in cima a `src/lib/changelog.js`.

## Sulla schermata Home

- **iPhone**: apri il link con Safari → tasto **Condividi** (il quadrato con la freccia; su iOS recenti può stare nel menu **···** accanto all'indirizzo) → **Aggiungi alla schermata Home** → **Aggiungi**.
- **Android**: Chrome → menu **⋮** → **Installa app** / **Aggiungi a schermata Home**. Quando Chrome lo permette, nella guida c'è direttamente il pulsante **Installa adesso**.

La guida passo passo si apre dal riquadro **Mettila sulla Home**, sempre in fondo alla scheda Serata, oppure da ⚙️ → **Sulla Home**. Ha due schede, **iPhone** e **Android**, e si apre già su quella del telefono in uso. Ogni passo ha una schermata disegnata con evidenziato il punto da toccare. In fondo c'è il tasto per copiare il link da mandare agli amici.

Sull'iPhone l'app sulla Home ha una memoria separata da Safari. Per questo il link d'invito resta nell'indirizzo (`#join=…`), così l'icona se lo porta dietro. Se un'app appena installata parte vuota, la registrazione chiede subito il link d'invito; c'è anche il riquadro **"Collega l'app al gruppo"** nella scheda Serata.

## Aspetto

⚙️ → **Aspetto** cambia tema: **Neon Notte** (default), **Velluto**, **Tavolo verde**. Ogni scheda ha il suo sfondo. I colori sono variabili CSS in `src/index.css`: per un tema nuovo basta aggiungere un blocco `[data-theme='...']` e una voce in `src/lib/theme.js`.

## Sincronizzazione con Supabase (5 minuti, gratis)

1. Crea un progetto su [supabase.com](https://supabase.com).
2. **SQL Editor** → incolla ed esegui `supabase/schema.sql`.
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
