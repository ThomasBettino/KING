// La chiamata del tavolo: una telefonata di gruppo dal vivo, con WebRTC.
//
// La voce va direttamente da un telefono all'altro: ognuno è collegato con ognuno (al massimo CALL_MAX persone).
// Supabase serve solo per presentarsi, nella solita tabella "rooms" (nessuno script SQL in più):
//   "<gruppo>~chat~!call~<tavolo>~in~<pid>"           data { pid, name, sid, since, at, n, mute }: sono in chiamata
//                                                     (sid = '' quando esco; n cresce a ogni battito)
//   "<gruppo>~chat~!call~<tavolo>~to~<a>~<da>~<msg>"  data { pid: da, to: a, sid, rsid, att, k: 'o' | 'a', sdp }:
//                                                     l'offerta (o la risposta) WebRTC di "da" per "a"
// Stanno sotto "chat~" apposta: dalla versione 3 dello script il server fa scrivere le righe della chat solo col
// proprio giocatore (data.pid = chi scrive). Chi legge controlla che il pid scritto nell'id sia lo stesso: così
// nessuno entra in chiamata, o manda offerte, col nome di un altro. "!call" non è mai l'id di un tavolo: la chat
// del tavolo (readChat) queste righe non le vede.
//
// Chi entra dopo chiama chi c'è già (manda l'offerta, l'altro risponde): lo decidono tutti e due allo stesso modo,
// senza parlarsi (vedi offers). Le offerte aspettano tutti i candidati ICE (niente trickle): un'offerta e una
// risposta bastano per collegarsi.
//
// La strada: diretta quando si può (server STUN pubblici per sapere da che indirizzo si esce). Quando due telefoni
// non riescono a parlarsi direttamente (ripetitori Wi-Fi, dati mobili, reti che isolano i dispositivi) la voce passa
// dal "server di appoggio" (TURN) del gruppo, se qualcuno l'ha impostato: riga "<gruppo>~turn",
// data { servers: [{ urls, username, credential }], by, name, at }, la leggono solo quelli del gruppo.
// La voce resta cifrata da telefono a telefono (DTLS-SRTP): il server la passa senza poterla ascoltare.

import { useEffect, useSyncExternalStore } from 'react';
import { base, headers } from './remote.js';
import { tokenMaybeExpired } from './auth.js';
import { serverNow } from './presence.js';
import { likePattern, serverMs, newMid } from './chat.js';
import { micError } from './voice.js';

export const CALL_MAX = 10; // persone in una chiamata (tutti collegati con tutti)
export const BEAT_MS = 10000; // ogni quanto dico "sono ancora in chiamata"
export const LIVE_MS = 32000; // nessun battito da più di così: è uscito (telefono spento, app chiusa…)
const POLL_FAST = 1000; // mentre ci si collega
const POLL_SLOW = 2500; // tutti collegati
const POLL_WATCH = 6000; // fuori dalla chiamata: chi c'è dentro
const GATHER_MS = 2500; // attesa massima dei candidati ICE prima di mandare l'offerta
const GATHER_RELAY_MS = 5000; // col server di appoggio: si aspetta anche il suo indirizzo
const TURN_URLS_MAX = 6;
const ANSWER_MS = 15000; // offerta senza risposta: si riprova
const CONNECT_MS = 12000; // risposta arrivata ma niente collegamento: si riprova (di solito ci vogliono 1-3 secondi)
const DISCONNECT_MS = 8000; // collegamento caduto da tanto così: si riprova
const RETRY_MS = [0, 4000, 12000, 30000]; // attese tra un tentativo e l'altro
const SIG_OVERLAP = 4000; // si rilegge un po' indietro: righe entrate quasi insieme
const SDP_MAX = 30000;
const TALK_LEVEL = 0.035; // livello (0..1) oltre il quale qualcuno sta parlando
const TALK_HOLD = 700; // e resta "parla" ancora per così
const SAMPLE_MS = 300;

