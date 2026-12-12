# I Ludopatici: note per chi sviluppa

- App React (Vite) + Tailwind + lucide-react in questa cartella. Dati in localStorage, sync opzionale con Supabase (vedi README).
- Test: `npm test` (logica pura: `scripts/test-logic.mjs`, e il motore del poker: `scripts/test-poker.mjs`). Build: `npm run build`.
- Poker online: `src/lib/poker/` (motore deterministico che rigioca il registro delle mosse, chiamate a Supabase, lobby e saldo),
  `src/components/poker/` (schermate), `supabase/poker.sql` (tabelle e funzioni: chi ha il progetto Supabase lo esegue una volta).
  Se cambi le regole in `engine.js`, i tavoli già giocati vengono rigiocati con le regole nuove: non cambiare il significato delle mosse esistenti.
  Regali in euro a tutto il gruppo ("dai 20€ a tutti"): `GIFTS` in `src/lib/poker/ledger.js`, una riga per regalo (id nuovo, data); non togliere quelli già dati.
- Chi è online e il Bar: `src/lib/presence.js` (battito ogni 30 s, bibite in `DRINKS`), disegni in `src/components/Drinks.jsx`, liste in `src/components/Online.jsx`.
  Le righe di presenza stanno nella stessa tabella `rooms` delle serate (id `<gruppo>~presenza~<giocatore>`): la sync delle serate deve continuare a leggere solo `id=eq.<gruppo>`.
- Deploy: merge su `master` → GitHub Actions (`.github/workflows/deploy-pages.yml` nella radice del repo) pubblica su GitHub Pages.
- Testi dell'interfaccia in italiano, tono goliardico.

## Ogni novità va annunciata

Quando aggiungi o cambi qualcosa che gli utenti vedono, aggiungi una voce **in cima** a `src/lib/changelog.js`
con `v` = ultima versione + 1 (titolo + righe `{ icon, title, text, action? }`).
Chi apre l'app dopo l'aggiornamento trova il pop-up "Novità" con le voci che non ha ancora visto;
chi ha l'app già aperta vede il pulsante "C'è un aggiornamento" (controllo su `version.json`) e, ricaricando, il pop-up.
