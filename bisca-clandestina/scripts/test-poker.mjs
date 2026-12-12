// Test del poker online: valutazione delle mani, regole delle puntate, piatti, rebuy, premi, saldo.
// In fondo: centinaia di partite a caso giocate da "bot" per controllare che fiches ed euro tornino sempre.
import assert from 'node:assert/strict';
import { bestHand, score5, fullDeck, validCard } from '../src/lib/poker/cards.js';
import { apply, replay, initState, nextSys, legal, buildPots, potTotal, prizeTable, endPayload, summarize, readCfg, REBUY_MS, LEVELS } from '../src/lib/poker/engine.js';
import { summarizeRoom, ledger, onlineStandings, MARKER_KINDS, GIFTS } from '../src/lib/poker/ledger.js';
import { stable } from '../src/lib/util.js';

/* ───────── carte ───────── */
{
  const H = (s) => bestHand(s.split(' '));
  const order = [
    'As Ks Qs Js Ts 2d 3c', // scala reale
    '9h 8h 7h 6h 5h Ad Kc', // scala colore
    '8c 8d 8h 8s Kd 2c 3h', // poker
    'Kc Kd Kh 7s 7d 2c 3h', // full
    'Ad Jd 8d 4d 2d Kc Qh', // colore
    '9c 8d 7h 6s 5c Ad 2h', // scala
    'Qc Qd Qh 7s 4d 2c 3h', // tris
    'Ac Ad 7h 7s 4d 2c 3h', // doppia coppia
    'Jc Jd 9h 7s 4d 2c 3h', // coppia
    'Ac Jd 9h 7s 4d 2c 3h', // carta alta
  ];
  const names = order.map((x) => H(x).name);
  assert.deepEqual(names, [
    'Scala reale', 'Scala colore al 9', 'Poker di 8', 'Full di re e 7', "Colore all'asso",
    'Scala al 9', 'Tris di donne', 'Doppia coppia: assi e 7', 'Coppia di jack', 'Carta alta: asso',
  ]);
  for (let i = 1; i < order.length; i++) assert.ok(H(order[i - 1]).score > H(order[i]).score, `${names[i - 1]} > ${names[i]}`);
  // la scala A-2-3-4-5 è la più bassa, l'asso va in fondo
  const wheel = H('Ah 2c 3d 4s 5h Kd Qc');
  assert.equal(wheel.name, 'Scala al 5');
  assert.deepEqual(wheel.cards, ['5h', '4s', '3d', '2c', 'Ah']);
  assert.ok(H('6h 2c 3d 4s 5h Kd Qc').score > wheel.score);
  assert.ok(H('Ah 2h 3h 4h 5h Kd Qc').name === 'Scala colore al 5');
  // kicker
  assert.ok(H('Ac Ad Kh 7s 4d 2c 3h').score > H('Ac Ad Qh 7s 4d 2c 3h').score);
  assert.ok(H('Ac Ad Kh Ks 5d 2c 3h').score > H('Ac Ad Kh Ks 4d 2c 3h').score);
  assert.ok(H('3c 3d 3h As Ad 2c 4h').score > H('2c 2d 2h Ks Kd 5c 4h').score);
  // il tavolo gioca per tutti: pareggio
  assert.equal(H('2c 3d As Ks Qs Js Ts').score, H('4c 5d As Ks Qs Js Ts').score);
  // ordine delle carte: prima la combinazione
  assert.deepEqual(H('Ac Jd 9h 9s 4d 2c 3h').cards.slice(0, 2).map((c) => c[0]), ['9', '9']);
  // prima del flop
  assert.equal(bestHand(['Kc', 'Kd']).name, 'Coppia di re');
  assert.equal(bestHand(['Ac', 'Kd']).name, 'Carta alta: asso');
  assert.equal(fullDeck().length, 52);
  assert.equal(new Set(fullDeck()).size, 52);
  assert.ok(fullDeck().every(validCard));
  assert.equal(score5(['2c', '3d', '4h', '5s', '7c']).cat, 0);
}

