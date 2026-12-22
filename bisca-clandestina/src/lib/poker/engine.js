// Motore del Texas Hold'em (No Limit, torneo "sit & go").
//
// La partita è un registro di mosse numerate (vedi supabase/poker.sql): ogni telefono lo rilegge con
// apply() e arriva allo stesso identico stato. Nessuna mossa usa l'orologio del telefono: i tempi
// (livelli dei bui, tempo per decidere, rebuy) si contano con l'ora del server scritta su ogni mossa.
// Una mossa che le regole non permettono viene ignorata da tutti allo stesso modo.

import { bestHand, validCard } from './cards.js';

/** Le fiches con cui si parte nei tavoli nuovi: finiscono nelle regole del tavolo (cfg.chips), così i tavoli già aperti restano come sono */
export const START_CHIPS = 5000;
/** Tavoli senza cfg.chips nelle regole: si scrive da sempre, ma se ce ne fosse uno si rigioca con le fiches di allora */
export const OLD_START_CHIPS = 10000;
/** Le fiches di partenza che si scelgono con un tocco quando si apre un tavolo (si può scrivere anche un altro numero) */
export const START_CHOICES = [2000, 5000, 10000, 20000];
/** Le fiches di partenza scritte a mano: a multipli di 100 (la fiche più piccola), tra 1.000 e 1.000.000; null se non è un numero */
export function cleanStartChips(v) {
  const n = Math.round(Number(String(v).replace(/[.\s]/g, '').replace(',', '.')) / 100) * 100;
  return Number.isFinite(n) && n > 0 ? Math.min(1000000, Math.max(1000, n)) : null;
}
/** Bui per livello [piccolo, grande] */
export const LEVELS = [
  [50, 100], [75, 150], [100, 200], [150, 300], [200, 400], [300, 600], [400, 800], [500, 1000],
  [700, 1400], [1000, 2000], [1500, 3000], [2000, 4000], [3000, 6000], [5000, 10000], [8000, 16000],
  [10000, 20000], [15000, 30000], [20000, 40000], [30000, 60000], [50000, 100000], [80000, 160000], [100000, 200000],
];
export const SPEEDS = [
  { id: 'turbo', label: 'Veloce', min: 5 },
  { id: 'normal', label: 'Normale', min: 8 },
  { id: 'slow', label: 'Lenta', min: 12 },
];
export const TURNS = [20, 30, 45];
export const PAYOUTS = [
  { id: 'all', label: 'Vince tutto', shares: [1] },
  { id: 'two', label: '70 / 30', shares: [0.7, 0.3] },
  { id: 'three', label: '60 / 30 / 10', shares: [0.6, 0.3, 0.1] },
];
export const REBUY_MS = 30000; // tempo per decidere se rientrare
// Tavoli nuovi (cfg.askShow): dopo una mano vinta senza showdown si può chiedere a chi ha vinto di mostrare le carte
export const ASK_MS = 40000; // tempo per chiedere (poi si riparte comunque)
export const LOOK_MS = 10000; // carte mostrate: tempo per guardarle
export const NOSHOW_MS = 1000; // "non le mostro": si riparte quasi subito
// pause (ora del server) prima delle mosse automatiche
export const T = { first: 2500, board: 1000, runout: 1800, show: 700, afterFold: 2600, afterShow: 5500, away: 1500, end: 2500 };

const round2 = (n) => Math.round(n * 100) / 100;
const clampInt = (v, lo, hi, d) => {
  const n = Math.round(Number(v));
  return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : d;
};
const has = (arr, x) => arr.includes(x);

/** Regole del tavolo scelte da chi lo crea (sempre ripulite: arrivano dal registro) */
export function readCfg(c = {}) {
  const payout = PAYOUTS.find((p) => p.id === c.payout) || PAYOUTS[0];
  return {
    title: String(c.title || '').trim().slice(0, 40) || 'Tavolo',
    entry: round2(Math.min(1000, Math.max(0, Number(c.entry) || 0))),
    seats: clampInt(c.seats, 2, 9, 6),
    chips: clampInt(c.chips, 1000, 1000000, OLD_START_CHIPS),
    levelMin: clampInt(c.levelMin, 2, 30, 8),
    turnSec: clampInt(c.turnSec, 10, 120, 30),
    payout: payout.id,
    shares: payout.shares,
    rebuy: clampInt(c.rebuy, 0, 10, 0), // per quanti livelli si può rientrare (0 = mai)
    askShow: c.askShow === true, // tavoli nuovi: si può chiedere di mostrare le carte (finestra di ASK_MS)
  };
}