/** Server STUN pubblici (per sapere da che indirizzo esco). Si possono cambiare per prova in localStorage "bisca.v1.ice". */
export const ICE_DEFAULT = [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun1.l.google.com:19302'] }, { urls: 'stun:stun.cloudflare.com:3478' }];

/* ───────────── logica pura (testata in scripts/test-logic.mjs) ───────────── */

export const callBase = (room, tid) => `${room}~chat~!call~${tid}~`;
export const rosterPrefix = (room, tid) => `${callBase(room, tid)}in~`;
export const rosterId = (room, tid, pid) => rosterPrefix(room, tid) + pid;
export const signalPrefix = (room, tid, to) => `${callBase(room, tid)}to~${to}~`;
export const signalId = (room, tid, to, from, mid) => `${signalPrefix(room, tid, to)}${from}~${mid}`;
export const callKey = (cfg) => `${base(cfg)}|${cfg.room}`;
export const newSid = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8).padEnd(6, '0')}`;

const str = (s, n) => (typeof s === 'string' ? s.slice(0, n) : '');
const num = (x) => (Number.isFinite(x) ? x : 0);

/* il server di appoggio (TURN) del gruppo */

export const turnId = (room) => `${room}~turn`;
// indirizzi turn:/turns: buoni; via la porta 53 (i browser la aspettano a vuoto)
const goodTurnUrl = (u) => typeof u === 'string' && /^turns?:[^\s"'<>]{3,200}$/i.test(u) && !/:53(\?|$)/.test(u);

/** La riga del server di appoggio letta dal server: { servers, by, name, at } (servers vuoto = tolto; null se non valida) */
export function cleanTurn(d) {
  if (!d || typeof d !== 'object' || !Array.isArray(d.servers)) return null;
  const servers = [];
  let left = TURN_URLS_MAX;
  for (const x of d.servers.slice(0, 4)) {
    if (!x || typeof x !== 'object' || typeof x.username !== 'string' || typeof x.credential !== 'string') continue;
    const urls = (Array.isArray(x.urls) ? x.urls : [x.urls]).filter(goodTurnUrl).slice(0, left);
    if (!urls.length) continue;
    left -= urls.length;
    servers.push({ urls, username: x.username.slice(0, 200), credential: x.credential.slice(0, 200) });
  }
  return { servers, by: str(d.by, 64), name: str(d.name, 40), at: num(d.at) };
}

/**
 * I dati del server di appoggio scritti nel modulo: l'indirizzo ("host:porta", anche più d'uno, o indirizzi turn:/turns:),
 * utente e password. Nel primo campo si può incollare anche tutto il pezzo "iceServers" copiato dal sito del servizio
 * (JSON o JavaScript): utente e password si prendono da lì. Ritorna [{ urls, username, credential }] o lancia un errore da mostrare.
 */
export function parseTurnInput({ server = '', username = '', password = '' } = {}) {
  const text = String(server).trim();
  const user = String(username).trim();
  const pass = String(password).trim();
  if (/urls/.test(text) && /[{]/.test(text)) {
    const out = [];
    for (const block of text.match(/\{[^{}]*\}/g) || []) {
      const urls = [...block.matchAll(/(turns?:[^"'\s,\]]+)/gi)].map((m) => m[1]).filter(goodTurnUrl);
      const u = /username["']?\s*:\s*["']([^"']+)["']/.exec(block);
      const p = /credential["']?\s*:\s*["']([^"']+)["']/.exec(block);
      if (urls.length && u && p) out.push({ urls, username: u[1], credential: p[1] });
    }
    const t = cleanTurn({ servers: out });
    if (!t.servers.length) throw new Error('Nel testo incollato non trovo indirizzi turn: con utente (username) e password (credential).');
    return t.servers;
  }
  if (!text) throw new Error('Scrivi l’indirizzo del server (tipo relay1.expressturn.com:3478).');
  if (!user || !pass) throw new Error('Servono anche utente e password del server.');
  // si prendono gli indirizzi buoni e si saltano le altre parole (es. "TURN server: relay1.expressturn.com:3478")
  const urls = [];
  const parts = text.split(/[\s,;]+/).filter(Boolean);
  let port53 = false;
  for (const part of parts) {
    if (/^turns?:/i.test(part)) {
      if (/:53(\?|$)/.test(part)) port53 = true; // la porta 53 i telefoni non la usano: si salta
      else if (goodTurnUrl(part)) urls.push(part);
      continue;
    }
    const m = /^(?:[a-z]+:\/\/)?([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+)(?::(\d{1,5}))?\/?$/i.exec(part); // un nome col punto o un IP
    if (!m || (m[2] && (+m[2] < 1 || +m[2] > 65535))) continue;
    if (m[2] === '53') {
      port53 = true;
      continue;
    }
    const host = m[1];
    const port = m[2] || '3478';
    urls.push(`turn:${host}:${port}?transport=udp`, `turn:${host}:${port}?transport=tcp`);
  }
  if (!urls.length && port53) throw new Error('Questo indirizzo non va bene: la porta 53 i telefoni non la usano, mettine un’altra (tipo 3478).');
  if (!urls.length) throw new Error(`Non capisco l’indirizzo «${parts[0].slice(0, 60)}»: scrivilo tipo relay1.expressturn.com:3478.`);
  return cleanTurn({ servers: [{ urls: [...new Set(urls)], username: user, credential: pass }] }).servers;
}

/** Il nome del server di appoggio da mostrare (es. relay1.expressturn.com) */
export const turnHost = (turn) => {
  const u = turn && turn.servers && turn.servers[0] && turn.servers[0].urls[0];
  const m = u && /^turns?:([^:?]+)/i.exec(u);
  return m ? m[1] : '';
};

/** I server da dare a WebRTC: gli STUN di sempre (o quelli di prova in localStorage) più il server di appoggio del gruppo */
export function iceFor(turn, base = ICE_DEFAULT) {
  return [...base, ...(turn && Array.isArray(turn.servers) ? turn.servers : [])];
}

/** Che strade ha un lato del collegamento, dalle righe a=candidate di una descrizione SDP: { host, mdns, srflx, relay } */
export function sdpRoutes(sdp) {
  const out = { host: false, mdns: false, srflx: false, relay: false };
  for (const m of String(sdp || '').matchAll(/^a=candidate:\S+ \d+ \S+ \d+ (\S+) \d+ typ (host|srflx|prflx|relay)/gm)) {
    if (m[2] === 'host') out[/\.local$/i.test(m[1]) ? 'mdns' : 'host'] = true;
    else out[m[2] === 'relay' ? 'relay' : 'srflx'] = true;
  }
  return out;
}

/** Le strade in parole (per capire perché due telefoni non si collegano): "casa, internet, server" */
export const routesText = (r) =>
  r ? [r.host && 'casa', r.mdns && 'casa (nascosta)', r.srflx && 'internet', r.relay && 'server'].filter(Boolean).join(', ') || 'nessuna' : '?';

/** Una riga "sono in chiamata" letta dal server: { pid, name, sid, since, at, n, mute } (null se non è valida o è falsa) */
export function cleanEntry(row, room, tid) {
  const pre = rosterPrefix(room, tid);
  if (!row || typeof row.id !== 'string' || !row.id.startsWith(pre)) return null;
  const pid = row.id.slice(pre.length);
  const d = row.data;
  // il pid dell'id deve essere chi ha scritto la riga (il server controlla data.pid)
  if (!pid || !d || typeof d !== 'object' || d.pid !== pid) return null;
  return { pid, name: str(d.name, 40), sid: str(d.sid, 24), since: num(d.since), at: num(d.at), n: num(d.n), mute: !!d.mute };
}

/** Un'offerta o una risposta per me (me = il mio pid) letta dal server (null se non è valida o è falsa) */
export function cleanSignal(row, room, tid, me) {
  const pre = signalPrefix(room, tid, me);
  if (!row || typeof row.id !== 'string' || !row.id.startsWith(pre)) return null;
  const rest = row.id.slice(pre.length);
  const cut = rest.lastIndexOf('~');
  const from = cut > 0 ? rest.slice(0, cut) : '';
  const d = row.data;
  if (!from || from === me || !d || typeof d !== 'object' || d.pid !== from || d.to !== me) return null;
  if ((d.k !== 'o' && d.k !== 'a') || typeof d.sdp !== 'string' || !d.sdp || d.sdp.length > SDP_MAX) return null;
  if (!Number.isInteger(d.att) || d.att < 1 || typeof d.sid !== 'string' || !d.sid || typeof d.rsid !== 'string' || !d.rsid) return null;
  const t = serverMs(row.updated_at);
  return { id: row.id, from, k: d.k, sid: d.sid.slice(0, 24), rsid: d.rsid.slice(0, 24), att: d.att, sdp: d.sdp, t: Number.isFinite(t) ? t : 0 };
}

/** Tra due in chiamata manda l'offerta (a) chi è entrato dopo: tutti e due lo calcolano uguale dalle stesse righe */
export const offers = (a, b) => (a.since !== b.since ? a.since > b.since : a.sid > b.sid);

/**
 * Quando ho visto "battere" ognuno (ora del server stimata, come now), come observe in presence.js: se il battito
 * cambia tra due controlli, è arrivato dopo il controllo precedente. Alla prima occhiata mi fido di "at", mai nel futuro.
 * prev: { pid: { sid, n, seenAt } }, polledAt: quando è andato a buon fine il controllo precedente (0 = mai).
 */
export function observeBeats(prev, entries, now, polledAt = 0) {
  const next = {};
  for (const e of entries) {
    const p = prev[e.pid];
    if (p && p.sid === e.sid && p.n === e.n) next[e.pid] = p;
    else {
      const guess = Math.min(now, e.at);
      next[e.pid] = { sid: e.sid, n: e.n, seenAt: p && polledAt ? Math.max(guess, polledAt) : guess };
    }
  }
  return next;
}

/** Chi è in chiamata adesso, nell'ordine in cui è entrato */
export const liveEntries = (entries, seen, now) =>
  entries.filter((e) => e.sid && seen[e.pid] && now - seen[e.pid].seenAt < LIVE_MS).sort((a, b) => a.since - b.since || (a.pid < b.pid ? -1 : 1));

const quoted = (s) => `"${String(s).replace(/(["\\])/g, '\\$1')}"`;

