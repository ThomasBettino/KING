import { SUIT_SYMBOL, rankLabel, isRed } from '../../lib/poker/cards.js';
import { chipsShort } from './format.js';
import { CHIP_VALUES, pileChips } from '../../lib/poker/bets.js';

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

/** Le fiches del gruppo, come quelle vere: bianca (coi bordi blu) 100, rossa 500, blu 1.000, verde 5.000, nera 10.000 */
const WHITE = 'rgb(255 255 255 / 0.9)';
const CHIP_LOOK = {
  10000: { bg: '#1c1c23', rim: '#000000', spot: '#ffffff', ring: WHITE, ink: '#ffffff' }, // nera
  5000: { bg: '#169a4b', rim: '#0a5a2b', spot: '#ffffff', ring: WHITE, ink: '#ffffff' }, // verde
  1000: { bg: '#1f55d8', rim: '#0f2f86', spot: '#ffffff', ring: WHITE, ink: '#ffffff' }, // blu
  500: { bg: '#dc2b2b', rim: '#7c1111', spot: '#ffffff', ring: WHITE, ink: '#ffffff' }, // rossa
  100: { bg: '#f4f4f0', rim: '#7d879b', spot: '#1f4fc4', ring: '#1f4fc4', ink: '#12204a' }, // bianca coi bordi blu
};
/** Il valore scritto sulla fiche: 10.000 diventa 10K */
const chipText = (v) => (v >= 10000 ? `${Math.round(v / 1000)}K` : String(v));

/** Una fiche vista dall'alto: bordo a spicchi, cerchio tratteggiato e il valore in mezzo. size: pixel o '100%' */
export function Chip({ value, size = 40, label = true, className = '', style }) {
  const k = CHIP_LOOK[value] || CHIP_LOOK[100];
  const txt = chipText(value);
  return (
    <svg viewBox="0 0 40 40" width={size} height={size} className={`shrink-0 ${className}`} style={style} aria-hidden="true" data-chip={value}>
      <circle cx="20" cy="20" r="19.3" fill={k.bg} />
      {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
        <rect key={a} x="17" y="0.7" width="6" height="6.4" rx="1.2" fill={k.spot} transform={`rotate(${a} 20 20)`} />
      ))}
      <circle cx="20" cy="20" r="19.3" fill="none" stroke={k.rim} strokeWidth="1.1" />
      <circle cx="20" cy="20" r="12.8" fill={k.bg} stroke={k.ring} strokeWidth="1.3" strokeDasharray="2.4 1.8" />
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
  const list = pileChips(amount).slice(0, cols);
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