export function initState(tid = '') {
  return {
    tid,
    status: 'none', // none → open → running → done | cancelled
    cfg: null,
    by: null,
    byName: '',
    createdAt: null,
    ps: [], // giocatori in ordine di posto
    n0: 0, // giocatori al via
    startAt: null,
    startBtn: 0,
    handNo: 0,
    button: null,
    hand: null,
    last: null, // l'ultima mano finita (per mostrare chi ha vinto)
    lastEndAt: null,
    lastEndKind: null,
    money: [], // movimenti in euro { pid, amount, kind, at, seq }
    prizes: {},
    endAt: null,
    lastSeq: -1,
    feed: [], // ultime mosse, per animazioni e cronaca
    bad: [], // mosse ignorate
    tamper: [], // carte scoperte fuori tempo
  };
}

const player = (s, pid) => s.ps.find((p) => p.pid === pid);
const toMs = (at) => (typeof at === 'number' ? at : Date.parse(at));

/** Applica una riga del registro { seq, action, at }. Non modifica lo stato ricevuto. */
export function apply(prev, entry) {
  if (!entry || entry.seq !== prev.lastSeq + 1) return prev;
  const at = toMs(entry.at);
  const a = entry.action || {};
  const s = structuredClone(prev);
  s.lastSeq = entry.seq;
  let res;
  try {
    res = step(s, a, at, entry.seq);
  } catch (e) {
    res = `errore: ${e.message}`;
  }
  if (res === true) {
    s.feed = [...s.feed.slice(-39), feedItem(a, at, entry.seq, s)];
    return s;
  }
  return { ...prev, lastSeq: entry.seq, bad: [...prev.bad.slice(-19), { seq: entry.seq, type: a.type, why: res }] };
}

export function replay(entries, tid = '') {
  let s = initState(tid);
  for (const e of entries) s = apply(s, e);
  return s;
}

function feedItem(a, at, seq, s) {
  const it = { seq, at, type: a.type, pid: a.pid || null };
  if (a.type === 'act' || a.type === 'timeout') Object.assign(it, { move: a.move || 'timeout', to: a.to ?? null, hand: a.hand ?? null });
  if (a.type === 'board') Object.assign(it, { n: a.n });
  if (a.type === 'show' && a.own) Object.assign(it, { own: true, pid: Object.keys(a.cards || {})[0] || null });
  return it;
}

function money(s, pid, amount, kind, at, seq) {
  if (amount) s.money.push({ pid, amount: round2(amount), kind, at, seq });
}

function step(s, a, at, seq) {
  switch (a.type) {
    case 'create': {
      if (seq !== 0 || s.status !== 'none') return 'creazione doppia';
      s.cfg = readCfg(a.cfg);
      s.by = a.pid || null;
      s.byName = String(a.name || '').slice(0, 40);
      s.createdAt = at;
      s.status = 'open';
      return true;
    }
    case 'join': {
      if (s.status !== 'open') return 'tavolo non aperto';
      if (!a.pid || player(s, a.pid)) return 'già seduto';
      if (s.ps.length >= s.cfg.seats) return 'tavolo pieno';
      let seat = 0;
      while (s.ps.some((p) => p.seat === seat)) seat++;
      s.ps.push({ pid: a.pid, name: String(a.name || '').slice(0, 40), seat, chips: s.cfg.chips, paid: s.cfg.entry, buys: 1, out: false, place: null, away: false, bust: null, joinedAt: at });
      s.ps.sort((x, y) => x.seat - y.seat);
      money(s, a.pid, -s.cfg.entry, 'entry', at, seq);
      return true;
    }
    case 'leave': {
      if (s.status !== 'open') return 'partita iniziata';
      const p = player(s, a.pid);
      if (!p) return 'non seduto';
      s.ps = s.ps.filter((x) => x !== p);
      money(s, p.pid, p.paid, 'refund', at, seq);
      return true;
    }
    case 'start': {
      if (s.status !== 'open') return 'non aperto';
      if (a.pid !== s.by) return 'solo chi ha creato il tavolo';
      if (s.ps.length < 2) return 'servono almeno 2 giocatori';
      s.status = 'running';
      s.startAt = at;
      s.n0 = s.ps.length;
      s.startBtn = s.ps[(Number(a.r) >>> 0) % s.ps.length].seat;
      return true;
    }
    case 'cancel': {
      if (a.pid !== s.by) return 'solo chi ha creato il tavolo';
      if (s.status !== 'open' && s.status !== 'running') return 'già chiuso';
      for (const p of s.ps) money(s, p.pid, p.paid, 'refund', at, seq);
      s.status = 'cancelled';
      s.hand = null;
      s.endAt = at;
      return true;
    }
    case 'deal': return deal(s, a, at, seq);
    case 'act': return act(s, a, at);
    case 'timeout': return timeout(s, a, at);
    case 'board': return board(s, a, at, seq);
    case 'show': return show(s, a, at, seq);
    case 'ask': return ask(s, a, at);
    case 'pass': return pass(s, a, at);
    case 'back':
    case 'away': {
      const p = player(s, a.pid);
      if (!p || (s.status !== 'open' && s.status !== 'running')) return 'non al tavolo';
      p.away = a.type === 'away';
      return true;
    }
    case 'rebuy': {
      const p = player(s, a.pid);
      if (s.status !== 'running' || !p || p.out || !p.bust) return 'niente rebuy';
      if (p.bust.declined || at >= p.bust.at + REBUY_MS) return 'tempo scaduto';
      p.chips = s.cfg.chips;
      p.paid = round2(p.paid + s.cfg.entry);
      p.buys += 1;
      p.bust = null;
      p.away = false;
      money(s, p.pid, -s.cfg.entry, 'rebuy', at, seq);
      return true;
    }
    case 'norebuy': {
      const p = player(s, a.pid);
      if (s.status !== 'running' || !p || p.out || !p.bust || p.bust.declined) return 'niente da decidere';
      p.bust.declined = true;
      resolvePending(s, at);
      return true;
    }
    case 'rekey': return player(s, a.pid) || a.pid === s.by ? true : 'non al tavolo';
    case 'end': return end(s, a, at, seq);
    default: return 'mossa sconosciuta';
  }
}

