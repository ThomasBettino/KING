import assert from 'node:assert/strict';
import { settle } from '../src/lib/settle.js';
import { mergeStates } from '../src/lib/merge.js';
import { computeStats, autoBadges, sortRows } from '../src/lib/stats.js';
import { demoState } from '../src/lib/demo.js';

// --- settle ---
{
  const bal = { a: 50, b: -20, c: -30, d: 10, e: -10 };
  const { transfers } = settle(bal, 1);
  const net = {};
  transfers.forEach((t) => { net[t.from] = (net[t.from] || 0) - t.amount; net[t.to] = (net[t.to] || 0) + t.amount; });
  for (const k of Object.keys(bal)) assert.equal(Math.round((net[k] || 0) * 100), Math.round(bal[k] * 100), `saldo ${k}`);
  assert.ok(transfers.length <= 4, 'max n-1 bonifici');

  // arrotondamento con residuo: 33.33/33.33/-66.66 -> somma sempre 0
  const r = settle({ a: 33.33, b: 33.33, c: -66.66 }, 1);
  const tot = r.transfers.reduce((s, t) => s + (t.to === 'c' ? -t.amount : t.amount), 0);
  assert.equal(Object.values(r.adjusted).reduce((a, b) => a + b, 0), 0);
  assert.ok(Number.isFinite(tot));

  // importi identici: 1 solo bonifico per coppia
  assert.equal(settle({ a: 20, b: -20, c: 10, d: -10 }).transfers.length, 2);
  assert.equal(settle({}).transfers.length, 0);
}

// --- stats su dati demo ---
{
  const d = demoState();
  const { rows } = computeStats(d);
  const totalNet = rows.reduce((a, r) => a + r.net, 0);
  assert.ok(Math.abs(totalNet) < 0.01, `i saldi devono fare 0, fa ${totalNet}`);
  assert.ok(rows.every((r) => r.wins <= r.played));
  const badges = autoBadges(rows);
  assert.ok(badges.find((b) => b.id === 'bancomat').winners[0].net <= Math.min(...rows.map((r) => r.net)) + 1e-9);
  assert.ok(badges.find((b) => b.id === 'boss').winners[0].net >= Math.max(...rows.map((r) => r.net)) - 1e-9);
  assert.equal(sortRows(rows, 'net')[0].net, Math.max(...rows.map((r) => r.net)));
}

// --- merge: due telefoni modificano insieme ---
{
  const base = demoState();
  const n = base.nextNight;
  const [p0, p1, p2] = base.players;
  const T = Date.now();
  const A = structuredClone(base);
  const B = structuredClone(base);
  A.nextNight.rsvp[p2.id] = { v: 'in', t: T + 1000 };
  B.nextNight.rsvp[p1.id] = { v: 'out', t: T + 2000 };
  B.nextNight.bring[1].by = p0.id; B.nextNight.bring[1].t = T + 3000;
  A.players[0].del = true; A.players[0].t = T + 5000;
  const m = mergeStates(A, B);
  assert.equal(m.nextNight.rsvp[p2.id].v, 'in');
  assert.equal(m.nextNight.rsvp[p1.id].v, 'out');
  assert.equal(m.nextNight.bring[0].by === p0.id || m.nextNight.bring.some((b) => b.by === p0.id), true);
  assert.equal(m.players.find((p) => p.id === p0.id).del, true);
  // idempotenza e commutatività del risultato
  const m2 = mergeStates(B, A);
  assert.equal(JSON.stringify(m2.nextNight.rsvp), JSON.stringify(m.nextNight.rsvp));
  assert.equal(JSON.stringify(mergeStates(m, m)), JSON.stringify(m));
  // chiusura serata non viene "resuscitata"
  const C = structuredClone(base); C.nextNight.closed = true; C.nextNight.t = T + 9000;
  assert.equal(mergeStates(B, C).nextNight.closed, true);
}
console.log('✅ tutti i test passati');
