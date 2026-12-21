// Le puntate dal pannello del tavolo: fiches toccate e tasti veloci. Solo interfaccia: le mosse che partono
// sono quelle di sempre (bet, raise, call, allin) e le controlla il motore (engine.js).

/** I tagli delle fiches, dal più grande (i colori sono in components/poker/Cards.jsx) */
export const CHIP_VALUES = [1000, 500, 100, 50, 10, 5];

/** Quante fiches di ogni taglio fanno un importo, dalla più grande: [{ value, n }] */
export function chipBreakdown(amount) {
  let left = Math.max(0, Math.floor(Number(amount) || 0));
  const out = [];
  for (const value of CHIP_VALUES) {
    const n = Math.floor(left / value);
    if (n) out.push({ value, n });
    left -= n * value;
  }
  return out;
}

/**
 * Le puntate veloci: «Raise» (due volte il buio grande, o il rilancio minimo se qualcuno ha già rilanciato di più),
 * il "3-bet" (tre volte il piatto) e l'all-in.
 * to: a quanto arriva la mia puntata (null se quel tasto ora non si può usare). Se non ho abbastanza fiches è all-in.
 * L: legal() del motore, bigBlind: il buio grande della mano.
 */
export function quickBets(L, bigBlind) {
  if (!L || !L.canRaise) return [];
  const ok = (v) => (v >= L.maxTo ? L.maxTo : v >= L.minTo ? v : null);
  return [
    { id: 'raise', title: 'Raise', sub: '', to: ok(Math.max(2 * bigBlind, L.minTo)) },
    { id: 'pot', title: '3-bet', sub: '3× piatto', to: ok(Math.max(3 * L.pot, L.minTo)) },
    { id: 'allin', title: 'All-in 🔥', sub: '', to: L.maxTo },
  ];
}

/**
 * Cosa diventa la mia puntata se metto davanti a me altre `added` fiches:
 * 'allin', 'call', 'bet' o 'raise' validi, oppure 'small' (troppo poco). null se non ho messo niente.
 */
export function betKind(L, added) {
  if (!L || added <= 0) return null;
  const to = Math.min(L.maxTo, L.mine + added);
  if (to >= L.maxTo) return 'allin';
  if (to === L.current && L.current > L.mine) return 'call';
  if (L.canRaise && to >= L.minTo && to > L.current) return L.isBet ? 'bet' : 'raise';
  return 'small';
}
