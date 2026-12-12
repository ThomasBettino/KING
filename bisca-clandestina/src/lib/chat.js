// La chat del tavolo: messaggi scritti e vocali.
//
// Come le presenze, sta nella tabella "rooms" delle serate (nessuno script SQL in più), una riga per messaggio:
//   "<gruppo>~chat~<tavolo>~<msg>"  data { pid, name, k: 't', text }  oppure  { pid, name, k: 'v', dur, w }
//   "<gruppo>~voce~<tavolo>~<msg>"  data { a, n, r }: l'audio di un vocale (vedi voice.js)
// L'ora di ogni messaggio è quella del server (updated_at = now() quando la riga entra): a ogni giro si
// leggono solo i messaggi nuovi, e l'audio si scarica solo quando qualcuno preme play.
// La tabella non permette di cancellare: i vocali più vecchi di 30 giorni vengono svuotati ({}), il testo resta.

import { useEffect, useSyncExternalStore } from 'react';
import { base, headers } from './remote.js';
import { serverNow } from './presence.js';
import { encodeVoice, decodeVoice, keepVoice, stopVoice } from './voice.js';

export const MAX_TEXT = 280;
export const CHAT_LIMIT = 80; // messaggi letti all'apertura (i più recenti)
const KEEP = 200; // messaggi tenuti in memoria
const POLL_OPEN = 2500; // ogni quanto si controlla con la chat aperta
const POLL_IDLE = 5000; // e con la chat chiusa (servono gli avvisi)
const OVERLAP_MS = 10000; // si rilegge un po' indietro: righe entrate quasi insieme
export const VOICE_KEEP_MS = 30 * 24 * 60 * 60 * 1000;

/** Le frasi pronte, per chi non ha voglia di scrivere con le carte in mano */
export const QUICK = ['Muoviti! ⏰', 'Che culo! 🍀', 'Bluff! 🤥', 'Ben giocata 👏', 'Ahahah 😂', 'Torno subito 🚽'];

/* ───────────── logica pura (testata in scripts/test-logic.mjs) ───────────── */

export const chatPrefix = (room, tid) => `${room}~chat~${tid}~`;
export const voiceRowId = (room, tid, mid) => `${room}~voce~${tid}~${mid}`;
export const newMid = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7).padEnd(5, '0')}`;

/**
 * Filtro "like" di PostgREST per gli id che iniziano con prefix: \ % _ diventano letterali; * (che
 * PostgREST trasforma sempre in %) diventa _ e il controllo esatto si fa poi con startsWith.
 */
export const likePattern = (prefix) => `${prefix.replace(/[\\%_]/g, (c) => `\\${c}`).replace(/\*/g, '_')}*`;

/** Le date del server (anche con i microsecondi) in millisecondi */
export const serverMs = (iso) => (typeof iso === 'string' ? Date.parse(iso.replace(/(\.\d{3})\d+/, '$1')) : NaN);

const str = (s, n) => (typeof s === 'string' ? s.slice(0, n) : '');
/** Un messaggio letto dal server, ripulito (null se non è valido) */
export function cleanMsg(d) {
  if (!d || typeof d !== 'object' || typeof d.pid !== 'string' || !d.pid) return null;
  const who = { pid: d.pid.slice(0, 64), name: str(d.name, 40) };
  if (d.k === 't') {
    const text = str(d.text, MAX_TEXT).trim();
    return text ? { ...who, k: 't', text } : null;
  }
  if (d.k === 'v' && Number.isFinite(d.dur) && d.dur > 0) return { ...who, k: 'v', dur: Math.min(d.dur, 60), w: str(d.w, 40).replace(/[^0-9]/g, '') };
  return null;
}

/** Una riga della tabella → messaggio { id, t (ora del server), ...cleanMsg } */
export function rowToMsg(row, prefix) {
  if (!row || typeof row.id !== 'string' || !row.id.startsWith(prefix)) return null;
  const id = row.id.slice(prefix.length);
  const t = serverMs(row.updated_at);
  const m = cleanMsg(row.data);
  return id && m && Number.isFinite(t) ? { id, t, ...m } : null;
}

const byTime = (a, b) => a.t - b.t || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
/** Unisce i messaggi arrivati a quelli già visti (quelli del server vincono sulle copie locali) */
export function mergeMsgs(old, rows, keep = KEEP) {
  if (!rows.length) return old;
  const map = new Map(old.map((m) => [m.id, m]));
  for (const r of rows) map.set(r.id, r);
  const out = [...map.values()].sort(byTime);
  return out.length > keep ? out.slice(out.length - keep) : out;
}

/** Quanti messaggi degli altri dopo l'ultima lettura */
export const unreadOf = (msgs, me, readAt) => msgs.reduce((n, m) => n + (m.pid !== me && !m.local && m.t > readAt ? 1 : 0), 0);

/* ───────────── chiamate a Supabase ───────────── */

async function get(cfg, query) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?${query}`, { headers: headers(cfg), cache: 'no-store' });
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
  return r.json();
}

