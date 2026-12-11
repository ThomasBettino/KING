// Sincronizzazione opzionale con Supabase via REST (nessuna dipendenza).
// Tabella: public.rooms (id text pk, data jsonb, updated_at timestamptz) - vedi supabase/schema.sql

// Le chiavi "anon" legacy sono JWT (eyJ...) e vanno anche in Authorization;
// le nuove chiavi "sb_publishable_..." vanno solo nell'header apikey.
const headers = (cfg, extra = {}) => ({
  apikey: cfg.key,
  ...(cfg.key.startsWith('eyJ') ? { Authorization: `Bearer ${cfg.key}` } : {}),
  'Content-Type': 'application/json',
  ...extra,
});
// Accetta anche URL incollati senza https:// o con /rest/v1 in fondo
const base = (cfg) => {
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
  const body = (await r.text()).slice(0, 160);
  if (r.status === 404 || /PGRST205|does not exist/.test(body)) throw new Error(`Tabella "rooms" non trovata: esegui lo script SQL nel progetto. (${r.status})`);
  if (/Invalid API key|No API key/i.test(body)) throw new Error(`Chiave non valida: ricopia la chiave pubblica del progetto. (${r.status})`);
  throw new Error(`Supabase ${r.status}: ${body}`);
}

export async function pull(cfg) {
  const r = await call(`${base(cfg)}/rest/v1/rooms?id=eq.${encodeURIComponent(cfg.room)}&select=data`, { headers: headers(cfg) });
  const rows = await r.json();
  return rows[0]?.data || null;
}

export async function push(cfg, data) {
  await call(`${base(cfg)}/rest/v1/rooms?on_conflict=id`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
    body: JSON.stringify({ id: cfg.room, data, updated_at: new Date().toISOString() }),
  });
}

// Link invito: contiene URL + anon key (pubbliche per design) + codice stanza.
export function inviteLink(cfg) {
  const payload = btoa(unescape(encodeURIComponent(JSON.stringify({ url: cfg.url, key: cfg.key, room: cfg.room }))));
  return `${location.origin}${location.pathname}#join=${payload}`;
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
