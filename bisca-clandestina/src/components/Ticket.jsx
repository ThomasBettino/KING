import { useEffect, useMemo, useRef, useState } from 'react';
import { MapPin, Scissors, ChevronsDown } from 'lucide-react';
import { Avatar } from './ui.jsx';
import { eur, timeShort } from '../lib/util.js';

const SPADE = 'M12 2C8 7 3 10 3 14a4.5 4.5 0 0 0 8 2.7c-.1 2-.8 3.7-2.5 5.3h7c-1.7-1.6-2.4-3.3-2.5-5.3a4.5 4.5 0 0 0 8-2.7c0-4-5-7-9-12z';
export const Spade = ({ size = 16, className = '' }) => (
  <svg viewBox="0 0 24 24" width={size} height={size} className={className} fill="currentColor" aria-hidden="true">
    <path d={SPADE} />
  </svg>
);

/** Codice a barre finto, sempre uguale per lo stesso biglietto */
function Barcode({ seed, className = '' }) {
  const bars = useMemo(() => {
    let s = 7;
    for (const ch of String(seed)) s = (s * 31 + ch.charCodeAt(0)) >>> 0;
    const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
    return Array.from({ length: 26 }, () => [1 + Math.floor(rnd() * 3), 1 + Math.floor(rnd() * 2)]);
  }, [seed]);
  return (
    <div className={`flex items-stretch ${className}`} aria-hidden="true">
      {bars.map(([w, g], i) => (
        <span key={i} className="bg-current" style={{ width: w * 1.5, marginRight: g * 1.5 }} />
      ))}
    </div>
  );
}

/** Timbro "Dentro" sul biglietto strappato */
export function Stamp({ at, small = false, className = '' }) {
  const d = new Date(at);
  return (
    <div className={`pointer-events-none select-none rounded-xl border-[3px] border-white/90 bg-black/10 text-center font-display uppercase leading-none text-white ${small ? '!rounded-lg !border-2 px-1.5 py-1' : 'px-3 py-1.5'} ${className}`}>
      <div className={small ? 'text-[13px] tracking-wider' : 'text-2xl tracking-[0.14em]'}>Dentro</div>
      <div className={`mt-0.5 font-sans font-extrabold tracking-[0.16em] ${small ? 'text-[7px]' : 'text-[10px]'}`}>
        {d.toLocaleDateString('it-IT', { day: '2-digit', month: 'short' })} · {timeShort(at)}
      </div>
    </div>
  );
}

const Label = ({ children }) => <div className="text-[9px] font-extrabold uppercase tracking-[0.2em] text-white/70">{children}</div>;

/**
 * Biglietto d'ingresso personale. Con `onTear` la matrice in fondo si può tirare giù col dito
 * per strapparla; quando `torn` diventa un orario la matrice cade e compare il timbro.
 */