/* ───────────── mani ───────────── */

/** Chi gioca la prossima mano: chi ha fiches e non sta decidendo se rientrare */
const contenders = (s) => s.ps.filter((p) => !p.out && !p.bust && p.chips > 0);
const levelAt = (s, at) => Math.max(0, Math.min(LEVELS.length - 1, Math.floor((at - s.startAt) / (s.cfg.levelMin * 60000))));

function deal(s, a, at, seq) {
  if (s.status !== 'running') return 'partita non in corso';
  if (s.hand) return 'mano in corso';
  if (Number(a.hand) !== s.handNo + 1) return 'numero mano';
  resolvePending(s, at);
  if (pendingOpen(s, at)) return 'qualcuno sta decidendo il rebuy';
  const parts = contenders(s);
  if (parts.length < 2) return 'partita finita';
  if (!Array.isArray(a.pids) || a.pids.join('|') !== parts.map((p) => p.pid).join('|')) return 'giocatori sbagliati';

  // bottone: alla prima mano quello sorteggiato, poi al prossimo giocatore in senso orario
  const after = (seat, incl) => parts.find((p) => (incl ? p.seat >= seat : p.seat > seat)) || parts[0];
  const btnP = s.handNo === 0 ? after(s.startBtn, true) : after(s.button, false);
  const n = parts.length;
  const bi = parts.indexOf(btnP);
  const sbP = n === 2 ? btnP : parts[(bi + 1) % n];
  const bbP = n === 2 ? parts[(bi + 1) % n] : parts[(bi + 2) % n];
  const level = levelAt(s, at);
  const [sb, bb] = LEVELS[level];

  const h = {
    n: s.handNo + 1,
    dseq: seq,
    pids: parts.map((p) => p.pid),
    button: btnP.pid,
    sb: sbP.pid,
    bb: bbP.pid,
    level,
    blinds: [sb, bb],
    street: 0,
    board: [],
    start: Object.fromEntries(parts.map((p) => [p.pid, p.chips])),
    bet: Object.fromEntries(parts.map((p) => [p.pid, 0])),
    total: Object.fromEntries(parts.map((p) => [p.pid, 0])),
    folded: [],
    allin: [],
    actedAt: {}, // puntata più alta che il giocatore aveva davanti quando ha parlato l'ultima volta
    current: bb,
    minRaise: bb,
    aggressor: null,
    moves: {}, // ultima mossa di ognuno in questo giro (per le etichette)
    toAct: null,
    turnAt: at,
    phase: 'bet',
    phaseAt: at,
    runout: false,
    shown: {},
  };
  s.hand = h;
  s.button = btnP.seat;
  post(s, h, sbP.pid, sb);
  post(s, h, bbP.pid, bb);
  h.moves[sbP.pid] = { move: 'sb', to: h.bet[sbP.pid] };
  h.moves[bbP.pid] = { move: 'bb', to: h.bet[bbP.pid] };
  // preflop parla per primo: a due il bottone (che è piccolo buio), altrimenti chi è dopo il grande buio
  const first = n === 2 ? btnP.pid : parts[(bi + 3) % n].pid;
  settle(s, h, at, prevPid(h, first));
  return true;
}

function post(s, h, pid, amount) {
  const p = player(s, pid);
  const x = Math.min(amount, p.chips);
  p.chips -= x;
  h.bet[pid] += x;
  h.total[pid] += x;
  if (p.chips === 0 && !has(h.allin, pid)) h.allin.push(pid);
}

