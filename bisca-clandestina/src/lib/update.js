// Accorgersi che è uscita una versione nuova anche se l'app è rimasta aperta
// (su iPhone l'app sulla Home spesso riprende da dove era, senza ricaricarsi).
/* global __BUILD__ */
export const BUILD = typeof __BUILD__ !== 'undefined' ? __BUILD__ : 'dev';

/** true se sul sito c'è una build diversa da quella che sta girando */
export async function newerBuildAvailable() {
  if (BUILD === 'dev') return false;
  try {
    const r = await fetch(`./version.json?t=${Date.now()}`, { cache: 'no-store' });
    if (!r.ok) return false;
    const j = await r.json();
    return !!j.build && j.build !== BUILD;
  } catch {
    return false;
  }
}
