import { eur } from '../lib/util.js';

export const Avatar = ({ p, size = 36 }) => (
  <span
    className="inline-flex shrink-0 items-center justify-center rounded-full border border-gold-500/40 bg-felt-800"
    style={{ width: size, height: size, fontSize: size * 0.55 }}
  >
    {p?.emoji || '🃏'}
  </span>
);

export const Money = ({ v, className = '', big = false }) => (
  <span className={`font-display font-bold tabular-nums ${big ? 'text-2xl' : ''} ${v > 0 ? 'text-emerald-400' : v < 0 ? 'text-blood-400' : 'text-stone-400'} ${className}`}>
    {eur(v, { sign: true })}
  </span>
);

export const Empty = ({ emoji = '🃏', title, children }) => (
  <div className="card text-center">
    <div className="text-5xl">{emoji}</div>
    <h3 className="mt-2 font-display text-lg font-bold text-gold-400">{title}</h3>
    <div className="mt-1 text-sm text-stone-400">{children}</div>
  </div>
);

export const Stepper = ({ value, onChange, min = 0, max = 20 }) => (
  <div className="inline-flex items-center overflow-hidden rounded-xl border border-white/15 bg-ink-900">
    <button type="button" className="h-10 w-10 text-xl font-bold text-stone-300 active:bg-white/10" onClick={() => onChange(Math.max(min, value - 1))}>−</button>
    <span className="w-8 text-center font-bold tabular-nums">{value}</span>
    <button type="button" className="h-10 w-10 text-xl font-bold text-gold-400 active:bg-white/10" onClick={() => onChange(Math.min(max, value + 1))}>+</button>
  </div>
);
