// Carte da poker: "As" = asso di picche, "Td" = 10 di quadri.
// Semi: s picche, h cuori, d quadri, c fiori.

export const RANKS = '23456789TJQKA';
export const SUIT_SYMBOL = { s: '♠', h: '♥', d: '♦', c: '♣' };
export const SUIT_NAME = { s: 'picche', h: 'cuori', d: 'quadri', c: 'fiori' };

export const validCard = (c) => typeof c === 'string' && c.length === 2 && RANKS.includes(c[0]) && 'shdc'.includes(c[1]);
export const rankVal = (c) => RANKS.indexOf(c[0]) + 2; // 2..14
export const rankLabel = (c) => (c[0] === 'T' ? '10' : c[0]);
export const isRed = (c) => c[1] === 'h' || c[1] === 'd';

/** Nomi delle combinazioni, dalla più bassa alla più alta */
export const CATEGORIES = ['Carta alta', 'Coppia', 'Doppia coppia', 'Tris', 'Scala', 'Colore', 'Full', 'Poker', 'Scala colore', 'Scala reale'];

const PLURAL = { 14: 'assi', 13: 're', 12: 'donne', 11: 'jack', 10: '10', 9: '9', 8: '8', 7: '7', 6: '6', 5: '5', 4: '4', 3: '3', 2: '2' };
const ONE = { 14: 'asso', 13: 're', 12: 'donna', 11: 'jack', 10: '10', 9: '9', 8: '8', 7: '7', 6: '6', 5: '5', 4: '4', 3: '3', 2: '2' };
const TO = { 14: "all'asso", 13: 'al re', 12: 'alla donna', 11: 'al jack', 10: 'al 10', 9: 'al 9', 8: "all'8", 7: 'al 7', 6: 'al 6', 5: 'al 5', 4: 'al 4', 3: 'al 3', 2: 'al 2' };

/** Valuta esattamente 5 carte: { cat, vals, score } (score più alto = mano migliore) */
export function score5(cs) {
  const v = cs.map(rankVal).sort((a, b) => b - a);
  const flush = cs.every((c) => c[1] === cs[0][1]);
  let straight = 0;
  if (new Set(v).size === 5) {
    if (v[0] - v[4] === 4) straight = v[0];
    else if (v[0] === 14 && v[1] === 5) straight = 5; // A-2-3-4-5: l'asso vale 1
  }
  const count = {};
  v.forEach((x) => (count[x] = (count[x] || 0) + 1));
  const g = Object.entries(count)
    .map(([r, n]) => [n, Number(r)])
    .sort((a, b) => b[0] - a[0] || b[1] - a[1]);
  let cat;
  let vals;
  if (straight && flush) [cat, vals] = [straight === 14 ? 9 : 8, [straight]];
  else if (g[0][0] === 4) [cat, vals] = [7, [g[0][1], g[1][1]]];
  else if (g[0][0] === 3 && g[1][0] === 2) [cat, vals] = [6, [g[0][1], g[1][1]]];
  else if (flush) [cat, vals] = [5, v];
  else if (straight) [cat, vals] = [4, [straight]];
  else if (g[0][0] === 3) [cat, vals] = [3, [g[0][1], g[1][1], g[2][1]]];
  else if (g[0][0] === 2 && g[1][0] === 2) [cat, vals] = [2, [g[0][1], g[1][1], g[2][1]]];
  else if (g[0][0] === 2) [cat, vals] = [1, [g[0][1], g[1][1], g[2][1], g[3][1]]];
  else [cat, vals] = [0, v];
  let score = cat;
  for (let i = 0; i < 5; i++) score = score * 16 + (vals[i] || 0);
  return { cat, vals, score };
}

/** La migliore mano di 5 carte tra quelle date (5, 6 o 7): { cat, vals, score, cards, name } */
export function bestHand(cards) {
  const cs = cards.filter(validCard);
  if (cs.length < 5) return describeShort(cs);
  let best = null;
  const n = cs.length;
  for (let a = 0; a < n; a++)
    for (let b = a + 1; b < n; b++)
      for (let c = b + 1; c < n; c++)
        for (let d = c + 1; d < n; d++)
          for (let e = d + 1; e < n; e++) {
            const five = [cs[a], cs[b], cs[c], cs[d], cs[e]];
            const s = score5(five);
            if (!best || s.score > best.score) best = { ...s, cards: five };
          }
  return { ...best, cards: orderCards(best), name: handName(best) };
}

// con meno di 5 carte (prima del flop): coppia servita o carta alta
function describeShort(cs) {
  const v = cs.map(rankVal).sort((a, b) => b - a);
  if (!v.length) return { cat: -1, vals: [], score: -1, cards: [], name: '' };
  const pair = v.length >= 2 && v[0] === v[1];
  const best = pair ? { cat: 1, vals: [v[0]] } : { cat: 0, vals: v };
  return { ...best, score: -1, cards: cs, name: handName(best) };
}

/** Le 5 carte in ordine "di lettura": prima quelle che contano (es. il tris), poi le altre */
function orderCards(h) {
  const wheel = (h.cat === 4 || h.cat === 8) && h.vals[0] === 5; // nella scala A-2-3-4-5 l'asso va in fondo
  const rv = (c) => (wheel && c[0] === 'A' ? 1 : rankVal(c));
  if ([0, 4, 5, 8, 9].includes(h.cat)) return [...h.cards].sort((a, b) => rv(b) - rv(a));
  const w = (c) => {
    const i = h.vals.indexOf(rankVal(c));
    return i < 0 ? 99 : i;
  };
  return [...h.cards].sort((a, b) => w(a) - w(b) || rankVal(b) - rankVal(a));
}

export function handName({ cat, vals }) {
  switch (cat) {
    case 9: return 'Scala reale';
    case 8: return `Scala colore ${TO[vals[0]]}`;
    case 7: return `Poker di ${PLURAL[vals[0]]}`;
    case 6: return `Full di ${PLURAL[vals[0]]} e ${PLURAL[vals[1]]}`;
    case 5: return `Colore ${TO[vals[0]]}`;
    case 4: return `Scala ${TO[vals[0]]}`;
    case 3: return `Tris di ${PLURAL[vals[0]]}`;
    case 2: return `Doppia coppia: ${PLURAL[vals[0]]} e ${PLURAL[vals[1]]}`;
    case 1: return `Coppia di ${PLURAL[vals[0]]}`;
    case 0: return `Carta alta: ${ONE[vals[0]]}`;
    default: return '';
  }
}

/** Mazzo completo (per test e per la guida) */
export const fullDeck = () => [...RANKS].flatMap((r) => ['s', 'h', 'd', 'c'].map((s) => r + s));
