import { eur } from '../lib/util.js';

/** Foto del giocatore se l'ha caricata, altrimenti la sua emoji */
export const Avatar = ({ p, size = 36, className = '' }) =>
  p?.photo ? (
    <img
      src={p.photo}
      alt=""
      draggable={false}
      className={`inline-block shrink-0 rounded-full bg-ink-800 object-cover align-middle ring-1 ring-white/20 ${className}`}
      style={{ width: size, height: size }}
    />
  ) : (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-brand-800 align-middle shadow-inner ring-1 ring-white/20 ${className}`}
      style={{ width: size, height: size, fontSize: size * 0.55 }}
    >
      {p?.emoji || '🃏'}
    </span>
  );

export const Money = ({ v, className = '', big = false }) => (
  <span className={`font-display tabular-nums tracking-wide ${big ? 'text-[1.7rem] leading-none' : 'text-lg'} ${v > 0 ? 'text-ok-400' : v < 0 ? 'text-hot-400' : 'text-stone-400'} ${className}`}>
    {eur(v, { sign: true })}
  </span>
);

export const Empty = ({ emoji = '🃏', title, children }) => (
  <div className="card text-center">
    <div className="text-5xl">{emoji}</div>
    <h3 className="mt-2 font-display text-2xl uppercase tracking-wide text-gradient">{title}</h3>
    <div className="mt-1 text-sm text-stone-400">{children}</div>
  </div>
);

export const Stepper = ({ value, onChange, min = 0, max = 20 }) => (
  <div className="inline-flex items-center overflow-hidden rounded-full border border-white/10 bg-ink-900/80">
    <button type="button" className="h-10 w-10 text-xl font-bold text-stone-300 active:bg-white/10" onClick={() => onChange(Math.max(min, value - 1))}>−</button>
    <span className="w-7 text-center font-display text-lg tabular-nums">{value}</span>
    <button type="button" className="h-10 w-10 text-xl font-bold text-accent-400 active:bg-white/10" onClick={() => onChange(Math.min(max, value + 1))}>+</button>
  </div>
);
