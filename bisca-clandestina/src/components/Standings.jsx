import { useState } from 'react';
import { ChevronDown, Megaphone, Plus, Pencil, Crown } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { sortRows } from '../lib/stats.js';
import { Avatar, Empty, Money } from './ui.jsx';
import { dateShort, eur } from '../lib/util.js';

const MEDAL = ['🥇', '🥈', '🥉'];

export default function Standings({ onGufa, onResults, onEditNight }) {
  const { stats, nights, players, loadDemo, playerById } = useStore();
  const [by, setBy] = useState('net');
  const [open, setOpen] = useState(null);

  if (!players.length) {
    return (
      <Empty emoji="🏆" title="Classifica vuota">
        Aggiungi i giocatori da ⚙️ Impostazioni, oppure prova subito con dei dati finti.
        <div className="mt-3"><button className="btn-gold" onClick={loadDemo}>Carica dati demo</button></div>
      </Empty>
    );
  }

  const rows = sortRows(stats.rows, by);
  const played = nights.length;
  const moved = nights.reduce((a, n) => a + n.entries.reduce((s, e) => s + n.buyIn + (e.rebuys || 0) * n.rebuyCost, 0), 0);
  const rebuyKing = [...stats.rows].sort((a, b) => b.rebuySpend - a.rebuySpend)[0];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-2 text-center">
        <Tile label="Serate" value={played} />
        <Tile label="Soldi in gioco" value={eur(moved)} />
        <Tile label="Re del Rebuy" value={rebuyKing && rebuyKing.rebuySpend > 0 ? `${rebuyKing.player.emoji} ${eur(rebuyKing.rebuySpend)}` : '—'} />
      </div>

      <div className="flex items-center justify-between">
        <h2 className="h-title">Classifica</h2>
        <div className="inline-flex rounded-xl border border-white/15 bg-ink-800 p-0.5 text-xs font-bold">
          {[['net', 'Saldo €'], ['points', 'Punti']].map(([k, l]) => (
            <button key={k} onClick={() => setBy(k)} className={`rounded-[10px] px-3 py-1.5 ${by === k ? 'bg-gold-500 text-ink-950' : 'text-stone-300'}`}>{l}</button>
          ))}
        </div>
      </div>

      <ol className="space-y-2">
        {rows.map((r, i) => (
          <li key={r.player.id} className={`card !p-0 overflow-hidden ${i === 0 && r.played ? 'border-gold-500/60' : ''}`}>
            <div className="flex items-center gap-2 p-3">
              <div className="w-7 text-center font-display text-lg font-black text-gold-400">{MEDAL[i] || i + 1}</div>
              <button className="flex min-w-0 flex-1 items-center gap-2 text-left" onClick={() => setOpen(open === r.player.id ? null : r.player.id)}>
                <Avatar p={r.player} />
                <div className="min-w-0">
                  <div className="flex items-center gap-1 truncate font-bold">
                    {r.player.name} {i === 0 && r.played > 0 && <Crown size={14} className="text-gold-400" />}
                  </div>
                  <div className="text-xs text-stone-400">{r.points}pt · {r.played} serate · {r.wins}🏆</div>
                </div>
              </button>
              <div className="text-right">
                <Money v={r.net} big />
              </div>
              <button className="btn-red btn-sm !px-2" onClick={() => onGufa(r.player)} aria-label={`Gufa ${r.player.name}`} title="Gufa / manda a quel paese">
                <Megaphone size={16} />
              </button>
              <button onClick={() => setOpen(open === r.player.id ? null : r.player.id)} aria-label="Dettagli" className="text-stone-500">
                <ChevronDown size={18} className={`transition ${open === r.player.id ? 'rotate-180' : ''}`} />
              </button>
            </div>
            {open === r.player.id && (
              <div className="grid grid-cols-3 gap-2 border-t border-white/10 bg-black/30 p-3 text-center text-xs">
                <Stat l="Serate" v={r.played} />
                <Stat l="Vittorie" v={r.wins} />
                <Stat l="Podii" v={r.podiums} />
                <Stat l="Ultimi posti" v={r.lasts} />
                <Stat l="Rebuy" v={`${r.rebuys} (${eur(r.rebuySpend)})`} />
                <Stat l="Pacchi" v={r.pacchi} />
                <div className="col-span-3 text-stone-400">
                  Ultime posizioni: {r.form.length ? r.form.map((p) => `${p}°`).join(' · ') : '—'}
                </div>
              </div>
            )}
          </li>
        ))}
      </ol>
      <p className="text-center text-[11px] text-stone-500">Punti: N − posizione + 1, +2 al vincitore. Saldo = incassi − buy-in − rebuy.</p>

      <button className="btn-gold w-full" onClick={onResults}><Plus size={16} /> Inserisci risultati serata</button>

      {nights.length > 0 && (
        <section>
          <h2 className="h-title mb-2">Storico serate</h2>
          <ul className="space-y-2">
            {[...nights].reverse().map((n) => {
              const w = [...n.entries].sort((a, b) => a.position - b.position)[0];
              const wp = playerById(w?.playerId);
              return (
                <li key={n.id} className="card flex items-center gap-3 !p-3">
                  <div className="flex-1">
                    <div className="font-bold">{dateShort(n.date)}</div>
                    <div className="text-xs text-stone-400">{n.entries.length} giocatori · buy-in {eur(n.buyIn)} · 🏆 {wp ? wp.name : '—'}</div>
                  </div>
                  <button className="btn-ghost btn-sm" onClick={() => onEditNight(n)}><Pencil size={14} /></button>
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
  <div className="card !p-2">
    <div className="font-display text-lg font-bold text-gold-300">{value}</div>
    <div className="text-[10px] uppercase tracking-widest text-stone-400">{label}</div>
  </div>
);
const Stat = ({ l, v }) => (
  <div>
    <div className="font-bold text-stone-100">{v}</div>
    <div className="text-stone-500">{l}</div>
  </div>
);
