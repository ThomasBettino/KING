# I Ludopatici: note per chi sviluppa

- App React (Vite) + Tailwind + lucide-react in questa cartella. Dati in localStorage, sync opzionale con Supabase (vedi README).
- Test: `npm test` (logica pura: `scripts/test-logic.mjs`, e il motore del poker: `scripts/test-poker.mjs`). Build: `npm run build`.
- Poker online: `src/lib/poker/` (motore deterministico che rigioca il registro delle mosse, chiamate a Supabase, lobby e saldo),
  `src/components/poker/` (schermate), `supabase/poker.sql` (tabelle e funzioni: chi ha il progetto Supabase lo esegue una volta).
  Se cambi le regole in `engine.js`, i tavoli già giocati vengono rigiocati con le regole nuove: non cambiare il significato delle mosse esistenti.
  Script SQL: se lo cambi, alza `poker_version()` in `supabase/poker.sql` e `SERVER_V` in `src/lib/poker/room.js` (chi ha lo script vecchio vede il riquadro per aggiornarlo).
  Le regole nuove che hanno bisogno dello script nuovo valgono solo per i tavoli creati dopo (es. `cfg.askShow`, «fammi vedere»): i tavoli vecchi si rigiocano identici.
  Regali in euro a tutto il gruppo ("dai 20€ a tutti"): `GIFTS` in `src/lib/poker/ledger.js`, una riga per regalo (id nuovo, data); non togliere quelli già dati.
- Account (script SQL versione 3): `src/lib/auth.js` (email e password con Supabase Auth via REST, sessione e rinnovo del token), `src/lib/access.js`
  (versione dello script, «chi sei» nel gruppo), `src/components/Account.jsx` (Accedi / Registrati, «Chi sei?»), tabella `members` (gruppo, giocatore, account).
  Sul server non fidarti mai del giocatore mandato dal telefono: le funzioni lo prendono dall'account (`bisca__me`, `poker__me`) e le regole RLS di `rooms`
  (`bisca__can_read` / `bisca__can_write`) fanno scrivere le righe personali solo col proprio nome. Se aggiungi un tipo di riga in `rooms`, pensa a chi può scriverla.
- Chi è online e il Bar: `src/lib/presence.js` (battito ogni 30 s, bibite in `DRINKS`), disegni in `src/components/Drinks.jsx`, liste in `src/components/Online.jsx`.
  Le righe di presenza stanno nella stessa tabella `rooms` delle serate (id `<gruppo>~presenza~<giocatore>`): la sync delle serate deve continuare a leggere solo `id=eq.<gruppo>`.
- Chat del tavolo: `src/lib/chat.js` (righe `<gruppo>~chat~<tavolo>~<msg>` in `rooms`, audio dei vocali a parte in `~voce~`), `src/lib/voice.js` (microfono,
  codec IMA ADPCM a 16 kHz, riproduzione con un solo `<audio>`), `src/components/poker/Chat.jsx`. La tabella `rooms` non permette di cancellare:
  l'audio vecchio si svuota con un PATCH (`dropOldVoices`). Non usare MediaRecorder: iPhone e Android registrano in formati che l'altro non sempre suona.
- Chiamata del tavolo (telefonata dal vivo): `src/lib/call.js` (WebRTC, ognuno collegato con ognuno; una chiamata alla volta, vive anche fuori dal tavolo),
  `src/components/poker/Call.jsx` (tasto 📞, foglio, microfono accanto al nome, barra verde in `App.jsx`). Righe in `rooms` sotto `<gruppo>~chat~!call~<tavolo>~`
  (`in~<pid>` = sono in chiamata, `to~<a>~<da>~<msg>` = offerta/risposta): stanno sotto `chat~` perché il server v3 controlla `data.pid` = chi scrive,
  e chi legge scarta le righe col pid dell'id diverso da `data.pid` (`cleanEntry`/`cleanSignal`). "!call" non è mai un id di tavolo: `readChat` non le vede.
  STUN pubblici più il «server di appoggio» TURN del gruppo, se impostato: riga `<gruppo>~turn` (`{ servers: [{ urls, username, credential }] }`, la scrive
  chiunque del gruppo dal foglio della chiamata dopo `testTurn`; arriva anche a chiamata iniziata perché la query del giro la legge). `parseTurnInput` accetta
  host:porta, indirizzi turn:/turns: o il pezzo «iceServers» incollato; la porta 53 si scarta. Per provare altri STUN: localStorage `bisca.v1.ice`.
  In chiamata la chat non registra vocali.
- Chi deve a chi: `src/lib/poker/settle.js` (conto a fine partita, righe `<gruppo>~pagato~<tavolo>~<chi paga>~<chi riceve>` in `rooms`), `src/components/poker/Settle.jsx`.
  Non cambiare l'algoritmo di `settleTable`: i segni «pagato» sono legati alle coppie chi paga → chi riceve. Vale per i tavoli finiti dopo `SETTLE_FROM`.
- Puntate al tavolo: fiches e tasti veloci in `src/lib/poker/bets.js` (solo interfaccia: partono le solite mosse bet/raise/call/allin), disegni in `Cards.jsx`.
  Le fiches seguono la leggenda del gruppo (`CHIP_VALUES`: 10.000 nera, 5.000 verde, 1.000 blu, 500 rossa, 100 bianca coi bordi blu); sotto le 100 non ci sono
  fiches, quindi le pile si disegnano con `pileChips` (il resto diventa una bianca in più: l'importo esatto è sempre scritto accanto).
  Le pile di fiches sul panno occupano `CHIP_W`×`CHIP_H` in `layout.js` (rimpicciolite col tavolo pieno): se le ingrandisci, ricontrolla che non coprano posti e carte.
- Deploy: merge su `master` → GitHub Actions (`.github/workflows/deploy-pages.yml` nella radice del repo) pubblica su GitHub Pages.
- Testi dell'interfaccia in italiano, tono goliardico.

## Ogni novità va annunciata

Quando aggiungi o cambi qualcosa che gli utenti vedono, aggiungi una voce **in cima** a `src/lib/changelog.js`
con `v` = ultima versione + 1 (titolo + righe `{ icon, title, text, action? }`).
Chi apre l'app dopo l'aggiornamento trova il pop-up "Novità" con le voci che non ha ancora visto;
chi ha l'app già aperta vede il pulsante "C'è un aggiornamento" (controllo su `version.json`) e, ricaricando, il pop-up.
