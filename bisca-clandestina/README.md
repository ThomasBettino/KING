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

- **Serata**: biglietto con data/ora, host + bottone Google Maps, buy-in, rebuy, posti; **Ci sono / Pacco** live, lista confermati/paccari/silenziosi, checklist "chi porta cosa", invito WhatsApp.
- **Classifica**: ordinabile per **Saldo €** o **Punti** (N − posizione + 1, +2 al vincitore); serate, vittorie, podii, ultimi posti, Re del Rebuy, pacchi, storico modificabile. Ogni giocatore ha il tasto **Gufa** (trash talk + pioggia di emoji + WhatsApp). Da qui si inseriscono i **risultati serata**: partecipanti, rebuy, incasso, posizione (automatica dall'incasso o a mano), preset di spartizione del piatto, controllo che i conti quadrino.
- **Timer**: bui configurabili, anello di avanzamento, suono a cambio livello (cash, gallo, drammatico…), schermo sempre acceso, continua anche in background.

**Registrazione e foto profilo**: tocca ❓ in alto a destra (o il riquadro "Chi sei?" in cima alla Serata). Se il tuo nome c'è già lo tocchi; se sei nuovo tocchi **Foto**, scegli un'immagine qualsiasi dal telefono, la sistemi (trascini per spostarla, pizzichi o usi la barra per ingrandirla), scrivi il nome e premi **Entra**. La foto diventa il tuo avatar ovunque: classifica, presenze, chi porta cosa, gufate. Per cambiarla o toglierla tocca la tua faccina in alto a destra (lì puoi anche scegliere un'emoji o cambiare nome). Chi organizza può mettere la foto anche agli amici da ⚙️ → *Giocatori*, toccando la faccina. Le foto vengono ritagliate e compresse sul telefono (160×160, pochi KB) e le vede tutto il gruppo.

**Guida**: al primo avvio si apre un tutorial a schede (registrazione con foto, Ci sono / Pacco, chi porta cosa, classifica e gufate, timer, cosa fa chi organizza). Si riapre da "Come funziona l'app?" in fondo alla scheda Serata o da ⚙️.

**Novità**: dopo ogni aggiornamento, chi apre l'app trova un pop-up con le novità che non ha ancora visto (una volta sola). Se l'app era già aperta, ad esempio ripresa dalla Home dell'iPhone, compare il pulsante **"C'è un aggiornamento"**: l'app confronta la sua versione con `version.json`, generato a ogni build. Tutte le novità sono in ⚙️ → **Novità**. Per annunciare una funzione nuova basta aggiungere una voce in cima a `src/lib/changelog.js`.

## Sulla schermata Home

- **iPhone**: apri il link con Safari → tasto **Condividi** (il quadrato con la freccia; su iOS recenti può stare nel menu **···** accanto all'indirizzo) → **Aggiungi alla schermata Home** → **Aggiungi**.
- **Android**: Chrome → menu **⋮** → **Installa app** / **Aggiungi a schermata Home**. Quando Chrome lo permette, in ⚙️ → **Sulla Home** c'è direttamente il pulsante **Installa l'app**.

La guida passo passo è in ⚙️ → **Sulla Home**. Su iPhone, finché l'app è aperta in Safari, in fondo alla scheda Serata c'è anche un promemoria.

Sull'iPhone l'app sulla Home ha una memoria separata da Safari. Per questo il link d'invito resta nell'indirizzo (`#join=…`), così l'icona se lo porta dietro. Se un'app appena installata parte vuota, la scheda Serata mostra il riquadro **"Collega l'app al gruppo"**: si incolla lì il link d'invito.

## Aspetto

⚙️ → **Aspetto** cambia tema: **Neon Notte** (default), **Velluto**, **Tavolo verde**. Ogni scheda ha il suo sfondo. I colori sono variabili CSS in `src/index.css`: per un tema nuovo basta aggiungere un blocco `[data-theme='...']` e una voce in `src/lib/theme.js`.

## Sincronizzazione con Supabase (5 minuti, gratis)

1. Crea un progetto su [supabase.com](https://supabase.com).
2. **SQL Editor** → incolla ed esegui `supabase/schema.sql`.
3. Copia l'URL del progetto (`https://xxxx.supabase.co`, in **Project Settings → Data API** o dal tasto **Connect**) e la chiave pubblica (**Project Settings → API Keys**: la *Publishable key* `sb_publishable_…`, oppure la vecchia *anon key*).
4. Nell'app: ⚙️ → *Sincronizzazione* → incolla URL e key, premi **Genera** per il codice stanza → **Salva e collega**.
5. Premi **Copia link invito** (o **Invita** sulla serata) e mandalo nel gruppo WhatsApp: chi lo apre è già collegato (il link contiene URL, chiave pubblica e codice stanza). Se qualcuno apre l'app senza il link (es. su iPhone dalla schermata Home), basta incollare il link in ⚙️ → *Hai ricevuto un link d'invito?*.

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
  "nextNight": { "id", "date", "hostId", "address", "buyIn", "rebuyAllowed", "rebuyCost", "maxSeats",
                 "rsvp": { "<playerId>": { "v": "in|out", "t" } },
                 "bring": [{ "id", "label", "by", "t", "del"? }], "closed" },
  "nights":   [{ "id", "date", "host", "buyIn", "rebuyCost",
                 "entries": [{ "playerId", "rebuys", "payout", "position" }],
                 "pacchi": ["playerId"], "t", "del"? }]
}
```
Saldo di una serata = `payout − buyIn − rebuys × rebuyCost`. `t` è il timestamp dell'ultima modifica usato dal merge.

## Note

- I font (Anton, DM Sans) sono inclusi nel pacchetto: nessuna richiesta a server esterni.
- I suoni sono sintetizzati con WebAudio (nessun file): su iOS partono dopo il primo tocco.
- Rigenera le icone con `npm run icons` (richiede Playwright).
