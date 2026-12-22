import assert from 'node:assert/strict';
import { mergeStates } from '../src/lib/merge.js';
import { computeStats, sortRows } from '../src/lib/stats.js';
import { demoState } from '../src/lib/demo.js';
import { pull, push, stamp, parseInvite } from '../src/lib/remote.js';
import { syncRound } from '../src/lib/syncer.js';
import { initialView, clampView, zoomView, sourceRect } from '../src/lib/photo.js';
import { sameName, stable } from '../src/lib/util.js';
import { CHANGELOG, LATEST, BASELINE, ACTIONS, unseenSince } from '../src/lib/changelog.js';
import { inviteHash } from '../src/lib/remote.js';
import { onboardingNeeded, firstStep } from '../src/lib/onboarding.js';
import { ticketNo, nightNumber, rsvpEntry, tornEntry, untornEntry, arrivals, tornSnapshot, ticketsOf, inviteDue, newArrivals, inviteText } from '../src/lib/tickets.js';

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

// --- remote: controllo leggero (solo updated_at), pull con data, push che ritorna la data del server ---
{
  const calls = [];
  const cfg = { url: 'https://abc.supabase.co', key: 'sb_publishable_xyz', room: 'r1' };
  globalThis.fetch = async (url, opts) => {
    calls.push({ url, opts });
    if (opts && opts.method === 'POST') return { ok: true, json: async () => [{ updated_at: '2026-12-11T10:00:00.5+00:00' }] };
    return { ok: true, json: async () => [{ updated_at: 'S1', data: { players: [] } }] };
  };
  assert.equal(await stamp(cfg), 'S1');
  assert.ok(calls[0].url.endsWith('rooms?id=eq.r1&select=updated_at'), calls[0].url);
  assert.deepEqual(await pull(cfg), { data: { players: [] }, stamp: 'S1' });
  assert.ok(calls[1].url.endsWith('&select=data,updated_at'));
  assert.equal(await push(cfg, { players: [] }), '2026-12-11T10:00:00.5+00:00');
  assert.ok(calls[2].url.includes('on_conflict=id') && calls[2].url.includes('select=updated_at'));
  assert.match(calls[2].opts.headers.Prefer, /return=representation/);
  globalThis.fetch = async () => ({ ok: true, json: async () => [] });
  assert.deepEqual(await pull(cfg), { data: null, stamp: null });
  assert.equal(await stamp(cfg), null);
}

// --- sync: scarica tutto (foto comprese) solo quando sul server è cambiato qualcosa ---
{
  const cfg = { url: 'https://abc.supabase.co', key: 'k', room: 'r1' };
  const server = { stamp: null, data: null, n: 0 };
  const log = [];
  const io = {
    stamp: async () => { log.push('stamp'); return server.stamp; },
    pull: async () => { log.push('pull'); return { data: server.data, stamp: server.stamp }; },
    push: async (_c, d) => { log.push('push'); server.data = structuredClone(d); server.stamp = `S${++server.n}`; return server.stamp; },
  };
  const photo = 'data:image/webp;base64,' + 'A'.repeat(9000);
  let local = { players: [{ id: 'a', name: 'Anna', emoji: '🦈', photo, t: 1 }], nights: [], nextNight: null };
  // 1) stanza vuota: scarica, poi carica i dati locali
  let r = await syncRound(cfg, local, null, io);
  assert.deepEqual(log.splice(0), ['stamp', 'pull', 'push']);
  assert.equal(r.cache.stamp, 'S1');
  // 2) niente di nuovo: solo il controllo leggero, nessun download né upload
  r = await syncRound(cfg, local, r.cache, io);
  assert.deepEqual(log.splice(0), ['stamp']);
  assert.equal(r.localChanged, false);
  // 3) modifica locale: carica senza riscaricare
  local = structuredClone(local); local.players.push({ id: 'b', name: 'Bea', emoji: '🐺', t: 2 });
  r = await syncRound(cfg, local, r.cache, io);
  assert.deepEqual(log.splice(0), ['stamp', 'push']);
  // 4) un altro telefono cambia la foto: il controllo lo vede e scarica
  server.data.players.find((p) => p.id === 'b').photo = 'data:image/jpeg;base64,BBBB';
  server.data.players.find((p) => p.id === 'b').t = 3;
  server.stamp = 'S-altro';
  r = await syncRound(cfg, local, r.cache, io);
  assert.deepEqual(log.splice(0), ['stamp', 'pull']);
  assert.equal(r.localChanged, true);
  assert.equal(r.merged.players.find((p) => p.id === 'b').photo, 'data:image/jpeg;base64,BBBB');
  assert.equal(r.merged.players.find((p) => p.id === 'a').photo, photo);
  // 5) cambio stanza: la cache vecchia non vale
  r = await syncRound({ ...cfg, room: 'r2' }, local, r.cache, io);
  assert.equal(log.splice(0)[1], 'pull');
}

// --- foto: ritaglio sempre dentro l'immagine, zoom attorno al punto toccato ---
{
  const W = 4000, H = 3000, B = 300;
  const v0 = initialView(W, H, B);
  assert.equal(v0.scale, B / H); // copre il riquadro col lato corto
  const r0 = sourceRect(v0, B);
  assert.ok(Math.abs(r0.size - H) < 1e-6 && Math.abs(r0.sx - (W - H) / 2) < 1e-6 && r0.sy === 0);
  // trascinando oltre il bordo l'immagine si ferma
  const far = clampView({ ...v0, x: 500, y: -9999 }, W, H, B);
  assert.equal(far.x, 0);
  assert.ok(Math.abs(far.y - (B - H * v0.scale)) < 1e-9);
  // zoom: il punto sotto il dito resta fermo e il ritaglio resta dentro l'immagine
  const v1 = zoomView(v0, 2, W, H, B, 150, 150);
  const before = { x: (150 - v0.x) / v0.scale, y: (150 - v0.y) / v0.scale };
  const after = { x: (150 - v1.x) / v1.scale, y: (150 - v1.y) / v1.scale };
  assert.ok(Math.abs(before.x - after.x) < 1e-6 && Math.abs(before.y - after.y) < 1e-6);
  const r1 = sourceRect(v1, B);
  assert.ok(r1.sx >= 0 && r1.sy >= 0 && r1.sx + r1.size <= W + 1e-6 && r1.sy + r1.size <= H + 1e-6);
  assert.equal(zoomView(v0, 99, W, H, B).zoom, 4);
  assert.equal(zoomView(v0, 0.1, W, H, B).zoom, 1);
  // foto verticale: si parte più in alto del centro (lì di solito c'è la faccia)
  const vp = initialView(1000, 2000, B);
  assert.ok(sourceRect(vp, B).sy < (2000 - 1000) / 2);
}

// --- novità: versioni in ordine, pop-up solo con quello che non hai visto ---
{
  const vs = CHANGELOG.map((r) => r.v);
  assert.deepEqual(vs, [...vs].sort((a, b) => b - a), 'CHANGELOG va dal più recente');
  assert.equal(new Set(vs).size, vs.length, 'versioni ripetute');
  assert.equal(LATEST, vs[0]);
  for (const r of CHANGELOG) {
    assert.ok(r.title && r.items.length, `voce ${r.v} vuota`);
    for (const it of r.items) {
      assert.ok(it.icon && it.title && it.text, `riga incompleta nella v${r.v}`);
      if (it.action) assert.ok(ACTIONS[it.action], `azione sconosciuta: ${it.action}`);
    }
  }
  assert.equal(unseenSince(String(LATEST)), null); // già tutto visto
  assert.deepEqual(unseenSince(null).map((r) => r.v), vs.filter((v) => v > BASELINE)); // chi c'era prima del pop-up
  assert.deepEqual(unseenSince(String(LATEST - 1)).map((r) => r.v), [LATEST]);
}

// --- registrazione al primo avvio ---
{
  const marco = { id: 'm', name: 'Marco', emoji: '🦈' };
  assert.equal(onboardingNeeded({ mePlayer: null, askedPhoto: false }), 'register');
  assert.equal(onboardingNeeded({ mePlayer: marco, askedPhoto: false }), 'photo'); // registrato senza foto
  assert.equal(onboardingNeeded({ mePlayer: marco, askedPhoto: true }), null); // chiesta una volta basta
  assert.equal(onboardingNeeded({ mePlayer: { ...marco, photo: 'data:x' }, askedPhoto: false }), null);
  // da dove parte
  assert.equal(firstStep({ mode: 'photo', syncEnabled: true, players: [marco], synced: true }), 'photo');
  assert.equal(firstStep({ mode: 'register', syncEnabled: false, players: [], synced: false }), 'join'); // app vuota e scollegata
  assert.equal(firstStep({ mode: 'register', syncEnabled: true, players: [], synced: false }), 'loading'); // aspetta il gruppo
  assert.equal(firstStep({ mode: 'register', syncEnabled: true, players: [], synced: true }), 'name'); // gruppo nuovo
  assert.equal(firstStep({ mode: 'register', syncEnabled: true, players: [marco], synced: false }), 'who');
  assert.equal(firstStep({ mode: 'register', syncEnabled: false, players: [marco], synced: false }), 'who'); // solo locale
}