const nextIdx = (h, pid) => (h.pids.indexOf(pid) + 1) % h.pids.length;
const prevPid = (h, pid) => h.pids[(h.pids.indexOf(pid) - 1 + h.pids.length) % h.pids.length];
const live = (h) => h.pids.filter((p) => !has(h.folded, p));
const needsAct = (h, pid) => !has(h.folded, pid) && !has(h.allin, pid) && (!(pid in h.actedAt) || h.bet[pid] < h.current);

/** Dopo ogni mossa: tocca a qualcun altro, si chiude il giro o la mano */
function settle(s, h, at, afterPid) {
  const inHand = live(h);
  if (inHand.length === 1) return winByFold(s, h, inHand[0], at);
  const canAct = inHand.filter((p) => !has(h.allin, p));
  const maxBet = Math.max(...inHand.map((p) => h.bet[p]));
  let open = canAct.some((p) => needsAct(h, p));
  // uno solo può ancora puntare e ha già messo quanto gli altri (tutti all-in): non deve fare nulla
  if (open && canAct.length === 1 && h.bet[canAct[0]] >= maxBet) open = false;
  if (open) {
    let i = nextIdx(h, afterPid);
    for (let k = 0; k < h.pids.length && !needsAct(h, h.pids[i]); k++) i = (i + 1) % h.pids.length;
    h.toAct = h.pids[i];
    h.turnAt = at;
    return;
  }
  // giro chiuso: la parte di puntata che nessuno ha visto torna a chi l'ha fatta
  returnUncalled(s, h);
  h.toAct = null;
  h.phaseAt = at;
  const stillBetting = live(h).filter((p) => !has(h.allin, p));
  if (h.street === 3) h.phase = 'show';
  else if (stillBetting.length <= 1) {
    h.runout = true; // tutti all-in: si mostrano le carte e si gira il resto del tavolo
    h.phase = 'show';
  } else h.phase = 'board';
}

function returnUncalled(s, h) {
  const bets = h.pids.map((p) => [p, h.bet[p]]).sort((x, y) => y[1] - x[1]);
  if (bets.length < 2) return;
  const [[top, hi], [, second]] = bets;
  const extra = hi - second;
  if (extra <= 0) return;
  const p = player(s, top);
  p.chips += extra;
  h.bet[top] -= extra;
  h.total[top] -= extra;
  if (p.chips > 0) h.allin = h.allin.filter((x) => x !== top);
}

/** Cosa può fare chi deve parlare (per i bottoni dell'app) */
export function legal(s, pid) {
  const h = s.hand;
  if (!h || h.phase !== 'bet' || h.toAct !== pid) return null;
  const p = player(s, pid);
  const mine = h.bet[pid];
  const toCall = Math.max(0, h.current - mine);
  const maxTo = mine + p.chips;
  const reopened = !(pid in h.actedAt) || h.current - h.actedAt[pid] >= h.minRaise;
  const canRaise = maxTo > h.current && reopened;
  return {
    toCall: Math.min(toCall, p.chips),
    canCheck: toCall === 0,
    canRaise,
    minTo: Math.min(maxTo, h.current + h.minRaise),
    maxTo,
    isBet: h.current === 0,
    current: h.current,
    mine,
    pot: potTotal(h),
  };
}

export const potTotal = (h) => (h ? h.pids.reduce((t, p) => t + h.total[p], 0) : 0);

function act(s, a, at) {
  const h = s.hand;
  if (!h || h.phase !== 'bet') return 'non si punta adesso';
  if (h.toAct !== a.pid) return 'non è il tuo turno';
  if (a.hand != null && Number(a.hand) !== h.n) return 'mano vecchia';
  const p = player(s, a.pid);
  const L = legal(s, a.pid);
  let move = a.move;
  let to = Math.floor(Number(a.to));
  if (move === 'allin') {
    // tutto dentro: è un rilancio se si può ancora rilanciare, altrimenti una chiamata
    if (L.canRaise) [move, to] = ['raise', L.maxTo];
    else move = L.canCheck ? 'check' : 'call';
  }
  switch (move) {
    case 'fold':
      h.folded.push(a.pid);
      break;
    case 'check':
      if (!L.canCheck) return 'non puoi passare';
      break;
    case 'call':
      if (L.canCheck) return 'niente da chiamare';
      put(s, h, a.pid, L.toCall);
      break;
    case 'bet':
    case 'raise': {
      if (!L.canRaise) return 'non puoi rilanciare';
      if (!Number.isFinite(to) || to > L.maxTo || to <= h.current) return 'importo non valido';
      const inc = to - h.current;
      if (inc < h.minRaise && to !== L.maxTo) return 'rilancio troppo piccolo';
      put(s, h, a.pid, to - L.mine);
      if (inc >= h.minRaise) {
        h.minRaise = inc;
        h.aggressor = a.pid;
      }
      h.current = to;
      move = L.isBet ? 'bet' : 'raise';
      break;
    }
    default:
      return 'mossa sconosciuta';
  }
  h.actedAt[a.pid] = h.current;
  p.away = false;
  h.moves[a.pid] = { move: has(h.allin, a.pid) && move !== 'fold' ? 'allin' : move, to: h.bet[a.pid] };
  settle(s, h, at, a.pid);
  return true;
}

