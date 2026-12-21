// Un tavolo visto da questo telefono: legge il registro ogni ~1 s, lo rigioca con il motore e,
// quando tocca a "qualcuno" (nuova mano, carte in tavola, showdown, tempo scaduto, fine partita),
// scrive la mossa di servizio. Lo fanno tutti i telefoni al tavolo, a turno e con un po' di ritardo
// diverso per ognuno: entra solo la prima (le altre trovano il numero già preso e lasciano perdere).

import { apply, initState, nextSys, endPayload, askWindow } from './engine.js';
import { P, PokerError, fetchLog, clockOffset, keyFor, localKeys } from './api.js';

const POLL_MS = 1200;
const TIMEOUT_MARGIN = 700; // non dichiarare scaduto un turno al millisecondo: gli orologi non sono perfetti

export class TableClient {
  constructor(cfg, tid, me, { keys = localKeys } = {}) {
    this.cfg = cfg;
    this.tid = tid;
    this.me = me;
    this.keys = keys;
    this.s = initState(tid);
    this.loaded = false;
    this.error = null; // problema di rete (si riprova da soli)
    this.missing = false; // manca lo script SQL
    this.offset = 0; // ora del server - ora del telefono
    this.holes = {}; // dseq -> le mie due carte
    this.needKey = false; // sono seduto ma questo telefono non ha la chiave giusta
    this.busy = null; // mossa mia in viaggio
    this.version = 0;
    this.listeners = new Set();
    this.alive = false;
    this.timer = null;
    this.polling = null;
    this.writing = false;
    this.mine = new Set(); // seq delle mosse di servizio scritte da qui
    this.backoffUntil = 0;
    this.jitter = Math.floor(Math.random() * 250);
    this.clockAt = 0;
  }

  subscribe = (fn) => {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  };
  getVersion = () => this.version;
  emit() {
    this.version++;
    for (const f of this.listeners) f();
  }
  now() {
    return Date.now() + this.offset;
  }

  /* ───────────── ciclo ───────────── */

  start() {
    if (this.alive) return;
    this.alive = true;
    this.onVis = () => document.visibilityState === 'visible' && this.kick(0);
    document.addEventListener('visibilitychange', this.onVis);
    this.kick(0);
  }
  stop() {
    this.alive = false;
    clearTimeout(this.timer);
    document.removeEventListener('visibilitychange', this.onVis);
  }
  kick(ms = 0) {
    clearTimeout(this.timer);
    if (this.alive) this.timer = setTimeout(() => this.tick(), ms);
  }
  async tick() {
    if (!this.alive || document.visibilityState === 'hidden') return; // riparte quando torni sull'app
    if (Date.now() - this.clockAt > 60000) await this.syncClock();
    await this.poll();
    await this.drive();
    this.ensureHole();
    this.kick(this.wait());
  }
  /** fra quanto ricontrollare: ~1 s, o prima se una mossa di servizio sta per scadere */
  wait() {
    const due = this.due();
    if (!due) return POLL_MS;
    return Math.max(80, Math.min(POLL_MS, due.when - this.now() + 20));
  }
  async syncClock() {
    this.clockAt = Date.now();
    try {
      this.offset = await clockOffset(this.cfg);
    } catch {
      this.clockAt = Date.now() - 50000; // riprova fra poco
    }
  }

  async poll() {
    if (this.polling) return this.polling;
    this.polling = (async () => {
      try {
        const rows = await fetchLog(this.cfg, this.tid, this.s.lastSeq);
        this.ingest(rows);
        const was = this.error || !this.loaded;
        this.error = null;
        this.missing = false;
        this.loaded = true;
        if (was) this.emit();
      } catch (e) {
        if (e.code === 'missing') this.missing = true;
        if (this.error !== e.message) {
          this.error = e.message;
          this.emit();
        }
      } finally {
        this.polling = null;
      }
    })();
    return this.polling;
  }

  ingest(rows) {
    let s = this.s;
    for (const r of rows) s = apply(s, r);
    if (s === this.s) return;
    this.s = s;
    // una mossa di servizio scritta da qui è stata scartata (di solito: orologio sballato) → pausa e riallinea
    if (s.bad.some((b) => this.mine.has(b.seq))) {
      for (const b of s.bad) this.mine.delete(b.seq);
      this.backoffUntil = this.now() + 2500;
      this.clockAt = 0;
    }
    const seated = s.ps.some((p) => p.pid === this.me) || s.by === this.me;
    this.needKey = seated && s.status !== 'done' && s.status !== 'cancelled' && (!this.keys.get(this.tid) || this.needKey);
    this.emit();
  }

  accept(res, t0) {
    if (!res || typeof res.seq !== 'number') return this.kick(0);
    if (t0 && res.at) {
      // l'ora scritta dal server sulla mossa: buona occasione per riallineare l'orologio
      const mid = (t0 + Date.now()) / 2;
      const off = Date.parse(res.at) - mid;
      if (Number.isFinite(off)) this.offset = this.offset * 0.5 + off * 0.5;
    }
    if (res.seq === this.s.lastSeq + 1) this.ingest([res]);
    else this.kick(0);
  }

  /* ───────────── mosse di servizio ───────────── */

  /** la prossima mossa di servizio e quando la scriverei io */
  due() {
    const s = this.s;
    if (!this.loaded || s.status !== 'running') return null;
    const due = nextSys(s, this.now());
    if (!due || due.kind === 'wait') return due && { ...due, when: due.at };
    return { ...due, when: due.at + (due.kind === 'timeout' ? TIMEOUT_MARGIN : 0) + this.delay() };
  }
  /** chi è al tavolo scrive per primo; gli altri aspettano il loro turno, chi guarda soltanto per ultimo */
  delay() {
    const s = this.s;
    const seated = s.ps.filter((p) => !p.out).map((p) => p.pid);
    const i = seated.indexOf(this.me);
    if (i < 0) return 4000 + this.jitter * 4;
    const k = seated.length;
    return ((i - (s.handNo % k) + k) % k) * 900 + this.jitter;
  }