/* ───────── simulatore: fa la parte del server (mazzo, carte in tavola, showdown) ───────── */
function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const shuffle = (arr, r) => {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(r() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
};
const HASH = 'f'.repeat(64);

class Sim {
  constructor(seed = 1) {
    this.log = [];
    this.s = initState('t');
    this.now = 1_700_000_000_000;
    this.decks = {};
    this.r = rng(seed);
    this.rig = null;
  }
  push(action, dt = 400) {
    this.now += Math.max(1, dt);
    const e = { seq: this.log.length, at: this.now, action };
    this.log.push(e);
    this.s = apply(this.s, e);
    return !this.s.bad.some((b) => b.seq === e.seq);
  }
  setup({ players = ['a', 'b', 'c'], cfg = {}, r = 0 } = {}) {
    this.push({ type: 'create', pid: players[0], name: players[0].toUpperCase(), hash: HASH, cfg: { title: 'Test', entry: 10, seats: 9, levelMin: 8, turnSec: 30, payout: 'all', ...cfg } });
    for (const p of players) this.push({ type: 'join', pid: p, name: p.toUpperCase(), hash: HASH });
    assert.ok(this.push({ type: 'start', pid: players[0], r }));
    return this;
  }
  hole(dseq, pid) {
    const i = this.log[dseq].action.pids.indexOf(pid);
    const d = this.decks[dseq];
    return [d[2 * i], d[2 * i + 1]];
  }
  deck(pids) {
    const rig = this.rig || {};
    this.rig = null;
    const deck = new Array(52).fill(null);
    const used = new Set();
    pids.forEach((p, i) => {
      if (rig.holes?.[p]) [deck[2 * i], deck[2 * i + 1]] = rig.holes[p];
    });
    (rig.board || []).forEach((c, k) => (deck[51 - k] = c));
    deck.forEach((c) => c && used.add(c));
    const rest = shuffle(fullDeck().filter((c) => !used.has(c)), this.r);
    return deck.map((c) => c || rest.pop());
  }
  /** esegue la prossima mossa automatica (se tocca a un giocatore non fa nulla, salvo timeouts) */
  sys({ timeouts = false } = {}) {
    const due = nextSys(this.s, this.now);
    if (!due) return false;
    const dt = due.at - this.now;
    switch (due.kind) {
      case 'wait':
        this.now = due.at;
        return true;
      case 'deal': {
        this.decks[this.log.length] = this.deck(due.pids);
        return this.push({ type: 'deal', hand: due.hand, pids: due.pids }, dt);
      }
      case 'board': {
        const d = this.decks[due.dseq];
        const all = [d[51], d[50], d[49], d[48], d[47]].slice(0, due.n);
        return this.push({ type: 'board', dseq: due.dseq, n: due.n, cards: all.slice(due.n === 3 ? 0 : due.n - 1), board: all }, dt);
      }
      case 'show':
        return this.push({ type: 'show', dseq: due.dseq, cards: Object.fromEntries(due.pids.map((p) => [p, this.hole(due.dseq, p)])) }, dt);
      case 'timeout':
        return timeouts ? this.push({ type: 'timeout', pid: due.pid, hand: due.hand }, dt) : false;
      case 'end':
        return this.push({ type: 'end', ...endPayload(this.s, this.now + Math.max(1, dt)) }, dt);
      default:
        return false;
    }
  }
  /** mosse automatiche finché non tocca a un giocatore (o finché non finisce la mano in corso) */
  run(opts) {
    for (let k = 0; k < 50; k++) {
      const had = !!this.s.hand;
      if (!this.sys(opts)) break;
      if (had && !this.s.hand) break;
    }
    return this;
  }
  act(pid, move, to) {
    return this.push({ type: 'act', pid, hand: this.s.hand?.n, move, to });
  }
  /** gioca "passa o chiama" per tutti finché cond() non è vera */
  until(cond, opts) {
    for (let k = 0; !cond(); k++) {
      if (k > 500) throw new Error('until: bloccato');
      const h = this.s.hand;
      if (h && h.phase === 'bet') this.act(h.toAct, legal(this.s, h.toAct).canCheck ? 'check' : 'call');
      else if (!this.sys(opts)) throw new Error('until: niente da fare');
    }
    return this;
  }
  get h() {
    return this.s.hand;
  }
  chips(pid) {
    return this.s.ps.find((p) => p.pid === pid).chips;
  }
}
const sumChips = (s) => s.ps.reduce((t, p) => t + p.chips, 0) + potTotal(s.hand);

/* ───────── una mano completa a 3 ───────── */
{
  const S = new Sim().setup({ players: ['a', 'b', 'c'] });
  assert.equal(S.s.status, 'running');
  S.rig = { holes: { b: ['Ac', 'Qd'], c: ['Kh', 'Ks'] }, board: ['As', 'Kd', '7h', '2c', '9s'] };
  S.run();
  const h = S.h;
  assert.equal(h.n, 1);
  assert.deepEqual([h.button, h.sb, h.bb], ['a', 'b', 'c']);
  assert.equal(h.toAct, 'a', 'a tre parla per primo il bottone');
  assert.deepEqual([S.chips('b'), S.chips('c')], [9950, 9900]);
  assert.ok(S.act('a', 'call'));
  assert.equal(S.h.toAct, 'b');
  assert.ok(S.act('b', 'raise', 300));
  assert.equal(S.h.minRaise, 200);
  const L = legal(S.s, 'c');
  assert.deepEqual([L.toCall, L.canRaise, L.minTo, L.maxTo], [200, true, 500, 10000]);
  assert.ok(!S.act('c', 'raise', 400), 'rilancio troppo piccolo');
  assert.match(S.s.bad.at(-1).why, /troppo piccolo/);
  assert.ok(!S.act('a', 'call'), 'non è il turno di a');
  assert.ok(!S.act('c', 'check'), 'non si può passare con una puntata davanti');
  assert.ok(S.act('c', 'call'));
  assert.equal(S.h.toAct, 'a');
  assert.ok(S.act('a', 'fold'));
  assert.equal(S.h.phase, 'board');
  assert.equal(potTotal(S.h), 700);
  S.run();
  assert.deepEqual(S.h.board, ['As', 'Kd', '7h']);
  assert.equal(S.h.toAct, 'b', 'dopo il flop parla il primo a sinistra del bottone ancora in mano');
  assert.ok(S.act('b', 'check'));
  assert.ok(!S.act('c', 'bet', 50), 'puntata minima = grande buio');
  assert.ok(S.act('c', 'bet', 500));
  assert.ok(S.act('b', 'call'));
  S.run();
  assert.equal(S.h.board.length, 4);
  assert.ok(S.act('b', 'check') && S.act('c', 'check'));
  S.run();
  assert.ok(S.act('b', 'check') && S.act('c', 'check'));
  assert.equal(S.h.phase, 'show');
  S.run();
  const last = S.s.last;
  assert.equal(last.pots.length, 1);
  assert.deepEqual(last.pots[0].winners, ['c']);
  assert.equal(last.pots[0].amount, 1700);
  assert.equal(last.hands.c.name, 'Tris di re');
  assert.deepEqual([S.chips('a'), S.chips('b'), S.chips('c')], [9900, 9200, 10900]);
  assert.equal(sumChips(S.s), 30000);
  // seconda mano: il bottone passa a b
  S.run();
  assert.deepEqual([S.h.n, S.h.button, S.h.sb, S.h.bb, S.h.toAct], [2, 'b', 'c', 'a', 'b']);
  // il registro riletto da capo dà lo stesso stato
  assert.equal(stable(replay(S.log, 't')), stable(S.s));
}

/* ───────── testa a testa: il bottone è piccolo buio e parla per primo solo prima del flop ───────── */
{
  const S = new Sim(2).setup({ players: ['a', 'b'], r: 1 }).run();
  assert.deepEqual([S.h.button, S.h.sb, S.h.bb, S.h.toAct], ['b', 'b', 'a', 'b']);
  assert.ok(S.act('b', 'call'));
  assert.equal(S.h.toAct, 'a', 'il grande buio ha la parola');
  assert.equal(legal(S.s, 'a').canCheck, true);
  assert.ok(S.act('a', 'check'));
  S.run();
  assert.equal(S.h.toAct, 'a', 'dopo il flop parla per primo il grande buio');
  assert.ok(S.act('a', 'bet', 100) && S.act('b', 'fold'));
  assert.equal(S.s.last.fold, true);
  assert.deepEqual([S.chips('a'), S.chips('b')], [10100, 9900]);
  S.run();
  assert.deepEqual([S.h.button, S.h.toAct], ['a', 'a'], 'il bottone si alterna');
}

/* ───────── all-in corti: chi ha già parlato può rilanciare solo davanti a un rilancio pieno ───────── */
for (const [aTo, bTo, reopen] of [[350, 420, false], [400, 520, true]]) {
  const S = new Sim(3).setup({ players: ['a', 'b', 'c', 'd'] }).run();
  assert.deepEqual([S.h.button, S.h.sb, S.h.bb, S.h.toAct], ['a', 'b', 'c', 'd']);
  S.s.ps.find((p) => p.pid === 'a').chips = aTo;
  S.s.ps.find((p) => p.pid === 'b').chips = bTo - 50;
  assert.ok(S.act('d', 'raise', 300));
  assert.ok(S.act('a', 'allin'));
  assert.equal(S.h.current, aTo);
  assert.ok(S.act('b', 'allin'));
  assert.equal(S.h.current, bTo);
  assert.equal(S.h.minRaise, 200, 'i rilanci corti non cambiano il rilancio minimo');
  assert.equal(legal(S.s, 'c').canRaise, true, 'chi non ha ancora parlato può rilanciare');
  assert.ok(S.act('c', 'call'));
  assert.equal(legal(S.s, 'd').canRaise, reopen, reopen ? 'due all-in corti fanno un rilancio pieno' : 'un rilancio corto non riapre');
  if (!reopen) assert.ok(!S.act('d', 'raise', 2000));
  // all-in: rilancio con tutte le fiches se si può rilanciare, altrimenti chiamata
  assert.ok(S.act('d', 'allin'));
  assert.equal(S.h.bet.d, reopen ? 10000 : bTo);
}

/* ───────── tutti all-in: carte scoperte, piatto principale e laterale ───────── */
{
  const S = new Sim(4).setup({ players: ['a', 'b', 'c'] });
  S.rig = { holes: { a: ['Ah', 'Ad'], b: ['Kh', 'Kd'], c: ['Qh', 'Qd'] }, board: ['2c', '7s', '9d', 'Jc', '3h'] };
  S.run();
  S.s.ps.find((p) => p.pid === 'a').chips = 2000;
  S.s.ps.find((p) => p.pid === 'b').chips = 4950; // 5000 col piccolo buio
  assert.ok(S.act('a', 'allin'));
  assert.ok(S.act('b', 'allin'));
  assert.ok(S.act('c', 'call'));
  assert.equal(S.h.runout, true);
  assert.equal(S.h.phase, 'show', 'prima si mostrano le carte');
  assert.deepEqual(buildPots(S.h).map((p) => [p.amount, p.eligible.join('')]), [[6000, 'abc'], [6000, 'bc']]);
  S.run();
  const last = S.s.last;
  assert.equal(last.board.length, 5);
  assert.deepEqual(last.pots.map((p) => [p.amount, p.winners.join('')]), [[6000, 'a'], [6000, 'b']]);
  assert.deepEqual([S.chips('a'), S.chips('b'), S.chips('c')], [6000, 6000, 5000]);
}

/* ───────── piatto diviso: le fiches dispari al primo a sinistra del bottone ───────── */
{
  const S = new Sim(5).setup({ players: ['a', 'b', 'c', 'd'] });
  S.rig = { holes: { a: ['6c', '7d'], c: ['2c', '3d'], d: ['4c', '5d'] }, board: ['As', 'Ks', 'Qs', 'Js', 'Ts'] };
  S.run();
  assert.ok(S.act('d', 'call') && S.act('a', 'call') && S.act('b', 'fold') && S.act('c', 'check'));
  for (let st = 0; st < 3; st++) {
    S.run();
    assert.ok(S.act('c', 'check') && S.act('d', 'check') && S.act('a', 'check'));
  }
  S.run();
  assert.deepEqual(S.s.last.pots[0].share, { c: 117, d: 117, a: 116 });
  assert.equal(S.s.last.pots[0].name, 'Scala reale');
  assert.equal(sumChips(S.s), 40000);
}

/* ───────── puntata non vista: torna indietro ───────── */
{
  const S = new Sim(6).setup({ players: ['a', 'b', 'c'] }).run();
  S.s.ps.find((p) => p.pid === 'c').chips = 200; // grande buio con poche fiches
  assert.ok(S.act('a', 'raise', 1000));
  assert.ok(S.act('b', 'fold'));
  assert.ok(S.act('c', 'allin'));
  assert.equal(S.h.bet.a, 300, '700 tornano ad a: nessuno poteva chiamarli');
  assert.equal(S.h.runout, true);
}

/* ───────── tempo scaduto: passa o lascia, poi salta le mani finché non torna ───────── */
{
  const S = new Sim(7).setup({ players: ['a', 'b', 'c'] }).run();
  assert.equal(S.h.toAct, 'a');
  assert.ok(!S.push({ type: 'timeout', pid: 'a', hand: 1 }, 29000), 'troppo presto');
  assert.ok(S.push({ type: 'timeout', pid: 'a', hand: 1 }, 1500));
  assert.ok(S.h.folded.includes('a'));
  assert.equal(S.s.ps.find((p) => p.pid === 'a').away, true);
  assert.ok(S.act('b', 'call') && S.act('c', 'check'));
  S.run();
  assert.ok(S.act('b', 'check'));
  assert.ok(!S.push({ type: 'timeout', pid: 'c', hand: 1 }, 1000), 'c non è assente: deve aspettare');
  assert.ok(S.act('c', 'check'));
  // mano 2: a è assente, il tempo scade subito; poi torna
  S.until(() => S.s.hand?.n === 2 && S.h.toAct === 'a');
  assert.ok(S.push({ type: 'timeout', pid: 'a', hand: 2 }, 10));
  assert.ok(S.push({ type: 'back', pid: 'a' }));
  assert.equal(S.s.ps.find((p) => p.pid === 'a').away, false);
}

/* ───────── carte scoperte fuori tempo: la mano non vale ───────── */
{
  const S = new Sim(8).setup({ players: ['a', 'b', 'c'] }).run();
  assert.ok(S.act('a', 'raise', 400));
  const d = S.decks[S.h.dseq];
  assert.ok(S.push({ type: 'board', dseq: S.h.dseq, n: 3, cards: [d[51], d[50], d[49]], board: [d[51], d[50], d[49]] }));
  assert.equal(S.s.hand, null);
  assert.ok(S.s.last.void);
  assert.equal(S.s.tamper.length, 1);
  assert.deepEqual(S.s.ps.map((p) => p.chips), [10000, 10000, 10000]);
}

/* ───────── vince senza showdown e mostra le carte per scelta ───────── */
{
  const S = new Sim(9).setup({ players: ['a', 'b'] }).run();
  assert.ok(S.act(S.h.toAct, 'raise', 300));
  const winner = S.h.pids.find((p) => p !== S.h.toAct);
  const loser = S.h.toAct;
  const dseq = S.h.dseq;
  assert.ok(S.act(loser, 'fold'));
  assert.ok(S.push({ type: 'show', own: true, dseq, cards: { [winner]: S.hole(dseq, winner) } }));
  assert.deepEqual(S.s.last.shown[winner], S.hole(dseq, winner));
}

/* ───────── eliminazioni, rebuy e premi ───────── */
{
  const S = new Sim(10).setup({ players: ['a', 'b', 'c'], cfg: { rebuy: 2, payout: 'two' } });
  S.rig = { holes: { a: ['2c', '7d'], b: ['Ah', 'Ad'], c: ['3c', '8d'] }, board: ['Kc', 'Ks', '9h', '4d', '5s'] };
  S.run();
  assert.ok(S.act('a', 'allin') && S.act('b', 'call') && S.act('c', 'fold'));
  S.run();
  const a = () => S.s.ps.find((p) => p.pid === 'a');
  assert.equal(a().chips, 0);
  assert.ok(a().bust && !a().out, 'con il rebuy aperto si aspetta la decisione');
  const due = nextSys(S.s, S.now);
  assert.equal(due.kind, 'wait');
  assert.ok(!S.push({ type: 'deal', hand: 2, pids: ['b', 'c'] }, 2000), 'niente mano nuova mentre si decide');
  assert.ok(S.push({ type: 'rebuy', pid: 'a' }, 1000));
  assert.deepEqual([a().chips, a().paid, a().buys, a().bust], [10000, 20, 2, null]);
  S.run();
  assert.deepEqual(S.h.pids, ['a', 'b', 'c']);
  // a va all-in, gli altri lasciano: a vince i bui, nessuno esce
  S.until(() => S.h.toAct === 'a');
  assert.ok(S.act('a', 'allin'));
  while (S.s.hand && S.h.phase === 'bet') S.act(S.h.toAct, 'fold');
  assert.equal(a().out, false);
  assert.equal(S.s.hand, null);
  // c resta a secco col rebuy aperto e non decide: scaduto il tempo esce, terzo
  const c = () => S.s.ps.find((p) => p.pid === 'c');
  const st = structuredClone(S.s);
  const cc = st.ps.find((p) => p.pid === 'c');
  st.ps.find((p) => p.pid === 'b').chips += cc.chips;
  cc.chips = 0;
  cc.bust = { hand: st.handNo, at: S.now, stack: 100 };
  S.s = st;
  assert.equal(nextSys(S.s, S.now).kind, 'wait');
  assert.ok(!S.push({ type: 'rebuy', pid: 'c' }, REBUY_MS), 'tempo per il rebuy scaduto');
  const d2 = nextSys(S.s, S.now);
  assert.equal(d2.kind, 'deal');
  assert.deepEqual(d2.pids, ['a', 'b']);
  assert.ok(S.sys());
  assert.equal(c().out, true);
  assert.equal(c().place, 3);
  // a dice no al rebuy: esce subito
  S.until(() => S.h.toAct === 'a');
  const st2 = structuredClone(S.s);
  st2.hand = null;
  const aa = st2.ps.find((p) => p.pid === 'a');
  st2.ps.find((p) => p.pid === 'b').chips += aa.chips;
  aa.chips = 0;
  aa.bust = { hand: st2.handNo, at: S.now, stack: 50 };
  S.s = st2;
  assert.ok(S.push({ type: 'norebuy', pid: 'a' }, 500));
  assert.deepEqual([a().out, a().place], [true, 2]);
  assert.equal(nextSys(S.s, S.now).kind, 'end');
  assert.ok(S.sys());
  assert.equal(S.s.status, 'done');
  assert.equal(S.s.ps.find((p) => p.pid === 'b').place, 1);
  // piatto: 3 ingressi + 1 rebuy = 40€, a 3 giocatori si pagano due posti (70/30)
  assert.deepEqual(S.s.prizes, { b: 28, a: 12 });
}

/* ───────── fine partita: premi in euro e saldo ───────── */
{
  const S = new Sim(11).setup({ players: ['a', 'b', 'c'], cfg: { payout: 'two', entry: 10 } });
  // c perde tutto contro a, poi b contro a
  S.rig = { holes: { a: ['Ah', 'Ad'], c: ['2c', '7d'] }, board: ['Kc', 'Ks', '9h', '4d', '5s'] };
  S.run();
  assert.ok(S.act('a', 'allin') && S.act('b', 'fold') && S.act('c', 'call'));
  S.run();
  assert.equal(S.s.ps.find((p) => p.pid === 'c').place, 3);
  // mano 2 a due: b va all-in e perde
  S.rig = { holes: { a: ['Ah', 'Ad'], b: ['2c', '7d'] }, board: ['Kc', 'Ks', '9h', '4d', '5s'] };
  S.run();
  assert.equal(S.h.toAct, 'b');
  assert.ok(S.act('b', 'allin') && S.act('a', 'call'));
  S.run();
  assert.equal(S.s.ps.find((p) => p.pid === 'b').place, 2);
  assert.equal(nextSys(S.s, S.now).kind, 'end');
  while (S.s.status === 'running' && S.sys());
  assert.equal(S.s.status, 'done');
  const places = Object.fromEntries(S.s.ps.map((p) => [p.pid, p.place]));
  assert.deepEqual(Object.values(places).sort(), [1, 2, 3]);
  const winner = S.s.ps.find((p) => p.place === 1).pid;
  const second = S.s.ps.find((p) => p.place === 2).pid;
  assert.deepEqual(S.s.prizes, { [winner]: 21, [second]: 9 });
  assert.deepEqual(prizeTable(S.s), { 1: 21, 2: 9 });
  // saldo: dal registro completo e dalle sole mosse "di contorno" viene uguale
  const full = summarize(S.s);
  const rows = S.log.filter((e) => MARKER_KINDS.includes(e.action.type)).map((e) => ({ tid: 't', seq: e.seq, kind: e.action.type, action: e.action, at: new Date(e.at).toISOString() }));
  const [mk] = summarizeRoom(rows);
  for (const pid of ['a', 'b', 'c']) {
    assert.equal(mk.players[pid].prize, full.players[pid].prize);
    assert.equal(mk.players[pid].place, full.players[pid].place);
    assert.equal(ledger([mk], pid).balance, ledger([full], pid).balance);
  }
  const L = ledger([full], winner, { gifts: [] });
  assert.equal(L.balance, 11);
  assert.deepEqual([L.games, L.wins, L.cashes], [1, 1, 1]);
  assert.deepEqual(L.moves.map((m) => [m.kind, m.before, m.after]), [['prize', -10, 11], ['entry', 0, -10]]);
  // il regalo a tutti: è il primo movimento e il saldo parte da lì
  const G = ledger([full], winner, { gifts: [{ id: 'x', amount: 20, at: 0, title: 'Regalo' }] });
  assert.deepEqual([G.balance, G.net], [31, 11]);
  assert.deepEqual(G.moves.map((m) => [m.kind, m.before, m.after]), [['prize', 10, 31], ['entry', 20, 10], ['gift', 0, 20]]);
  const given = GIFTS.reduce((t, g) => t + g.amount, 0);
  assert.equal(given, 20);
  const st = onlineStandings([full]);
  assert.equal(st[0].pid, winner);
  assert.equal(st.reduce((t, r) => t + r.net, 0), 0, 'quello che vince uno lo perdono gli altri');
  assert.ok(st.every((r) => r.balance === r.net + given), 'il regalo vale per tutti');
  const nobody = ledger([full], 'zz');
  assert.deepEqual([nobody.games, nobody.balance, nobody.net, nobody.moves.length], [0, given, 0, GIFTS.length], 'anche chi non ha mai giocato');
}

/* ───────── tavolo: posti, uscite prima del via, annullamento ───────── */
{
  const S = new Sim(12);
  S.push({ type: 'create', pid: 'a', name: 'A', hash: HASH, cfg: { entry: 5, seats: 2 } });
  assert.ok(S.push({ type: 'join', pid: 'a', name: 'A' }));
  assert.ok(S.push({ type: 'join', pid: 'b', name: 'B' }));
  assert.ok(!S.push({ type: 'join', pid: 'c', name: 'C' }), 'tavolo pieno');
  assert.ok(!S.push({ type: 'join', pid: 'a', name: 'A' }), 'già seduto');
  assert.ok(S.push({ type: 'leave', pid: 'b' }));
  assert.ok(S.push({ type: 'join', pid: 'c', name: 'C' }));
  assert.deepEqual(S.s.ps.map((p) => [p.pid, p.seat]), [['a', 0], ['c', 1]]);
  assert.ok(!S.push({ type: 'start', pid: 'c' }), 'solo chi ha creato il tavolo');
  assert.ok(S.push({ type: 'start', pid: 'a', r: 7 }));
  assert.ok(!S.push({ type: 'join', pid: 'b', name: 'B' }), 'partita iniziata');
  assert.ok(!S.push({ type: 'leave', pid: 'c' }), 'non si esce a partita iniziata');
  S.run();
  assert.ok(S.push({ type: 'cancel', pid: 'a' }));
  assert.equal(S.s.status, 'cancelled');
  const L = ledger([summarize(S.s)], 'b');
  assert.equal(L.net, 0);
  assert.equal(L.balance, GIFTS.reduce((t, g) => t + g.amount, 0));
  assert.equal(ledger([summarize(S.s)], 'a').net, 0);
  assert.equal(readCfg({ seats: 99, entry: -3, turnSec: 1 }).seats, 9);
  assert.equal(readCfg({ entry: -3 }).entry, 0);
}

/* ───────── i bui salgono col tempo del server ───────── */
{
  const S = new Sim(13).setup({ players: ['a', 'b'], cfg: { levelMin: 5 } }).run();
  assert.deepEqual(S.h.blinds, LEVELS[0]);
  S.act(S.h.toAct, 'fold');
  S.now += 5 * 60000;
  S.run();
  assert.deepEqual(S.h.blinds, LEVELS[1]);
}

/* ───────── partite a caso: le fiches e gli euro tornano sempre ───────── */
{
  let games = 0;
  let hands = 0;
  for (let g = 0; g < Number(process.env.POKER_GAMES || 120); g++) {
    const r = rng(1000 + g);
    const n = 2 + Math.floor(r() * 8);
    const players = Array.from({ length: n }, (_, i) => `p${i}`);
    const rebuy = r() < 0.4 ? 2 : 0;
    const S = new Sim(5000 + g).setup({ players, cfg: { levelMin: 2, rebuy, payout: ['all', 'two', 'three'][g % 3], entry: [5, 10, 12.5][g % 3] }, r: Math.floor(r() * 100) });
    let steps = 0;
    while (S.s.status === 'running') {
      assert.ok(++steps < 30000, `partita ${g} infinita`);
      const before = S.s.bad.length;
      const h = S.s.hand;
      const pending = S.s.ps.filter((p) => p.bust && !p.out && !p.bust.declined && S.now + 1000 < p.bust.at + REBUY_MS);
      if (pending.length && r() < 0.5) {
        const p = pending[0];
        S.push({ type: r() < 0.5 ? 'rebuy' : 'norebuy', pid: p.pid }, 1000);
      } else if (h && h.phase === 'bet') {
        const pid = h.toAct;
        const L = legal(S.s, pid);
        const x = r();
        const big = L.toCall > (L.maxTo - L.mine) * 0.3; // chiamata pesante: si lascia più spesso
        if (x < 0.03) S.push({ type: 'timeout', pid, hand: h.n }, 31000);
        else if (!L.canCheck && x < (big ? 0.6 : 0.25)) S.act(pid, 'fold');
        else if (x < 0.8 || !L.canRaise) S.act(pid, L.canCheck ? 'check' : 'call');
        else if (x < 0.83) S.act(pid, 'allin');
        else {
          const to = Math.min(L.maxTo, L.minTo + Math.floor(r() * r() * L.minTo * 3));
          S.act(pid, L.isBet ? 'bet' : 'raise', to);
        }
        if (h.phase === 'bet' && S.s.ps.find((p) => p.pid === pid)?.away && r() < 0.5) S.push({ type: 'back', pid });
      } else {
        S.sys({ timeouts: true });
      }
      assert.equal(S.s.bad.length, before, `mossa rifiutata: ${JSON.stringify(S.s.bad.at(-1))} (partita ${g})`);
      const buys = S.s.ps.reduce((t, p) => t + p.buys, 0);
      assert.equal(sumChips(S.s), buys * 10000, `fiches che non tornano (partita ${g})`);
      assert.ok(S.s.ps.every((p) => p.chips >= 0));
      if (S.s.hand?.phase === 'bet') {
        const t = S.s.hand.toAct;
        assert.ok(!S.s.hand.folded.includes(t) && !S.s.hand.allin.includes(t), 'tocca a uno che non può parlare');
      }
    }
    hands += S.s.handNo;
    assert.equal(S.s.status, 'done');
    const places = S.s.ps.map((p) => p.place).sort((x, y) => x - y);
    assert.deepEqual(places, Array.from({ length: n }, (_, i) => i + 1));
    const paidOut = Object.values(S.s.prizes).reduce((t, v) => t + v, 0);
    assert.equal(Math.round(paidOut * 100), Math.round(S.s.ps.reduce((t, p) => t + p.paid, 0) * 100), 'premi = piatto in euro');
    const sum = S.s.money.reduce((t, m) => t + m.amount, 0);
    assert.ok(Math.abs(sum) < 0.001, 'gli euro si pareggiano');
    assert.equal(stable(replay(S.log, 't')), stable(S.s), 'rileggere il registro dà lo stesso stato');
    games++;
  }
  console.log(`   ${games} partite a caso, ${hands} mani: tutto torna`);
}

console.log('✅ poker: tutti i test passati');
