// Poker online: chiamate a Supabase (registro delle mosse e funzioni di supabase/poker.sql).
// Niente SDK: fetch semplice, come la sincronizzazione delle serate (vedi ../remote.js).

import { base, headers } from '../remote.js';
import { MARKER_KINDS } from './ledger.js';

export class PokerError extends Error {
  /** code: conflict (mossa già scritta da un altro) | missing (manca lo script SQL) | auth | net | rule */
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

const enc = encodeURIComponent;

async function req(cfg, path, { method = 'GET', body } = {}) {
  let r;
  try {
    r = await fetch(`${base(cfg)}/rest/v1/${path}`, {
      method,
      headers: headers(cfg),
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: 'no-store',
    });
  } catch {
    throw new PokerError('net', 'Connessione assente');
  }
  const text = await r.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (r.ok) return data;
  const code = (data && data.code) || '';
  const msg = (data && (data.message || data.hint)) || `Errore ${r.status}`;
  if (r.status === 409 || code === '23505') throw new PokerError('conflict', msg);
  if (['PGRST202', 'PGRST205', '42P01', '42883'].includes(code) || r.status === 404) throw new PokerError('missing', msg);
  if (r.status === 401 || r.status === 403 || /api key/i.test(msg)) throw new PokerError('auth', msg);
  throw new PokerError('rule', msg);
}

export const rpc = (cfg, fn, args = {}) => req(cfg, `rpc/${fn}`, { method: 'POST', body: args });

const PAGE = 500;

/** Le mosse di un tavolo dopo `after` (tutte, anche se sono tante) */
export async function fetchLog(cfg, tid, after = -1) {
  const out = [];
  for (;;) {
    const from = out.length ? out[out.length - 1].seq : after;
    const rows = await req(cfg, `poker_log?tid=eq.${enc(tid)}&seq=gt.${from}&select=seq,kind,action,at&order=seq.asc&limit=${PAGE}`);
    out.push(...rows);
    if (rows.length < PAGE) return out;
  }
}

/** Le mosse "di contorno" di tutti i tavoli della stanza (da sinceMs, ora del server, se dato) */
export async function fetchMarkers(cfg, sinceMs = null) {
  const out = [];
  const since = sinceMs ? `&at=gte.${enc(new Date(sinceMs).toISOString())}` : '';
  for (let offset = 0; ; offset += PAGE) {
    const rows = await req(
      cfg,
      `poker_log?room=eq.${enc(cfg.room)}&kind=in.(${MARKER_KINDS.join(',')})${since}&select=tid,seq,kind,action,at&order=at.asc,tid.asc,seq.asc&limit=${PAGE}&offset=${offset}`
    );
    out.push(...rows);
    if (rows.length < PAGE) return out;
  }
}

/** Differenza tra l'orologio del server e quello del telefono (ms) */
export async function clockOffset(cfg) {
  const t0 = Date.now();
  const iso = await rpc(cfg, 'poker_now');
  const t1 = Date.now();
  return Date.parse(iso) - (t0 + t1) / 2;
}

export const P = {
  version: (cfg) => rpc(cfg, 'poker_version'),
  create: (cfg, tid, action) => rpc(cfg, 'poker_create', { p_room: cfg.room, p_tid: tid, p_action: action }),
  join: (cfg, tid, seq, pid, name, hash) => rpc(cfg, 'poker_join', { p_tid: tid, p_seq: seq, p_pid: pid, p_name: name, p_hash: hash }),
  act: (cfg, tid, seq, secret, action) => rpc(cfg, 'poker_act', { p_tid: tid, p_seq: seq, p_secret: secret, p_action: action }),
  sys: (cfg, tid, seq, action) => rpc(cfg, 'poker_sys', { p_tid: tid, p_seq: seq, p_action: action }),
  deal: (cfg, tid, seq, hand, pids) => rpc(cfg, 'poker_deal', { p_tid: tid, p_seq: seq, p_hand: hand, p_pids: pids }),
  hole: (cfg, tid, dseq, secret) => rpc(cfg, 'poker_hole', { p_tid: tid, p_dseq: dseq, p_secret: secret }),
  board: (cfg, tid, seq, dseq, n) => rpc(cfg, 'poker_board', { p_tid: tid, p_seq: seq, p_dseq: dseq, p_n: n }),
  show: (cfg, tid, seq, dseq, pids) => rpc(cfg, 'poker_show', { p_tid: tid, p_seq: seq, p_dseq: dseq, p_pids: pids }),
  mine: (cfg, tid, seq, dseq, secret) => rpc(cfg, 'poker_mine', { p_tid: tid, p_seq: seq, p_dseq: dseq, p_secret: secret }),
  rekey: (cfg, tid, seq, pid, hash) => rpc(cfg, 'poker_rekey', { p_tid: tid, p_seq: seq, p_pid: pid, p_hash: hash }),
};

/* ───────────── chiave segreta di questo telefono, per tavolo ───────────── */

const LS_KEYS = 'bisca.v1.pokerKeys';
const readKeys = () => {
  try {
    return JSON.parse(localStorage.getItem(LS_KEYS)) || {};
  } catch {
    return {};
  }
};
export const secretFor = (tid) => readKeys()[tid] || null;
export function saveSecret(tid, secret) {
  const k = readKeys();
  k[tid] = secret;
  try {
    localStorage.setItem(LS_KEYS, JSON.stringify(k));
  } catch {
    /* pieno: la chiave resta solo in memoria */
  }
}
const hex = (bytes) => [...bytes].map((x) => x.toString(16).padStart(2, '0')).join('');
export function randomHex(n = 32) {
  const b = new Uint8Array(n);
  crypto.getRandomValues(b);
  return hex(b);
}
export async function sha256hex(text) {
  if (!crypto?.subtle) throw new PokerError('rule', 'Questo browser non supporta la crittografia: apri l’app da https://');
  return hex(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))));
}
/** Dove questo telefono tiene le sue chiavi (i test ne usano uno finto per ogni giocatore) */
export const localKeys = { get: secretFor, set: saveSecret };

/** La chiave del tavolo (la stessa se c'è già: una risposta persa non deve cambiarla) e la sua impronta */
export async function keyFor(tid, { fresh = false, keys = localKeys } = {}) {
  let secret = fresh ? null : keys.get(tid);
  if (!secret) {
    secret = randomHex(32);
    keys.set(tid, secret);
  }
  return { secret, hash: await sha256hex(secret) };
}

export const newTid = () => `t${Date.now().toString(36)}${randomHex(4)}`;
