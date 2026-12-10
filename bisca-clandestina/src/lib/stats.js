// Classifica, statistiche e badge automatici.
export const MANUAL_BADGES = [
  { id: 'piangina', emoji: '😭', name: 'Il Piangina', desc: 'Si lamenta di ogni mano persa' },
  { id: 'allin', emoji: '🙈', name: 'All-in al buio', desc: 'Spinge tutto senza guardare le carte' },
  { id: 'bluffone', emoji: '🤥', name: 'Il Bluffone', desc: 'Bluffa con la 7-2 e pretende rispetto' },
  { id: 'culo', emoji: '🍀', name: 'Culo Pazzesco', desc: 'Il river è sempre dalla sua parte' },
  { id: 'slowroll', emoji: '🐌', name: 'Slowroll Man', desc: 'Ci mette 5 minuti per mostrare il colore' },
  { id: 'tilt', emoji: '🤬', name: 'Tilt Totale', desc: 'Ha preso a pugni il tavolo' },
];

export const livePlayers = (s) => (s.players || []).filter((p) => !p.del);
export const liveNights = (s) =>
  (s.nights || []).filter((n) => !n.del).sort((a, b) => new Date(a.date) - new Date(b.date));

export const entryNet = (night, e) => (Number(e.payout) || 0) - (Number(night.buyIn) || 0) - (Number(e.rebuys) || 0) * (Number(night.rebuyCost) || 0);

/** Punti per serata: N - posizione + 1, +2 bonus al vincitore */
export const entryPoints = (n, pos) => n - pos + 1 + (pos === 1 ? 2 : 0);

export function computeStats(state) {
  const players = livePlayers(state);
  const nights = liveNights(state);
  const map = {};
  players.forEach((p) => {
    map[p.id] = { player: p, played: 0, wins: 0, podiums: 0, lasts: 0, rebuys: 0, rebuySpend: 0, net: 0, points: 0, pacchi: 0, form: [], awards: {} };
  });

  for (const n of nights) {
    const N = n.entries.length;
    for (const e of n.entries) {
      const s = map[e.playerId];
      if (!s) continue;
      s.played++;
      if (e.position === 1) s.wins++;
      if (e.position <= 3 && N >= 3) s.podiums++;
      if (e.position === N && N >= 2) s.lasts++;
      s.rebuys += Number(e.rebuys) || 0;
      s.rebuySpend += (Number(e.rebuys) || 0) * (Number(n.rebuyCost) || 0);
      s.net += entryNet(n, e);
      s.points += entryPoints(N, e.position);
      s.form.push(e.position);
    }
    (n.pacchi || []).forEach((id) => map[id] && map[id].pacchi++);
    (n.awards || []).forEach((a) => {
      if (map[a.playerId]) map[a.playerId].awards[a.badge] = (map[a.playerId].awards[a.badge] || 0) + 1;
    });
  }

  const rows = Object.values(map).map((s) => ({ ...s, net: Math.round(s.net * 100) / 100, form: s.form.slice(-5) }));
  return { rows, nights };
}

export const sortRows = (rows, by) =>
  [...rows].sort((a, b) =>
    by === 'net'
      ? b.net - a.net || b.points - a.points || a.player.name.localeCompare(b.player.name)
      : b.points - a.points || b.net - a.net || a.player.name.localeCompare(b.player.name)
  );

/** Badge automatici della Bacheca della Vergogna (assegnati a tutti i pari merito) */
export function autoBadges(rows) {
  const played = rows.filter((r) => r.played > 0 || r.pacchi > 0);
  const top = (key, pred, dir = 1) => {
    const cand = played.filter(pred);
    if (!cand.length) return [];
    const vals = cand.map((r) => r[key]);
    const best = dir === 1 ? Math.max(...vals) : Math.min(...vals);
    return cand.filter((r) => r[key] === best);
  };
  const defs = [
    { id: 'bancomat', emoji: '🏧', name: 'Il Bancomat', blurb: 'Eroga banconote a tutto il tavolo', winners: top('net', (r) => r.net < 0, -1), stat: (r) => `${r.net.toLocaleString('it-IT')}€ da inizio stagione`, tone: 'shame' },
    { id: 'paccaro', emoji: '📦', name: 'Il Paccaro Seriale', blurb: 'Promette, conferma… e sparisce', winners: top('pacchi', (r) => r.pacchi > 0), stat: (r) => `${r.pacchi} pacchi`, tone: 'shame' },
    { id: 'rebuy', emoji: '🔁', name: 'Re del Rebuy', blurb: 'Il portafoglio è un pozzo senza fondo', winners: top('rebuySpend', (r) => r.rebuySpend > 0), stat: (r) => `${r.rebuys} rebuy · ${r.rebuySpend}€ spesi`, tone: 'shame' },
    { id: 'cucchiaio', emoji: '🥄', name: 'Cucchiaio di Legno', blurb: 'Il primo a salutare, sempre', winners: top('lasts', (r) => r.lasts > 0), stat: (r) => `${r.lasts} ultimi posti`, tone: 'shame' },
    { id: 'boss', emoji: '👑', name: 'Il Boss', blurb: 'Quello da evitare al tavolo', winners: top('net', (r) => r.net > 0), stat: (r) => `+${r.net.toLocaleString('it-IT')}€ da inizio stagione`, tone: 'glory' },
  ];
  return defs;
}