  async drive() {
    const due = this.due();
    if (!due || due.kind === 'wait' || this.writing) return;
    const now = this.now();
    if (now < due.when || now < this.backoffUntil) return;
    const { cfg, tid, s } = this;
    const seq = s.lastSeq + 1;
    this.writing = true;
    const t0 = Date.now();
    try {
      let res;
      if (due.kind === 'deal') res = await P.deal(cfg, tid, seq, due.hand, due.pids);
      else if (due.kind === 'board') res = await P.board(cfg, tid, seq, due.dseq, due.n);
      else if (due.kind === 'show') res = await P.show(cfg, tid, seq, due.dseq, due.pids);
      else if (due.kind === 'timeout') res = await P.sys(cfg, tid, seq, { type: 'timeout', pid: due.pid, hand: due.hand });
      else if (due.kind === 'end') {
        const pay = endPayload(s, now);
        if (!pay) return;
        res = await P.sys(cfg, tid, seq, { type: 'end', ...pay });
      }
      if (res) this.mine.add(res.seq);
      this.accept(res, t0);
    } catch (e) {
      if (e.code === 'conflict') await this.poll(); // l'ha già scritta un altro
      else this.backoffUntil = this.now() + (e.code === 'net' ? 1500 : 4000);
    } finally {
      this.writing = false;
    }
  }

  /* ───────────── le mie carte ───────────── */

  async ensureHole() {
    const h = this.s.hand;
    if (!h || !h.pids.includes(this.me) || this.holes[h.dseq] || this.holeBusy === h.dseq) return;
    const secret = this.keys.get(this.tid);
    if (!secret) {
      if (!this.needKey) {
        this.needKey = true;
        this.emit();
      }
      return;
    }
    this.holeBusy = h.dseq;
    try {
      const cards = await P.hole(this.cfg, this.tid, h.dseq, secret);
      if (Array.isArray(cards)) {
        this.holes = Object.fromEntries([...Object.entries(this.holes).slice(-3), [h.dseq, cards]]);
        this.emit();
      }
    } catch (e) {
      if (e.code === 'rule' && /seduto/.test(e.message)) {
        this.needKey = true;
        this.emit();
      }
    } finally {
      this.holeBusy = null;
    }
  }

  /* ───────────── le mie mosse ───────────── */

  /** scrive una mossa; se un altro ha preso il numero, rilegge e riprova finché ha ancora senso */
  async write(kind, call, stillValid = () => true) {
    this.busy = kind;
    this.emit();
    try {
      for (let attempt = 0; attempt < 4; attempt++) {
        const t0 = Date.now();
        try {
          const res = await call(this.s.lastSeq + 1);
          this.accept(res, t0);
          // entrata nel registro ma contro le regole: tutti la ignorano, lo diciamo a chi l'ha fatta
          const bad = res && this.s.bad.find((b) => b.seq === res.seq);
          if (bad) throw new PokerError('rule', `Mossa non valida: ${bad.why}`);
          return true;
        } catch (e) {
          if (e.code !== 'conflict') throw e;
          await this.poll();
          if (!stillValid(this.s)) return false;
        }
      }
      return false;
    } finally {
      this.busy = null;
      this.emit();
    }
  }

  secret() {
    const k = this.keys.get(this.tid);
    if (!k) {
      this.needKey = true;
      this.emit();
      throw new PokerError('rule', 'Questo telefono non ha la chiave del tavolo');
    }
    return k;
  }

  /** mossa firmata: act, leave, start, cancel, back, away, rebuy, norebuy, ask, pass */
  async send(action) {
    const secret = this.secret();
    const valid =
      action.type === 'act'
        ? (s) => s.hand && s.hand.n === action.hand && s.hand.phase === 'bet' && s.hand.toAct === this.me
        : action.type === 'ask' || action.type === 'pass'
          ? (s) => !!askWindow(s) // la mano nuova è già partita: non serve più
          : () => true;
    try {
      return await this.write(action.type, (seq) => P.act(this.cfg, this.tid, seq, secret, action), valid);
    } catch (e) {
      if (e.code === 'rule' && /seduto/.test(e.message)) {
        this.needKey = true;
        this.emit();
      }
      throw e;
    }
  }

  act(move, to) {
    const h = this.s.hand;
    return this.send({ type: 'act', move, ...(to != null ? { to } : {}), hand: h?.n });
  }

  async join(name) {
    const { hash } = await keyFor(this.tid, { keys: this.keys });
    return this.write('join', (seq) => P.join(this.cfg, this.tid, seq, this.me, name, hash), (s) => s.status === 'open' && !s.ps.some((p) => p.pid === this.me));
  }

  /** gioca da questo telefono: nuova chiave (la vecchia smette di valere, e lo vedono tutti) */
  async rekey() {
    const { hash } = await keyFor(this.tid, { fresh: true, keys: this.keys });
    const ok = await this.write('rekey', (seq) => P.rekey(this.cfg, this.tid, seq, this.me, hash));
    if (ok) {
      this.needKey = false;
      this.holes = {};
      this.emit();
      this.ensureHole();
    }
    return ok;
  }

  /** mostra a tutti le mie carte dell'ultima mano */
  async showMine() {
    const secret = this.secret();
    const dseq = this.s.last?.dseq;
    if (dseq == null) return false;
    return this.write('mine', (seq) => P.mine(this.cfg, this.tid, seq, dseq, secret), (s) => s.last?.dseq === dseq);
  }
}