/** I messaggi di un tavolo: gli ultimi CHAT_LIMIT, o solo quelli dopo since (ora del server, ms) */
export async function readChat(cfg, tid, since = 0) {
  const pre = chatPrefix(cfg.room, tid);
  let q = `id=like.${encodeURIComponent(likePattern(pre))}&select=id,data,updated_at&order=updated_at.desc&limit=${CHAT_LIMIT}`;
  if (since) q += `&updated_at=gt.${encodeURIComponent(new Date(since).toISOString())}`;
  const rows = await get(cfg, q);
  return (Array.isArray(rows) ? rows : []).map((x) => rowToMsg(x, pre)).filter(Boolean);
}

/** Scrive una riga nuova. Se c'è già (un invio ripetuto dopo un errore di rete) va bene lo stesso. */
export async function insertRow(cfg, id, data) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'return=minimal' }),
    body: JSON.stringify({ id, data }),
  });
  if (!r.ok && r.status !== 409) throw new Error(`Supabase ${r.status}`);
}

/** L'audio di un vocale, pronto da ascoltare: { pcm, rate } (null se è scaduto) */
export async function readVoice(cfg, tid, mid) {
  const rows = await get(cfg, `id=eq.${encodeURIComponent(voiceRowId(cfg.room, tid, mid))}&select=data`);
  return decodeVoice(Array.isArray(rows) && rows[0] ? rows[0].data : null);
}