/**
 * La query di un giro: chi è in chiamata al tavolo e, se me è dato, le offerte e risposte per me arrivate dopo
 * since (ora del server, ms; 0 = tutte). Una sola richiesta per tutte e due le cose.
 */
export function callQuery(room, tid, me, since = 0) {
  if (!me) return `id=like.${encodeURIComponent(likePattern(rosterPrefix(room, tid)))}&select=id,data&limit=100`;
  const roster = `id.like.${quoted(likePattern(rosterPrefix(room, tid)))}`;
  let sig = `id.like.${quoted(likePattern(signalPrefix(room, tid, me)))}`;
  if (since > 0) sig = `and(${sig},updated_at.gt.${quoted(new Date(since).toISOString())})`;
  // e il server di appoggio del gruppo: se qualcuno lo imposta durante la chiamata, vale subito
  const turn = `id.eq.${quoted(turnId(room))}`;
  return `or=${encodeURIComponent(`(${roster},${sig},${turn})`)}&select=id,data,updated_at&order=updated_at.asc&limit=300`;
}

/* ───────────── chiamate a Supabase ───────────── */

async function get(cfg, query) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?${query}`, { headers: headers(cfg), cache: 'no-store' });
  if (!r.ok) {
    if (r.status === 401) tokenMaybeExpired();
    throw new Error(`Supabase ${r.status}`);
  }
  const j = await r.json();
  return Array.isArray(j) ? j : [];
}

/** Scrive la mia riga "sono in chiamata" (keepalive: parte anche mentre l'app si chiude) */
export async function writeEntry(cfg, tid, data, keepalive = false) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?on_conflict=id`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
    body: JSON.stringify({ id: rosterId(cfg.room, tid, data.pid), data }),
    keepalive,
  });
  if (!r.ok) {
    if (r.status === 401) tokenMaybeExpired();
    throw new Error(`Supabase ${r.status}`);
  }
}

/** Manda un'offerta o una risposta (una riga nuova: l'ora la mette il server) */
export async function writeSignal(cfg, tid, data) {
  const r = await fetch(`${base(cfg)}/rest/v1/rooms`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'return=minimal' }),
    body: JSON.stringify({ id: signalId(cfg.room, tid, data.to, data.pid, newMid()), data }),
  });
  if (!r.ok) {
    if (r.status === 401) tokenMaybeExpired();
    throw new Error(`Supabase ${r.status}`);
  }
}

/** Il server di appoggio del gruppo (null se nessuno l'ha mai impostato) */
export async function readTurn(cfg) {
  const rows = await get(cfg, `id=eq.${encodeURIComponent(turnId(cfg.room))}&select=data`);
  return rows[0] ? cleanTurn(rows[0].data) : null;
}

/** Imposta (o toglie, con servers vuoto) il server di appoggio per tutto il gruppo. who: { pid, name } */
export async function saveTurn(cfg, servers, who) {
  const data = { servers, by: who.pid, name: str(who.name, 40), at: serverNow() };
  const r = await fetch(`${base(cfg)}/rest/v1/rooms?on_conflict=id`, {
    method: 'POST',
    headers: headers(cfg, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
    body: JSON.stringify({ id: turnId(cfg.room), data }),
  });
  if (!r.ok) {
    if (r.status === 401) tokenMaybeExpired();
    throw new Error(`Supabase ${r.status}`);
  }
  const t = cleanTurn(data);
  if (call && call.cfg.room === cfg.room && call.key === callKey(cfg)) applyTurn(call, t);
  return t;
}

/**
 * Prova il server di appoggio da questo telefono (niente microfono): chiede un indirizzo al server e aspetta
 * che arrivi. { ok: true } oppure { ok: false, why: 'timeout' (non risponde) | 'refused' (non accetta i dati) | 'error' }
 */
export function testTurn(servers, ms = 8000) {
  return new Promise((resolve) => {
    let pc;
    try {
      pc = new RTCPeerConnection({ iceServers: servers, iceTransportPolicy: 'relay' });
    } catch {
      resolve({ ok: false, why: 'error' });
      return;
    }
    let done = false;
    const finish = (r) => {
      if (done) return;
      done = true;
      clearTimeout(t);
      try {
        pc.close();
      } catch {
        /* già chiuso */
      }
      resolve(r);
    };
    const t = setTimeout(() => finish({ ok: false, why: 'timeout' }), ms);
    let refused = false; // il server ha risposto "utente o password sbagliati"
    pc.onicecandidate = (e) => {
      if (e.candidate && isRelay(e.candidate)) finish({ ok: true });
    };
    pc.onicecandidateerror = (e) => {
      if (e && (e.errorCode === 401 || e.errorCode === 403 || e.errorCode === 431)) refused = true;
    };
    pc.onicegatheringstatechange = () => pc.iceGatheringState === 'complete' && finish({ ok: false, why: refused ? 'refused' : 'timeout' });
    pc.createDataChannel('prova');
    pc.createOffer()
      .then((o) => pc.setLocalDescription(o))
      .catch(() => finish({ ok: false, why: 'error' }));
  });
}

const isRelay = (c) => c.type === 'relay' || / typ relay /.test(c.candidate || '');

/** L'ora dell'ultima offerta o risposta per me a quel tavolo (0 se non ce ne sono): da lì in poi si leggono le nuove */
export async function lastSignalAt(cfg, tid, me) {
  const rows = await get(cfg, `id=like.${encodeURIComponent(likePattern(signalPrefix(cfg.room, tid, me)))}&select=updated_at&order=updated_at.desc&limit=1`);
  const t = rows[0] ? serverMs(rows[0].updated_at) : NaN;
  return Number.isFinite(t) ? t : 0;
}

/** Svuota le mie offerte e risposte vecchie (più di un giorno): la tabella non permette di cancellare */
export async function dropOldSignals(cfg, me, now = Date.now()) {
  const ids = `${likePattern(`${cfg.room}~chat~!call~`)}~to~*`;
  const cut = encodeURIComponent(new Date(now - 24 * 60 * 60 * 1000).toISOString());
  const r = await fetch(
    `${base(cfg)}/rest/v1/rooms?id=like.${encodeURIComponent(ids)}&data->>pid=eq.${encodeURIComponent(me)}&data->>sdp=not.is.null&updated_at=lt.${cut}`,
    { method: 'PATCH', headers: headers(cfg, { Prefer: 'return=minimal' }), body: JSON.stringify({ data: { pid: me } }) },
  );
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
}

/* ───────────── lo stato (per React) ───────────── */

const blankState = (rosters = {}) => ({
  status: 'off', // 'off' | 'joining' | 'on'
  tid: null,
  key: '',
  title: '',
  me: null, // { pid, name }
  error: null,
  notice: null, // perché la chiamata si è chiusa da sola
  mute: false,
  talking: false, // sto parlando io
  needTap: false, // il telefono non fa partire l'audio da solo: serve un tocco
  micOff: false, // il microfono si è spento (un'altra app, una telefonata…)
  net: false, // non riesco a parlare con Supabase (chi è già collegato si sente lo stesso)
  relay: false, // c'è il server di appoggio del gruppo
  peers: [], // [{ pid, name, state: 'connecting' | 'connected' | 'failed', talking, mute, route: 'direct' | 'relay' | null, why }]
  rosters, // { "<gruppo>|<tavolo>": { list: [{ pid, name, mute, since }], ready } }
});
let st = blankState();
const subs = new Set();
function set(patch) {
  st = { ...st, ...patch };
  for (const f of subs) f();
}
const subscribe = (f) => {
  subs.add(f);
  return () => subs.delete(f);
};
const snapshot = () => st;
/** Lo stato della chiamata (per i test e per chi non usa React) */
export const callSnapshot = snapshot;

const EMPTY_ROSTER = Object.freeze({ list: Object.freeze([]), ready: false });
function setRoster(k, list) {
  const old = st.rosters[k];
  const sig = (l) => l.map((e) => `${e.pid}:${e.mute ? 1 : 0}:${e.name}`).join('|');
  if (old && old.ready && sig(old.list) === sig(list)) return;
  set({ rosters: { ...st.rosters, [k]: { list, ready: true } } });
}

export const callSupported = () =>
  typeof window !== 'undefined' && typeof window.RTCPeerConnection === 'function' && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);