function put(s, h, pid, amount) {
  const p = player(s, pid);
  const x = Math.max(0, Math.min(amount, p.chips));
  p.chips -= x;
  h.bet[pid] += x;
  h.total[pid] += x;
  if (p.chips === 0 && !has(h.allin, pid)) h.allin.push(pid);
}

function timeout(s, a, at) {
  const h = s.hand;
  if (!h || h.phase !== 'bet' || h.toAct !== a.pid) return 'non è il suo turno';
  if (a.hand != null && Number(a.hand) !== h.n) return 'mano vecchia';
  const p = player(s, a.pid);
  const waited = at - h.turnAt;
  if (waited < (p.away ? 0 : s.cfg.turnSec * 1000)) return 'tempo non ancora scaduto';
  const canCheck = h.bet[a.pid] >= h.current;
  if (!canCheck) h.folded.push(a.pid);
  h.actedAt[a.pid] = h.current;
  p.away = true; // salta le prossime mani finché non torna
  h.moves[a.pid] = { move: canCheck ? 'check' : 'fold', to: h.bet[a.pid], auto: true };
  settle(s, h, at, a.pid);
  return true;
}

function board(s, a, at) {
  const h = s.hand;
  if (!h || a.dseq !== h.dseq) return 'altra mano';
  if (h.phase !== 'board') return voidHand(s, h, at, 'carte in tavola scoperte fuori tempo');
  const want = h.street === 0 ? 3 : h.street + 3;
  if (Number(a.n) !== want || !Array.isArray(a.board) || a.board.length !== want || !a.board.every(validCard)) return 'carte non valide';
  h.board = a.board.slice();
  h.street += 1;
  for (const p of h.pids) h.bet[p] = 0;
  h.current = 0;
  h.minRaise = h.blinds[1];
  h.actedAt = {};
  h.moves = {};
  h.aggressor = null;
  h.phaseAt = at;
  if (h.runout) {
    if (h.street === 3) resolveShowdown(s, h, at);
    return true;
  }
  h.phase = 'bet';
  const btn = h.pids.includes(h.button) ? h.button : h.pids[0];
  settle(s, h, at, btn); // dopo il flop parla il primo a sinistra del bottone
  return true;
}

function show(s, a, at) {
  const cards = a.cards && typeof a.cards === 'object' ? a.cards : {};
  const ok = Object.values(cards).every((c) => Array.isArray(c) && c.length === 2 && c.every(validCard));
  if (!ok) return 'carte non valide';
  if (a.own) {
    // carte mostrate per scelta a mano finita (es. bluff vincente)
    const pid = Object.keys(cards)[0];
    if (s.last && s.last.dseq === a.dseq && s.last.pids.includes(pid)) {
      s.last.shown = { ...s.last.shown, [pid]: cards[pid] };
      s.last.own = [...(s.last.own || []), pid];
      const g = askOpen(s);
      if (g && g.winner === pid && !g.L.showAt) g.L.showAt = at;
      return true;
    }
    if (s.hand && s.hand.dseq === a.dseq) return voidHand(s, s.hand, at, 'carte mostrate a mano in corso');
    return 'mano vecchia';
  }
  const h = s.hand;
  if (!h || a.dseq !== h.dseq) return 'altra mano';
  if (h.phase !== 'show') return voidHand(s, h, at, 'carte dei giocatori scoperte fuori tempo');
  const want = live(h).sort();
  if (Object.keys(cards).sort().join('|') !== want.join('|')) return voidHand(s, h, at, 'carte sbagliate allo showdown');
  h.shown = { ...cards };
  h.phaseAt = at;
  if (h.runout && h.street < 3) h.phase = 'board';
  else resolveShowdown(s, h, at);
  return true;
}

/** Qualcuno ha scoperto carte che non doveva: la mano non vale, a ognuno tornano le sue fiches */
function voidHand(s, h, at, why) {
  for (const pid of h.pids) player(s, pid).chips += h.total[pid];
  s.tamper.push({ at, n: h.n, why });
  s.last = { n: h.n, dseq: h.dseq, pids: h.pids, board: h.board, shown: {}, pots: [], void: why, at };
  endHand(s, h, at, 'fold');
  return true;
}