/** Svuota l'audio dei vocali del gruppo più vecchi di VOICE_KEEP_MS (il messaggio resta) */
export async function dropOldVoices(cfg, now = Date.now()) {
  const pre = `${cfg.room}~voce~`;
  const cut = encodeURIComponent(new Date(now - VOICE_KEEP_MS).toISOString());
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?id=like.${encodeURIComponent(likePattern(pre))}&updated_at=lt.${cut}&data=neq.%7B%7D`, {
    method: 'PATCH',
    headers: headers(cfg, { Prefer: 'return=minimal' }),
    body: JSON.stringify({ data: {} }),
  });
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
}

/* ───────────── lo store: la chat del tavolo aperto ───────────── */

const LS_READ = 'bisca.v1.chatRead'; // { tavolo: ora del server dell'ultimo messaggio letto }
function loadRead() {
  try {
    const o = JSON.parse(localStorage.getItem(LS_READ));
    return o && typeof o === 'object' ? o : {};
  } catch {
    return {};
  }
}
function saveRead(tid, t) {
  try {
    const o = loadRead();
    o[tid] = t;
    const keys = Object.keys(o);
    if (keys.length > 40) keys.sort((a, b) => o[a] - o[b]).slice(0, keys.length - 40).forEach((k) => delete o[k]);
    localStorage.setItem(LS_READ, JSON.stringify(o));
  } catch {
    /* pazienza */
  }
}

const blank = () => ({ tid: null, msgs: [], ready: false, error: null, readAt: 0 });
const OFF = Object.freeze(blank());
let st = blank();
const subs = new Set();
function set(patch) {
  st = { ...st, ...patch };
  for (const f of subs) f();
}
const subscribe = (f) => {
  subs.add(f);
  return () => subs.delete(f);
};
const snapshot = () => st;
/** Lo stato della chat (per i test e per chi non usa React) */
export const chatSnapshot = snapshot;

let cur = null; // { cfg, tid }: la chat accesa (null = spenta)
let cursor = 0; // ora del server dell'ultimo messaggio letto dal server
let timer = null;
let busy = false;
let again = false;
let open = false;
const cleaned = new Set(); // gruppi in cui i vocali vecchi sono già stati svuotati (una volta a sessione)
const visible = () => typeof document === 'undefined' || document.visibilityState === 'visible';

async function poll() {
  clearTimeout(timer);
  timer = null;
  const c = cur;
  if (!c || !visible()) return;
  if (busy) {
    again = true;
    return;
  }
  busy = true;
  try {
    const rows = await readChat(c.cfg, c.tid, cursor ? cursor - OVERLAP_MS : 0);
    if (cur !== c) return;
    for (const r of rows) cursor = Math.max(cursor, r.t);
    set({ msgs: mergeMsgs(st.msgs, rows), ready: true, error: null });
    if (open) markRead();
  } catch (e) {
    if (cur === c) set({ error: e.message || 'Connessione assente' });
  } finally {
    busy = false;
    // "again" può averlo chiesto anche la chat di un altro tavolo, aperta mentre questa leggeva
    if (again) {
      again = false;
      timer = setTimeout(poll, 0);
    } else if (cur) schedule();
  }
}

function schedule() {
  clearTimeout(timer);
  timer = cur && visible() ? setTimeout(poll, open ? POLL_OPEN : POLL_IDLE) : null;
}

function onVisibility() {
  if (cur && visible()) poll();
}

/** Accende la chat di un tavolo (una sola alla volta) */
export function startChat(cfg, tid) {
  if (cur && cur.tid === tid && cur.cfg === cfg) return;
  stopChat();
  cur = { cfg, tid };
  cursor = 0;
  set({ ...blank(), tid, readAt: Number(loadRead()[tid]) || 0 });
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibility);
  poll();
}

export function stopChat() {
  clearTimeout(timer);
  timer = null;
  cur = null;
  open = false;
  stopVoice();
  if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibility);
}

/** La chat è a schermo: si controlla più spesso e i messaggi risultano letti */
export function setChatOpen(on) {
  open = on;
  if (on) markRead();
  if (cur && !busy) schedule();
  // la prima volta che qualcuno apre la chat: via l'audio dei vocali vecchi del gruppo
  const key = cur && `${base(cur.cfg)}|${cur.cfg.room}`;
  if (on && key && !cleaned.has(key)) {
    cleaned.add(key);
    dropOldVoices(cur.cfg).catch(() => cleaned.delete(key));
  }
}

export function markRead() {
  const last = st.msgs.reduce((t, m) => (m.local ? t : Math.max(t, m.t)), st.readAt);
  if (last > st.readAt) {
    set({ readAt: last });
    if (st.tid) saveRead(st.tid, last);
  }
}

function patchMsg(id, patch) {
  set({ msgs: st.msgs.map((m) => (m.id === id ? { ...m, ...patch } : m)) });
}

async function deliver(c, mid) {
  const m = st.msgs.find((x) => x.id === mid);
  if (!m || !m.local) return;
  patchMsg(mid, { state: 'sending' });
  try {
    if (m.voice) await insertRow(c.cfg, voiceRowId(c.cfg.room, c.tid, mid), m.voice); // prima l'audio, poi il messaggio
    await insertRow(c.cfg, chatPrefix(c.cfg.room, c.tid) + mid, m.data);
    if (cur !== c) return;
    patchMsg(mid, { state: 'sent' });
    poll();
  } catch {
    if (cur === c) patchMsg(mid, { state: 'failed' });
  }
}

function addLocal(who, data, voice) {
  const c = cur;
  if (!c || !who || !who.pid) return null;
  const mid = newMid();
  const full = { pid: who.pid, name: str(who.name, 40), ...data };
  set({ msgs: mergeMsgs(st.msgs, [{ id: mid, t: serverNow(), ...full, local: true, state: 'sending', data: full, voice }]) });
  deliver(c, mid);
  return mid;
}

/** Manda un messaggio scritto. who: { pid, name } */
export function sendText(text, who) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim().slice(0, MAX_TEXT);
  return clean ? addLocal(who, { k: 't', text: clean }) : null;
}

/** Manda un vocale preparato con prepareVoice (voice.js) */
export function sendVoice(v, who) {
  if (!v || !cur) return null;
  const mid = addLocal(who, { k: 'v', dur: Math.round(v.dur * 10) / 10, w: v.wave }, encodeVoice(v));
  if (mid) keepVoice(mid, v.pcm, v.rate); // il mio lo riascolto subito, senza scaricarlo
  return mid;
}

/** Riprova un messaggio non partito */
export function retryMsg(mid) {
  if (cur) deliver(cur, mid);
}

/** Per playVoice (voice.js): scarica e decodifica l'audio di un vocale */
export function voiceLoader(mid) {
  const c = cur;
  return () => (c ? readVoice(c.cfg, c.tid, mid) : Promise.resolve(null));
}

/* ───────────── React ───────────── */

/** La chat del tavolo tid (accesa solo se on: gruppo collegato e tavolo esistente) */
export function useTableChat(cfg, tid, on) {
  useEffect(() => {
    if (!on) return undefined;
    startChat(cfg, tid);
    return () => stopChat();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, cfg.url, cfg.key, cfg.room, tid]);
  const snap = useSyncExternalStore(subscribe, snapshot);
  return on && snap.tid === tid ? snap : OFF;
}