/** Gli STUN da usare: quelli di sempre, o quelli di prova in localStorage "bisca.v1.ice" */
function stunBase() {
  try {
    const x = JSON.parse(localStorage.getItem('bisca.v1.ice'));
    if (Array.isArray(x)) return x;
  } catch {
    /* quelli di sempre */
  }
  return ICE_DEFAULT;
}

/** Il server di appoggio del gruppo per la chiamata in corso (anche cambiato a chiamata iniziata) */
function applyTurn(c, turn) {
  const sig = JSON.stringify(turn ? turn.servers : []);
  if (sig === c.turnSig) return;
  const changed = c.turnSig != null;
  c.turnSig = sig;
  c.ice = iceFor(turn, stunBase());
  c.relay = !!(turn && turn.servers.length);
  // chi non è ancora collegato riprova subito con la strada nuova (tocca a chi manda l'offerta)
  if (changed) for (const p of c.peers.values()) if (p.role === 'offer' && p.phase !== 'connected') startOffer(c, p);
  if (st.relay !== c.relay) set({ relay: c.relay });
}

/* ───────────── il motore: la chiamata in corso ───────────── */

let call = null; // la chiamata in corso (una sola alla volta)
let joining = null; // il tocco su "Entra" in attesa del microfono
const cleaned = new Set(); // gruppi in cui le mie offerte vecchie sono già state svuotate (una volta a sessione)
const visible = () => typeof document === 'undefined' || document.visibilityState === 'visible';
const quiet = (p) => p && p.catch && p.catch(() => {});

/** Entra nella chiamata del tavolo. Va chiamata dentro il tocco (il microfono e l'audio partono lì). who: { pid, name } */
export async function joinCall(cfg, tid, who, { title = '' } = {}) {
  const key = callKey(cfg);
  if (!who || !who.pid) return;
  if (call && call.key === key && call.tid === tid && call.me.pid === who.pid) return; // già dentro
  if (joining && joining.key === key && joining.tid === tid) return; // sto già entrando
  if (call) leaveCall();
  if (!callSupported()) {
    set({ error: 'Questo browser non fa chiamate: apri l’app con Safari (iPhone) o Chrome (Android).', notice: null });
    return;
  }
  const token = { key, tid };
  joining = token;
  set({ status: 'joining', tid, key, title, me: { pid: who.pid, name: str(who.name, 40) }, error: null, notice: null, mute: false, needTap: false, micOff: false, net: false, peers: [], talking: false });
  let stream = null;
  const abort = (error) => {
    if (stream) stream.getTracks().forEach((t) => t.stop());
    if (joining === token) {
      joining = null;
      set({ ...blankState(st.rosters), error });
    }
  };
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  } catch (e) {
    abort(micError(e));
    return;
  }
  if (joining !== token) return abort(null); // ha riattaccato mentre il telefono chiedeva il microfono
  let rows;
  let cursor;
  let turn;
  try {
    [rows, cursor, turn] = await Promise.all([get(cfg, callQuery(cfg.room, tid, null)), lastSignalAt(cfg, tid, who.pid), readTurn(cfg).catch(() => null)]);
  } catch {
    abort('Non riesco a collegarmi: controlla la connessione e riprova.');
    return;
  }
  if (joining !== token) return abort(null);
  const now = serverNow();
  const entries = rows.map((r) => cleanEntry(r, cfg.room, tid)).filter(Boolean);
  const seen = observeBeats({}, entries, now);
  if (liveEntries(entries, seen, now).filter((e) => e.pid !== who.pid).length >= CALL_MAX) {
    abort(`La chiamata è piena: al massimo ${CALL_MAX} persone.`);
    return;
  }
  joining = null;
  const c = {
    cfg,
    tid,
    key,
    me: { pid: who.pid, name: str(who.name, 40) },
    sid: newSid(),
    since: now,
    n: 0,
    mute: false,
    stream,
    peers: new Map(), // pid → peer
    seen,
    entries,
    polledAt: now,
    cursor,
    sigSeen: new Set(),
    stash: new Map(), // offerte arrivate prima di vedere chi le manda
    beatAt: 0,
    timer: null,
    sampler: null,
    busy: false,
    again: false,
    fast: Date.now() + 20000,
    fails: 0,
    closed: false,
    tick: 0,
    ice: null,
    relay: false,
    turnSig: null,
  };
  call = c;
  applyTurn(c, turn);
  syncPeers(c, now); // a chi c'è già l'offerta parte subito (chi entra dopo chiama)
  watchTrack(c);
  if (typeof window !== 'undefined') window.addEventListener('pagehide', onPageHide);
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibility);
  c.sampler = setInterval(() => sample(c), SAMPLE_MS);
  set({ status: 'on' });
  publish(c);
  if (!cleaned.has(key)) {
    cleaned.add(key);
    dropOldSignals(cfg, who.pid).catch(() => cleaned.delete(key));
  }
  loop(c);
}

