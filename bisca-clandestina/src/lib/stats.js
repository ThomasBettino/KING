// Classifica e statistiche.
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
    map[p.id] = { player: p, played: 0, wins: 0, podiums: 0, lasts: 0, rebuys: 0, rebuySpend: 0, net: 0, points: 0, pacchi: 0, form: [] };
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