/* ───────────── "fammi vedere!" tra una mano e l'altra (tavoli con askShow) ───────────── */

/** La mano appena vinta senza showdown, finché si può ancora chiedere di mostrare: { L, winner } */
function askOpen(s) {
  const L = s.last;
  if (!s.cfg?.askShow || s.status !== 'running' || s.hand || !L || !L.fold || L.void || L.n !== s.handNo) return null;
  const winner = Object.keys(L.won || {})[0];
  return winner ? { L, winner } : null;
}

/** Chi ha perso chiede a chi ha vinto di mostrare le carte */
function ask(s, a, at) {
  const g = askOpen(s);
  if (!g) return 'niente da chiedere';
  const { L, winner } = g;
  if (a.pid === winner || !L.pids.includes(a.pid) || player(s, a.pid)?.out) return 'non eri in questa mano';
  if (player(s, winner)?.away) return 'chi ha vinto non c’è';
  if (L.showAt || L.noshow) return 'ha già deciso';
  if (at >= s.lastEndAt + ASK_MS) return 'tempo scaduto';
  if ((L.asks || []).includes(a.pid)) return 'già chiesto';
  L.asks = [...(L.asks || []), a.pid];
  return true;
}

/** "Passa alla mano successiva". Per chi ha vinto, prima di mostrarle, vuol dire "non le mostro" */
function pass(s, a, at) {
  const g = askOpen(s);
  if (!g) return 'niente da aspettare';
  const { L, winner } = g;
  const p = player(s, a.pid);
  if (!p || p.out || !L.pids.includes(a.pid)) return 'non eri in questa mano';
  if (a.pid === winner && !L.showAt) {
    if (L.noshow) return 'già fatto';
    L.noshow = at;
    return true;
  }
  if ((L.passed || []).includes(a.pid)) return 'già fatto';
  L.passed = [...(L.passed || []), a.pid];
  L.passAt = at;
  return true;
}

/**
 * Quando parte la prossima mano dopo una mano vinta senza showdown (tavoli con askShow):
 * - chi ha vinto le mostra: LOOK_MS per guardarle (meno, se tutti quelli in mano hanno passato);
 * - chi ha vinto non le mostra (o passa): subito;
 * - tutti gli altri hanno passato e nessuno aspetta una risposta: subito;
 * - altrimenti alla fine della finestra (ASK_MS). Mai prima della pausa di sempre (T.afterFold).
 */
function askUntil(s, g) {
  const { L, winner } = g;
  const t0 = s.lastEndAt;
  const min = t0 + T.afterFold;
  const here = s.ps.filter((p) => L.pids.includes(p.pid) && !p.out && !p.away);
  const passed = new Set(L.passed || []);
  if (L.showAt) return here.every((p) => passed.has(p.pid)) ? Math.max(min, (L.passAt || 0) + 300, L.showAt + 1500) : L.showAt + LOOK_MS;
  if (L.noshow) return Math.max(min, L.noshow + NOSHOW_MS);
  const asking = !player(s, winner)?.away && (L.asks || []).some((pid) => !passed.has(pid));
  if (!asking && here.every((p) => p.pid === winner || passed.has(p.pid))) return Math.max(min, (L.passAt || t0) + 300);
  return t0 + ASK_MS;
}

/** Per l'app: la finestra "fammi vedere" dopo una mano vinta senza showdown (null se non c'è) */
export function askWindow(s) {
  const g = askOpen(s);
  if (!g) return null;
  const { L, winner } = g;
  return {
    winner,
    winnerAway: !!player(s, winner)?.away,
    pids: L.pids,
    asks: L.asks || [],
    passed: L.passed || [],
    showAt: L.showAt || null,
    noshow: L.noshow || null,
    askEnd: s.lastEndAt + ASK_MS,
    next: askUntil(s, g),
  };
}

function winByFold(s, h, pid, at) {
  const amount = potTotal(h);
  player(s, pid).chips += amount;
  h.phase = 'done';
  h.toAct = null;
  s.last = { n: h.n, dseq: h.dseq, pids: h.pids, board: h.board, shown: {}, pots: [{ amount, winners: [pid], share: { [pid]: amount } }], fold: true, won: { [pid]: amount }, at };
  endHand(s, h, at, 'fold');
}