/** Riattacca (notice: perché, se non l'ho deciso io; write: false se un altro mio telefono ha preso il mio posto) */
export function leaveCall({ notice = null, write = true } = {}) {
  joining = null;
  const c = call;
  if (!c) {
    if (st.status !== 'off') set({ ...blankState(st.rosters), notice });
    return;
  }
  call = null;
  c.closed = true;
  clearTimeout(c.timer);
  clearInterval(c.sampler);
  for (const p of [...c.peers.values()]) dropPeer(c, p);
  c.stream.getTracks().forEach((t) => t.stop());
  if (write) quiet(writeEntry(c.cfg, c.tid, { pid: c.me.pid, name: c.me.name, sid: '', at: serverNow(), n: c.n + 1 }, true));
  if (typeof window !== 'undefined') window.removeEventListener('pagehide', onPageHide);
  if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibility);
  // chi vede il tavolo non mi vede più dentro
  const k = `${c.key}|${c.tid}`;
  const r = st.rosters[k];
  const rosters = r ? { ...st.rosters, [k]: { ...r, list: r.list.filter((e) => e.pid !== c.me.pid) } } : st.rosters;
  set({ ...blankState(rosters), notice });
}

/** Muto (gli altri non mi sentono) o no */
export function setMute(on) {
  const c = call;
  if (!c) return;
  c.mute = !!on;
  for (const t of c.stream.getAudioTracks()) t.enabled = !c.mute;
  c.beatAt = 0; // gli altri lo vedono subito
  set({ mute: c.mute, talking: false });
  loop(c);
}

/** Dentro un tocco: fa partire l'audio degli altri (se il telefono non l'ha fatto da solo) e riaccende il microfono */
export function resumeAudio() {
  const c = call;
  if (!c) return;
  if (st.micOff) restartMic(c);
  const plays = [...c.peers.values()].filter((p) => p.audio).map((p) => Promise.resolve(p.audio.play()));
  Promise.all(plays).then(
    () => call === c && st.needTap && set({ needTap: false }),
    () => call === c && !st.needTap && set({ needTap: true }),
  );
}

/** Toglie l'avviso di fine chiamata o l'errore */
export const clearCallNotice = () => (st.notice || st.error ? set({ notice: null, error: null }) : undefined);

function onPageHide() {
  leaveCall();
}

function onVisibility() {
  const c = call;
  if (!c || !visible()) return;
  // di ritorno dal secondo piano: si riparte subito e l'audio degli altri riprende
  for (const p of c.peers.values()) if (p.audio && p.audio.paused) quiet(p.audio.play());
  loop(c);
}

function schedule(c, ms) {
  clearTimeout(c.timer);
  c.timer = call === c ? setTimeout(() => loop(c), ms) : null;
}

/** Si controlla spesso mentre qualcuno si sta collegando (non chi non ce la fa: quello riprova piano) */
function interval(c) {
  const t = Date.now();
  if (t < c.fast) return POLL_FAST;
  for (const p of c.peers.values()) {
    if (p.phase === 'failed' || (p.phase === 'connected' && !p.disc)) continue;
    if (t - p.phaseAt < 30000) return POLL_FAST;
  }
  return POLL_SLOW;
}

async function loop(c) {
  if (call !== c) return;
  clearTimeout(c.timer);
  if (c.busy) {
    c.again = true;
    return;
  }
  c.busy = true;
  let ok = true;
  try {
    if (!c.beatAt || Date.now() - c.beatAt >= BEAT_MS) await beat(c).catch(() => (ok = false));
    if (call !== c) return;
    const since = c.cursor > 0 ? c.cursor - SIG_OVERLAP : 0;
    const rows = await get(c.cfg, callQuery(c.cfg.room, c.tid, c.me.pid, since));
    if (call !== c) return;
    absorb(c, rows);
  } catch {
    ok = false;
  } finally {
    if (call === c) {
      c.fails = ok ? 0 : c.fails + 1;
      if ((c.fails >= 2) !== st.net) set({ net: c.fails >= 2 });
    }
    c.busy = false;
    if (call === c) {
      const again = c.again;
      c.again = false;
      schedule(c, again ? 0 : interval(c));
    }
  }
}

async function beat(c) {
  c.n += 1;
  c.beatAt = Date.now();
  const data = { pid: c.me.pid, name: c.me.name, sid: c.sid, since: c.since, at: serverNow(), n: c.n, mute: c.mute };
  try {
    await writeEntry(c.cfg, c.tid, data);
  } catch (e) {
    c.beatAt = Date.now() - BEAT_MS + 2000; // si riprova tra poco
    throw e;
  }
}

/** Un giro di lettura: chi c'è, chi è uscito, le offerte e risposte nuove, chi va richiamato */
function absorb(c, rows) {
  const { room } = c.cfg;
  const now = serverNow();
  const entries = [];
  const sigs = [];
  for (const r of rows) {
    if (r && r.id === turnId(room)) {
      applyTurn(c, cleanTurn(r.data));
      continue;
    }
    const e = cleanEntry(r, room, c.tid);
    if (e) entries.push(e);
    else {
      const s = cleanSignal(r, room, c.tid, c.me.pid);
      if (s) sigs.push(s);
    }
  }
  c.seen = observeBeats(c.seen, entries, now, c.polledAt);
  c.polledAt = now;
  c.entries = entries;

  // la mia riga: un altro mio telefono è entrato dopo di me → qui si chiude; se no la riscrivo
  const mine = entries.find((e) => e.pid === c.me.pid);
  if (mine && mine.sid && mine.sid !== c.sid && offers(mine, c)) {
    leaveCall({ notice: 'Sei in chiamata da un altro telefono: qui l’ho chiusa.', write: false });
    return;
  }
  if (!mine || mine.sid !== c.sid) c.beatAt = 0;

  syncPeers(c, now);
  for (const s of sigs) {
    if (c.sigSeen.has(s.id)) continue;
    c.sigSeen.add(s.id);
    c.cursor = Math.max(c.cursor, Math.min(s.t, now)); // mai nel futuro: una riga con l'ora sballata non mi fa perdere le altre
    onSignal(c, s);
  }
  if (c.sigSeen.size > 400) c.sigSeen = new Set([...c.sigSeen].slice(-200));
  timeouts(c);
  publish(c);
}

