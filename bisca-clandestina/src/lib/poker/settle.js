// Chi deve a chi: a fine partita chi ha perso manda la sua parte a chi ha vinto.
// I soldi veri non passano dall'app: qui si calcola chi deve mandare quanto a chi, e si segna chi l'ha fatto.
//
// I segni "pagato" stanno nella tabella rooms delle serate (niente SQL nuovo), una riga per passaggio di soldi:
//   id   "<gruppo>~pagato~<tavolo>~<chi paga>~<chi riceve>"
//   data { ok: true|false, by: "<chi l'ha segnato>", at: ms, amount: euro }
// Una riga per passaggio: se due persone segnano nello stesso momento non si cancellano a vicenda.

import { useEffect, useSyncExternalStore } from 'react';
import { base, headers, syncEnabled } from '../remote.js';
import { summarize } from './engine.js';

/** Le partite finite prima di questo aggiornamento non hanno il conto (lì i soldi erano per finta) */
export const SETTLE_FROM = Date.UTC(2026, 11, 21, 9, 0);
/** Nella scheda Poker restano le partite a soldi degli ultimi giorni */
export const SETTLE_DAYS = 30;
export const SETTLE_MAX = 30; // e al massimo tante partite
const DAY = 24 * 60 * 60 * 1000;

const cents = (v) => Math.round((Number(v) || 0) * 100);
const cmpId = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const placeOf = (p) => p.place || 99;

/** Il tavolo è finito a soldi dopo l'aggiornamento: ha senso fare i conti */
export const hasSettle = (t) => !!t && t.status === 'done' && (t.endAt || 0) >= SETTLE_FROM && cents(t.pool) > 0;

/**
 * Il conto di un tavolo finito: per ognuno quanto ha messo (ingresso + rebuy), il premio e il guadagno (net),
 * e i passaggi di soldi. Prima paga da solo chi deve esattamente quanto spetta a qualcuno, poi il debito più
 * grande va al credito più grande: pochi pagamenti, e su tutti i telefoni esce lo stesso identico conto.
 * NON cambiare l'algoritmo: i segni "pagato" sono legati alle coppie chi paga → chi riceve.
 * t: riassunto del tavolo (summarize o summarizeMarkers). null se il tavolo non è finito.
 */
export function settleTable(t) {
  if (!t || t.status !== 'done') return null;
  const people = Object.entries(t.players || {})
    .map(([pid, p]) => {
      const paid = cents(p.paid);
      const prize = cents(p.prize);
      return { pid, name: String(p.name || ''), place: Number(p.place) || null, buys: Number(p.buys) || 1, paid: paid / 100, prize: prize / 100, net: (prize - paid) / 100, c: prize - paid };
    })
    .sort((a, b) => placeOf(a) - placeOf(b) || cmpId(a.pid, b.pid));
  const order = (a, b) => b.left - a.left || placeOf(a) - placeOf(b) || cmpId(a.pid, b.pid);
  const cred = people.filter((p) => p.c > 0).map((p) => ({ pid: p.pid, place: p.place, left: p.c })).sort(order);
  const debt = people.filter((p) => p.c < 0).map((p) => ({ pid: p.pid, place: p.place, left: -p.c })).sort(order);
  const moves = [];
  const move = (d, c, v) => {
    moves.push({ from: d.pid, to: c.pid, c: v });
    d.left -= v;
    c.left -= v;
  };
  for (const c of cred) {
    const d = debt.find((x) => x.left > 0 && x.left === c.left);
    if (d) move(d, c, d.left);
  }
  for (;;) {
    const c = cred.filter((x) => x.left > 0).sort(order)[0];
    const d = debt.filter((x) => x.left > 0).sort(order)[0];
    if (!c || !d) break;
    move(d, c, Math.min(c.left, d.left));
  }
  const rank = Object.fromEntries(people.map((p, i) => [p.pid, i]));
  const transfers = moves
    .sort((a, b) => rank[a.to] - rank[b.to] || rank[a.from] - rank[b.from])
    .map((m) => ({ key: payKey(t.tid, m.from, m.to), from: m.from, to: m.to, amount: m.c / 100 }));
  return {
    tid: t.tid,
    title: t.title || 'Tavolo',
    endAt: t.endAt || null,
    pool: cents(t.pool) / 100,
    people: people.map(({ c, ...p }) => p),
    transfers,
    balanced: people.reduce((s, p) => s + p.c, 0) === 0,
  };
}

/** Il conto di un tavolo dallo stato del motore (al tavolo); null se non c'è niente da sistemare */
export function settleState(s) {
  if (!s || s.status !== 'done') return null;
  const t = summarize(s);
  return hasSettle(t) ? settleTable(t) : null;
}

/** Cosa riguarda me: il mio risultato, a chi devo mandare (owe) e chi deve mandare a me (get) */
export function sideOf(st, me) {
  const p = st?.people.find((x) => x.pid === me);
  if (!p) return null;
  return { ...p, owe: st.transfers.filter((x) => x.from === me), get: st.transfers.filter((x) => x.to === me) };
}

/** Le partite di "Chi deve a chi" nella scheda Poker: finite e verificate, a soldi, recenti; le più nuove prima */
export function settleList(tables, now = Date.now()) {
  return tables
    .filter((t) => t.verified && hasSettle(t) && now - t.endAt < SETTLE_DAYS * DAY)
    .sort((a, b) => b.endAt - a.endAt)
    .slice(0, SETTLE_MAX)
    .map(settleTable)
    .filter((x) => x && x.transfers.length);
}

/** Un passaggio è pagato se qualcuno dei due l'ha segnato (e non l'ha poi tolto) */
export const isPaid = (marks, key) => marks[key]?.ok === true;

