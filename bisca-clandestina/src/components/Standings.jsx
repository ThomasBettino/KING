import { useState } from 'react';
import { ChevronDown, Megaphone, Plus, Pencil, Crown } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { sortRows } from '../lib/stats.js';
import { Avatar, Empty, Money } from './ui.jsx';
import { dateShort, eur } from '../lib/util.js';
import { ticketsOf } from '../lib/tickets.js';

export default function Standings({ onGufa, onResults, onEditNight }) {
  const { stats, nights, players, loadDemo, playerById, raw } = useStore();
  const [by, setBy] = useState('net');
  const [open, setOpen] = useState(null);

  if (!players.length) {
    return (
      <Empty emoji="🏆" title="Classifica vuota">
        Aggiungi i giocatori da ⚙️ Impostazioni, oppure prova subito con dei dati finti.
        <div className="mt-3"><button className="btn-accent" onClick={loadDemo}>Carica dati demo</button></div>
      </Empty>
    );
  }

  const rows = sortRows(stats.rows, by);
  const played = nights.length;
  const moved = nights.reduce((a, n) => a + n.entries.reduce((s, e) => s + n.buyIn + (e.rebuys || 0) * n.rebuyCost, 0), 0);
  const rebuyKing = [...stats.rows].sort((a, b) => b.rebuySpend - a.rebuySpend)[0];

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-3 gap-2.5">
        <Tile label="Serate" value={played} />
        <Tile label="In gioco" value={eur(moved)} />
        <Tile label="Re del Rebuy" value={rebuyKing && rebuyKing.rebuySpend > 0 ? <><Avatar p={rebuyKing.player} size={22} className="-mt-1 mr-1" />{eur(rebuyKing.rebuySpend)}</> : '—'} />
      </div>

      <div className="flex items-center justify-between">
        <h2 className="h-title !mb-0">Classifica</h2>
        <div className="inline-flex rounded-full border border-white/10 bg-ink-900/70 p-1 text-xs font-extrabold backdrop-blur">
          {[['net', 'Saldo €'], ['points', 'Punti']].map(([k, l]) => (
            <button key={k} onClick={() => setBy(k)} className={`rounded-full px-4 py-1.5 transition ${by === k ? 'bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow shadow-accent-500/40' : 'text-stone-300'}`}>{l}</button>
          ))}
        </div>
      </div>

      <ol className="space-y-2.5">
        {rows.map((r, i) => {
          const first = i === 0 && r.played > 0;
          return (
            <li key={r.player.id} className={`card !p-0 overflow-hidden ${first ? '!border-accent-400/70 shadow-[0_0_30px_-6px] shadow-accent-500/50' : ''}`}>
              <div className="flex items-center gap-2.5 p-3 pl-4">
                <div className={`w-8 text-center font-display text-4xl leading-none ${i < 3 ? 'text-gradient' : 'text-stone-500'}`}>{i + 1}</div>
                <button className="flex min-w-0 flex-1 items-center gap-2.5 text-left" onClick={() => setOpen(open === r.player.id ? null : r.player.id)}>
                  <Avatar p={r.player} size={42} />
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5 truncate font-extrabold">
                      {r.player.name} {first && <Crown size={15} className="shrink-0 text-accent-400" />}
                    </div>
                    <div className="truncate text-xs text-stone-400">{r.points}pt · {r.played} serate</div>
                  </div>
                </button>
                <Money v={r.net} big />
                <button className="btn-hot !p-2.5" onClick={() => onGufa(r.player)} aria-label={`Gufa ${r.player.name}`} title="Gufa / manda a quel paese">
                  <Megaphone size={16} />
                </button>
                <button onClick={() => setOpen(open === r.player.id ? null : r.player.id)} aria-label="Dettagli" className="text-stone-500">
                  <ChevronDown size={18} className={`transition ${open === r.player.id ? 'rotate-180' : ''}`} />
                </button>
              </div>
              {open === r.player.id && (
                <div className="grid grid-cols-3 gap-3 border-t border-white/[0.08] bg-black/25 p-4 text-center text-xs">
                  <Stat l="Serate" v={r.played} />
                  <Stat l="Vittorie" v={r.wins} />
                  <Stat l="Podii" v={r.podiums} />
                  <Stat l="Ultimi posti" v={r.lasts} />
                  <Stat l="Rebuy" v={`${r.rebuys} (${eur(r.rebuySpend)})`} />
                  <Stat l="Pacchi" v={r.pacchi} />
                  <div className="col-span-3 text-stone-400">
                    Ultime posizioni: {r.form.length ? r.form.map((p) => `${p}°`).join(' · ') : '—'}
                  </div>
                  <div className="col-span-3 -mt-1 text-stone-400">🎟️ Biglietti strappati: <b className="text-stone-200">{ticketsOf(raw, r.player.id).length}</b></div>
                </div>
              )}
            </li>
          );
        })}
      </ol>
      <p className="text-center text-[11px] text-stone-500">Punti: N − posizione + 1, +2 al vincitore. Saldo = incassi − buy-in − rebuy.</p>

      <button className="btn-accent w-full !py-4" onClick={onResults}><Plus size={16} /> Inserisci risultati serata</button>

      {nights.length > 0 && (
        <section>
          <h2 className="h-title">Storico serate</h2>
          <ul className="space-y-2">
            {[...nights].reverse().map((n) => {
              const w = [...n.entries].sort((a, b) => a.position - b.position)[0];
              const wp = playerById(w?.playerId);
              return (
                <li key={n.id} className="card flex items-center gap-3 !p-3 !pl-4">
                  <div className="flex-1">
                    <div className="break-words font-display text-lg uppercase tracking-wide">{n.title || dateShort(n.date)}</div>
                    <div className="text-xs text-stone-400">{n.title ? `${dateShort(n.date)} · ` : ''}{n.entries.length} giocatori · buy-in {eur(n.buyIn)} · 🏆 {wp ? wp.name : '—'}</div>
                  </div>
                  <button className="btn-ghost btn-sm !px-3" onClick={() => onEditNight(n)} aria-label="Modifica serata"><Pencil size={14} /></button>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </div>
  );
}

const Tile = ({ label, value }) => (
  <div className="card !rounded-3xl !px-2 !py-3 text-center">
    <div className="truncate font-display text-2xl leading-none text-gradient">{value}</div>
    <div className="mt-1.5 text-[10px] font-extrabold uppercase tracking-[0.16em] text-stone-400">{label}</div>
  </div>
);
const Stat = ({ l, v }) => (
  <div>
    <div className="font-display text-xl text-stone-100">{v}</div>
    <div className="text-stone-500">{l}</div>
  </div>
);
