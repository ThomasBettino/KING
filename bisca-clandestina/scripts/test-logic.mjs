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
console.log('✅ tutti i test passati');
