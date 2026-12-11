export const uid = () => Math.random().toString(36).slice(2, 8) + Date.now().toString(36).slice(-4);
export const now = () => Date.now();

export const eur = (n, { sign = false } = {}) => {
  const v = Math.round((Number(n) || 0) * 100) / 100;
  const abs = Math.abs(v);
  const txt = abs.toLocaleString('it-IT', { minimumFractionDigits: abs % 1 ? 2 : 0, maximumFractionDigits: 2 });
  const s = v < 0 ? '-' : sign && v > 0 ? '+' : '';
  return `${s}${txt}€`;
};

export const num = (v) => {
  const n = parseFloat(String(v).replace(',', '.'));
  return Number.isFinite(n) ? n : 0;
};

export const dateLong = (iso) =>
  new Date(iso).toLocaleDateString('it-IT', { weekday: 'long', day: 'numeric', month: 'long' });
export const dateShort = (iso) =>
  new Date(iso).toLocaleDateString('it-IT', { day: '2-digit', month: 'short', year: '2-digit' });
export const timeShort = (iso) =>
  new Date(iso).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });

/** Valore per <input type="datetime-local"> in ora locale */
export const toLocalInput = (d = new Date()) => {
  const x = new Date(d);
  x.setMinutes(x.getMinutes() - x.getTimezoneOffset());
  return x.toISOString().slice(0, 16);
};
export const defaultNextDate = () => {
  const d = new Date();
  d.setDate(d.getDate() + ((5 - d.getDay() + 7) % 7 || 7)); // prossimo venerdì
  d.setHours(21, 0, 0, 0);
  return toLocalInput(d);
};

export const countdown = (iso) => {
  const diff = new Date(iso).getTime() - Date.now();
  if (diff < -1000 * 60 * 60 * 8) return { label: 'Serata finita?', tone: 'past' };
  if (diff < 0) return { label: 'Si gioca ORA 🔥', tone: 'live' };
  const m = Math.floor(diff / 60000);
  const d = Math.floor(m / 1440);
  const h = Math.floor((m % 1440) / 60);
  if (d > 0) return { label: `Tra ${d}g ${h}h`, tone: 'future' };
  if (h > 0) return { label: `Tra ${h}h ${m % 60}min`, tone: 'soon' };
  return { label: `Tra ${m} min`, tone: 'soon' };
};

export const mapsUrl = (q) => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}`;
export const waUrl = (text) => `https://wa.me/?text=${encodeURIComponent(text)}`;

export const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

/** Emoji usate come avatar quando un giocatore non ha la foto */
export const EMOJIS = ['🦈', '🐺', '🎩', '🦊', '🐍', '🤡', '🐷', '🦁', '🐻', '🦉', '🐙', '🦄', '💀', '👽', '🤠', '😎'];
export const randomEmoji = () => pick(EMOJIS);

/** Stesso nome a meno di maiuscole e spazi */
export const sameName = (a, b) => (a || '').trim().toLowerCase().replace(/\s+/g, ' ') === (b || '').trim().toLowerCase().replace(/\s+/g, ' ');

/** JSON stringify con chiavi ordinate: utile per confrontare stati */
export const stable = (v) =>
  JSON.stringify(v, (_, x) =>
    x && typeof x === 'object' && !Array.isArray(x)
      ? Object.keys(x).sort().reduce((o, k) => ((o[k] = x[k]), o), {})
      : x
  );
