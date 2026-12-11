import assert from 'node:assert/strict';
import { mergeStates } from '../src/lib/merge.js';
import { computeStats, sortRows } from '../src/lib/stats.js';
import { demoState } from '../src/lib/demo.js';
import { pull, parseInvite } from '../src/lib/remote.js';

// --- remote: header giusti per chiavi nuove e legacy, URL normalizzato, link invito ---
{
  const calls = [];
  globalThis.fetch = async (url, opts) => { calls.push({ url, opts }); return { ok: true, json: async () => [] }; };
  await pull({ url: 'https://abc.supabase.co/', key: 'sb_publishable_xyz', room: 'r1' });
  assert.equal(calls[0].opts.headers.apikey, 'sb_publishable_xyz');
  assert.equal(calls[0].opts.headers.Authorization, undefined);
  assert.ok(calls[0].url.startsWith('https://abc.supabase.co/rest/v1/rooms?id=eq.r1'));
  await pull({ url: 'abc.supabase.co/rest/v1/', key: 'eyJhbGciOiJIUzI1NiJ9.x.y', room: 'r1' });
  assert.equal(calls[1].opts.headers.Authorization, 'Bearer eyJhbGciOiJIUzI1NiJ9.x.y');
  assert.ok(calls[1].url.startsWith('https://abc.supabase.co/rest/v1/rooms?'));
  const cfg = { url: 'https://abc.supabase.co', key: 'sb_publishable_xyz', room: 'stanza42' };
  const link = 'https://x.github.io/KING/#join=' + Buffer.from(JSON.stringify(cfg)).toString('base64');
  assert.deepEqual(parseInvite(link), cfg);
  assert.equal(parseInvite('https://x.github.io/KING/'), null);
  globalThis.fetch = async () => ({ ok: false, status: 404, text: async () => '{"code":"PGRST205","message":"Could not find the table public.rooms"}' });
  await assert.rejects(pull(cfg), /Tabella "rooms" non trovata/);
  globalThis.fetch = async () => { throw new TypeError('Failed to fetch'); };
  await assert.rejects(pull(cfg), /Non riesco a raggiungere Supabase/);
}

// --- stats su dati demo ---
{
  const d = demoState();
  const { rows } = computeStats(d);
  const totalNet = rows.reduce((a, r) => a + r.net, 0);
  assert.ok(Math.abs(totalNet) < 0.01, `i saldi devono fare 0, fa ${totalNet}`);
  assert.ok(rows.every((r) => r.wins <= r.played));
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
  // il titolo cambiato su un telefono sopravvive alle conferme fatte su un altro
  const D = structuredClone(base); D.nextNight.title = 'La rivincita'; D.nextNight.t = T + 7000;
  const E = structuredClone(base); E.nextNight.rsvp[p2.id] = { v: 'in', t: T + 8000 };
  const de = mergeStates(D, E);
  assert.equal(de.nextNight.title, 'La rivincita');
  assert.equal(de.nextNight.rsvp[p2.id].v, 'in');
  // chiusura serata non viene "resuscitata"
  const C = structuredClone(base); C.nextNight.closed = true; C.nextNight.t = T + 9000;
  assert.equal(mergeStates(B, C).nextNight.closed, true);
}
console.log('✅ tutti i test passati');