const alive = (c, p, pc) => call === c && !c.closed && c.peers.get(p.pid) === p && (pc === undefined || p.pc === pc);

/** Tiene un collegamento per ognuno di quelli in chiamata, e chiude quelli di chi è uscito */
function syncPeers(c, now) {
  const live = liveEntries(c.entries, c.seen, now).filter((e) => e.pid !== c.me.pid);
  const byPid = new Map(c.entries.map((e) => [e.pid, e]));
  const liveSet = new Set(live.map((e) => e.pid));
  for (const p of [...c.peers.values()]) {
    const e = byPid.get(p.pid);
    if (e && e.sid !== p.sid) dropPeer(c, p); // uscito (sid vuoto) o rientrato da capo
    else if (!liveSet.has(p.pid) && p.phase !== 'connected') dropPeer(c, p); // sparito: se è collegato lo tengo finché si sente
    else if (e) {
      p.name = e.name || p.name;
      p.mute = e.mute;
    }
  }
  for (const e of live) {
    if (c.peers.has(e.pid) || c.peers.size >= CALL_MAX - 1) continue;
    const p = {
      pid: e.pid,
      sid: e.sid,
      since: e.since,
      name: e.name,
      mute: e.mute,
      role: offers(c, e) ? 'offer' : 'answer',
      pc: null,
      att: 0,
      phase: 'wait', // wait → (offer → sent | answer) → connecting → connected; failed
      phaseAt: Date.now(),
      fails: 0,
      nextTry: 0,
      disc: 0,
      audio: null,
      talkAt: 0,
      talking: false,
      route: null, // 'direct' | 'relay': da dove passa la voce, una volta collegati
      mine: null, // le mie strade per questo collegamento (sdpRoutes)
      theirs: null, // e le sue
    };
    c.peers.set(e.pid, p);
    c.fast = Date.now() + 15000;
    if (p.role === 'offer') startOffer(c, p);
    else {
      const s = c.stash.get(e.pid);
      c.stash.delete(e.pid);
      if (s && s.sid === e.sid) answer(c, p, s);
    }
  }
}

function setPhase(p, phase) {
  p.phase = phase;
  p.phaseAt = Date.now();
  if (phase !== 'connected') {
    p.disc = 0;
    p.route = null;
  }
}

function makePc(c, p) {
  const pc = new RTCPeerConnection({ iceServers: c.ice || stunBase(), bundlePolicy: 'max-bundle', rtcpMuxPolicy: 'require' });
  p.mine = null;
  p.theirs = null;
  for (const t of c.stream.getAudioTracks()) pc.addTrack(t, c.stream);
  pc.ontrack = (ev) => {
    if (alive(c, p, pc)) attachAudio(c, p, (ev.streams && ev.streams[0]) || new MediaStream([ev.track]));
  };
  const onState = () => onPcState(c, p, pc);
  pc.onconnectionstatechange = onState;
  pc.oniceconnectionstatechange = onState;
  return pc;
}

function closePc(p) {
  const pc = p.pc;
  p.pc = null;
  if (!pc) return;
  pc.ontrack = null;
  pc.onconnectionstatechange = null;
  pc.oniceconnectionstatechange = null;
  try {
    pc.close();
  } catch {
    /* già chiuso */
  }
}

function dropPeer(c, p) {
  closePc(p);
  if (p.audio) {
    try {
      p.audio.pause();
      p.audio.srcObject = null;
      p.audio.remove();
    } catch {
      /* pazienza */
    }
    p.audio = null;
  }
  if (c.peers.get(p.pid) === p) c.peers.delete(p.pid);
}

/**
 * Aspetta i candidati ICE: l'offerta parte con tutti dentro. Senza server di appoggio al massimo GATHER_MS;
 * con il server si aspetta il suo indirizzo (poi ancora un attimo), al massimo GATHER_RELAY_MS.
 */
function gathered(pc, relay) {
  if (pc.iceGatheringState === 'complete') return Promise.resolve();
  return new Promise((res) => {
    let soon = null;
    const done = () => {
      clearTimeout(t);
      clearTimeout(soon);
      pc.removeEventListener('icegatheringstatechange', on);
      pc.removeEventListener('icecandidate', cand);
      res();
    };
    const on = () => pc.iceGatheringState === 'complete' && done();
    const cand = (e) => {
      if (relay && !soon && e.candidate && isRelay(e.candidate)) soon = setTimeout(done, 400);
    };
    const t = setTimeout(done, relay ? GATHER_RELAY_MS : GATHER_MS);
    pc.addEventListener('icegatheringstatechange', on);
    pc.addEventListener('icecandidate', cand);
  });
}

async function startOffer(c, p) {
  closePc(p);
  p.att += 1;
  const att = p.att;
  const pc = makePc(c, p);
  p.pc = pc;
  setPhase(p, 'offer');
  try {
    await pc.setLocalDescription(await pc.createOffer());
    await gathered(pc, c.relay);
    if (!alive(c, p, pc)) return;
    p.mine = sdpRoutes(pc.localDescription.sdp);
    await writeSignal(c.cfg, c.tid, { pid: c.me.pid, to: p.pid, sid: c.sid, rsid: p.sid, att, k: 'o', sdp: pc.localDescription.sdp });
    if (!alive(c, p, pc) || p.phase !== 'offer') return;
    setPhase(p, 'sent');
    c.fast = Date.now() + ANSWER_MS;
  } catch {
    if (alive(c, p, pc)) fail(c, p);
  }
}

async function answer(c, p, s) {
  closePc(p);
  p.att = s.att;
  const pc = makePc(c, p);
  p.pc = pc;
  setPhase(p, 'answer');
  try {
    p.theirs = sdpRoutes(s.sdp);
    await pc.setRemoteDescription({ type: 'offer', sdp: s.sdp });
    await pc.setLocalDescription(await pc.createAnswer());
    await gathered(pc, c.relay);
    if (!alive(c, p, pc)) return;
    p.mine = sdpRoutes(pc.localDescription.sdp);
    await writeSignal(c.cfg, c.tid, { pid: c.me.pid, to: p.pid, sid: c.sid, rsid: p.sid, att: s.att, k: 'a', sdp: pc.localDescription.sdp });
    if (alive(c, p, pc) && p.phase === 'answer') setPhase(p, 'connecting');
  } catch {
    if (alive(c, p, pc)) fail(c, p);
  }
  publish(c);
}