/** Piatto principale e piatti laterali, da quanto ha messo ognuno */
export function buildPots(h) {
  const inHand = live(h);
  const levels = [...new Set(inHand.map((p) => h.total[p]))].sort((x, y) => x - y);
  const pots = [];
  let prev = 0;
  for (const L of levels) {
    let amount = 0;
    for (const p of h.pids) amount += Math.max(0, Math.min(h.total[p], L) - prev);
    const eligible = inHand.filter((p) => h.total[p] >= L);
    if (amount > 0) {
      const last = pots[pots.length - 1];
      if (last && last.eligible.join('|') === eligible.join('|')) last.amount += amount;
      else pots.push({ amount, eligible });
    }
    prev = L;
  }
  let extra = 0;
  for (const p of h.pids) extra += Math.max(0, h.total[p] - prev);
  if (extra > 0) {
    if (pots.length) pots[pots.length - 1].amount += extra;
    else pots.push({ amount: extra, eligible: inHand });
  }
  return pots;
}

function resolveShowdown(s, h, at) {
  const hands = {};
  for (const pid of live(h)) hands[pid] = bestHand([...(h.shown[pid] || []), ...h.board]);
  // le fiches dispari vanno al primo vincitore a sinistra del bottone
  const order = [];
  for (let i = 0, j = nextIdx(h, h.button); i < h.pids.length; i++, j = (j + 1) % h.pids.length) order.push(h.pids[j]);
  const won = {};
  const pots = buildPots(h).map((pot) => {
    const top = Math.max(...pot.eligible.map((p) => hands[p].score));
    const winners = order.filter((p) => pot.eligible.includes(p) && hands[p].score === top);
    const each = Math.floor(pot.amount / winners.length);
    let odd = pot.amount - each * winners.length;
    const share = {};
    for (const w of winners) {
      share[w] = each + (odd > 0 ? 1 : 0);
      odd--;
      won[w] = (won[w] || 0) + share[w];
      player(s, w).chips += share[w];
    }
    return { amount: pot.amount, winners, share, name: hands[winners[0]].name };
  });
  h.phase = 'done';
  h.toAct = null;
  s.last = {
    n: h.n,
    dseq: h.dseq,
    pids: h.pids,
    board: h.board,
    shown: h.shown,
    hands: Object.fromEntries(Object.entries(hands).map(([p, x]) => [p, { name: x.name, cards: x.cards, cat: x.cat }])),
    pots,
    won,
    at,
  };
  endHand(s, h, at, 'show');
}

function endHand(s, h, at, kind) {
  s.hand = null;
  s.handNo = h.n;
  s.lastEndAt = at;
  s.lastEndKind = kind;
  const busted = h.pids.map((pid) => player(s, pid)).filter((p) => p.chips === 0 && !p.out);
  if (!busted.length) return;
  if (h.level < s.cfg.rebuy) {
    for (const p of busted) p.bust = { hand: h.n, at, stack: h.start[p.pid] };
  } else {
    eliminate(s, busted.map((p) => ({ p, stack: h.start[p.pid] })));
  }
}

/** Fuori! Chi aveva più fiches a inizio mano prende il posto migliore */
function eliminate(s, list) {
  const outIds = new Set(list.map((x) => x.p.pid));
  const remaining = s.ps.filter((p) => !p.out && !outIds.has(p.pid)).length;
  list
    .sort((x, y) => y.stack - x.stack || x.p.seat - y.p.seat)
    .forEach((x, i) => {
      x.p.out = true;
      x.p.place = remaining + 1 + i;
      x.p.bust = null;
      x.p.away = false;
    });
}

const pendingOpen = (s, at) => s.ps.some((p) => !p.out && p.bust && !p.bust.declined && at < p.bust.at + REBUY_MS);

/** Chi era rimasto a secco col rebuy aperto: quando tutti hanno deciso (o è scaduto il tempo) esce */
function resolvePending(s, at) {
  const pend = s.ps.filter((p) => !p.out && p.bust);
  if (!pend.length || pendingOpen(s, at)) return;
  eliminate(s, pend.map((p) => ({ p, stack: p.bust.stack })));
}

/** Fine partita: un solo giocatore rimasto. Premi in euro secondo la ripartizione scelta */
function end(s, a, at, seq) {
  if (s.status !== 'running' || s.hand) return 'partita in corso';
  resolvePending(s, at);
  if (pendingOpen(s, at)) return 'qualcuno sta decidendo il rebuy';
  const alive = s.ps.filter((p) => !p.out);
  if (alive.length !== 1) return 'non è finita';
  alive[0].place = 1;
  const prizes = prizeTable(s);
  for (const p of s.ps) {
    const v = prizes[p.place] || 0;
    if (v) {
      s.prizes[p.pid] = v;
      money(s, p.pid, v, 'prize', at, seq);
    }
  }
  if (a.prizes && Object.entries(a.prizes).some(([pid, v]) => round2(Number(v)) !== (s.prizes[pid] || 0))) {
    s.tamper.push({ at, why: 'premi scritti diversi da quelli calcolati' });
  }
  s.status = 'done';
  s.endAt = at;
  return true;
}

