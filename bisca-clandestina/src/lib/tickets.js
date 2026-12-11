// Biglietti d'ingresso della serata.
//
// Dove stanno i dati (scelto perché anche i telefoni con l'app vecchia non li cancellino):
// - next.ticketAt / next.ticketBy: quando e chi ha mandato i biglietti. È un campo della serata,
//   quindi si cambia insieme a `t` e vince l'ultima modifica.
// - next.rsvp[id].torn / tornBy: biglietto strappato all'ingresso. Sta dentro la risposta
//   "Ci sono", che si unisce persona per persona: due telefoni che strappano insieme non si pestano i piedi.
// - night.torn = { id: ora } nello storico: si copia quando si chiude la serata con i risultati.
import { liveNights } from './stats.js';
import { dateLong, timeShort, eur } from './util.js';

/** Numero di serie del biglietto: 4 cifre, sempre uguale per la stessa persona nella stessa serata */
export function ticketNo(nightId = '', playerId = '') {
  let h = 2166136261;
  for (const ch of `${nightId}:${playerId}`) h = Math.imul(h ^ ch.charCodeAt(0), 16777619) >>> 0;
  return String(h % 10000).padStart(4, '0');
}

/** Numero della serata: 1 + le serate già giocate prima di quella data */
export const nightNumber = (state, date) => 1 + liveNights(state).filter((n) => new Date(n.date) < new Date(date)).length;

/** Nuova risposta Ci sono / Pacco. Chi resta "Ci sono" tiene il biglietto strappato. */
export function rsvpEntry(prev, v, t) {
  const e = { v, t };
  if (v === 'in' && prev && prev.torn) Object.assign(e, { torn: prev.torn, tornBy: prev.tornBy ?? null });
  return e;
}
/** Biglietto strappato: chi entra è per forza "Ci sono" */
export const tornEntry = (prev, by, t) => ({ v: 'in', t, torn: t, tornBy: by ?? null });
/** Strappato per sbaglio: torna intero, la risposta resta quella di prima */
export const untornEntry = (prev, t) => ({ v: prev?.v ?? 'in', t });

/** Chi è già entrato, in ordine di arrivo */
export const arrivals = (next) =>
  Object.entries(next?.rsvp || {})
    .filter(([, r]) => r && r.torn)
    .map(([id, r]) => ({ id, at: r.torn, by: r.tornBy || null }))
    .sort((a, b) => a.at - b.at);

/** Fotografia dei biglietti strappati, da salvare nello storico quando si chiude la serata */
export const tornSnapshot = (rsvp = {}) =>
  Object.fromEntries(
    Object.entries(rsvp || {})
      .filter(([, r]) => r && r.torn)
      .map(([id, r]) => [id, r.torn])
  );

/** La collezione di un giocatore: biglietti strappati nelle serate passate e in quella in corso, dal più recente */
export function ticketsOf(state, playerId) {
  if (!playerId) return [];
  const out = [];
  const nights = liveNights(state);
  nights.forEach((n, i) => {
    const at = n.torn?.[playerId];
    if (!at) return;
    const nid = n.nextId || n.id;
    out.push({ key: n.id, nightId: nid, title: n.title || '', date: n.date, address: n.address || '', hostId: n.host || null, at, no: ticketNo(nid, playerId), nightNo: i + 1 });
  });
  const nx = state?.nextNight;
  const mine = nx && !nx.closed ? nx.rsvp?.[playerId] : null;
  if (mine && mine.torn) {
    out.push({ key: nx.id, nightId: nx.id, title: nx.title || '', date: nx.date, address: nx.address || '', hostId: nx.hostId || null, at: mine.torn, no: ticketNo(nx.id, playerId), nightNo: nightNumber(state, nx.date), live: true });
  }
  return out.sort((a, b) => new Date(b.date) - new Date(a.date));
}

/** Il pop-up "Sei invitato" va mostrato? Una volta per serata, e non a chi ha mandato i biglietti. */
export const inviteDue = ({ next, me, seen }) =>
  !!(next && !next.closed && next.ticketAt && me && seen !== next.id && next.ticketBy !== me);

/** Chiave di un arrivo, per non annunciarlo due volte */
export const arrivalKey = (next, a) => `${next.id}:${a.id}:${a.at}`;

/**
 * Arrivi nuovi da annunciare a chi ha l'app aperta: non i tuoi, non quelli che hai segnato tu,
 * non quelli di più di 2 minuti fa. Aggiunge a `known` tutto quello che vede.
 */
export function newArrivals(next, known, { me = null, now = Date.now(), windowMs = 120000 } = {}) {
  const out = [];
  if (!next) return out;
  for (const a of arrivals(next)) {
    const k = arrivalKey(next, a);
    if (known.has(k)) continue;
    known.add(k);
    if (a.id !== me && a.by !== me && now - a.at < windowMs) out.push(a);
  }
  return out;
}

/** Testo del messaggio WhatsApp che accompagna l'immagine del biglietto */
export function inviteText({ next, host, going = 0, link }) {
  return [
    '🎟️ BIGLIETTO D’INGRESSO · I LUDOPATICI ♠️',
    next.title ? `🎉 ${next.title}` : null,
    `📅 ${dateLong(next.date)} ore ${timeShort(next.date)}`,
    `🏠 ${host ? host.name : 'da definire'}${next.address ? ` (${next.address})` : ''}`,
    `💶 Buy-in ${eur(next.buyIn)}${next.rebuyAllowed ? ` · rebuy ${eur(next.rebuyCost)}` : ' · niente rebuy'}`,
    going > 0 ? `🪑 ${going}/${next.maxSeats} confermati` : `🪑 ${next.maxSeats} posti`,
    '',
    `Conferma nell’app (Ci sono / Pacco) e all’ingresso strappa il tuo biglietto: ${link}`,
  ]
    .filter((x) => x !== null)
    .join('\n');
}
