import { SUIT_SYMBOL, rankLabel, isRed } from '../../lib/poker/cards.js';
import { chipsShort } from './format.js';
import { CHIP_VALUES, chipBreakdown } from '../../lib/poker/bets.js';

const SIZES = {
  xs: [22, 31],
  sm: [32, 45],
  board: [40, 56],
  md: [44, 62],
  lg: [58, 81],
};

/** Una carta scoperta ("As") o coperta (c = null); size: nome della misura o [larghezza, altezza] */
export function PlayingCard({ c, size = 'md', dim = false, hi = false, deal = false, className = '', style }) {
  const [w, h] = Array.isArray(size) ? size : SIZES[size] || SIZES.md;
  const box = { width: w, height: h, ...style };
  const anim = deal ? 'animate-deal' : '';
  if (!c) {
    return (
      <span className={`relative inline-block shrink-0 overflow-hidden rounded-[5px] bg-gradient-to-br from-brand-500 to-brand-900 shadow-md shadow-black/50 ring-1 ring-white/30 ${anim} ${className}`} style={box} aria-label="carta coperta">
        <span className="absolute inset-[3px] rounded-[3px] border border-white/25 bg-[repeating-linear-gradient(45deg,rgb(255_255_255/0.08)_0_3px,transparent_3px_6px)]" />
        {h > 40 && <span className="absolute inset-0 flex items-center justify-center text-white/50" style={{ fontSize: h * 0.32 }}>♠</span>}
      </span>
    );
  }
  const red = isRed(c);
  const suit = SUIT_SYMBOL[c[1]];
  return (
    <span
      className={`relative inline-block shrink-0 select-none rounded-[5px] bg-white font-sans shadow-md shadow-black/50 transition ${red ? 'text-[#d3183a]' : 'text-[#17131f]'} ${dim ? 'opacity-40 grayscale-[60%]' : ''} ${hi ? 'ring-2 ring-accent-400 -translate-y-1 shadow-accent-500/50' : 'ring-1 ring-black/10'} ${anim} ${className}`}
      style={box}
      aria-label={`${rankLabel(c)} di ${suit}`}
    >
      <span className="absolute left-[9%] top-[3%] font-extrabold leading-none tracking-tighter" style={{ fontSize: h * (c[0] === 'T' ? 0.29 : 0.33) }}>
        {rankLabel(c)}
      </span>
      <span className="absolute left-[10%] leading-none" style={{ top: h * 0.36, fontSize: h * 0.25 }}>{suit}</span>
      <span className="absolute bottom-[3%] right-[7%] leading-none" style={{ fontSize: h * 0.5 }}>{suit}</span>
    </span>
  );
}

/** Le due carte di un giocatore, piccole e un po' sovrapposte */
export function HoleMini({ cards, size = 'xs', dim = false, hi = [] }) {
  const list = cards || [null, null];
  return (
    <span className="inline-flex">
      {list.map((c, i) => (
        <PlayingCard key={i} c={c} size={size} dim={dim} hi={c && hi.includes(c)} className={i ? '-ml-2 rotate-6' : '-rotate-6'} />
      ))}
    </span>
  );
}

/* ───────────── fiches ───────────── */

export { CHIP_VALUES };

/** I colori delle fiches, come quelle vere */
const CHIP_LOOK = {
  1000: { bg: '#f2c230', rim: '#8f6c00', ink: '#3a2a00' }, // gialla
  500: { bg: '#8b45d6', rim: '#4b1f80', ink: '#ffffff' }, // viola
  100: { bg: '#25252d', rim: '#000000', ink: '#ffffff' }, // nera
  50: { bg: '#18a058', rim: '#0b5f33', ink: '#ffffff' }, // verde
  10: { bg: '#2f6fed', rim: '#173f99', ink: '#ffffff' }, // blu
  5: { bg: '#e0322f', rim: '#861815', ink: '#ffffff' }, // rossa
};

/** Una fiche vista dall'alto: bordo a spicchi bianchi e il valore in mezzo. size: pixel o '100%' */
export function Chip({ value, size = 40, label = true, className = '', style }) {
  const k = CHIP_LOOK[value] || CHIP_LOOK[5];
  const txt = String(value);
  return (
    <svg viewBox="0 0 40 40" width={size} height={size} className={`shrink-0 ${className}`} style={style} aria-hidden="true">
      <circle cx="20" cy="20" r="19.3" fill={k.bg} />
      {[0, 60, 120, 180, 240, 300].map((a) => (
        <rect key={a} x="16.5" y="0.7" width="7" height="6.6" rx="1.3" fill="#fff" transform={`rotate(${a} 20 20)`} />
      ))}
      <circle cx="20" cy="20" r="19.3" fill="none" stroke={k.rim} strokeWidth="1.1" />
      <circle cx="20" cy="20" r="12.8" fill={k.bg} stroke="rgb(255 255 255 / 0.85)" strokeWidth="1.3" strokeDasharray="2.4 1.8" />
      {label && (
        <text x="20" y="20.6" textAnchor="middle" dominantBaseline="central" fontSize={txt.length > 3 ? 8.8 : txt.length > 2 ? 10.2 : 12} fontWeight="900" fill={k.ink} fontFamily="ui-sans-serif, system-ui, sans-serif">
          {txt}
        </text>
      )}
    </svg>
  );
}

/** Una pila di fiches vere (le colonne dei tagli più grandi) */
export function ChipPile({ amount, size = 18, cols = 2, per = 4 }) {
  const list = chipBreakdown(amount).slice(0, cols);
  const step = Math.max(2, Math.round(size * 0.17));
  const tall = Math.max(0, ...list.map((c) => Math.min(c.n, per))) - 1;
  return (
    <span className="relative inline-flex shrink-0 items-end" style={{ height: size + step * Math.max(0, tall) }} aria-hidden="true">
      {list.map((c, i) => (
        <span key={c.value} className="relative" style={{ width: size, height: size + step * (Math.min(c.n, per) - 1), marginLeft: i ? -Math.round(size * 0.3) : 0 }}>
          {Array.from({ length: Math.min(c.n, per) }, (_, j) => (
            <Chip key={j} value={c.value} size={size} label={false} className="absolute left-0 drop-shadow-[0_1px_1px_rgb(0_0_0/0.55)]" style={{ bottom: j * step }} />
          ))}
        </span>
      ))}
    </span>
  );
}

/** Le fiches puntate sul tavolo: la pila e l'importo bene in vista */
export function ChipStack({ amount, size = 19, className = '' }) {
  if (!amount) return null;
  return (
    <span className={`inline-flex items-end gap-1 ${className}`}>
      <ChipPile amount={amount} size={size} />
      <span className="rounded-full bg-black/65 px-1.5 py-px text-[14px] font-extrabold tabular-nums leading-[19px] text-white shadow ring-1 ring-white/20">{chipsShort(amount)}</span>
    </span>
  );
}
