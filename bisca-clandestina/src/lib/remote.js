// Sincronizzazione opzionale con Supabase via REST (nessuna dipendenza).
import { authToken, tokenMaybeExpired } from './auth.js';
// Tabella: public.rooms (id text pk, data jsonb, updated_at timestamptz) - vedi supabase/schema.sql

// Le chiavi "anon" legacy sono JWT (eyJ...) e vanno anche in Authorization;
// le nuove chiavi "sb_publishable_..." vanno solo nell'header apikey.
// Con un account (vedi auth.js) in Authorization va il token dell'account: così il server sa chi sei.
export const headers = (cfg, extra = {}) => {
  const tok = authToken(cfg);
  return {
    apikey: cfg.key,
    ...(tok ? { Authorization: `Bearer ${tok}` } : cfg.key.startsWith('eyJ') ? { Authorization: `Bearer ${cfg.key}` } : {}),
    'Content-Type': 'application/json',
    ...extra,
  };
};
// Accetta anche URL incollati senza https:// o con /rest/v1 in fondo
export const base = (cfg) => {
  const u = cfg.url.trim().replace(/\/+$/, '').replace(/\/rest\/v1$/, '');
  return /^https?:\/\//.test(u) ? u : `https://${u}`;
};

export const syncEnabled = (cfg) => !!(cfg && cfg.url && cfg.key && cfg.room);

// fetch con messaggi d'errore comprensibili durante la configurazione
async function call(url, opts) {
  let r;
  try {
    r = await fetch(url, opts);
  } catch {
    throw new Error("Non riesco a raggiungere Supabase: controlla l'URL del progetto e la connessione.");
  }
  if (r.ok) return r;
  if (r.status === 401) tokenMaybeExpired(); // token scaduto mentre il telefono dormiva: si rinnova
  const body = (await r.text()).slice(0, 160);
  if (r.status === 404 || /PGRST205|does not exist/.test(body)) throw new Error(`Tabella "rooms" non trovata: esegui lo script SQL nel progetto. (${r.status})`);
  if (/Invalid API key|No API key/i.test(body)) throw new Error(`Chiave non valida: ricopia la chiave pubblica del progetto. (${r.status})`);
  throw new Error(`Supabase ${r.status}: ${body}`);
}

const roomUrl = (cfg) => `${base(cfg)}/rest/v1/rooms?id=eq.${encodeURIComponent(cfg.room)}`;

/** Solo la data dell'ultima modifica della stanza: pochi byte, si può chiedere spesso. */
export async function stamp(cfg) {
  const r = await call(`${roomUrl(cfg)}&select=updated_at`, { headers: headers(cfg) });
  const rows = await r.json();
  return rows[0]?.updated_at || null;
}

/** Tutti i dati della stanza (foto comprese) + la data dell'ultima modifica. */
export async function pull(cfg) {
  const r = await call(`${roomUrl(cfg)}&select=data,updated_at`, { headers: headers(cfg) });
  const rows = await r.json();
  return { data: rows[0]?.data || null, stamp: rows[0]?.updated_at || null };
}

/** Salva i dati; ritorna la nuova data di modifica come la scrive il server. */
export async function push(cfg, data) {
  const r = await call(`${base(cfg)}/rest/v1/rooms?on_conflict=id&select=updated_at`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=representation' }),
    body: JSON.stringify({ id: cfg.room, data, updated_at: new Date().toISOString() }),
  });
  const rows = await r.json().catch(() => null);
  return (Array.isArray(rows) && rows[0]?.updated_at) || null;
}

// Link invito: contiene URL + anon key (pubbliche per design) + codice stanza.
export const inviteHash = (cfg) => `#join=${btoa(unescape(encodeURIComponent(JSON.stringify({ url: cfg.url, key: cfg.key, room: cfg.room }))))}`;
export function inviteLink(cfg) {
  return `${location.origin}${location.pathname}${inviteHash(cfg)}`;
}
export function parseInvite(hash) {
  const m = /[#&]join=([^&]+)/.exec(hash || '');
  if (!m) return null;
  try {
    const cfg = JSON.parse(decodeURIComponent(escape(atob(m[1]))));
    return cfg.url && cfg.key && cfg.room ? cfg : null;
  } catch {
    return null;
  }
}
