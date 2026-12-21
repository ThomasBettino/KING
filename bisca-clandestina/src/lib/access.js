// Chi può entrare nel gruppo e con che nome. Con lo script SQL versione 3 il server vuole un account
// (email e password) e sa a quale giocatore del gruppo è legato; prima della versione 3 si entra come una volta.

import { projectBase, authToken } from './auth.js';

export const AUTH_V = 3; // da questa versione dello script SQL servono gli account
const LS_V = 'bisca.v1.serverV'; // { url, v }: per non aspettare la rete a ogni apertura
const LS_MEMBER = 'bisca.v1.member'; // { url, room, user, pid }

const readLS = (k) => {
  try {
    return JSON.parse(localStorage.getItem(k));
  } catch {
    return null;
  }
};
const writeLS = (k, v) => {
  try {
    if (v == null) localStorage.removeItem(k);
    else localStorage.setItem(k, JSON.stringify(v));
  } catch {
    /* pazienza */
  }
};

/**
 * In che punto sei:
 * 'local' (niente gruppo online) · 'checking' (sto chiedendo al server) · 'open' (server vecchio: si entra come prima)
 * 'login' (serve l'account) · 'claim' (account ok, scegli chi sei nel gruppo) · 'ok' (dentro, con il tuo giocatore)
 */
export function accessStatus({ enabled, serverV, session, member }) {
  if (!enabled) return 'local';
  if (serverV == null) return 'checking';
  if (serverV < AUTH_V) return 'open';
  if (!session) return 'login';
  if (member === undefined) return 'checking';
  return member ? 'ok' : 'claim';
}

/* ───────────── versione dello script sul server ───────────── */

export const cachedServerV = (cfg) => {
  const c = readLS(LS_V);
  return c && cfg && c.url === cfg.url && Number.isFinite(c.v) ? c.v : null;
};

/** La versione dello script SQL del gruppo (0 se il poker non è ancora attivato). Si chiede senza account. */
export async function fetchServerV(cfg) {
  const h = { apikey: cfg.key, 'Content-Type': 'application/json', ...(cfg.key.startsWith('eyJ') ? { Authorization: `Bearer ${cfg.key}` } : {}) };
  let r;
  try {
    r = await fetch(`${projectBase(cfg.url)}/rest/v1/rpc/poker_version`, { method: 'POST', headers: h, body: '{}' });
  } catch {
    throw new Error('Niente connessione con Supabase.');
  }
  if (r.status === 404) return save(cfg, 0);
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
  return save(cfg, Number(await r.json()) || 1);
}
function save(cfg, v) {
  writeLS(LS_V, { url: cfg.url, v });
  return v;
}

/* ───────────── il mio giocatore nel gruppo ───────────── */

export const cachedMember = (cfg, session) => {
  const m = readLS(LS_MEMBER);
  return m && session && m.url === cfg.url && m.room === cfg.room && m.user === session.user?.id ? { pid: m.pid } : undefined;
};
export const rememberMember = (cfg, session, pid) => writeLS(LS_MEMBER, pid && session ? { url: cfg.url, room: cfg.room, user: session.user?.id, pid } : null);

async function rpc(cfg, fn, args) {
  const tok = authToken(cfg);
  let r;
  try {
    r = await fetch(`${projectBase(cfg.url)}/rest/v1/rpc/${fn}`, {
      method: 'POST',
      headers: { apikey: cfg.key, 'Content-Type': 'application/json', ...(tok ? { Authorization: `Bearer ${tok}` } : {}) },
      body: JSON.stringify(args),
    });
  } catch {
    throw Object.assign(new Error('Niente connessione: riprova.'), { code: 'net' });
  }
  const j = await r.json().catch(() => null);
  if (!r.ok) throw Object.assign(new Error(j?.message || `Supabase ${r.status}`), { code: r.status === 401 ? 'auth' : 'rule', status: r.status });
  return j;
}

/** { me: pid|null, exists, claimed: [pid], players: [{ id, name, emoji, photo }] } */
export const groupStatus = (cfg) => rpc(cfg, 'bisca_status', { p_room: cfg.room });

/** "Questo sono io": lega l'account al giocatore pid (o a un giocatore nuovo con quel pid e nome) */
export const claimPlayer = (cfg, pid, name) => rpc(cfg, 'bisca_claim', { p_room: cfg.room, p_pid: pid, p_name: name || '' });