/* ───────────── segni "pagato" su Supabase ───────────── */

const SEP = '~pagato~';
export const payKey = (tid, from, to) => `${tid}~${from}~${to}`;
export const paidId = (room, key) => `${room}${SEP}${key}`;
export const READ_CHUNK = 40; // id per richiesta: l'indirizzo resta corto

export function cleanMark(d) {
  if (!d || typeof d !== 'object' || typeof d.ok !== 'boolean') return null;
  return { ok: d.ok, by: typeof d.by === 'string' ? d.by.slice(0, 40) : null, at: Number.isFinite(d.at) ? d.at : 0 };
}

const quoted = (s) => `"${s.replace(/(["\\])/g, '\\$1')}"`;

/** I segni dei passaggi indicati: { chiave: { ok, by, at } } (quelli mai toccati non ci sono) */
export async function readMarks(cfg, keys) {
  const out = {};
  const pre = paidId(cfg.room, '');
  for (let i = 0; i < keys.length; i += READ_CHUNK) {
    const list = keys
      .slice(i, i + READ_CHUNK)
      .map((k) => encodeURIComponent(quoted(paidId(cfg.room, k))))
      .join(',');
    const r = await fetch(`${base(cfg)}/rest/v1/rooms?id=in.(${list})&select=id,data`, { headers: headers(cfg), cache: 'no-store' });
    if (!r.ok) throw new Error(`Supabase ${r.status}`);
    const rows = await r.json();
    for (const x of Array.isArray(rows) ? rows : []) {
      const m = typeof x?.id === 'string' && x.id.startsWith(pre) ? cleanMark(x.data) : null;
      if (m) out[x.id.slice(pre.length)] = m;
    }
  }
  return out;
}

/** Scrive il segno di un passaggio (se la riga c'è già la aggiorna) */
export async function writeMark(cfg, key, data) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?on_conflict=id`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
    body: JSON.stringify({ id: paidId(cfg.room, key), data, updated_at: new Date().toISOString() }),
  });
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
}

/* ───────────── lo store: i segni dei passaggi a schermo ───────────── */

let st = { room: null, marks: {}, known: {}, error: null }; // known: chiavi già lette almeno una volta
const subs = new Set();
const changedAt = {}; // chiave → quando l'ho cambiata da qui (Infinity mentre la scrivo)
const inflight = new Set();

function set(patch) {
  st = { ...st, ...patch };
  for (const f of subs) f();
}
const subscribe = (f) => {
  subs.add(f);
  return () => subs.delete(f);
};
const snapshot = () => st;
export const marksSnapshot = snapshot;

/** Rilegge i segni dei passaggi indicati (una richiesta alla volta per lo stesso gruppo di chiavi) */
export async function refreshMarks(cfg, keys) {
  if (!syncEnabled(cfg) || !keys.length) return;
  const sig = `${cfg.room}|${keys.join(',')}`;
  if (inflight.has(sig)) return;
  inflight.add(sig);
  const started = Date.now();
  try {
    const got = await readMarks(cfg, keys);
    const same = st.room === cfg.room;
    const marks = same ? { ...st.marks } : {};
    const known = same ? { ...st.known } : {};
    for (const k of keys) {
      known[k] = true;
      if ((changedAt[k] || 0) >= started) continue; // l'ho appena cambiato io: la lettura è vecchia
      if (got[k]) marks[k] = got[k];
      else delete marks[k];
    }
    set({ room: cfg.room, marks, known, error: null });
  } catch (e) {
    set({ error: e.message });
  } finally {
    inflight.delete(sig);
  }
}

/**
 * Segna un passaggio come pagato (ok) o di nuovo da pagare. Si vede subito su questo telefono;
 * se Supabase dice di no torna com'era e l'errore sale a chi ha chiamato.
 */
export async function markPaid(cfg, key, ok, by, amount) {
  const same = st.room === cfg.room;
  const prev = same ? st.marks[key] : undefined;
  const mark = { ok, by, at: Date.now() };
  changedAt[key] = Infinity;
  set({ room: cfg.room, known: same ? st.known : {}, marks: { ...(same ? st.marks : {}), [key]: { ...mark, saving: true } } });
  try {
    await writeMark(cfg, key, { ...mark, amount });
    set({ marks: { ...st.marks, [key]: mark } });
  } catch (e) {
    const marks = { ...st.marks };
    if (prev) marks[key] = prev;
    else delete marks[key];
    set({ marks });
    throw e;
  } finally {
    changedAt[key] = Date.now();
  }
}

/**
 * I segni dei passaggi indicati, riletti ogni poll ms finché il componente è a schermo e l'app è aperta.
 * { marks, error, loaded }: loaded diventa vero quando tutte le chiavi sono state lette almeno una volta.
 */
export function usePaidMarks(cfg, keys, { poll = 10000 } = {}) {
  const snap = useSyncExternalStore(subscribe, snapshot);
  const on = syncEnabled(cfg) && keys.length > 0;
  const sig = keys.join(',');
  useEffect(() => {
    if (!on) return undefined;
    const go = () => document.visibilityState === 'visible' && refreshMarks(cfg, keys);
    go();
    const iv = setInterval(go, poll);
    document.addEventListener('visibilitychange', go);
    return () => {
      clearInterval(iv);
      document.removeEventListener('visibilitychange', go);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, cfg.url, cfg.key, cfg.room, sig, poll]);
  if (snap.room !== cfg.room) return EMPTY;
  return { marks: snap.marks, error: snap.error, loaded: keys.every((k) => snap.known[k]) };
}
const EMPTY = Object.freeze({ marks: Object.freeze({}), error: null, loaded: false });