export const pool = (s) => round2(s.ps.reduce((t, p) => t + p.paid, 0));

/** { posto: euro } — se i giocatori sono pochi si pagano meno posti (mai tutti) */
export function prizeTable(s) {
  const cents = Math.round(pool(s) * 100);
  const n = Math.max(1, Math.min(s.cfg.shares.length, (s.n0 || s.ps.length) - 1));
  const shares = s.cfg.shares.slice(0, n);
  const tot = shares.reduce((x, y) => x + y, 0);
  const parts = shares.map((x) => Math.floor((cents * x) / tot));
  parts[0] += cents - parts.reduce((x, y) => x + y, 0);
  return Object.fromEntries(parts.map((c, i) => [i + 1, c / 100]));
}

/* ───────────── mosse automatiche ───────────── */

/**
 * La prossima mossa "di servizio" che qualcuno al tavolo deve scrivere, e da quando (ora del server):
 * nuova mano, carte in tavola, showdown, tempo scaduto, fine partita.
 */
export function nextSys(s, now) {
  if (s.status !== 'running') return null;
  const h = s.hand;
  if (!h) {
    const waiting = s.ps.filter((p) => !p.out && p.bust && !p.bust.declined && now < p.bust.at + REBUY_MS);
    if (waiting.length) return { kind: 'wait', at: Math.max(...waiting.map((p) => p.bust.at + REBUY_MS)) };
    const g = askOpen(s);
    const pause = g ? askUntil(s, g) : s.lastEndAt ? s.lastEndAt + (s.lastEndKind === 'show' ? T.afterShow : T.afterFold) : s.startAt + T.first;
    const parts = contenders(s);
    if (parts.length < 2) return { kind: 'end', at: (s.lastEndAt || s.startAt) + T.end };
    return { kind: 'deal', at: pause, hand: s.handNo + 1, pids: parts.map((p) => p.pid) };
  }
  if (h.phase === 'bet') {
    const p = player(s, h.toAct);
    return { kind: 'timeout', at: h.turnAt + (p.away ? T.away : s.cfg.turnSec * 1000), pid: h.toAct, hand: h.n };
  }
  if (h.phase === 'board') return { kind: 'board', at: h.phaseAt + (h.runout ? T.runout : T.board), dseq: h.dseq, n: h.street === 0 ? 3 : h.street + 3 };
  if (h.phase === 'show') return { kind: 'show', at: h.phaseAt + T.show, dseq: h.dseq, pids: live(h) };
  return null;
}

/** Posti e premi da scrivere nella mossa "end", per la lobby (li ricalcolano comunque tutti) */
export function endPayload(s, now) {
  const t = structuredClone(s);
  resolvePending(t, now);
  if (pendingOpen(t, now)) return null;
  const alive = t.ps.filter((p) => !p.out);
  if (alive.length !== 1) return null;
  alive[0].place = 1;
  const table = prizeTable(t);
  const places = Object.fromEntries(t.ps.map((p) => [p.pid, p.place]));
  const prizes = {};
  for (const [pid, place] of Object.entries(places)) if (table[place]) prizes[pid] = table[place];
  return { places, prizes };
}

/* ───────────── per l'app ───────────── */

export const levelInfo = (s, now) => {
  if (!s.startAt) return { level: 0, blinds: LEVELS[0], next: LEVELS[1], msLeft: s.cfg ? s.cfg.levelMin * 60000 : 0 };
  const level = levelAt(s, now);
  const len = s.cfg.levelMin * 60000;
  return { level, blinds: LEVELS[level], next: LEVELS[Math.min(level + 1, LEVELS.length - 1)], msLeft: level >= LEVELS.length - 1 ? 0 : s.startAt + (level + 1) * len - now };
};

/** Chi è ancora in gioco (con o senza fiches in mano) */
export const alivePlayers = (s) => s.ps.filter((p) => !p.out);

/** Riassunto di un tavolo per lobby e saldo */
export function summarize(s) {
  return {
    tid: s.tid,
    title: s.cfg?.title || 'Tavolo',
    cfg: s.cfg,
    by: s.by,
    byName: s.byName,
    createdAt: s.createdAt,
    status: s.status,
    startAt: s.startAt,
    endAt: s.endAt,
    players: Object.fromEntries(s.ps.map((p) => [p.pid, { name: p.name, paid: p.paid, buys: p.buys, place: p.place, prize: s.prizes[p.pid] || 0, chips: p.chips, out: p.out, seat: p.seat }])),
    money: s.money,
    pool: pool(s),
    verified: true,
  };
}
