import { uid } from './util.js';

// Dati demo deterministici per provare subito l'app.
function rng(seed) {
  let s = seed;
  return () => ((s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296);
}

export function demoState() {
  const t = Date.now();
  const names = [['Marco', '🦈'], ['Luca', '🐺'], ['Giorgio', '🎩'], ['Fede', '🦊'], ['Sara', '🐍'], ['Dani', '🤡'], ['Pippo', '🐷']];
  const players = names.map(([name, emoji]) => ({ id: uid(), name, emoji, t }));
  const r = rng(42);
  const nights = [];
  for (let i = 5; i >= 1; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i * 7);
    d.setHours(21, 0, 0, 0);
    const order = [...players].sort(() => r() - 0.5);
    const playing = order.slice(0, 5 + Math.floor(r() * 2));
    const buyIn = 20;
    const rebuyCost = 10;
    const entries = playing.map((p, idx) => ({ playerId: p.id, rebuys: r() < 0.45 ? 1 + Math.floor(r() * 2) : 0, position: idx + 1, payout: 0 }));
    const pot = entries.reduce((a, e) => a + buyIn + e.rebuys * rebuyCost, 0);
    const shares = [0.6, 0.3, 0.1];
    let left = pot;
    shares.forEach((sh, idx) => {
      const v = idx === 2 ? left : Math.round(pot * sh);
      entries[idx].payout = v;
      left -= v;
    });
    const absent = players.filter((p) => !playing.includes(p));
    nights.push({
      id: uid(),
      date: d.toISOString(),
      host: playing[0].id,
      buyIn,
      rebuyCost,
      entries,
      pacchi: absent.filter(() => r() < 0.5).map((p) => p.id),
      torn: Object.fromEntries(playing.map((p, k) => [p.id, d.getTime() - 20 * 60000 + k * 5 * 60000])), // biglietti strappati all'ingresso
      t,
    });
  }
  const next = new Date();
  next.setDate(next.getDate() + 3);
  next.setHours(21, 0, 0, 0);
  const nextNight = {
    id: uid(),
    createdAt: t,
    t,
    title: 'Torneo di Natale',
    date: next.toISOString(),
    hostId: players[0].id,
    address: 'Via Roma 1, Milano',
    buyIn: 20,
    rebuyAllowed: true,
    rebuyCost: 10,
    maxSeats: 8,
    rsvp: {
      [players[0].id]: { v: 'in', t },
      [players[1].id]: { v: 'in', t },
      [players[4].id]: { v: 'out', t },
    },
    bring: [
      { id: uid(), label: '🍺 Birre', by: players[1].id, t },
      { id: uid(), label: '🎰 Fiche', by: null, t },
      { id: uid(), label: '🥔 Patatine', by: null, t },
    ],
  };
  return { players, nights, nextNight };
}
