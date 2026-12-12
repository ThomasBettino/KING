// Chi è online e cosa beve.
//
// Ogni telefono con l'app aperta scrive ogni 30 secondi una riga nella tabella "rooms", la stessa
// delle serate (nessuno script SQL in più):
//   id   "<codice del gruppo>~presenza~<id del giocatore>"
//   data { at, off, drink: { id, at } }
// "at" è l'ora del server se il poker è attivo (poker_now), se no quella del telefono.
// Quando l'app va in secondo piano scrive off: true. Chi legge non si fida degli orologi dei
// telefoni: conta quando vede cambiare "at" (vedi observe), così un'ora sballata non sballa niente.

import { useEffect, useSyncExternalStore } from 'react';
import { base, headers, syncEnabled } from './remote.js';
import { clockOffset } from './poker/api.js';

export const BEAT_MS = 30000; // ogni quanto dico "ci sono"
export const ONLINE_MS = 75000; // nessun segnale da più di così: offline
export const DRINK_MS = 4 * 60 * 60 * 1000; // la bibita resta al posto per 4 ore
const CLOCK_MS = 10 * 60 * 1000; // ogni quanto si ricontrolla l'ora del server

/** Il listino del Bar (i disegni sono in components/Drinks.jsx) */
export const DRINKS = [
  { id: 'birra', name: 'Birra', the: 'la birra', emoji: '🍺', note: 'bionda e ghiacciata', served: 'Ecco la tua birra!', act: 'si stappa una birra' },
  { id: 'vino', name: 'Vino', the: 'il vino', emoji: '🍷', note: 'rosso della casa', served: 'Ecco il tuo calice di rosso!', act: 'si versa un calice di rosso' },
  { id: 'coca', name: 'Coca', the: 'la coca', emoji: '🥤', note: 'con ghiaccio e cannuccia', served: 'Ecco la tua coca, con ghiaccio!', act: 'si prende una coca col ghiaccio' },
  { id: 'acqua', name: 'Acqua', the: 'l’acqua', emoji: '💧', note: 'per chi guida', served: 'Ecco la tua acqua!', act: 'va ad acqua: stasera si fa sul serio' },
  { id: 'te', name: 'Tè', the: 'il tè', emoji: '🍵', note: 'caldo, come dalla nonna', served: 'Ecco il tuo tè: occhio che scotta!', act: 'si fa un tè, come dalla nonna' },
];
export const drinkById = (id) => DRINKS.find((d) => d.id === id) || null;

/* ───────────── logica pura (testata in scripts/test-logic.mjs) ───────────── */

const SEP = '~presenza~';
export const presenceId = (room, pid) => `${room}${SEP}${pid}`;

const isNum = Number.isFinite;
const cleanDrink = (d) => (d && typeof d === 'object' && isNum(d.at) ? { id: drinkById(d.id) ? d.id : null, at: d.at } : null);
/** Una riga letta dal server, ripulita (null se non è una riga di presenza valida) */
export const cleanRow = (d) => (d && typeof d === 'object' && isNum(d.at) ? { at: d.at, off: !!d.off, drink: cleanDrink(d.drink) } : null);

/**
 * Quando ho visto "muoversi" ognuno (ora stimata del server, come now).
 * Se "at" cambia tra due controlli, quel telefono ha scritto dopo il controllo precedente: lo conto
 * visto non prima di allora, qualunque ora segni il suo orologio. Alla prima occhiata mi fido di "at",
 * ma mai nel futuro. prev: { pid: { at, seenAt } }, rows: { pid: riga }, asked: giocatori chiesti,
 * polledAt: quando è andato a buon fine il controllo precedente (0 = mai).
 */
export function observe(prev, rows, asked, now, polledAt = 0) {
  const next = {};
  for (const pid of asked) {
    const r = rows[pid];
    const p = prev[pid];
    if (!r) next[pid] = { at: null, seenAt: null };
    else if (p && p.at === r.at) next[pid] = p;
    else {
      const guess = Math.min(now, r.at);
      next[pid] = { at: r.at, seenAt: p && polledAt ? Math.max(guess, polledAt) : guess };
    }
  }
  return next;
}

/** La bibita, se è ancora sul tavolo */
export const liveDrink = (d, now) => (d && d.id && drinkById(d.id) && now - d.at < DRINK_MS ? d : null);

/** Online, ultima volta visto (per "visto 5 min fa") e bibita di un giocatore */
export function statusOf(row, seen, now) {
  if (!row) return { online: false, lastAt: null, drink: null };
  const online = !row.off && seen?.seenAt != null && now - seen.seenAt < ONLINE_MS;
  const lastAt = online ? now : Math.max(Math.min(row.at, now), seen?.seenAt ?? -Infinity);
  return { online, lastAt, drink: liveDrink(row.drink, now) };
}

