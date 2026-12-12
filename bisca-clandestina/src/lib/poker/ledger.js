// Saldo in euro del poker online: ingressi, rebuy, rimborsi e premi di ogni tavolo.
// I soldi veri non passano dall'app: il saldo è il conto tra amici, come per le serate a casa.

import { readCfg } from './engine.js';

const round2 = (n) => Math.round(n * 100) / 100;
const toMs = (at) => (typeof at === 'number' ? at : Date.parse(at));

/**
 * Regali a tutto il gruppo: valgono per tutti, anche per chi non ha ancora giocato,
 * e compaiono nel saldo come primo movimento. Per farne un altro basta aggiungere una riga.
 */
export const GIFTS = [{ id: 'regalo-20', amount: 20, at: Date.UTC(2026, 11, 12), title: '20€ a tutti' }];

/** Le mosse che servono alla lobby e al saldo (le altre restano nel registro del tavolo) */
export const MARKER_KINDS = ['create', 'join', 'leave', 'start', 'cancel', 'rebuy', 'end'];

/**
 * Riassunto di un tavolo dalle sole mosse "di contorno", senza rigiocare le mani.
 * rows: [{ seq, kind, action, at }] in ordine di seq.
 */
export function summarizeMarkers(tid, rows) {
  let t = null;
  const money = (pid, amount, kind, at, seq) => amount && t.money.push({ pid, amount: round2(amount), kind, at, seq });
  for (const r of rows) {
    const a = r.action || {};
    const at = toMs(r.at);
    if (r.kind === 'create') {
      if (r.seq !== 0) continue;
      const cfg = readCfg(a.cfg);
      t = { tid, title: cfg.title, cfg, by: a.pid || null, byName: a.name || '', createdAt: at, status: 'open', startAt: null, endAt: null, players: {}, money: [], pool: 0, verified: false };
      continue;
    }
    if (!t) continue;
    const p = t.players[a.pid];
    switch (r.kind) {
      case 'join':
        if (t.status === 'open' && a.pid && !p && Object.keys(t.players).length < t.cfg.seats) {
          t.players[a.pid] = { name: String(a.name || '').slice(0, 40), paid: t.cfg.entry, buys: 1, place: null, prize: 0 };
          money(a.pid, -t.cfg.entry, 'entry', at, r.seq);
        }
        break;
      case 'leave':
        if (t.status === 'open' && p) {
          money(a.pid, p.paid, 'refund', at, r.seq);
          delete t.players[a.pid];
        }
        break;
      case 'start':
        if (t.status === 'open' && a.pid === t.by && Object.keys(t.players).length >= 2) {
          t.status = 'running';
          t.startAt = at;
        }
        break;
      case 'cancel':
        if (a.pid === t.by && (t.status === 'open' || t.status === 'running')) {
          for (const [pid, x] of Object.entries(t.players)) money(pid, x.paid, 'refund', at, r.seq);
          t.status = 'cancelled';
          t.endAt = at;
        }
        break;
      case 'rebuy':
        if (t.status === 'running' && p) {
          p.paid = round2(p.paid + t.cfg.entry);
          p.buys += 1;
          money(a.pid, -t.cfg.entry, 'rebuy', at, r.seq);
        }
        break;
      case 'end':
        if (t.status === 'running') {
          for (const [pid, place] of Object.entries(a.places || {})) if (t.players[pid]) t.players[pid].place = Number(place) || null;
          for (const [pid, v] of Object.entries(a.prizes || {})) {
            if (!t.players[pid]) continue;
            t.players[pid].prize = round2(Number(v) || 0);
            money(pid, t.players[pid].prize, 'prize', at, r.seq);
          }
          t.status = 'done';
          t.endAt = at;
        }
        break;
      default:
    }
  }
  if (t) t.pool = round2(Object.values(t.players).reduce((s, x) => s + x.paid, 0));
  return t;
}

/** Raggruppa le righe della stanza per tavolo e le riassume */
export function summarizeRoom(rows) {
  const by = new Map();
  for (const r of rows) {
    if (!by.has(r.tid)) by.set(r.tid, []);
    by.get(r.tid).push(r);
  }
  const out = [];
  for (const [tid, list] of by) {
    const t = summarizeMarkers(tid, list.sort((x, y) => x.seq - y.seq));
    if (t) out.push(t);
  }
  return out.sort((x, y) => y.createdAt - x.createdAt);
}

/**
 * Il conto di un giocatore: partite, vittorie, saldo e movimenti con il saldo prima e dopo.
 * tables: riassunti (summarize o summarizeMarkers). Il saldo comprende i regali (GIFTS);
 * net è solo quello che si è vinto o perso ai tavoli.
 */
export function ledger(tables, pid, { gifts = GIFTS } = {}) {
  const moves = gifts.map((g) => ({ pid, amount: round2(g.amount), kind: 'gift', at: g.at, seq: -1, tid: `regalo:${g.id}`, title: g.title, place: null }));
  let games = 0;
  let wins = 0;
  let cashes = 0;
  for (const t of tables) {
    const me = t.players[pid];
    if (!me && !t.money.some((m) => m.pid === pid)) continue;
    if (me && (t.status === 'running' || t.status === 'done')) games++;
    if (me && t.status === 'done' && me.place === 1) wins++;
    if (me && me.prize > 0) cashes++;
    for (const m of t.money) if (m.pid === pid) moves.push({ ...m, tid: t.tid, title: t.title, place: me?.place ?? null });
  }
  moves.sort((x, y) => x.at - y.at || x.seq - y.seq);
  let balance = 0;
  let net = 0;
  for (const m of moves) {
    m.before = balance;
    balance = round2(balance + m.amount);
    m.after = balance;
    if (m.kind !== 'gift') net = round2(net + m.amount);
  }
  return { games, wins, cashes, balance, net, moves: moves.reverse() };
}

/** Classifica del poker online: saldo di tutti quelli che hanno giocato (regali compresi) */
export function onlineStandings(tables, { gifts = GIFTS } = {}) {
  const ids = new Set();
  for (const t of tables) for (const m of t.money) ids.add(m.pid);
  return [...ids]
    .map((pid) => {
      const l = ledger(tables, pid, { gifts });
      const name = tables.map((t) => t.players[pid]?.name).find(Boolean) || '';
      return { pid, name, games: l.games, wins: l.wins, balance: l.balance, net: l.net };
    })
    .filter((r) => r.games > 0 || r.net !== 0)
    .sort((x, y) => y.balance - x.balance || y.wins - x.wins);
}