export default function Ticket({ night, host, holder, no, nightNo, torn = null, onTear = null, className = '' }) {
  const d = new Date(night.date);
  const [drag, setDrag] = useState(0);
  const [fall, setFall] = useState(0); // da dove parte la caduta, se strappato col dito
  const [gone, setGone] = useState(!!torn);
  const [fresh, setFresh] = useState(false); // strappato adesso: timbro animato
  const was = useRef(!!torn);
  const start = useRef(null);
  const can = !!onTear && !torn;

  useEffect(() => {
    if (!torn) {
      was.current = false;
      setGone(false);
      setFresh(false);
      return undefined;
    }
    if (was.current) return undefined;
    was.current = true;
    setFresh(true);
    const tm = setTimeout(() => setGone(true), 850);
    return () => clearTimeout(tm);
  }, [torn]);

  const down = (e) => {
    if (!can) return;
    start.current = e.clientY;
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const move = (e) => {
    if (start.current == null) return;
    setDrag(Math.max(0, Math.min(150, e.clientY - start.current)));
  };
  const up = () => {
    if (start.current == null) return;
    start.current = null;
    if (drag > 60) {
      setFall(drag);
      onTear();
    }
    setDrag(0);
  };

  const stubStyle = torn
    ? { '--from': `${fall * 0.6}px`, '--rot': fall * 0.07 }
    : drag
      ? { transform: `translateY(${drag * 0.6}px) rotate(${drag * 0.07}deg)`, transformOrigin: 'left top', transition: 'none' }
      : { transition: 'transform .25s ease-out' };

  return (
    <div className={`ticket relative select-none ${className}`}>
      <div className={`ticket-top relative overflow-hidden px-5 pt-4 text-white ${torn ? 'ticket-torn pb-8' : 'pb-6'}`}>
        <Spade size={170} className="pointer-events-none absolute -bottom-8 -right-8 rotate-12 text-white/[0.07]" />
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 font-display text-base uppercase tracking-[0.12em]">
            <Spade size={15} /> I Ludopatici
          </span>
          <span className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-white/80">Serata n° {nightNo}</span>
        </div>
        <div className="mt-1 text-[10px] font-extrabold uppercase tracking-[0.32em] text-white/70">Biglietto d’ingresso</div>
        <h3 className="mt-3 break-words font-display text-[2rem] uppercase leading-[0.95] tracking-wide drop-shadow-[0_3px_0_rgb(0_0_0/0.18)]">
          {night.title || 'Serata di poker'}
        </h3>

        <div className="mt-3 flex items-end gap-3">
          <div className="font-display text-[4.4rem] leading-[0.8] drop-shadow-[0_4px_0_rgb(0_0_0/0.18)]">{d.getDate()}</div>
          <div className="min-w-0 pb-0.5">
            <div className="font-display text-2xl uppercase leading-none">{d.toLocaleDateString('it-IT', { month: 'long' })}</div>
            <div className="mt-1 text-[11px] font-extrabold uppercase tracking-[0.2em] text-white/80">{d.toLocaleDateString('it-IT', { weekday: 'long' })}</div>
          </div>
          <div className="ml-auto rounded-xl bg-black/30 px-2.5 py-1 font-display text-3xl leading-none tracking-wide">{timeShort(night.date)}</div>
        </div>

        <div className="mt-4 grid grid-cols-[1fr_auto] gap-2">
          <div className="min-w-0 rounded-2xl bg-black/20 px-3 py-2">
            <Label>A casa di</Label>
            <div className="mt-1 flex min-w-0 items-center gap-1.5 font-bold">
              {host ? (
                <>
                  <Avatar p={host} size={20} />
                  <span className="truncate">{host.name}</span>
                </>
              ) : (
                'Da decidere'
              )}
            </div>
          </div>
          <div className="rounded-2xl bg-black/20 px-3 py-2">
            <Label>Buy-in</Label>
            <div className="mt-1 whitespace-nowrap font-bold">
              {eur(night.buyIn)}
              <span className="text-xs font-semibold text-white/70">{night.rebuyAllowed ? ` · rebuy ${eur(night.rebuyCost)}` : ' · no rebuy'}</span>
            </div>
          </div>
        </div>
        {night.address && (
          <div className="mt-2 flex min-w-0 items-center gap-1.5 text-sm text-white/85">
            <MapPin size={14} className="shrink-0" /> <span className="truncate">{night.address}</span>
          </div>
        )}

        {holder && (
          <div className="mt-4 flex items-center gap-2.5 border-t border-white/20 pt-3">
            <Avatar p={holder} size={38} className="ring-2 !ring-white/60" />
            <div className="min-w-0 flex-1">
              <Label>Intestato a</Label>
              <div className="truncate font-display text-xl uppercase leading-tight tracking-wide">{holder.name}</div>
            </div>
            <div className="shrink-0 text-right">
              <Label>N°</Label>
              <div className="font-display text-xl leading-tight tracking-wider">{no}</div>
            </div>
          </div>
        )}

        {torn && <Stamp at={torn} className={`absolute right-5 top-[4.6rem] -rotate-12 ${fresh ? 'animate-stamp' : ''}`} />}
      </div>

      {!gone && (
        <div
          className={`ticket-bottom px-5 pb-4 pt-4 ${torn ? 'stub-fall' : ''} ${can ? 'cursor-grab touch-none active:cursor-grabbing' : ''}`}
          style={stubStyle}
          onPointerDown={down}
          onPointerMove={move}
          onPointerUp={up}
          onPointerCancel={up}
          aria-hidden={!can}
        >
          <div className="flex items-center gap-3">
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5 text-[10px] font-extrabold uppercase tracking-[0.2em] text-alt-300">
                <Scissors size={13} /> Strappa all’ingresso
              </div>
              <div className="mt-1 text-xs leading-snug text-stone-400">{can ? 'Quando arrivi tira giù questa parte' : 'Vale 1 ingresso'}</div>
            </div>
            <div className="shrink-0 text-right text-stone-200">
              <Barcode seed={`${night.id}${no}`} className="h-9" />
              <div className="mt-1 text-[9px] font-extrabold tracking-[0.25em] text-stone-400">N° {no}</div>
            </div>
          </div>
          {can && <ChevronsDown size={18} className="mx-auto -mb-1 mt-1 animate-bounce text-stone-500" />}
        </div>
      )}
    </div>
  );
}

/** Biglietto strappato in piccolo, per la collezione nel profilo */
export function TicketStub({ t, host }) {
  const d = new Date(t.date);
  return (
    <div className="ticket w-[8.6rem] shrink-0">
      <div className="ticket-top ticket-torn relative overflow-hidden px-3 pb-6 pt-3 text-white">
        <Spade size={80} className="pointer-events-none absolute -bottom-4 -right-4 rotate-12 text-white/[0.08]" />
        <div className="flex items-center justify-between text-[8px] font-extrabold uppercase tracking-[0.16em] text-white/75">
          <span>N° {t.no}</span>
          <span>#{t.nightNo}</span>
        </div>
        <div className="mt-2 font-display text-[2.7rem] leading-[0.82]">{d.getDate()}</div>
        <div className="font-display text-sm uppercase leading-tight">{d.toLocaleDateString('it-IT', { month: 'short', year: 'numeric' })}</div>
        <div className="mt-2 truncate text-xs font-extrabold">{t.title || 'Serata di poker'}</div>
        <div className="truncate text-[10px] text-white/75">{host ? `da ${host.name}` : ' '}</div>
        <Stamp at={t.at} small className="absolute right-2 top-7 -rotate-12" />
      </div>
    </div>
  );
}
