# I Ludopatici: note per chi sviluppa

- App React (Vite) + Tailwind + lucide-react in questa cartella. Dati in localStorage, sync opzionale con Supabase (vedi README).
- Test: `npm test` (logica pura, `scripts/test-logic.mjs`). Build: `npm run build`.
- Deploy: merge su `master` → GitHub Actions (`.github/workflows/deploy-pages.yml` nella radice del repo) pubblica su GitHub Pages.
- Testi dell'interfaccia in italiano, tono goliardico.

## Ogni novità va annunciata

Quando aggiungi o cambi qualcosa che gli utenti vedono, aggiungi una voce **in cima** a `src/lib/changelog.js`
con `v` = ultima versione + 1 (titolo + righe `{ icon, title, text, action? }`).
Chi apre l'app dopo l'aggiornamento trova il pop-up "Novità" con le voci che non ha ancora visto;
chi ha l'app già aperta vede il pulsante "C'è un aggiornamento" (controllo su `version.json`) e, ricaricando, il pop-up.
