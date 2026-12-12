// Numeri e parole del tavolo di poker

/** 12500 → "12.500" */
export const chips = (n) => Math.round(Number(n) || 0).toLocaleString('it-IT');

/** Versione corta per i posti al tavolo: 9.850, 12,5k, 1,2M */
export function chipsShort(n) {
  const v = Math.round(Number(n) || 0);
  if (v < 10000) return v.toLocaleString('it-IT');
  if (v < 1e6) return `${(v / 1000).toLocaleString('it-IT', { maximumFractionDigits: v < 100000 ? 1 : 0 })}k`;
  return `${(v / 1e6).toLocaleString('it-IT', { maximumFractionDigits: 1 })}M`;
}

export const MOVE_LABEL = {
  fold: 'Lascia',
  check: 'Check',
  call: 'Chiama',
  bet: 'Punta',
  raise: 'Rilancia',
  allin: 'All-in',
  sb: 'Buio',
  bb: 'Buio',
};

/** Etichetta dell'ultima mossa di un giocatore in questo giro */
export function moveLabel(m) {
  if (!m) return '';
  const base = MOVE_LABEL[m.move] || '';
  if (m.move === 'fold' || m.move === 'check') return m.auto ? `${base} ⏱` : base;
  return m.to ? `${base} ${chipsShort(m.to)}` : base;
}

/** 0:23 */
export const clock = (ms) => {
  const t = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
};

export const placeLabel = (n) => (n ? `${n}°` : '');
export const MEDAL = { 1: '🥇', 2: '🥈', 3: '🥉' };
