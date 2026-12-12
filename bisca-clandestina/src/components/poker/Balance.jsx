import { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { ledger } from '../../lib/poker/ledger.js';
import { eur, dateShort } from '../../lib/util.js';

const KIND = {
  entry: ['🎟️', 'Ingresso'],
  rebuy: ['🔁', 'Rebuy'],
  refund: ['↩️', 'Rimborso'],
  prize: ['🏆', 'Premio'],
};

const tone = (v) => (v > 0 ? 'text-ok-400' : v < 0 ? 'text-hot-400' : 'text-stone-300');

/** Partite, vittorie e saldo del poker online, con i movimenti (saldo prima → dopo) */
export default function PokerBalance({ tables, pid, limit = 6, title = true }) {
  const [all, setAll] = useState(false);
  const l = ledger(tables, pid);
  const moves = all ? l.moves : l.moves.slice(0, limit);
  return (
    <div>
      <div className="grid grid-cols-3 gap-2 text-center">
        <Tile label="Partite" value={l.games} />
        <Tile label="Vittorie" value={l.wins} />
        <Tile label="Saldo" value={<span className={tone(l.balance)}>{eur(l.balance, { sign: true })}</span>} />
      </div>
      {l.moves.length > 0 ? (
        <>
          {title && <div className="label mt-4">Movimenti</div>}
          <ul className={`${title ? '' : 'mt-3'} space-y-1.5`}>
            {moves.map((m) => {
              const [icon, label] = KIND[m.kind] || ['•', m.kind];
              return (
                <li key={`${m.tid}:${m.seq}:${m.kind}`} className="flex items-center gap-2.5 rounded-2xl border border-white/[0.07] bg-white/[0.04] px-3 py-2">
                  <span className="text-lg" aria-hidden="true">{icon}</span>
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm font-bold">
                      {label}
                      {m.kind === 'prize' && m.place ? ` ${m.place}° posto` : ''} <span className="font-normal text-stone-400">· {m.title}</span>
                    </div>
                    <div className="text-[11px] text-stone-500">
                      {dateShort(m.at)} · saldo {eur(m.before, { sign: true })} → <b className={tone(m.after)}>{eur(m.after, { sign: true })}</b>
                    </div>
                  </div>
                  <span className={`shrink-0 font-display text-lg tabular-nums ${tone(m.amount)}`}>{eur(m.amount, { sign: true })}</span>
                </li>
              );
            })}
          </ul>
          {l.moves.length > limit && (
            <button className="btn-ghost btn-sm mx-auto mt-2 flex" onClick={() => setAll(!all)}>
              <ChevronDown size={14} className={all ? 'rotate-180' : ''} /> {all ? 'Meno' : `Tutti i movimenti (${l.moves.length})`}
            </button>
          )}
        </>
      ) : (
        <p className="mt-3 rounded-2xl border border-dashed border-white/15 p-3 text-sm leading-snug text-stone-400">
          Ancora nessuna partita online. Siediti a un tavolo: qui vedrai ingressi, vincite e il saldo aggiornato.
        </p>
      )}
    </div>
  );
}

const Tile = ({ label, value }) => (
  <div className="rounded-2xl bg-black/25 px-1 py-2.5">
    <div className="font-display text-2xl leading-none">{value}</div>
    <div className="mt-1 text-[10px] font-extrabold uppercase tracking-wider text-stone-500">{label}</div>
  </div>
);