function onSignal(c, s) {
  if (s.rsid !== c.sid) return; // per una mia chiamata di prima
  const p = c.peers.get(s.from);
  if (!p || p.sid !== s.sid) {
    if (s.k === 'o') c.stash.set(s.from, s); // non lo vedo ancora in chiamata: la tengo da parte
    return;
  }
  if (s.k === 'o') {
    if (p.role !== 'answer' || (s.att <= p.att && p.pc)) return; // già risposto (o è vecchia)
    answer(c, p, s);
  } else {
    const pc = p.pc;
    if (p.role !== 'offer' || s.att !== p.att || !pc || pc.signalingState !== 'have-local-offer') return;
    p.theirs = sdpRoutes(s.sdp);
    pc.setRemoteDescription({ type: 'answer', sdp: s.sdp })
      .then(() => {
        if (alive(c, p, pc) && p.phase !== 'connected') setPhase(p, 'connecting');
        publish(c);
      })
      .catch(() => alive(c, p, pc) && fail(c, p));
  }
}

function linkState(pc) {
  const cs = pc.connectionState;
  if (cs) return cs;
  const ice = pc.iceConnectionState;
  return ice === 'completed' ? 'connected' : ice === 'checking' ? 'connecting' : ice;
}

function onPcState(c, p, pc) {
  if (!alive(c, p, pc)) return;
  const cs = linkState(pc);
  if (cs === 'connected') {
    if (p.phase !== 'connected') {
      setPhase(p, 'connected');
      findRoute(c, p, pc);
    }
    p.fails = 0;
    p.disc = 0;
  } else if (cs === 'failed') fail(c, p);
  else if (cs === 'disconnected' && p.phase === 'connected' && !p.disc) p.disc = Date.now();
  publish(c);
}

/** Da dove passa la voce: diretta o dal server di appoggio (la coppia di candidati scelta da ICE) */
async function findRoute(c, p, pc) {
  for (let i = 0; i < 3; i++) {
    try {
      const rep = await pc.getStats();
      let pair = null;
      rep.forEach((x) => {
        if (x.type === 'transport' && x.selectedCandidatePairId) pair = rep.get(x.selectedCandidatePairId) || pair;
      });
      if (!pair) rep.forEach((x) => {
        if (x.type === 'candidate-pair' && x.state === 'succeeded' && (x.nominated || x.selected) && !pair) pair = x;
      });
      const local = pair && rep.get(pair.localCandidateId);
      const remote = pair && rep.get(pair.remoteCandidateId);
      if (local) {
        if (!alive(c, p, pc)) return;
        p.route = local.candidateType === 'relay' || (remote && remote.candidateType === 'relay') ? 'relay' : 'direct';
        publish(c);
        return;
      }
    } catch {
      return;
    }
    await new Promise((r) => setTimeout(r, 700));
  }
}

/** Collegamento non riuscito: chi offre riprova (sempre più piano), chi risponde aspetta l'offerta nuova */
function fail(c, p) {
  closePc(p);
  p.fails += 1;
  setPhase(p, 'failed');
  p.nextTry = Date.now() + RETRY_MS[Math.min(p.fails - 1, RETRY_MS.length - 1)];
}

function timeouts(c) {
  const t = Date.now();
  for (const p of [...c.peers.values()]) {
    const age = t - p.phaseAt;
    if (p.role === 'answer') {
      // la nuova offerta arriverà: intanto si vede che non si collega
      if (((p.phase === 'answer' || p.phase === 'connecting') && age > CONNECT_MS) || (p.phase === 'connected' && p.disc && t - p.disc > DISCONNECT_MS * 3)) fail(c, p);
      continue;
    }
    if ((p.phase === 'sent' && age > ANSWER_MS) || (p.phase === 'connecting' && age > CONNECT_MS) || (p.phase === 'connected' && p.disc && t - p.disc > DISCONNECT_MS)) fail(c, p);
    if (p.phase === 'failed' && t >= p.nextTry) startOffer(c, p);
  }
}

/* ───────────── l'audio ───────────── */

let box = null;
function audioBox() {
  if (!box || !box.isConnected) {
    box = document.createElement('div');
    box.hidden = true;
    box.setAttribute('aria-hidden', 'true');
    box.dataset.call = 'audio';
    document.body.appendChild(box);
  }
  return box;
}

function attachAudio(c, p, stream) {
  if (!p.audio) {
    const el = document.createElement('audio');
    el.autoplay = true;
    el.setAttribute('playsinline', '');
    el.dataset.pid = p.pid;
    audioBox().appendChild(el);
    p.audio = el;
  }
  if (p.audio.srcObject !== stream) p.audio.srcObject = stream;
  const r = p.audio.play();
  if (r && r.catch) r.catch(() => call === c && !st.needTap && set({ needTap: true }));
}

/** Il microfono si è spento da solo (un'altra app, una telefonata, le cuffie staccate): si prova a riaccenderlo */
function watchTrack(c) {
  for (const t of c.stream.getAudioTracks()) {
    t.onended = () => {
      if (call === c) restartMic(c);
    };
  }
}

async function restartMic(c) {
  if (c.restarting) return;
  c.restarting = true;
  try {
    const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    if (call !== c) {
      s.getTracks().forEach((t) => t.stop());
      return;
    }
    const track = s.getAudioTracks()[0];
    track.enabled = !c.mute;
    c.stream.getTracks().forEach((t) => {
      t.onended = null;
      t.stop();
    });
    c.stream = s;
    watchTrack(c);
    for (const p of c.peers.values()) {
      const sender = p.pc && p.pc.getSenders().find((x) => !x.track || x.track.kind === 'audio');
      if (sender) quiet(sender.replaceTrack(track));
    }
    set({ micOff: false });
  } catch {
    if (call === c) set({ micOff: true });
  } finally {
    c.restarting = false;
  }
}

/** Chi sta parlando: il livello dell'audio che arriva (e del mio, dalle statistiche del collegamento) */
function recvLevel(p) {
  const pc = p.pc;
  if (!pc || typeof pc.getReceivers !== 'function') return null;
  for (const r of pc.getReceivers()) {
    if (!r.track || r.track.kind !== 'audio' || typeof r.getSynchronizationSources !== 'function') continue;
    const list = r.getSynchronizationSources() || [];
    return list.reduce((m, x) => Math.max(m, x.audioLevel || 0), 0);
  }
  return null;
}

