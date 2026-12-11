// Sincronizzazione opzionale con Supabase via REST (nessuna dipendenza).
// Tabella: public.rooms (id text pk, data jsonb, updated_at timestamptz) - vedi supabase/schema.sql

const headers = (cfg, extra = {}) => ({
  apikey: cfg.key,
  Authorization: `Bearer ${cfg.key}`,
  'Content-Type': 'application/json',
  ...extra,
});
const base = (cfg) => cfg.url.replace(/\/+$/, '');

export const syncEnabled = (cfg) => !!(cfg && cfg.url && cfg.key && cfg.room);

export async function pull(cfg) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?id=eq.${encodeURIComponent(cfg.room)}&select=data`, { headers: headers(cfg) });
  if (!r.ok) throw new Error(`Supabase ${r.status}: ${(await r.text()).slice(0, 120)}`);
  const rows = await r.json();
  return rows[0]?.data || null;
}

export async function push(cfg, data) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?on_conflict=id`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
    body: JSON.stringify({ id: cfg.room, data, updated_at: new Date().toISOString() }),
  });
  if (!r.ok) throw new Error(`Supabase ${r.status}: ${(await r.text()).slice(0, 120)}`);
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