/** "visto 5 min fa", "visto ieri alle 23:10"... */
export function seenLabel(lastAt, now) {
  if (lastAt == null) return 'non ancora visto';
  const m = Math.floor((now - lastAt) / 60000);
  if (m < 1) return 'visto poco fa';
  if (m < 60) return `visto ${m} min fa`;
  const h = Math.floor(m / 60);
  if (h < 6) return `visto ${h} ${h === 1 ? 'ora' : 'ore'} fa`;
  const day = (t) => new Date(t).setHours(0, 0, 0, 0);
  const days = Math.round((day(now) - day(lastAt)) / 86400000);
  const hm = new Date(lastAt).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });
  if (days <= 0) return `visto oggi alle ${hm}`;
  if (days === 1) return `visto ieri alle ${hm}`;
  if (days < 7) return `visto ${days} giorni fa`;
  return `visto il ${new Date(lastAt).toLocaleDateString('it-IT', { day: 'numeric', month: 'short' })}`;
}

/* ───────────── chiamate a Supabase ───────────── */

/** Scrive la mia riga (keepalive: parte anche mentre l'app si chiude) */
export async function writePresence(cfg, pid, data, { keepalive = false } = {}) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?on_conflict=id`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
    body: JSON.stringify({ id: presenceId(cfg.room, pid), data, updated_at: new Date().toISOString() }),
    keepalive,
  });
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
}

/** Le righe dei giocatori indicati: { pid: riga } (chi non ha ancora aperto l'app nuova non c'è) */
export async function readPresence(cfg, pids) {
  if (!pids.length) return {};
  const quoted = (s) => `"${s.replace(/(["\\])/g, '\\$1')}"`;
  const list = pids.map((p) => encodeURIComponent(quoted(presenceId(cfg.room, p)))).join(',');
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?id=in.(${list})&select=id,data`, { headers: headers(cfg), cache: 'no-store' });
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
  const rows = await r.json();
  const pre = presenceId(cfg.room, '');
  const out = {};
  for (const x of Array.isArray(rows) ? rows : []) {
    const row = typeof x?.id === 'string' && x.id.startsWith(pre) ? cleanRow(x.data) : null;
    if (row) out[x.id.slice(pre.length)] = row;
  }
  return out;
}

/* ───────────── il motore: un battito ogni 30 secondi finché l'app è aperta ───────────── */

const LS_DRINK = 'bisca.v1.drink'; // la mia bibita: { pid, id, at }
function loadDrink() {
  try {
    const d = JSON.parse(localStorage.getItem(LS_DRINK));
    const c = cleanDrink(d);
    return c && typeof d.pid === 'string' ? { pid: d.pid, ...c } : null;
  } catch {
    return null;
  }
}
function saveDrink(d) {
  try {
    localStorage.setItem(LS_DRINK, JSON.stringify(d));
  } catch {
    /* pazienza: resta in memoria */
  }
}

const blank = (key = '') => ({ key, me: null, rows: {}, seen: {}, polledAt: 0, drink: null, ready: false, error: null });
let st = { ...blank(), drink: loadDrink() };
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

let cfgNow = null; // gruppo collegato (null = motore spento)
let pidsNow = []; // giocatori del gruppo
let offset = 0; // ora del server - ora del telefono
let clockAt = 0;
let timer = null;
let lastTick = 0;
let lastBeat = 0;
let busy = false;
let again = false; // qualcuno ha chiesto un controllo mentre ne era già in corso uno
const wants = []; // ogni quanto vogliono aggiornarsi i componenti a schermo

/** Ora del server (stimata) */
export const serverNow = () => Date.now() + offset;
const keyOf = (cfg) => `${base(cfg)}|${cfg.room}`;
const visible = () => typeof document === 'undefined' || document.visibilityState === 'visible';

function send(cfg, { off = false, keepalive = false } = {}) {
  const me = st.me;
  if (!me) return Promise.resolve();
  lastBeat = Date.now();
  const d = st.drink && st.drink.pid === me ? { id: st.drink.id, at: st.drink.at } : null;
  return writePresence(cfg, me, { at: serverNow(), off, drink: d }, { keepalive }).catch(() => {});
}

async function poll(cfg) {
  const asked = [...new Set([...pidsNow, st.me].filter(Boolean))];
  try {
    const rows = await readPresence(cfg, asked);
    if (cfgNow !== cfg) return;
    const now = serverNow();
    // la mia bibita scelta da un altro telefono (o tolta): vale l'ultima
    let drink = st.drink;
    const remote = st.me ? rows[st.me]?.drink : null;
    if (remote && (!drink || drink.pid !== st.me || remote.at > drink.at)) {
      drink = { pid: st.me, ...remote };
      saveDrink(drink);
    }
    set({ rows, seen: observe(st.seen, rows, asked, now, st.polledAt), polledAt: now, drink, ready: true, error: null });
  } catch (e) {
    if (cfgNow === cfg) set({ error: e.message || 'Connessione assente' });
  }
}

async function tick() {
  clearTimeout(timer);
  timer = null;
  const cfg = cfgNow;
  if (!cfg || !visible()) return;
  if (busy) {
    again = true;
    return;
  }
  busy = true;
  lastTick = Date.now();
  try {
    if (Date.now() - clockAt > CLOCK_MS) {
      clockAt = Date.now();
      try {
        const o = await clockOffset(cfg);
        if (isNum(o) && Math.abs(o) < 86400000) offset = o;
      } catch {
        /* poker non attivato: va bene l'ora del telefono */
      }
    }
    await poll(cfg);
    // si scrive solo dopo aver letto: la prima volta così non si cancella la bibita scelta da un altro telefono
    if (cfgNow === cfg && st.me && st.ready && Date.now() - lastBeat >= BEAT_MS - 1500) await send(cfg);
  } finally {
    busy = false;
    if (again) {
      again = false;
      lastTick = 0;
    }
    schedule();
  }
}

function schedule() {
  clearTimeout(timer);
  timer = null;
  if (!cfgNow || !visible()) return;
  const every = Math.min(BEAT_MS, ...wants);
  timer = setTimeout(tick, Math.max(250, lastTick + every - Date.now()));
}

function hide() {
  clearTimeout(timer);
  timer = null;
  if (cfgNow && st.me && st.ready) send(cfgNow, { off: true, keepalive: true });
}
function onVisibility() {
  if (!cfgNow) return;
  if (visible()) {
    lastBeat = 0;
    tick();
  } else hide();
}

/** Accende il motore per questo gruppo e questo giocatore (me può essere null: allora guardo e basta) */
export function startPresence(cfg, me, pids) {
  if (pids) pidsNow = pids;
  const key = keyOf(cfg);
  if (st.key !== key) set({ ...blank(key), drink: st.drink });
  cfgNow = cfg;
  set({ me: me || null });
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibility);
  if (typeof window !== 'undefined') window.addEventListener('pagehide', hide);
  lastBeat = 0;
  tick();
}

/** Spegne il motore (e dice agli altri che sono andato via) */
export function stopPresence() {
  hide();
  cfgNow = null;
  if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibility);
  if (typeof window !== 'undefined') window.removeEventListener('pagehide', hide);
}

/** Ordino da bere (id null: "niente, grazie"). Lo vedono subito tutti. */
export function orderDrink(id) {
  const me = st.me;
  if (!me) return false;
  const prev = st.drink && st.drink.pid === me ? st.drink.at : 0;
  const drink = { pid: me, id: drinkById(id) ? id : null, at: Math.max(serverNow(), prev + 1) };
  saveDrink(drink);
  set({ drink });
  if (cfgNow && st.ready) send(cfgNow);
  return true;
}

/** Stato di un giocatore: { online, lastAt, drink }. Io sono sempre online, con la bibita appena scelta. */
export function presenceOf(snap, pid, now = serverNow()) {
  if (!pid || !snap.key) return { online: false, lastAt: null, drink: null };
  if (pid === snap.me) return { online: true, lastAt: now, drink: liveDrink(snap.drink?.pid === pid ? snap.drink : null, now), me: true };
  return statusOf(snap.rows[pid], snap.seen[pid], now);
}

/* ───────────── React ───────────── */

/** Da usare una volta sola (App): tiene acceso il battito finché il gruppo è collegato */
export function usePresenceEngine(cfg, me, pids) {
  const on = syncEnabled(cfg);
  const pidKey = pids.join(',');
  useEffect(() => {
    pidsNow = pidKey ? pidKey.split(',') : [];
    if (cfgNow) {
      lastTick = 0; // giocatori nuovi nel gruppo: si controlla subito
      schedule();
    }
  }, [pidKey]);
  useEffect(() => {
    if (!on) return undefined;
    startPresence(cfg, me);
    return () => stopPresence();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, cfg.url, cfg.key, cfg.room, me]);
}

/** Lo stato di tutti; con every (ms) si aggiorna più spesso finché il componente è a schermo */
export function usePresence(every = 0) {
  const snap = useSyncExternalStore(subscribe, snapshot);
  useEffect(() => {
    if (!every) return undefined;
    wants.push(every);
    schedule();
    return () => {
      wants.splice(wants.indexOf(every), 1);
    };
  }, [every]);
  return snap;
}