async function statsLevels(c, list) {
  // il mio livello ("media-source") e, per chi non ha getSynchronizationSources, quello che arriva ("inbound-rtp")
  let mine = null;
  for (const p of list) {
    try {
      const rep = await p.pc.getStats();
      rep.forEach((x) => {
        if (x.kind !== 'audio' && x.mediaType !== 'audio') return;
        if (x.type === 'media-source' && Number.isFinite(x.audioLevel)) mine = Math.max(mine ?? 0, x.audioLevel);
        if (x.type === 'inbound-rtp' && p.noSync && Number.isFinite(x.audioLevel) && x.audioLevel > TALK_LEVEL) p.talkAt = Date.now();
      });
    } catch {
      /* collegamento chiuso nel frattempo */
    }
    if (mine != null && !list.some((q) => q.noSync)) break;
  }
  return mine;
}

function sample(c) {
  if (call !== c) return;
  const t = Date.now();
  c.tick += 1;
  const connected = [...c.peers.values()].filter((p) => p.phase === 'connected' && p.pc);
  for (const p of connected) {
    const lv = recvLevel(p);
    p.noSync = lv == null;
    if (lv != null && lv > TALK_LEVEL) p.talkAt = t;
  }
  let changed = false;
  for (const p of c.peers.values()) {
    const talking = p.phase === 'connected' && !p.mute && t - p.talkAt < TALK_HOLD;
    if (talking !== p.talking) {
      p.talking = talking;
      changed = true;
    }
  }
  if (changed) publish(c);
  // ogni due giri: le statistiche (il mio livello)
  if (c.tick % 2 === 0 && connected.length && visible() && !c.statsBusy) {
    c.statsBusy = true;
    statsLevels(c, connected).then((mine) => {
      c.statsBusy = false;
      if (call !== c) return;
      if (mine != null && mine > TALK_LEVEL && !c.mute) c.meTalkAt = Date.now();
      const talking = !c.mute && Date.now() - (c.meTalkAt || 0) < TALK_HOLD + SAMPLE_MS * 2;
      if (talking !== st.talking) set({ talking });
    });
  } else if (!connected.length && st.talking) set({ talking: false });
}

/* ───────────── per l'interfaccia ───────────── */

function peerState(p) {
  if (p.phase === 'connected') return p.disc ? 'connecting' : 'connected';
  return p.fails >= 1 ? 'failed' : 'connecting'; // non ce l'ha fatta almeno una volta: si dice, intanto si riprova
}

function publish(c) {
  if (call !== c) return;
  const sorted = [...c.peers.values()].sort((a, b) => a.since - b.since || (a.pid < b.pid ? -1 : 1));
  const peers = sorted.map((p) => ({
    pid: p.pid,
    name: p.name,
    state: peerState(p),
    talking: p.talking,
    mute: p.mute,
    route: p.phase === 'connected' ? p.route : null,
    why: p.fails ? { mine: routesText(p.mine), theirs: routesText(p.theirs) } : null,
  }));
  // chi vede il tavolo vede in chiamata me e quelli con cui sono collegato (o mi sto collegando)
  const list = [{ pid: c.me.pid, name: c.me.name, mute: c.mute, since: c.since }, ...sorted.map((p) => ({ pid: p.pid, name: p.name, mute: p.mute, since: p.since }))];
  const k = `${c.key}|${c.tid}`;
  const sig = (arr) => JSON.stringify(arr);
  if (sig(peers) !== sig(st.peers)) set({ peers });
  setRoster(k, list);
}

/* ───────────── fuori dalla chiamata: chi c'è dentro (per il tasto del tavolo) ───────────── */

const watchers = new Map(); // "<gruppo>|<tavolo>" → { cfg, tid, refs, timer, seen, polledAt, busy }

function watchTick(k) {
  const w = watchers.get(k);
  if (!w) return;
  clearTimeout(w.timer);
  w.timer = null;
  const inThisCall = call && `${call.key}|${call.tid}` === k;
  if (inThisCall || !visible() || w.busy) {
    w.timer = setTimeout(() => watchTick(k), POLL_WATCH);
    return;
  }
  w.busy = true;
  get(w.cfg, callQuery(w.cfg.room, w.tid, null))
    .then((rows) => {
      if (watchers.get(k) !== w) return;
      const now = serverNow();
      const entries = rows.map((r) => cleanEntry(r, w.cfg.room, w.tid)).filter(Boolean);
      w.seen = observeBeats(w.seen, entries, now, w.polledAt);
      w.polledAt = now;
      if (!(call && `${call.key}|${call.tid}` === k)) setRoster(k, liveEntries(entries, w.seen, now).map((e) => ({ pid: e.pid, name: e.name, mute: e.mute, since: e.since })));
    })
    .catch(() => {})
    .finally(() => {
      w.busy = false;
      if (watchers.get(k) === w) w.timer = setTimeout(() => watchTick(k), POLL_WATCH);
    });
}

function onWatchVisible() {
  if (!visible()) return;
  for (const k of watchers.keys()) watchTick(k);
}

/** Guarda chi è in chiamata a un tavolo; ritorna la funzione per smettere */
export function watchCall(cfg, tid) {
  const k = `${callKey(cfg)}|${tid}`;
  let w = watchers.get(k);
  if (!w) {
    w = { cfg, tid, refs: 0, timer: null, seen: {}, polledAt: 0, busy: false };
    watchers.set(k, w);
    if (watchers.size === 1 && typeof document !== 'undefined') document.addEventListener('visibilitychange', onWatchVisible);
    watchTick(k);
  }
  w.refs += 1;
  return () => {
    w.refs -= 1;
    if (w.refs > 0 || watchers.get(k) !== w) return;
    clearTimeout(w.timer);
    watchers.delete(k);
    if (!watchers.size && typeof document !== 'undefined') document.removeEventListener('visibilitychange', onWatchVisible);
  };
}

/* ───────────── React ───────────── */

/** La mia chiamata (una sola alla volta, anche fuori dal tavolo) */
export const useCall = () => useSyncExternalStore(subscribe, snapshot);

/** Chi è in chiamata al tavolo tid (controllato solo se on: gruppo collegato e tavolo esistente) */
export function useCallRoster(cfg, tid, on) {
  const k = `${callKey(cfg)}|${tid}`;
  useEffect(() => {
    if (!on) return undefined;
    return watchCall(cfg, tid);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, k]);
  const snap = useSyncExternalStore(subscribe, snapshot);
  return (on && snap.rosters[k]) || EMPTY_ROSTER;
}
