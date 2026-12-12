import { SUIT_SYMBOL, rankLabel, isRed } from '../../lib/poker/cards.js';
import { chipsShort } from './format.js';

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

/** Pila di fiches con l'importo */
export function ChipStack({ amount, className = '' }) {
  if (!amount) return null;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full bg-black/55 py-0.5 pl-0.5 pr-2 text-[11px] font-extrabold tabular-nums text-white shadow ring-1 ring-white/15 ${className}`}>
      <span className="relative h-4 w-4 shrink-0 rounded-full border-2 border-dashed border-white/90 bg-accent-500">
        <span className="absolute inset-[2px] rounded-full bg-accent-400" />
      </span>
      {chipsShort(amount)}
    </span>
  );
}
