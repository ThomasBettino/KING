import { useEffect, useId, useRef, useState } from 'react';
import { useStore } from '../lib/store.jsx';
import { DRINKS, drinkById, orderDrink, presenceOf, serverNow, usePresence } from '../lib/presence.js';
import { play, buzz, unlockAudio } from '../lib/sounds.js';
import Modal from './Modal.jsx';
import { Avatar } from './ui.jsx';

/* ───────────── i disegni (64×64) ───────────── */

const INK = '#1c120b';

function Beer({ g }) {
  const handle = 'M43 28h4a8 8 0 0 1 8 8v7a8 8 0 0 1-8 8h-4';
  return (
    <>
      <defs>
        <linearGradient id={`${g}b`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffd650" />
          <stop offset="1" stopColor="#e7860f" />
        </linearGradient>
      </defs>
      <path d={handle} fill="none" stroke={INK} strokeWidth="8.5" strokeLinejoin="round" />
      <path d={handle} fill="none" stroke="#f9ecc9" strokeWidth="3.5" strokeLinejoin="round" />
      <rect x="11" y="20" width="33" height="39" rx="5" fill={`url(#${g}b)`} stroke={INK} strokeWidth="2.6" />
      <path d="M20 31v22M27.5 31v22M35 31v22" stroke="#fff" strokeOpacity=".28" strokeWidth="2.2" strokeLinecap="round" />
      <rect x="14.5" y="29" width="3" height="25" rx="1.5" fill="#fff" fillOpacity=".55" />
      <g fill="#fff" fillOpacity=".75">
        <circle cx="24" cy="46" r="1.4" />
        <circle cx="31" cy="38" r="1.1" />
        <circle cx="38.5" cy="49" r="1.5" />
        <circle cx="30" cy="53.5" r="1" />
        <circle cx="38" cy="34" r="1" />
      </g>
      <path d="M10 26c-3-4 0-10 6-9 1-6 10-8 14-3 4-4 12-2 13 4 5 0 7 6 3 8h-4v5a2.6 2.6 0 0 1-5.2 0v-5H10z" fill="#fffaf0" stroke={INK} strokeWidth="2.6" strokeLinejoin="round" />
      <circle cx="20" cy="21" r="1.7" fill="#efdfbb" />
      <circle cx="31" cy="18.5" r="1.4" fill="#efdfbb" />
      <circle cx="41" cy="22" r="1.2" fill="#efdfbb" />
    </>
  );
}

function Wine({ g }) {
  const bowl = 'M16 8h32c1.5 16-3 29-16 30.5C19 37 14.5 24 16 8z';
  return (
    <>
      <defs>
        <linearGradient id={`${g}w`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#c8173f" />
          <stop offset="1" stopColor="#5c0620" />
        </linearGradient>
        <clipPath id={`${g}c`}>
          <path d={bowl} />
        </clipPath>
      </defs>
      <rect x="30.2" y="36" width="3.6" height="19" fill="#eef0f6" stroke={INK} strokeWidth="2" />
      <ellipse cx="32" cy="56" rx="13" ry="3.8" fill="#eef0f6" stroke={INK} strokeWidth="2.4" />
      <path d={bowl} fill="#fff" fillOpacity=".16" />
      <g clipPath={`url(#${g}c)`}>
        <rect x="10" y="21" width="44" height="20" fill={`url(#${g}w)`} />
        <ellipse cx="32" cy="21" rx="17" ry="2.6" fill="#e0476d" />
      </g>
      <path d={bowl} fill="none" stroke={INK} strokeWidth="2.6" strokeLinejoin="round" />
      <path d="M21.5 12c-.6 7 .4 13 3 17" fill="none" stroke="#fff" strokeOpacity=".8" strokeWidth="2.4" strokeLinecap="round" />
    </>
  );
}

function Cola({ g }) {
  const glass = 'M14 13h36l-3.6 43a3.6 3.6 0 0 1-3.6 3.3H21.2a3.6 3.6 0 0 1-3.6-3.3z';
  const straw = 'M38 42 52 3';
  return (
    <>
      <defs>
        <linearGradient id={`${g}k`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#7d3517" />
          <stop offset="1" stopColor="#230807" />
        </linearGradient>
        <clipPath id={`${g}c`}>
          <path d={glass} />
        </clipPath>
      </defs>
      <path d={glass} fill="#fff" fillOpacity=".14" />
      <path d={straw} stroke={INK} strokeWidth="6.6" strokeLinecap="round" />
      <path d={straw} stroke="#fff" strokeWidth="3.6" />
      <path d={straw} stroke="#e23b3b" strokeWidth="3.6" strokeDasharray="3.4 3.4" />
      <g clipPath={`url(#${g}c)`}>
        <rect x="10" y="24" width="44" height="40" fill={`url(#${g}k)`} />
        <rect x="10" y="24" width="44" height="2.6" fill="#c98d5f" />
        <g fill="#fff" fillOpacity=".38">
          <circle cx="24" cy="41" r="1.2" />
          <circle cx="30" cy="49" r="1" />
          <circle cx="36" cy="37" r="1.3" />
          <circle cx="27" cy="55" r="1" />
          <circle cx="41" cy="47" r="1" />
        </g>
      </g>
      <g transform="translate(25 24) rotate(-14)">
        <rect x="-5.5" y="-5.5" width="11" height="11" rx="2.4" fill="#e9f8ff" fillOpacity=".94" stroke="#7fc4e2" strokeWidth="1.4" />
        <path d="M-3 -3h3.5" stroke="#fff" strokeWidth="1.4" strokeLinecap="round" />
      </g>
      <g transform="translate(36.5 26.5) rotate(17)">
        <rect x="-5" y="-5" width="10" height="10" rx="2.2" fill="#e9f8ff" fillOpacity=".94" stroke="#7fc4e2" strokeWidth="1.4" />
        <path d="M-2.6 -2.6h3" stroke="#fff" strokeWidth="1.4" strokeLinecap="round" />
      </g>
      <path d={glass} fill="none" stroke={INK} strokeWidth="2.6" strokeLinejoin="round" />
      <path d="M18.5 18 21 52" stroke="#fff" strokeOpacity=".5" strokeWidth="2.6" strokeLinecap="round" />
      <path d="M8.5 13a7 7 0 0 0 14 0z" fill="#ffe14d" stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <path d="M15.5 13v5.2M15.5 13l-4 3.6M15.5 13l4 3.6" stroke="#d6b21f" strokeWidth="1.1" strokeLinecap="round" />
    </>
  );
}

function Water({ g }) {
  const bottle = 'M27 13h10v3c0 3 8 4 8 10.5V55a5.5 5.5 0 0 1-5.5 5.5h-15A5.5 5.5 0 0 1 19 55V26.5C19 20 27 19 27 16z';
  return (
    <>
      <defs>
        <linearGradient id={`${g}a`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#9bd8ff" />
          <stop offset="1" stopColor="#2b86dc" />
        </linearGradient>
        <clipPath id={`${g}c`}>
          <path d={bottle} />
        </clipPath>
      </defs>
      <path d={bottle} fill="#e6f6ff" fillOpacity=".55" />
      <g clipPath={`url(#${g}c)`}>
        <rect x="15" y="30" width="34" height="34" fill={`url(#${g}a)`} />
        <path d="M15 30h34" stroke="#e8f7ff" strokeWidth="1.8" />
        <rect x="15" y="37" width="34" height="12" fill="#2f80ed" />
      </g>
      <path d="M32 38.6c2.6 3.2 3.7 4.8 3.7 6.2a3.7 3.7 0 0 1-7.4 0c0-1.4 1.1-3 3.7-6.2z" fill="#fff" />
      <path d={bottle} fill="none" stroke={INK} strokeWidth="2.6" strokeLinejoin="round" />
      <rect x="21.6" y="21" width="2.6" height="14" rx="1.3" fill="#fff" fillOpacity=".7" />
      <rect x="21.6" y="51" width="2.6" height="5" rx="1.3" fill="#fff" fillOpacity=".6" />
      <rect x="26.5" y="11" width="11" height="2.8" rx="1" fill="#a8dcfa" stroke={INK} strokeWidth="1.8" />
      <rect x="25.5" y="3.5" width="13" height="8" rx="2" fill="#2f80ed" stroke={INK} strokeWidth="2.2" />
      <path d="M28.8 5.6v3.8M32 5.6v3.8M35.2 5.6v3.8" stroke="#1a4fa3" strokeWidth="1.2" strokeLinecap="round" />
    </>
  );
}

function Tea({ g }) {
  const cup = 'M11 27h40c0 15.5-7.5 26-20 26S11 42.5 11 27z';
  const handle = 'M46 31.5c10-1 10.5 13.5-.5 13';
  return (
    <>
      <defs>
        <clipPath id={`${g}c`}>
          <path d={cup} />
        </clipPath>
      </defs>
      <path d="M23 21c-3.5-4 3-6.5-.5-11.5M31 20c-3.5-4 3-6.5-.5-12M39 21c-3.5-4 3-6.5-.5-11.5" fill="none" stroke="#fff" strokeOpacity=".8" strokeWidth="2.4" strokeLinecap="round" />
      <ellipse cx="31" cy="55.5" rx="25" ry="5.5" fill="#f4eee3" stroke={INK} strokeWidth="2.4" />
      <ellipse cx="31" cy="54.5" rx="14" ry="2.6" fill="#ded1bb" />
      <path d={handle} fill="none" stroke={INK} strokeWidth="8" strokeLinecap="round" />
      <path d={handle} fill="none" stroke="#fffaf2" strokeWidth="3.6" strokeLinecap="round" />
      <path d={cup} fill="#fffaf2" />
      <g clipPath={`url(#${g}c)`}>
        <rect x="8" y="35" width="46" height="3.4" fill="#e0533d" />
        <g fill="#e0533d">
          <circle cx="19" cy="43" r="1.3" />
          <circle cx="25" cy="45" r="1.3" />
          <circle cx="31" cy="46" r="1.3" />
          <circle cx="37" cy="45" r="1.3" />
          <circle cx="43" cy="43" r="1.3" />
        </g>
      </g>
      <path d={cup} fill="none" stroke={INK} strokeWidth="2.6" strokeLinejoin="round" />
      <ellipse cx="31" cy="27" rx="20" ry="4.3" fill="#fffaf2" stroke={INK} strokeWidth="2.4" />
      <ellipse cx="31" cy="27.6" rx="16.5" ry="2.9" fill="#b4621b" />
      <path d="M24.5 27.6c-3-6-10-7.5-13-1.5l-1.6 6.5" fill="none" stroke="#8b6b48" strokeWidth="1.3" strokeLinecap="round" />
      <rect x="5" y="32" width="9.5" height="10" rx="1.2" fill="#f6c945" stroke={INK} strokeWidth="1.6" transform="rotate(8 9.75 37)" />
    </>
  );
}

const ART = { birra: Beer, vino: Wine, coca: Cola, acqua: Water, te: Tea };

/** La bibita disegnata */
export function DrinkArt({ id, size = 40, className = '', style }) {
  const g = `dr${useId().replace(/[^a-zA-Z0-9]/g, '')}`;
  const Art = ART[id];
  if (!Art) return null;
  return (
    <svg viewBox="0 0 64 64" width={size} height={size} className={`shrink-0 ${className}`} style={style} role="img" aria-label={drinkById(id)?.name}>
      <Art g={g} />
    </svg>
  );
}

/* ───────────── il Bar ───────────── */

/** "Cosa ti porto?": si sceglie la bibita, che compare al tuo posto al tavolo */
export function BarSheet({ onClose, onNeedMe }) {
  const { me, players, syncEnabled } = useStore();
  const snap = usePresence(10000);
  const now = serverNow();
  const mine = presenceOf(snap, me, now).drink;
  const [served, setServed] = useState(null);
  const others = players.map((p) => ({ p, d: p.id !== me && presenceOf(snap, p.id, now).drink })).filter((x) => x.d);
  const close = useRef(onClose);
  close.current = onClose;

  // servito: si chiude da solo (il tavolo si ridisegna di continuo, per questo il ref)
  useEffect(() => {
    if (!served) return undefined;
    const tm = setTimeout(() => close.current(), 1500);
    return () => clearTimeout(tm);
  }, [served]);

  const pick = (id) => {
    unlockAudio();
    if (!orderDrink(id)) return;
    if (!id) {
      onClose();
      return;
    }
    play('clink');
    buzz(30);
    setServed(id);
  };

  if (served) {
    const d = drinkById(served);
    return (
      <Modal title="Il Bar" onClose={onClose}>
        <button className="flex w-full flex-col items-center pb-4 pt-2" onClick={onClose}>
          <DrinkArt id={served} size={128} className="animate-pop drop-shadow-[0_10px_10px_rgb(0_0_0/0.5)]" />
          <span className="mt-3 font-display text-3xl uppercase tracking-wide">{d.served}</span>
          <span className="mt-1 text-sm text-stone-400">Salute! Ce l’hai al tuo posto, al tavolo.</span>
        </button>
      </Modal>
    );
  }

  return (
    <Modal title="Il Bar" onClose={onClose}>
      {!syncEnabled || !me ? (
        <div className="pb-2 text-center">
          <div className="flex justify-center gap-1">
            {DRINKS.map((d) => (
              <DrinkArt key={d.id} id={d.id} size={44} />
            ))}
          </div>
          <p className="mt-3 text-sm text-stone-300">{!syncEnabled ? 'Il bar apre quando l’app è collegata al gruppo (⚙️ Impostazioni).' : 'Prima dicci chi sei: il barista vuole sapere a chi portarla.'}</p>
          {syncEnabled && onNeedMe && (
            <button className="btn-accent mt-3" onClick={onNeedMe}>
              Chi sei?
            </button>
          )}
        </div>
      ) : (
        <>
          <p className="text-sm text-stone-300">Cosa ti porto? La bibita sta al tuo posto, al tavolo, e la vedono tutti.</p>
          <div className="mt-3 grid grid-cols-6 gap-2">
            {DRINKS.map((d, i) => {
              const on = mine?.id === d.id;
              return (
                <button
                  key={d.id}
                  onClick={() => pick(d.id)}
                  className={`relative col-span-2 flex flex-col items-center rounded-2xl border px-1 pb-2.5 pt-2 transition active:scale-95 ${i === 3 ? 'col-start-2' : ''} ${
                    on ? 'border-accent-400 bg-accent-500/15 shadow-[0_0_24px_-6px] shadow-accent-500/60' : 'border-white/10 bg-white/[0.05]'
                  }`}
                  aria-pressed={on}
                >
                  <DrinkArt id={d.id} size={58} className="drop-shadow-[0_3px_4px_rgb(0_0_0/0.45)]" />
                  <span className="mt-1 font-display text-lg uppercase leading-none tracking-wide">{d.name}</span>
                  <span className="mt-0.5 text-center text-[10px] leading-tight text-stone-400">{d.note}</span>
                  {on && <span className="absolute right-1.5 top-1.5 rounded-full bg-accent-500 px-1.5 py-px text-[9px] font-extrabold uppercase text-accent-on">Il tuo</span>}
                </button>
              );
            })}
          </div>
          {mine && (
            <button className="btn-ghost mt-3 w-full" onClick={() => pick(null)}>
              Niente, grazie: porta via {drinkById(mine.id).the}
            </button>
          )}
          {others.length > 0 && (
            <div className="mt-4">
              <div className="label">Al bancone</div>
              <ul className="flex flex-wrap gap-2">
                {others.map(({ p, d }) => (
                  <li key={p.id} className="flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.05] py-1 pl-1 pr-2.5 text-xs font-bold">
                    <Avatar p={p} size={24} />
                    {p.name}
                    <DrinkArt id={d.id} size={22} />
                  </li>
                ))}
              </ul>
            </div>
          )}
          <p className="mt-4 text-center text-[11px] text-stone-500">Offre la casa. La bibita resta al tuo posto per 4 ore.</p>
        </>
      )}
    </Modal>
  );
}
