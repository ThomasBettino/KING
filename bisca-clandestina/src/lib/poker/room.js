// I tavoli di poker del gruppo (lobby, saldo, classifica online).
// Si scaricano solo le mosse "di contorno" (creazione, ingressi, rebuy, fine...): poche righe.
// I tavoli finiti si rigiocano una volta per intero con il motore (così i premi sono verificati)
// e il loro riassunto resta in memoria sul telefono.

import { useEffect, useSyncExternalStore } from 'react';
import { syncEnabled } from '../remote.js';
import { P, fetchLog, fetchMarkers } from './api.js';
import { summarizeRoom } from './ledger.js';
import { replay, summarize } from './engine.js';

const LS = 'bisca.v1.pokerRoom';
const OVERLAP = 60000; // riscarica l'ultimo minuto: le righe possono arrivare un attimo fuori ordine
const FINAL = ['done', 'cancelled'];

const blank = (room = null) => ({ room, rows: [], verified: {}, lastAt: 0, setup: 'unknown', serverV: null, error: null, tables: [], loaded: false });
let versionChecked = false; // la versione dello script SQL si rilegge a ogni apertura dell'app
const toMs = (at) => (typeof at === 'number' ? at : Date.parse(at));

let st = load();
const subs = new Set();
const probes = {}; // tavoli che risultano finiti ma il motore dice di no: riassunto non salvato

function load() {
  try {
    const j = JSON.parse(localStorage.getItem(LS));
    if (j && Array.isArray(j.rows)) {
      const s = { ...blank(j.room), rows: j.rows, verified: j.verified || {}, lastAt: j.lastAt || 0, setup: j.setup === 'ok' ? 'ok' : 'unknown' };
      return { ...s, tables: build(s.rows, s.verified) };
    }
  } catch {
    /* cache rovinata: si riparte */
  }
  return blank();
}

function persist() {
  try {
    localStorage.setItem(LS, JSON.stringify({ room: st.room, rows: st.rows, verified: st.verified, lastAt: st.lastAt, setup: st.setup }));
  } catch {
    /* memoria piena: pazienza, si riscarica */
  }
}

function build(rows, verified) {
  const fromMarkers = summarizeRoom(rows).filter((t) => !verified[t.tid]);
  return [...fromMarkers.map((t) => probes[t.tid] || t), ...Object.values(verified)].sort((x, y) => y.createdAt - x.createdAt);
}

function set(patch) {
  st = { ...st, ...patch };
  if ('rows' in patch || 'verified' in patch) st.tables = build(st.rows, st.verified);
  for (const f of subs) f();
}

const subscribe = (f) => {
  subs.add(f);
  return () => subs.delete(f);
};
const snapshot = () => st;

let inflight = null;
/** Aggiorna i tavoli della stanza (una richiesta alla volta) */
export function refreshRoom(cfg) {
  if (!syncEnabled(cfg)) return Promise.resolve();
  if (inflight) return inflight;
  inflight = (async () => {
    try {
      if (st.room !== cfg.room) {
        set(blank(cfg.room)); // altro gruppo: si riparte da zero
        versionChecked = false;
      }
      if (st.setup !== 'ok' || !versionChecked) {
        const v = await P.version(cfg);
        versionChecked = true;
        set({ setup: 'ok', serverV: Number(v) || 1 });
      }
      const rows = await fetchMarkers(cfg, st.lastAt ? st.lastAt - OVERLAP : null);
      const done = new Set(Object.keys(st.verified));
      const byKey = new Map(st.rows.map((r) => [`${r.tid}:${r.seq}`, r]));
      let lastAt = st.lastAt;
      for (const r of rows) {
        lastAt = Math.max(lastAt, toMs(r.at));
        if (!done.has(r.tid)) byKey.set(`${r.tid}:${r.seq}`, r);
      }
      const changed = byKey.size !== st.rows.length || lastAt !== st.lastAt;
      set({ ...(changed ? { rows: [...byKey.values()], lastAt } : {}), error: null, loaded: true });
      if (changed) persist();
      verifyFinished(cfg);
    } catch (e) {
      if (e.code === 'missing') set({ setup: 'missing', error: null, loaded: true });
      else set({ error: e.message, loaded: true });
    } finally {
      inflight = null;
    }
  })();
  return inflight;
}

let verifying = false;
/** I tavoli finiti si rigiocano per intero: premi e posti li decide il motore, non la mossa "end" */
async function verifyFinished(cfg) {
  if (verifying) return;
  verifying = true;
  try {
    for (const t of st.tables) {
      if (t.verified || !FINAL.includes(t.status)) continue;
      if (probes[t.tid] && Date.now() - probes[t.tid].probedAt < 60000) continue;
      const rows = await fetchLog(cfg, t.tid);
      const s = replay(rows, t.tid);
      if (FINAL.includes(s.status)) {
        delete probes[t.tid];
        const verified = { ...st.verified, [t.tid]: summarize(s) };
        set({ verified, rows: st.rows.filter((r) => r.tid !== t.tid) });
        persist();
      } else {
        probes[t.tid] = { ...summarize(s), verified: false, probedAt: Date.now() };
        set({ rows: [...st.rows] });
      }
    }
  } catch {
    /* si riprova al prossimo giro */
  } finally {
    verifying = false;
  }
}

/** Tavoli della stanza; con poll (ms) si aggiornano da soli finché il componente è a schermo */
export function usePokerRoom(cfg, { poll = 0 } = {}) {
  const snap = useSyncExternalStore(subscribe, snapshot);
  const on = syncEnabled(cfg);
  useEffect(() => {
    if (!on) return undefined;
    refreshRoom(cfg);
    if (!poll) return undefined;
    const iv = setInterval(() => document.visibilityState === 'visible' && refreshRoom(cfg), poll);
    const onVis = () => document.visibilityState === 'visible' && refreshRoom(cfg);
    document.addEventListener('visibilitychange', onVis);
    return () => {
      clearInterval(iv);
      document.removeEventListener('visibilitychange', onVis);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, cfg.url, cfg.key, cfg.room, poll]);
  return on && snap.room === cfg.room ? snap : { ...blank(cfg.room), setup: on ? 'unknown' : 'off' };
}

/** Versione dello script SQL che l'app si aspetta (3: account con email e password, mescolata da manuale, "fammi vedere") */
export const SERVER_V = 3;

/** Dopo aver eseguito lo script SQL: ricontrolla subito */
export function recheckSetup(cfg) {
  versionChecked = false;
  set({ setup: 'unknown', error: null });
  return refreshRoom(cfg);
}