// --- link d'invito: quello nell'indirizzo si rilegge uguale ---
{
  const cfg = { url: 'https://abc.supabase.co', key: 'sb_publishable_xyz', room: 'stanza-è-42' };
  assert.deepEqual(parseInvite('https://x.github.io/KING/' + inviteHash(cfg)), cfg);
}

// --- nomi doppi in registrazione ---
assert.ok(sameName(' Marco  B ', 'marco b'));
assert.ok(!sameName('Marco', 'Marco B'));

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
  // la foto messa su un telefono sopravvive alle conferme fatte su un altro
  const F = structuredClone(base); F.players[1].photo = 'data:image/webp;base64,XYZ'; F.players[1].t = T + 10000;
  const G = structuredClone(base); G.nextNight.rsvp[p1.id] = { v: 'in', t: T + 11000 };
  const fg = mergeStates(F, G);
  assert.equal(fg.players.find((p) => p.id === F.players[1].id).photo, 'data:image/webp;base64,XYZ');
  assert.equal(fg.nextNight.rsvp[p1.id].v, 'in');
  // ...e anche toglierla (photo vuota, più recente) vince
  const H2 = structuredClone(F); H2.players[1].photo = ''; H2.players[1].t = T + 12000;
  assert.equal(mergeStates(F, H2).players.find((p) => p.id === F.players[1].id).photo, '');
}
// --- biglietti d'ingresso: numeri, strappo, merge tra telefoni, invito, collezione, annunci ---
{
  const base = demoState();
  const [p0, p1, p2, p3] = base.players;
  const n = base.nextNight;
  const T = Date.now();
  // numero del biglietto: 4 cifre, stabile, diverso tra persone
  assert.match(ticketNo(n.id, p0.id), /^\d{4}$/);
  assert.equal(ticketNo(n.id, p0.id), ticketNo(n.id, p0.id));
  assert.notEqual(ticketNo(n.id, p0.id), ticketNo(n.id, p1.id));
  // numero della serata: dopo le 5 serate demo è la 6ª
  assert.equal(nightNumber(base, n.date), 6);
  // strappare rende "Ci sono"; restare "Ci sono" tiene lo strappo, "Pacco" lo toglie
  const torn = tornEntry({ v: 'out', t: 1 }, p1.id, T);
  assert.deepEqual(torn, { v: 'in', t: T, torn: T, tornBy: p1.id });
  assert.equal(rsvpEntry(torn, 'in', T + 1).torn, T);
  assert.equal(rsvpEntry(torn, 'out', T + 1).torn, undefined);
  assert.deepEqual(rsvpEntry(undefined, 'in', T), { v: 'in', t: T });
  assert.deepEqual(untornEntry(torn, T + 2), { v: 'in', t: T + 2 });
  // due telefoni strappano insieme biglietti diversi: restano entrambi (merge persona per persona)
  const A = structuredClone(base);
  const B = structuredClone(base);
  A.nextNight.rsvp[p2.id] = tornEntry(A.nextNight.rsvp[p2.id], p2.id, T + 100);
  B.nextNight.rsvp[p3.id] = tornEntry(B.nextNight.rsvp[p3.id], p0.id, T + 200);
  const m = mergeStates(A, B);
  assert.deepEqual(arrivals(m.nextNight).map((a) => a.id), [p2.id, p3.id]);
  assert.equal(arrivals(m.nextNight)[1].by, p0.id);
  assert.equal(stable(mergeStates(B, A).nextNight.rsvp), stable(m.nextNight.rsvp), 'stesso risultato in qualunque ordine');
  // "biglietti mandati" è un campo della serata con t nuovo: vince sulla copia vecchia e non cancella gli strappi
  const S = structuredClone(base);
  Object.assign(S.nextNight, { ticketAt: T + 300, ticketBy: p0.id, t: T + 300 });
  const ms = mergeStates(B, S);
  assert.equal(ms.nextNight.ticketAt, T + 300);
  assert.ok(ms.nextNight.rsvp[p3.id].torn, 'lo strappo arrivato da B resta');
  // invito: una volta per serata, non a chi l'ha mandato, non a chi non è registrato, non prima dell'invio
  assert.equal(inviteDue({ next: ms.nextNight, me: p1.id, seen: null }), true);
  assert.equal(inviteDue({ next: ms.nextNight, me: p1.id, seen: ms.nextNight.id }), false);
  assert.equal(inviteDue({ next: ms.nextNight, me: p0.id, seen: null }), false);
  assert.equal(inviteDue({ next: ms.nextNight, me: null, seen: null }), false);
  assert.equal(inviteDue({ next: base.nextNight, me: p1.id, seen: null }), false);
  assert.equal(inviteDue({ next: { ...ms.nextNight, closed: true }, me: p1.id, seen: null }), false);
  // fotografia per lo storico e collezione nel profilo
  const snap = tornSnapshot(m.nextNight.rsvp);
  assert.deepEqual(snap, { [p2.id]: T + 100, [p3.id]: T + 200 });
  const st = structuredClone(m);
  let col = ticketsOf(st, p2.id);
  assert.equal(col[0].live, true, 'serata in corso: il biglietto strappato è già in collezione');
  assert.equal(col[0].no, ticketNo(n.id, p2.id));
  st.nights.push({ id: 'chiusa', nextId: n.id, title: n.title, date: n.date, host: n.hostId, address: n.address, buyIn: 20, rebuyCost: 10, entries: [], pacchi: [], torn: snap, t: T });
  st.nextNight.closed = true;
  col = ticketsOf(st, p2.id);
  const closed = col.find((x) => x.key === 'chiusa');
  assert.ok(closed && !closed.live, 'chiusa la serata, il biglietto passa nello storico');
  assert.equal(closed.no, ticketNo(n.id, p2.id), 'con lo stesso numero');
  assert.equal(closed.nightNo, 6);
  assert.equal(col.filter((x) => x.live).length, 0, 'la serata chiusa non conta due volte');
  assert.deepEqual(ticketsOf(st, null), []);
  // nelle serate demo ha il biglietto chi ha giocato
  const played = base.nights.filter((x) => x.entries.some((e) => e.playerId === p0.id)).length;
  assert.equal(ticketsOf(base, p0.id).length, played);
  // annunci degli arrivi: solo nuovi, recenti, non i propri né quelli segnati da me
  const known = new Set();
  const nx = structuredClone(m.nextNight);
  assert.deepEqual(newArrivals(nx, known, { me: p2.id, now: T + 1000 }).map((a) => a.id), [p3.id]);
  assert.deepEqual(newArrivals(nx, known, { me: p2.id, now: T + 1000 }), [], 'già annunciati');
  nx.rsvp[p1.id] = tornEntry(nx.rsvp[p1.id], p1.id, T);
  assert.deepEqual(newArrivals(nx, known, { me: null, now: T + 5 * 60000 }), [], 'troppo vecchio');
  nx.rsvp[p0.id] = tornEntry(nx.rsvp[p0.id], p2.id, T + 2000);
  assert.deepEqual(newArrivals(nx, known, { me: p2.id, now: T + 3000 }), [], 'segnato da me');
  // testo del messaggio WhatsApp
  const txt = inviteText({ next: n, host: p0, going: 2, link: 'https://x/KING/#join=abc' });
  assert.match(txt, /BIGLIETTO D’INGRESSO/);
  assert.match(txt, /Torneo di Natale/);
  assert.match(txt, /2\/8 confermati/);
  assert.match(txt, /#join=abc$/);
  const txt0 = inviteText({ next: n, host: p0, going: 0, link: 'https://x/' });
  assert.match(txt0, /🪑 8 posti/, 'appena creata: niente "0/8 confermati"');
  assert.doesNotMatch(txt0, /confermati/);
}

// --- presenza: chi è online (senza fidarsi degli orologi dei telefoni) e cosa beve ---
{
  const P = await import('../src/lib/presence.js');
  const { observe, statusOf, liveDrink, seenLabel, cleanRow, ONLINE_MS, DRINK_MS, BEAT_MS } = P;
  assert.deepEqual(P.DRINKS.map((d) => d.id), ['birra', 'vino', 'coca', 'acqua', 'te']);
  for (const d of P.DRINKS) assert.ok(d.name && d.the && d.emoji && d.note && d.served && d.act, d.id);
  assert.equal(P.drinkById('te').name, 'Tè');
  assert.ok(ONLINE_MS > 2 * BEAT_MS, 'un battito perso non basta per sparire');

  const now = 1_800_000_000_000;
  const row = (at, extra = {}) => ({ at, off: false, drink: null, ...extra });
  // prima occhiata: mi fido di "at", ma mai del futuro
  let seen = observe({}, { a: row(now - 10000), b: row(now - 200000), c: row(now + 3600000) }, ['a', 'b', 'c', 'd'], now);
  assert.equal(seen.a.seenAt, now - 10000);
  assert.equal(seen.c.seenAt, now, 'orologio avanti di un’ora: lo conto visto adesso, non nel futuro');
  assert.deepEqual(seen.d, { at: null, seenAt: null });
  const st = (pid, rows, t = now) => statusOf(rows[pid], seen[pid], t);
  let rows = { a: row(now - 10000), b: row(now - 200000), c: row(now + 3600000) };
  assert.equal(st('a', rows).online, true);
  assert.equal(st('b', rows).online, false, 'ultimo segnale 200 secondi fa');
  assert.equal(st('c', rows).online, true);
  assert.equal(st('c', rows, now + ONLINE_MS + 1).online, false, 'smette di scrivere: sparisce anche con l’orologio avanti');
  assert.deepEqual(statusOf(undefined, seen.d, now), { online: false, lastAt: null, drink: null });
  assert.equal(st('b', rows).lastAt, now - 200000);
  assert.equal(st('a', rows).lastAt, now, 'online: visto adesso');

  // orologio indietro di 5 minuti: alla prima occhiata sembra via, al battito dopo è online
  const t1 = now + 30000;
  rows = { a: row(now - 10000), b: row(t1 - 300000) };
  seen = observe(seen, rows, ['a', 'b'], t1, now);
  assert.equal(seen.a.seenAt, now - 10000, 'stesso "at": niente di nuovo');
  assert.equal(seen.b.seenAt, now, 'ha scritto dopo il controllo di prima');
  assert.equal(statusOf(rows.b, seen.b, t1).online, true);
  assert.equal(statusOf(rows.b, seen.b, t1).lastAt, t1);
  const same = observe(seen, rows, ['a', 'b'], t1 + 1000, t1);
  assert.equal(same.a, seen.a, 'riga uguale: stesso oggetto');

  // app chiusa: off, e "visto" dall'ultimo segnale
  const t2 = t1 + 30000;
  rows = { a: row(t2 - 2000, { off: true }), b: rows.b };
  seen = observe(seen, rows, ['a', 'b'], t2, t1);
  assert.equal(statusOf(rows.a, seen.a, t2).online, false);
  assert.equal(statusOf(rows.a, seen.a, t2).lastAt, t2 - 2000);
  // ero via da un'ora: un cambio vecchio di 40 minuti non lo fa sembrare online
  const t3 = t2 + 3600000;
  rows = { a: row(t3 - 2400000), b: rows.b };
  seen = observe(seen, rows, ['a', 'b'], t3, t2);
  assert.equal(statusOf(rows.a, seen.a, t3).online, false);
  // un giocatore nuovo (non chiesto prima): prima occhiata, non "appena visto"
  const s4 = observe(seen, { a: rows.a, n: row(t3 - 3000000) }, ['a', 'n'], t3 + 1000, t3);
  assert.equal(statusOf(row(t3 - 3000000), s4.n, t3 + 1000).online, false);

  // bibite: valgono 4 ore, quelle sconosciute non esistono
  assert.equal(liveDrink({ id: 'birra', at: now - 1000 }, now).id, 'birra');
  assert.equal(liveDrink({ id: 'birra', at: now - DRINK_MS - 1 }, now), null, 'la birra di ieri sera non conta');
  assert.equal(liveDrink({ id: null, at: now }, now), null, '«niente, grazie»');
  assert.equal(cleanRow({ at: now, drink: { id: 'assenzio', at: now } }).drink.id, null);
  assert.equal(cleanRow({ at: 'ieri' }), null);
  assert.equal(cleanRow(null), null);
  assert.equal(statusOf(row(now - 999999, { off: true, drink: { id: 'vino', at: now - 1000 } }), null, now).drink.id, 'vino', 'la bibita resta anche da offline');

  // "visto ... fa"
  assert.equal(seenLabel(null, now), 'non ancora visto');
  assert.equal(seenLabel(now - 20000, now), 'visto poco fa');
  assert.equal(seenLabel(now - 5 * 60000, now), 'visto 5 min fa');
  assert.equal(seenLabel(now - 60 * 60000, now), 'visto 1 ora fa');
  assert.equal(seenLabel(now - 3 * 3600000, now), 'visto 3 ore fa');
  assert.match(seenLabel(now - 20 * 3600000, now), /^visto (ieri|oggi) alle \d\d:\d\d$/);
  assert.equal(seenLabel(now - 3 * 86400000, now), 'visto 3 giorni fa');
  assert.match(seenLabel(now - 40 * 86400000, now), /^visto il \d+ \S+/);

  // Supabase: righe nella tabella rooms, id "<gruppo>~presenza~<giocatore>"
  const cfg = { url: 'https://abc.supabase.co/', key: 'sb_publishable_xyz', room: 'gr"up,po' };
  const calls = [];
  globalThis.fetch = async (url, opts = {}) => {
    calls.push({ url, opts });
    if (opts.method === 'POST') return { ok: true, json: async () => null };
    return {
      ok: true,
      json: async () => [
        { id: 'gr"up,po~presenza~p1', data: { at: now, off: false, drink: { id: 'coca', at: now } } },
        { id: 'gr"up,po~presenza~p2', data: { boh: 1 } },
        { id: 'altro~presenza~p3', data: { at: now } },
      ],
    };
  };
  await P.writePresence(cfg, 'p1', { at: now, off: false, drink: null }, { keepalive: true });
  assert.equal(calls[0].url, 'https://abc.supabase.co/rest/v1/rooms?on_conflict=id');
  assert.match(calls[0].opts.headers.Prefer, /resolution=merge-duplicates/);
  assert.equal(calls[0].opts.keepalive, true);
  assert.equal(JSON.parse(calls[0].opts.body).id, 'gr"up,po~presenza~p1');
  const got = await P.readPresence(cfg, ['p1', 'p2']);
  const q = decodeURIComponent(calls[1].url.split('id=in.')[1]);
  assert.equal(q, '("gr\\"up,po~presenza~p1","gr\\"up,po~presenza~p2")&select=id,data', 'virgolette e virgole nel codice del gruppo');
  assert.deepEqual(Object.keys(got), ['p1'], 'righe rovinate o di altri gruppi: ignorate');
  assert.equal(got.p1.drink.id, 'coca');
  assert.deepEqual(await P.readPresence(cfg, []), {});

  // il motore: legge prima di scrivere (non cancella la bibita scelta da un altro telefono),
  // ordina da bere, dice "vado via" quando l'app si chiude
  const listeners = {};
  globalThis.document = { visibilityState: 'visible', addEventListener: (k, f) => (listeners[k] = f), removeEventListener: () => {} };
  globalThis.window = { addEventListener: () => {}, removeEventListener: () => {} };
  const server = { 'r9~presenza~me': { at: 5, off: false, drink: { id: 'vino', at: Date.now() - 60000 } } };
  const writes = [];
  globalThis.fetch = async (url, opts = {}) => {
    if (url.includes('/rpc/')) return { ok: false, status: 404, text: async () => '{"code":"PGRST202"}' };
    if (opts.method === 'POST') {
      const b = JSON.parse(opts.body);
      server[b.id] = b.data;
      writes.push(b);
      return { ok: true };
    }
    const ids = decodeURIComponent(url.split('id=in.(')[1].split(')&')[0]).split(',').map((s) => JSON.parse(s));
    return { ok: true, json: async () => ids.filter((id) => server[id]).map((id) => ({ id, data: server[id] })) };
  };
  const flush = async () => {
    for (let i = 0; i < 20; i++) await new Promise((r) => setTimeout(r, 0));
  };
  const c9 = { url: 'https://x.supabase.co', key: 'k', room: 'r9' };
  P.startPresence(c9, 'me', ['me', 'amico']);
  await flush();
  assert.equal(writes.length, 1, 'primo battito');
  assert.equal(writes[0].data.drink.id, 'vino', 'la bibita scelta dall’altro telefono resta');
  assert.equal(writes[0].data.off, false);
  server['r9~presenza~amico'] = { at: Date.now() + 1000, off: false, drink: { id: 'birra', at: Date.now() } };
  P.orderDrink('te');
  await flush();
  assert.equal(writes.at(-1).data.drink.id, 'te', 'ordinato: scritto subito');
  globalThis.document.visibilityState = 'hidden';
  listeners.visibilitychange();
  await flush();
  assert.equal(writes.at(-1).data.off, true, 'app in secondo piano: offline');
  globalThis.document.visibilityState = 'visible';
  listeners.visibilitychange();
  await flush();
  assert.equal(writes.at(-1).data.off, false, 'di nuovo qui');
  P.stopPresence();
  await flush();
  assert.equal(writes.at(-1).data.off, true);
  delete globalThis.document;
  delete globalThis.window;
}
// --- vocali: codec ADPCM, ricampionamento, taglio dei silenzi, WAV ---
{
  const V = await import('../src/lib/voice.js');
  const tone = (f, rate, secs, amp = 0.5) => Float32Array.from({ length: Math.round(rate * secs) }, (_, i) => amp * Math.sin((2 * Math.PI * f * i) / rate));
  const rms = (x, a = 0, b = x.length) => {
    let s = 0;
    for (let i = a; i < b; i++) s += x[i] * x[i];
    return Math.sqrt(s / (b - a));
  };
  // ricampionamento: la voce passa, quello che non ci sta a 16 kHz sparisce
  for (const inR of [48000, 44100]) {
    const a = V.resample(tone(1000, inR, 1), inR, 16000);
    assert.equal(a.length, 16000);
    assert.ok(Math.abs(rms(a, 300, a.length - 300) - 0.3536) < 0.01, `1 kHz intatto a ${inR}`);
    const b = V.resample(tone(12000, inR, 1), inR, 16000);
    assert.ok(rms(b, 300, b.length - 300) < 0.3536 * 0.01, `12 kHz tagliato a ${inR}`);
  }
  assert.deepEqual([...V.resample(Float32Array.from([0.1, -0.2]), 16000, 16000)].map((x) => +x.toFixed(3)), [0.1, -0.2]);

  // ADPCM: andata e ritorno su una "voce" (armoniche che cambiano), dispari compreso
  const R = 16000;
  const x = new Int16Array(R * 2 + 1);
  let ph = 0;
  for (let i = 0; i < x.length; i++) {
    const t = i / R;
    const f0 = 120 + 40 * Math.sin(2 * Math.PI * t);
    ph += (2 * Math.PI * f0) / R;
    let s = 0;
    for (let h = 1; h <= 20; h++) s += Math.exp(-(((h * f0 - 700) / 500) ** 2)) * Math.sin(h * ph) + 0.3 * Math.exp(-(((h * f0 - 2000) / 600) ** 2)) * Math.sin(h * ph);
    x[i] = Math.round(2500 * s * (0.6 + 0.4 * Math.sin(2 * Math.PI * 3 * t))); // picchi sui 23000, come una voce a volume pieno
  }
  const enc = V.adpcmEncode(x);
  assert.equal(enc.length, Math.ceil(x.length / 2), '4 bit a campione');
  const dec = V.adpcmDecode(enc, x.length);
  let se = 0;
  let ss = 0;
  for (let i = 0; i < x.length; i++) {
    se += (x[i] - dec[i]) ** 2;
    ss += x[i] ** 2;
  }
  assert.ok(10 * Math.log10(ss / se) > 18, 'la voce si capisce (SNR > 18 dB)');
  assert.deepEqual(V.adpcmDecode(enc, x.length), dec, 'decodifica sempre uguale');
  assert.equal(V.adpcmDecode(new Uint8Array(1), 5).length, 5, 'dati corti: niente errori');

  // dal microfono al vocale: via i silenzi, volume su, durata giusta
  assert.equal(V.prepareVoice(new Float32Array(48000), 48000), null, 'tutto silenzio');
  const mix = new Float32Array(48000 * 3);
  mix.set(tone(440, 48000, 1, 0.2), 48000);
  const v = V.prepareVoice(mix, 48000);
  assert.ok(Math.abs(v.dur - 1.4) < 0.05, `1 s di voce + 0,2 s per parte (${v.dur})`);
  assert.equal(v.pcm.length, Math.round(v.dur * 16000));
  assert.equal(v.rate, 16000);
  assert.match(v.wave, /^[0-9]{28}$/);
  assert.ok(Math.max(...v.pcm.map(Math.abs)) > 0.85 * 32767, 'volume portato su');
  const long = V.prepareVoice(tone(300, 16000, 33, 0.3), 16000);
  assert.equal(long.dur, V.VOICE_MAX_S, 'mai più di 30 secondi');

  // formato salvato, WAV, base64
  const saved = V.encodeVoice(v);
  assert.deepEqual(Object.keys(saved).sort(), ['a', 'n', 'r']);
  const back = V.decodeVoice(JSON.parse(JSON.stringify(saved)));
  assert.equal(back.rate, 16000);
  assert.equal(back.pcm.length, v.pcm.length);
  for (const bad of [null, {}, { ...saved, n: 0 }, { ...saved, n: 1.5 }, { ...saved, r: 99 }, { ...saved, a: '***' }, { ...saved, n: saved.n * 3 }]) assert.equal(V.decodeVoice(bad), null);
  const w = V.wavBytes(Int16Array.from([1, -2, 32767]), 16000);
  const dv = new DataView(w.buffer);
  assert.equal(String.fromCharCode(...w.slice(0, 4)) + String.fromCharCode(...w.slice(8, 12)), 'RIFFWAVE');
  assert.deepEqual([dv.getUint32(4, true), dv.getUint16(22, true), dv.getUint32(24, true), dv.getUint16(34, true), dv.getUint32(40, true)], [42, 1, 16000, 16, 6]);
  assert.deepEqual([dv.getInt16(44, true), dv.getInt16(46, true), dv.getInt16(48, true)], [1, -2, 32767]);
  const rnd = Uint8Array.from({ length: 70000 }, (_, i) => (i * 7919) % 256);
  assert.deepEqual(V.fromB64(V.toB64(rnd)), rnd, 'base64 anche oltre i 32 KB');
  assert.deepEqual([0, 7.4, 29.6, 75].map(V.voiceClock), ['0:00', '0:07', '0:30', '1:15']);
  assert.match(V.micError({ name: 'NotAllowedError' }), /bloccato/);
}

// --- chat del tavolo: id, filtri PostgREST, messaggi, chiamate e store ---
{
  const C = await import('../src/lib/chat.js');
  assert.equal(C.chatPrefix('r1', 'tA'), 'r1~chat~tA~');
  assert.equal(C.voiceRowId('r1', 'tA', 'm1'), 'r1~voce~tA~m1');
  assert.equal(C.likePattern('gr_u%p\\o* x~chat~t1~'), 'gr\\_u\\%p\\\\o_ x~chat~t1~*', '_ % \\ letterali, * diventa _');
  assert.match(C.newMid(), /^[0-9a-z]{13,}$/);
  assert.equal(C.serverMs('2026-12-12T14:04:31.295383+00:00'), Date.parse('2026-12-12T14:04:31.295Z'), 'microsecondi del server');
  assert.ok(Number.isNaN(C.serverMs(null)));

  // messaggi validi e no
  assert.deepEqual(C.cleanMsg({ pid: 't', name: 'Thomas', k: 't', text: '  ciao  ' }), { pid: 't', name: 'Thomas', k: 't', text: 'ciao' });
  assert.equal(C.cleanMsg({ pid: 't', k: 't', text: '   ' }), null);
  assert.equal(C.cleanMsg({ k: 't', text: 'chi sono?' }), null);
  assert.equal(C.cleanMsg({ pid: 't', k: 'x', text: 'boh' }), null);
  assert.equal(C.cleanMsg({ pid: 't', k: 't', text: 'x'.repeat(500) }).text.length, C.MAX_TEXT);
  assert.deepEqual(C.cleanMsg({ pid: 'l', k: 'v', dur: 99, w: '12a3<b>' }), { pid: 'l', name: '', k: 'v', dur: 60, w: '123' });
  assert.equal(C.cleanMsg({ pid: 'l', k: 'v', dur: 0 }), null);
  const pre = C.chatPrefix('r1', 'tA');
  assert.deepEqual(C.rowToMsg({ id: pre + 'm1', updated_at: '2026-12-12T10:00:00+00:00', data: { pid: 't', k: 't', text: 'ok' } }, pre), {
    id: 'm1',
    t: Date.parse('2026-12-12T10:00:00Z'),
    pid: 't',
    name: '',
    k: 't',
    text: 'ok',
  });
  assert.equal(C.rowToMsg({ id: 'r1~chat~tB~m1', updated_at: '2026-12-12T10:00:00Z', data: { pid: 't', k: 't', text: 'altro tavolo' } }, pre), null);
  assert.equal(C.rowToMsg({ id: pre + 'm1', updated_at: 'boh', data: { pid: 't', k: 't', text: 'x' } }, pre), null);

  // unione: il server vince sulla copia locale, ordine per ora, tetto
  const local = { id: 'b', t: 5, pid: 't', k: 't', text: 'x', local: true, state: 'sending' };
  const merged = C.mergeMsgs([{ id: 'a', t: 1 }, local], [{ id: 'b', t: 6, pid: 't', k: 't', text: 'x' }, { id: 'c', t: 3 }]);
  assert.deepEqual(merged.map((m) => m.id), ['a', 'c', 'b']);
  assert.equal(merged[2].local, undefined);
  assert.deepEqual(C.mergeMsgs([{ id: 'a', t: 1 }, { id: 'b', t: 1 }], [{ id: 'c', t: 2 }], 2).map((m) => m.id), ['b', 'c']);
  const old = [{ id: 'z', t: 1 }];
  assert.equal(C.mergeMsgs(old, []), old, 'niente di nuovo: stesso array');
  assert.equal(C.unreadOf([{ pid: 'm', t: 10 }, { pid: 't', t: 11 }, { pid: 'm', t: 5 }, { pid: 'l', t: 12, local: true }], 't', 6), 1);

  // chiamate
  const cfg = { url: 'https://x.supabase.co', key: 'k', room: 'r_1' };
  const calls = [];
  let reply = () => ({ ok: true, status: 200, json: async () => [] });
  globalThis.fetch = async (url, opts = {}) => {
    calls.push({ url, opts });
    return reply(url, opts);
  };
  reply = () => ({
    ok: true,
    json: async () => [
      { id: 'r_1~chat~tA~m2', updated_at: '2026-12-12T10:00:02+00:00', data: { pid: 'm', k: 't', text: 'b' } },
      { id: 'r_1~chat~tA~m1', updated_at: '2026-12-12T10:00:01+00:00', data: { pid: 't', k: 't', text: 'a' } },
      { id: 'rX1~chat~tA~m9', updated_at: '2026-12-12T10:00:03+00:00', data: { pid: 'x', k: 't', text: 'altro gruppo' } },
    ],
  });
  const got = await C.readChat(cfg, 'tA');
  assert.deepEqual(got.map((m) => m.id), ['m2', 'm1']);
  assert.equal(calls[0].url, `https://x.supabase.co/rest/v1/rooms?id=like.${encodeURIComponent('r\\_1~chat~tA~*')}&select=id,data,updated_at&order=updated_at.desc&limit=${C.CHAT_LIMIT}`);
  await C.readChat(cfg, 'tA', Date.parse('2026-12-12T10:00:00Z'));
  assert.ok(calls[1].url.endsWith(`&updated_at=gt.${encodeURIComponent('2026-12-12T10:00:00.000Z')}`));
  reply = () => ({ ok: false, status: 409 });
  await C.insertRow(cfg, 'r_1~chat~tA~m3', { pid: 't', k: 't', text: 'c' }); // già scritto: va bene
  assert.equal(calls[2].opts.method, 'POST');
  assert.equal(calls[2].opts.headers.Prefer, 'return=minimal');
  assert.deepEqual(JSON.parse(calls[2].opts.body), { id: 'r_1~chat~tA~m3', data: { pid: 't', k: 't', text: 'c' } }, 'l’ora la mette il server');
  reply = () => ({ ok: false, status: 500 });
  await assert.rejects(C.insertRow(cfg, 'x', {}), /500/);
  const V = await import('../src/lib/voice.js');
  const tiny = V.encodeVoice({ pcm: Int16Array.from([0, 1000, -1000, 0]), rate: 16000 });
  reply = () => ({ ok: true, json: async () => [{ data: tiny }] });
  assert.equal((await C.readVoice(cfg, 'tA', 'm4')).pcm.length, 4);
  assert.ok(calls.at(-1).url.endsWith(`?id=eq.${encodeURIComponent('r_1~voce~tA~m4')}&select=data`));
  reply = () => ({ ok: true, json: async () => [{ data: {} }] });
  assert.equal(await C.readVoice(cfg, 'tA', 'm4'), null, 'vocale scaduto');
  reply = () => ({ ok: true, status: 204 });
  await C.dropOldVoices(cfg, Date.parse('2026-12-31T00:00:00Z'));
  const drop = calls.at(-1);
  assert.equal(drop.opts.method, 'PATCH');
  assert.equal(drop.url, `https://x.supabase.co/rest/v1/rooms?id=like.${encodeURIComponent('r\\_1~voce~*')}&updated_at=lt.${encodeURIComponent('2026-12-01T00:00:00.000Z')}&data=neq.%7B%7D`);
  assert.equal(drop.opts.body, '{"data":{}}');

  // lo store: lettura, invio (prima l'audio, poi il messaggio), errore e nuovo tentativo, non letti
  const store = {};
  globalThis.localStorage = { getItem: (k) => store[k] ?? null, setItem: (k, v) => (store[k] = String(v)) };
  globalThis.document = { visibilityState: 'visible', addEventListener: () => {}, removeEventListener: () => {} };
  const server = new Map(); // id → { data, at }
  let clock = Date.now() - 600000; // il server "indietro": le copie locali (ora del telefono) stanno in fondo
  let failPosts = false;
  calls.length = 0;
  reply = (url, opts) => {
    if (opts.method === 'POST') {
      if (failPosts) return { ok: false, status: 503 };
      const b = JSON.parse(opts.body);
      if (server.has(b.id)) return { ok: false, status: 409 };
      server.set(b.id, { data: b.data, at: (clock += 1000) });
      return { ok: true, status: 201 };
    }
    const q = decodeURIComponent(url.split('?')[1]);
    const since = /updated_at=gt\.([^&]+)/.exec(q);
    const rows = [...server]
      .filter(([id, r]) => id.startsWith('r_1~chat~tA~') && (!since || r.at > Date.parse(since[1])))
      .map(([id, r]) => ({ id, data: r.data, updated_at: new Date(r.at).toISOString() }));
    return { ok: true, json: async () => rows };
  };
  const flush = async () => {
    for (let i = 0; i < 30; i++) await new Promise((r) => setTimeout(r, 0));
  };
  server.set('r_1~chat~tA~m0', { data: { pid: 'm', name: 'Marco', k: 't', text: 'ci siete?' }, at: (clock += 1000) });
  const snap = () => C.chatSnapshot();
  C.startChat(cfg, 'tA');
  await flush();
  assert.equal(snap().ready, true);
  assert.deepEqual(snap().msgs.map((m) => m.text), ['ci siete?']);
  assert.equal(C.unreadOf(snap().msgs, 't', snap().readAt), 1, 'il messaggio di Marco non l’ho letto');
  assert.ok(!calls[0].url.includes('updated_at=gt'), 'la prima volta si leggono gli ultimi');

  const id1 = C.sendText('  eccomi   qua ', { pid: 't', name: 'Thomas' });
  assert.equal(snap().msgs.at(-1).state, 'sending');
  await flush();
  assert.deepEqual(server.get(`r_1~chat~tA~${id1}`).data, { pid: 't', name: 'Thomas', k: 't', text: 'eccomi qua' });
  assert.ok(calls.at(-1).url.includes('updated_at=gt'), 'dopo: solo i nuovi');
  assert.equal(snap().msgs.at(-1).local, undefined, 'la copia del server ha preso il posto di quella locale');
  assert.equal(C.sendText('   ', { pid: 't' }), null, 'vuoto: niente');

  const voice = V.prepareVoice(Float32Array.from({ length: 16000 }, (_, i) => 0.3 * Math.sin((2 * Math.PI * 220 * i) / 16000)), 16000);
  const id2 = C.sendVoice(voice, { pid: 't', name: 'Thomas' });
  await flush();
  const posted = calls.filter((c) => c.opts.method === 'POST').map((c) => JSON.parse(c.opts.body).id);
  assert.deepEqual(posted.slice(-2), [`r_1~voce~tA~${id2}`, `r_1~chat~tA~${id2}`], 'prima l’audio, poi il messaggio');
  assert.equal(server.get(`r_1~chat~tA~${id2}`).data.k, 'v');
  assert.equal(V.decodeVoice(server.get(`r_1~voce~tA~${id2}`).data).pcm.length, voice.pcm.length);

  failPosts = true;
  const id3 = C.sendText('rete ballerina', { pid: 't', name: 'Thomas' });
  await flush();
  assert.equal(snap().msgs.find((m) => m.id === id3).state, 'failed');
  failPosts = false;
  C.retryMsg(id3);
  await flush();
  assert.ok(server.has(`r_1~chat~tA~${id3}`), 'riprovato e partito');
  assert.equal(snap().msgs.find((m) => m.id === id3).local, undefined);

  C.setChatOpen(true);
  assert.equal(C.unreadOf(snap().msgs, 't', snap().readAt), 0, 'chat aperta: tutto letto');
  assert.ok(JSON.parse(store['bisca.v1.chatRead']).tA > 0, 'ricordato per la prossima volta');
  assert.ok(calls.some((c) => c.opts.method === 'PATCH'), 'alla prima apertura si svuotano i vocali vecchi');
  C.setChatOpen(false);
  C.stopChat();
  delete globalThis.document;
  delete globalThis.localStorage;
}

// --- account: email e password (Supabase Auth), token nelle richieste, stato d'accesso ---
{
  const A = await import('../src/lib/auth.js');
  const X = await import('../src/lib/access.js');
  const R = await import('../src/lib/remote.js');
  // errori di Supabase Auth → messaggi chiari (formato nuovo e vecchio)
  const E = (status, j) => A.authError(status, j).code;
  assert.equal(E(400, { code: 400, error_code: 'invalid_credentials', msg: 'Invalid login credentials' }), 'credentials');
  assert.equal(E(400, { error: 'invalid_grant', error_description: 'Invalid login credentials' }), 'credentials');
  assert.equal(E(422, { code: 422, error_code: 'user_already_exists', msg: 'User already registered' }), 'exists');
  assert.equal(E(422, { error_code: 'weak_password', msg: 'Password should be at least 6 characters.' }), 'weak');
  assert.equal(E(400, { error_code: 'email_not_confirmed', msg: 'Email not confirmed' }), 'confirm');
  assert.equal(E(400, { error_code: 'validation_failed', msg: 'Unable to validate email address: invalid format' }), 'email');
  assert.equal(E(429, { error_code: 'over_request_rate_limit' }), 'rate');
  assert.equal(E(422, { error_code: 'signup_disabled', msg: 'Signups not allowed for this instance' }), 'closed');
  assert.equal(E(400, { error_code: 'refresh_token_not_found', msg: 'Invalid Refresh Token' }), 'expired');
  assert.match(A.authError(500, { msg: 'boh' }).message, /500: boh/);
  assert.equal(A.projectBase('abc.supabase.co/rest/v1/'), 'https://abc.supabase.co');

  // stato d'accesso
  const S = (o) => X.accessStatus({ enabled: true, serverV: 3, session: { user: { id: 'u' } }, member: { pid: 't' }, ...o });
  assert.deepEqual(
    [S({ enabled: false }), S({ serverV: null }), S({ serverV: 2 }), S({ session: null }), S({ member: undefined }), S({ member: null }), S({})],
    ['local', 'checking', 'open', 'login', 'checking', 'claim', 'ok'],
  );

  // finto Supabase: Auth + versione dello script + stato del gruppo
  const store = {};
  globalThis.localStorage = { getItem: (k) => store[k] ?? null, setItem: (k, v) => (store[k] = String(v)), removeItem: (k) => delete store[k] };
  const cfg = { url: 'https://x.supabase.co', key: 'sb_publishable_k', room: 'r1' };
  const calls = [];
  let n = 0;
  const users = { 'thomas@prova.it': 'segreto' };
  globalThis.fetch = async (url, opts = {}) => {
    calls.push({ url, opts });
    const body = opts.body ? JSON.parse(opts.body) : {};
    const ok = (j, status = 200) => ({ ok: true, status, json: async () => j });
    const ko = (status, j) => ({ ok: false, status, json: async () => j });
    const session = (email) => ok({ access_token: `tok${++n}`, refresh_token: `ref${n}`, expires_in: 3600, token_type: 'bearer', user: { id: 'uid-1', email } });
    if (url.endsWith('/auth/v1/signup')) return users[body.email] ? ko(422, { error_code: 'user_already_exists', msg: 'User already registered' }) : ((users[body.email] = body.password), session(body.email));
    if (url.endsWith('/auth/v1/token?grant_type=password')) return users[body.email] === body.password ? session(body.email) : ko(400, { error_code: 'invalid_credentials', msg: 'Invalid login credentials' });
    if (url.endsWith('/auth/v1/token?grant_type=refresh_token')) return body.refresh_token === `ref${n}` ? session('thomas@prova.it') : ko(400, { error_code: 'refresh_token_not_found' });
    if (url.endsWith('/auth/v1/logout')) return { ok: true, status: 204, json: async () => ({}) };
    if (url.endsWith('/rpc/poker_version')) return ok(3);
    if (url.endsWith('/rpc/bisca_status')) return ok({ me: null, exists: true, claimed: ['m'], players: [{ id: 't', name: 'Thomas' }] });
    if (url.endsWith('/rpc/bisca_claim')) return ok({ me: body.p_pid });
    return ko(404, {});
  };
  // senza account: la chiave pubblica e basta
  assert.equal(R.headers(cfg).Authorization, undefined);
  assert.equal(R.headers({ ...cfg, key: 'eyJhbGciOi' }).Authorization, 'Bearer eyJhbGciOi');
  assert.equal(await X.fetchServerV(cfg), 3);
  assert.equal(X.cachedServerV(cfg), 3, 'ricordata per la prossima apertura');
  // password corta, password sbagliata, account già esistente
  await assert.rejects(() => A.signUp(cfg, 'nuovo@prova.it', '123'), (e) => e.code === 'weak');
  await assert.rejects(() => A.signIn(cfg, 'thomas@prova.it', 'sbagliata'), (e) => e.code === 'credentials');
  await assert.rejects(() => A.signUp(cfg, 'Thomas@Prova.it ', 'altra123'), (e) => e.code === 'exists', 'email ripulita (minuscole, spazi)');
  assert.equal(A.sessionFor(cfg), null);
  // entra: la sessione resta sul telefono e va nelle richieste
  const s1 = await A.signIn(cfg, 'thomas@prova.it', 'segreto');
  assert.equal(s1.user.email, 'thomas@prova.it');
  assert.equal(JSON.parse(store['bisca.v1.auth']).access_token, s1.access_token);
  assert.equal(R.headers(cfg).Authorization, `Bearer ${s1.access_token}`);
  assert.equal(R.headers(cfg).apikey, cfg.key);
  assert.equal(A.authToken({ ...cfg, url: 'https://altro.supabase.co' }), null, 'un altro progetto non vede la sessione');
  // il gruppo: chi sono e "questo sono io"
  const st = await X.groupStatus(cfg);
  assert.deepEqual([st.me, st.claimed], [null, ['m']]);
  const claimCall = calls.filter((c) => c.url.endsWith('/rpc/bisca_claim'));
  assert.equal(claimCall.length, 0);
  assert.deepEqual(await X.claimPlayer(cfg, 't', 'Thomas'), { me: 't' });
  const last = calls.at(-1);
  assert.deepEqual(JSON.parse(last.opts.body), { p_room: 'r1', p_pid: 't', p_name: 'Thomas' });
  assert.equal(last.opts.headers.Authorization, `Bearer ${s1.access_token}`);
  X.rememberMember(cfg, A.sessionFor(cfg), 't');
  assert.deepEqual(X.cachedMember(cfg, A.sessionFor(cfg)), { pid: 't' });
  assert.equal(X.cachedMember({ ...cfg, room: 'r2' }, A.sessionFor(cfg)), undefined, 'altro gruppo: da chiedere');
  // rinnovo del token: uno alla volta
  const [a, b] = await Promise.all([A.refreshSession(), A.refreshSession()]);
  assert.equal(a, b);
  assert.notEqual(A.sessionFor(cfg).access_token, s1.access_token);
  assert.equal(calls.filter((c) => c.url.includes('grant_type=refresh_token')).length, 1);
  // refresh token non più valido: si esce
  store['bisca.v1.auth'] = JSON.stringify({ ...JSON.parse(store['bisca.v1.auth']) });
  n += 5;
  await assert.rejects(() => A.refreshSession(), (e) => e.code === 'expired');
  assert.equal(A.sessionFor(cfg), null);
  assert.equal(store['bisca.v1.auth'], undefined);
  // registrazione nuova ed uscita
  const s2 = await A.signUp(cfg, 'marco@prova.it', 'pippo123');
  assert.equal(s2.user.email, 'marco@prova.it');
  await A.signOut();
  assert.equal(A.sessionFor(cfg), null);
  assert.ok(calls.at(-1).url.endsWith('/auth/v1/logout?scope=local'), 'esce solo questo telefono');
  assert.equal(calls.at(-1).opts.headers.Authorization, `Bearer ${s2.access_token}`);
  // registrazione con conferma email accesa: niente sessione, messaggio chiaro
  globalThis.fetch = async () => ({ ok: true, status: 200, json: async () => ({ id: 'u2', email: 'luca@prova.it', confirmation_sent_at: 'x' }) });
  await assert.rejects(() => A.signUp(cfg, 'luca@prova.it', 'pippo123'), (e) => e.code === 'confirm' && /Confirm email/.test(e.message));
  // l'account della sessione c'è ancora? (cancellato su Supabase → si esce con l'avviso)
  {
    let userState = 'ok';
    let refreshed = 0;
    globalThis.fetch = async (url, opts = {}) => {
      if (url.endsWith('/auth/v1/token?grant_type=password')) return { ok: true, status: 200, json: async () => ({ access_token: 'acc1', refresh_token: 'ref1', expires_in: 3600, user: { id: 'u9', email: 'x@prova.it' } }) };
      if (url.endsWith('/auth/v1/token?grant_type=refresh_token')) {
        refreshed++;
        return userState === 'gone' ? { ok: false, status: 400, json: async () => ({ error_code: 'refresh_token_not_found' }) } : { ok: true, status: 200, json: async () => ({ access_token: 'acc2', refresh_token: 'ref2', expires_in: 3600, user: { id: 'u9', email: 'x@prova.it' } }) };
      }
      if (url.endsWith('/auth/v1/user')) {
        if (userState === 'ok' || (userState === 'old-token' && opts.headers.Authorization === 'Bearer acc2')) return { ok: true, status: 200, json: async () => ({ id: 'u9' }) };
        if (userState === 'old-token') return { ok: false, status: 401, json: async () => ({ error_code: 'bad_jwt', msg: 'invalid JWT: unable to parse or verify signature, token has invalid claims: token is expired' }) };
        return { ok: false, status: 403, json: async () => ({ code: 403, error_code: 'user_not_found', msg: 'User from sub claim in JWT does not exist' }) };
      }
      return { ok: false, status: 404, json: async () => ({}) };
    };
    assert.equal(await A.checkUser(cfg), 'gone', 'senza sessione');
    await A.signIn(cfg, 'x@prova.it', 'pippo123');
    assert.equal(await A.checkUser(cfg), 'ok');
    userState = 'old-token';
    assert.equal(await A.checkUser(cfg), 'ok', 'token scaduto: si rinnova e va');
    assert.equal(refreshed, 1);
    assert.equal(A.takeNotice(), null);
    userState = 'gone';
    assert.equal(await A.checkUser(cfg), 'gone', 'account cancellato');
    assert.equal(A.sessionFor(cfg), null, 'si esce');
    assert.match(A.takeNotice(), /Sono nuovo/);
    assert.equal(A.takeNotice(), null, 'l’avviso si vede una volta sola');
    await A.signIn(cfg, 'x@prova.it', 'pippo123');
    globalThis.fetch = async () => {
      throw new TypeError('Failed to fetch');
    };
    assert.equal(await A.checkUser(cfg), 'unknown', 'senza rete non si esce');
    assert.ok(A.sessionFor(cfg));
    A.clearSession();
  }
  // impostazioni pubbliche di Supabase Auth: conferma via email accesa o spenta, registrazioni chiuse
  const seen = [];
  globalThis.fetch = async (url, opts = {}) => {
    seen.push([url, opts.method]);
    return { ok: true, status: 200, json: async () => ({ external: { email: true }, disable_signup: false, mailer_autoconfirm: false }) };
  };
  assert.deepEqual(await A.authSettings(cfg), { confirm: true, closed: false });
  assert.deepEqual(seen.at(-1), ['https://x.supabase.co/auth/v1/settings', 'GET']);
  globalThis.fetch = async () => ({ ok: true, status: 200, json: async () => ({ disable_signup: true, mailer_autoconfirm: true }) });
  assert.deepEqual(await A.authSettings(cfg), { confirm: false, closed: true });
  globalThis.fetch = async () => ({ ok: false, status: 500, json: async () => ({}) });
  assert.equal(await A.authSettings(cfg), null, 'non si sa: niente avviso');
  assert.match(A.authError(400, { error_code: 'email_not_confirmed', msg: 'Email not confirmed' }).message, /Authentication → Users/);
  // rete assente
  globalThis.fetch = async () => {
    throw new TypeError('Failed to fetch');
  };
  await assert.rejects(() => A.signIn(cfg, 'thomas@prova.it', 'segreto'), (e) => e.code === 'net');
  assert.equal(await A.authSettings(cfg), null);
  delete globalThis.fetch;
  delete globalThis.localStorage;
}

// --- chiamata del tavolo: righe, chi chiama chi, chi è ancora dentro, query del giro ---
{
  const C = await import('../src/lib/call.js');
  const room = 'gruppo';
  const tid = 'tab1';
  // gli id: sotto "chat~" (il server controlla data.pid) ma fuori dalla chat del tavolo
  assert.equal(C.rosterId(room, tid, 'p1'), 'gruppo~chat~!call~tab1~in~p1');
  assert.equal(C.signalId(room, tid, 'p2', 'p1', 'm1'), 'gruppo~chat~!call~tab1~to~p2~p1~m1');
  const { chatPrefix } = await import('../src/lib/chat.js');
  assert.ok(!C.rosterId(room, tid, 'p1').startsWith(chatPrefix(room, tid)), 'la chat del tavolo non legge le righe della chiamata');
  assert.ok(C.callBase(room, tid).startsWith(`${room}~chat~`), 'per il server sono righe di chat: solo col proprio nome');

  // chi è in chiamata: il pid dell'id deve essere chi ha scritto la riga
  const row = (pid, data) => ({ id: C.rosterId(room, tid, pid), data: { pid, ...data } });
  const e1 = C.cleanEntry(row('p1', { name: 'Thomas', sid: 's1', since: 100, at: 200, n: 3, mute: 1 }), room, tid);
  assert.deepEqual(e1, { pid: 'p1', name: 'Thomas', sid: 's1', since: 100, at: 200, n: 3, mute: true });
  assert.equal(C.cleanEntry({ id: C.rosterId(room, tid, 'p2'), data: { pid: 'p1', sid: 's1' } }, room, tid), null, 'scritta da p1 col nome di p2');
  assert.equal(C.cleanEntry({ id: C.rosterId(room, 'altro', 'p1'), data: { pid: 'p1', sid: 's1' } }, room, tid), null, 'altro tavolo');
  assert.equal(C.cleanEntry({ id: C.rosterId(room, tid, 'p1'), data: null }, room, tid), null);
  assert.deepEqual(C.cleanEntry(row('p1', { name: 'x'.repeat(99), sid: 7, since: 'a', at: null }), room, tid), { pid: 'p1', name: 'x'.repeat(40), sid: '', since: 0, at: 0, n: 0, mute: false });

  // offerte e risposte: solo per me, col pid vero di chi le manda
  const sig = (to, from, data, at = '2026-12-22T10:00:00.123456+00:00') => ({ id: C.signalId(room, tid, to, from, 'mm'), updated_at: at, data: { pid: from, to, sid: 'sa', rsid: 'sb', att: 1, k: 'o', sdp: 'v=0', ...data } });
  const s1 = C.cleanSignal(sig('me', 'p1'), room, tid, 'me');
  assert.deepEqual(s1, { id: C.signalId(room, tid, 'me', 'p1', 'mm'), from: 'p1', k: 'o', sid: 'sa', rsid: 'sb', att: 1, sdp: 'v=0', t: Date.UTC(2026, 11, 22, 10, 0, 0, 123) });
  assert.equal(C.cleanSignal(sig('me', 'p1', { pid: 'p9' }), room, tid, 'me'), null, 'scritta da p9 col nome di p1');
  assert.equal(C.cleanSignal(sig('me', 'p1', { to: 'altro' }), room, tid, 'me'), null);
  assert.equal(C.cleanSignal(sig('altro', 'p1'), room, tid, 'me'), null, 'non è per me');
  assert.equal(C.cleanSignal(sig('me', 'me', { pid: 'me' }), room, tid, 'me'), null, 'a me stesso no');
  assert.equal(C.cleanSignal(sig('me', 'p1', { k: 'x' }), room, tid, 'me'), null);
  assert.equal(C.cleanSignal(sig('me', 'p1', { sdp: '' }), room, tid, 'me'), null, 'offerta svuotata dalla pulizia');
  assert.equal(C.cleanSignal(sig('me', 'p1', { sdp: 'x'.repeat(30001) }), room, tid, 'me'), null);
  assert.equal(C.cleanSignal(sig('me', 'p1', { att: 0 }), room, tid, 'me'), null);
  assert.equal(C.cleanSignal(sig('me', 'p1', { att: 1.5 }), room, tid, 'me'), null);
  assert.equal(C.cleanSignal(sig('me', 'p1', { rsid: '' }), room, tid, 'me'), null);
  assert.equal(C.cleanSignal({ id: C.signalPrefix(room, tid, 'me') + 'senza-msg', data: { pid: 'senza-msg', to: 'me', sid: 'a', rsid: 'b', att: 1, k: 'o', sdp: 'v' } }, room, tid, 'me'), null);
  assert.equal(C.cleanSignal(sig('me', 'p1', { k: 'a' }), room, tid, 'me').k, 'a');
  // un pid con "~" dentro resta intero (il messaggio è l'ultimo pezzo)
  assert.equal(C.cleanSignal({ id: C.signalId(room, tid, 'me', 'a~b', 'mm'), updated_at: 'x', data: { pid: 'a~b', to: 'me', sid: 'a', rsid: 'b', att: 2, k: 'a', sdp: 'v' } }, room, tid, 'me').from, 'a~b');

  // chi chiama chi: chi è entrato dopo, uguale visto dai due lati
  const A = { since: 100, sid: 'a' };
  const B = { since: 200, sid: 'b' };
  assert.equal(C.offers(B, A), true);
  assert.equal(C.offers(A, B), false);
  const A2 = { since: 100, sid: 'z' };
  assert.equal(C.offers(A2, A), true, 'stessa ora: decide il sid');
  assert.equal(C.offers(A, A2), false);

  // chi è ancora dentro: battiti visti cambiare, mai fidarsi del futuro
  const E = (pid, sid, at, n, since = 0) => ({ pid, name: pid, sid, since, at, n, mute: false });
  let seen = C.observeBeats({}, [E('a', 's', 1000, 1), E('b', 's', 900000, 1), E('c', 's', -50000, 1)], 10000);
  assert.deepEqual(seen, { a: { sid: 's', n: 1, seenAt: 1000 }, b: { sid: 's', n: 1, seenAt: 10000 }, c: { sid: 's', n: 1, seenAt: -50000 } });
  assert.deepEqual(C.liveEntries([E('a', 's', 1000, 1, 5), E('b', 's', 900000, 1, 3), E('c', 's', -50000, 1, 1)], seen, 10000).map((e) => e.pid), ['b', 'a'], 'c è un fantasma; in ordine di entrata');
  // a batte di nuovo (n cambia): visto non prima del controllo precedente, anche se il suo orologio dice altro
  seen = C.observeBeats(seen, [E('a', 's', 500, 2), E('b', 's', 900000, 1)], 40000, 10000);
  assert.equal(seen.a.seenAt, 10000);
  assert.equal(seen.b.seenAt, 10000, 'b non batte più: resta com’era');
  assert.equal(seen.c, undefined);
  assert.deepEqual(C.liveEntries([E('a', 's', 500, 2), E('b', 's', 900000, 1)], seen, 40000).map((e) => e.pid), ['a', 'b']);
  assert.deepEqual(C.liveEntries([E('a', 's', 500, 2), E('b', 's', 900000, 1)], seen, 10000 + C.LIVE_MS).map((e) => e.pid), [], 'nessun battito da LIVE_MS: fuori');
  // chi esce (sid vuoto) non è dentro, e chi rientra con un sid nuovo conta da capo
  seen = C.observeBeats(seen, [E('a', '', 41000, 3)], 41000, 40000);
  assert.deepEqual(C.liveEntries([E('a', '', 41000, 3)], seen, 41000), []);
  seen = C.observeBeats(seen, [E('a', 's2', 41000, 1)], 42000, 41000);
  assert.deepEqual(seen.a, { sid: 's2', n: 1, seenAt: 41000 });

  // la query del giro: chi c'è e le offerte per me dopo since, in una richiesta sola
  const q = decodeURIComponent(C.callQuery(room, tid, 'me', Date.UTC(2026, 0, 2, 3, 4, 5)));
  assert.equal(q, 'or=(id.like."gruppo~chat~!call~tab1~in~*",and(id.like."gruppo~chat~!call~tab1~to~me~*",updated_at.gt."2026-01-02T03:04:05.000Z"),id.eq."gruppo~turn")&select=id,data,updated_at&order=updated_at.asc&limit=300');
  assert.equal(decodeURIComponent(C.callQuery(room, tid, 'me', 0)), 'or=(id.like."gruppo~chat~!call~tab1~in~*",id.like."gruppo~chat~!call~tab1~to~me~*",id.eq."gruppo~turn")&select=id,data,updated_at&order=updated_at.asc&limit=300');
  assert.equal(decodeURIComponent(C.callQuery(room, tid, null)), 'id=like.gruppo~chat~!call~tab1~in~*&select=id,data&limit=100');
  // caratteri strani nel codice del gruppo: tra virgolette, con \ davanti a " e \ (provato anche contro PostgREST vero)
  assert.equal(decodeURIComponent(C.callQuery('a"b\\c,d', tid, null)), 'id=like.a"b\\\\c,d~chat~!call~tab1~in~*&select=id,data&limit=100');
  assert.ok(decodeURIComponent(C.callQuery('a"b\\c,d', tid, 'me')).startsWith('or=(id.like."a\\"b\\\\\\\\c,d~chat~!call~tab1~in~*"'));
  assert.ok(!/[\s"]/.test(C.callQuery('a"b c(d),e', tid, 'me', 5)), 'spazi e virgolette codificati per l’URL');
  assert.equal(C.callKey({ url: 'abc.supabase.co/rest/v1/', room: 'r' }), 'https://abc.supabase.co|r');
  assert.match(C.newSid(), /^[a-z0-9]{12,}$/);

  // il server di appoggio (TURN): scritto a mano, incollato dal sito, ripulito dal server
  assert.equal(C.turnId('gruppo'), 'gruppo~turn');
  assert.deepEqual(C.parseTurnInput({ server: ' relay1.expressturn.com:3478 ', username: ' ef123 ', password: 'segreto ' }), [
    { urls: ['turn:relay1.expressturn.com:3478?transport=udp', 'turn:relay1.expressturn.com:3478?transport=tcp'], username: 'ef123', credential: 'segreto' },
  ]);
  assert.deepEqual(C.parseTurnInput({ server: 'turn.esempio.it', username: 'u', password: 'p' })[0].urls, ['turn:turn.esempio.it:3478?transport=udp', 'turn:turn.esempio.it:3478?transport=tcp'], 'senza porta: 3478');
  assert.deepEqual(C.parseTurnInput({ server: 'a.it:80, turns:a.it:443?transport=tcp\nturn:a.it:53?transport=udp', username: 'u', password: 'p' })[0].urls, ['turn:a.it:80?transport=udp', 'turn:a.it:80?transport=tcp', 'turns:a.it:443?transport=tcp'], 'più indirizzi; la porta 53 si salta');
  const metered = `const peerConfiguration = {
    iceServers: [
      { urls: "stun:stun.relay.metered.ca:80" },
      { urls: "turn:global.relay.metered.ca:80", username: "abc123", credential: "xyz789" },
      { urls: "turn:global.relay.metered.ca:80?transport=tcp", username: "abc123", credential: "xyz789" },
      { urls: "turns:global.relay.metered.ca:443?transport=tcp", username: "abc123", credential: "xyz789" },
    ],
  };`;
  const mt = C.parseTurnInput({ server: metered });
  assert.equal(mt.length, 3);
  assert.deepEqual(mt[0], { urls: ['turn:global.relay.metered.ca:80'], username: 'abc123', credential: 'xyz789' });
  const json = JSON.stringify({ iceServers: [{ urls: ['turn:x.it:3478?transport=udp', 'turn:x.it:53?transport=udp'], username: 'a', credential: 'b' }] });
  assert.deepEqual(C.parseTurnInput({ server: json }), [{ urls: ['turn:x.it:3478?transport=udp'], username: 'a', credential: 'b' }], 'JSON incollato, senza la porta 53');
  assert.throws(() => C.parseTurnInput({ server: '', username: 'u', password: 'p' }), /indirizzo del server/);
  assert.throws(() => C.parseTurnInput({ server: 'relay.it:3478', username: '', password: 'p' }), /utente e password/);
  assert.throws(() => C.parseTurnInput({ server: 'relay.it:99999', username: 'u', password: 'p' }), /Non capisco/);
  assert.deepEqual(C.parseTurnInput({ server: 'TURN server: relay1.expressturn.com:3478', username: 'u', password: 'p' })[0].urls, ['turn:relay1.expressturn.com:3478?transport=udp', 'turn:relay1.expressturn.com:3478?transport=tcp'], 'le parole intorno si saltano');
  assert.throws(() => C.parseTurnInput({ server: 'relay.it:53', username: 'u', password: 'p' }), /porta 53/);
  assert.throws(() => C.parseTurnInput({ server: 'ciao come va', username: 'u', password: 'p' }), /Non capisco/);
  assert.throws(() => C.parseTurnInput({ server: '{ urls: "stun:solo.stun:3478" }' }), /Nel testo incollato/);
  assert.throws(() => C.parseTurnInput({ server: 'turn:a.it:53', username: 'u', password: 'p' }), /porta 53/);
  // dal server: solo indirizzi turn buoni, al massimo 6, con utente e password
  assert.equal(C.cleanTurn(null), null);
  assert.equal(C.cleanTurn({ servers: 'no' }), null);
  assert.deepEqual(C.cleanTurn({ servers: [], by: 't', name: 'Thomas', at: 5 }), { servers: [], by: 't', name: 'Thomas', at: 5 });
  const many = Array.from({ length: 9 }, (_, i) => `turn:h${i}.it:3478`);
  assert.equal(C.cleanTurn({ servers: [{ urls: many, username: 'u', credential: 'p' }] }).servers[0].urls.length, 6);
  assert.deepEqual(C.cleanTurn({ servers: [{ urls: 'turn:a.it:3478', username: 'u', credential: 'p' }, { urls: ['javascript:alert(1)', 'turn:b.it:3478'], username: 'u' }, { urls: ['turn:c.it:1'], username: 'u', credential: 'p' }] }).servers, [
    { urls: ['turn:a.it:3478'], username: 'u', credential: 'p' },
    { urls: ['turn:c.it:1'], username: 'u', credential: 'p' },
  ]);
  assert.equal(C.turnHost(C.cleanTurn({ servers: [{ urls: ['turns:relay1.expressturn.com:443?transport=tcp'], username: 'u', credential: 'p' }] })), 'relay1.expressturn.com');
  assert.equal(C.turnHost(null), '');
  // i server per WebRTC: gli STUN di sempre più quello del gruppo
  assert.deepEqual(C.iceFor(null), C.ICE_DEFAULT);
  const tt = { servers: [{ urls: ['turn:a.it:3478'], username: 'u', credential: 'p' }] };
  assert.deepEqual(C.iceFor(tt, []), tt.servers);
  assert.equal(C.iceFor(tt).length, C.ICE_DEFAULT.length + 1);
  // le strade di un telefono, dalla sua descrizione
  const sdp = ['v=0', 'a=candidate:1 1 udp 2122260223 192.168.1.20 54321 typ host generation 0', 'a=candidate:2 1 udp 1686052607 93.40.1.2 54321 typ srflx raddr 192.168.1.20 rport 54321', 'a=candidate:3 1 udp 2122260223 4b1c2d3e-aaaa.local 6000 typ host', 'a=candidate:4 1 udp 41885439 1.2.3.4 50000 typ relay raddr 0.0.0.0 rport 0'].join('\r\n');
  assert.deepEqual(C.sdpRoutes(sdp), { host: true, mdns: true, srflx: true, relay: true });
  assert.deepEqual(C.sdpRoutes('v=0\r\na=candidate:3 1 udp 2122260223 4b1c.local 6000 typ host'), { host: false, mdns: true, srflx: false, relay: false });
  assert.equal(C.routesText(C.sdpRoutes(sdp)), 'casa, casa (nascosta), internet, server');
  assert.equal(C.routesText(C.sdpRoutes('')), 'nessuna');
  assert.equal(C.routesText(null), '?');

  // fuori dal browser: niente chiamate, e lo stato iniziale è spento
  assert.equal(C.callSupported(), false);
  assert.equal(C.callSnapshot().status, 'off');
  assert.deepEqual(C.callSnapshot().peers, []);
}
console.log('✅ tutti i test passati');
