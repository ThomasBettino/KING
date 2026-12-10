import { Megaphone, Volume2 } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { autoBadges, MANUAL_BADGES } from '../lib/stats.js';
import { Avatar, Empty } from './ui.jsx';
import { SOUNDS, play, unlockAudio } from '../lib/sounds.js';

export default function Shame({ onGufa }) {
  const { stats, players, nights, loadDemo } = useStore();

  if (!players.length) {
    return (
      <Empty emoji="🤡" title="Nessuno da sbeffeggiare">
        Aggiungi i giocatori e gioca qualche serata. Oppure <button className="underline" onClick={loadDemo}>carica i dati demo</button>.
      </Empty>
    );
  }

  const badges = autoBadges(stats.rows);
  const medals = stats.rows
    .map((r) => ({ r, items: MANUAL_BADGES.filter((b) => r.awards[b.id]).map((b) => ({ ...b, n: r.awards[b.id] })) }))
    .filter((x) => x.items.length);

  return (
    <div className="space-y-5">
      <section>
        <h2 className="h-title mb-1">🪦 Bacheca della Vergogna</h2>
        <p className="mb-3 text-xs text-stone-400">Badge automatici, aggiornati dopo ogni serata. Niente appello.</p>
        {nights.length === 0 && <p className="card text-sm text-stone-400">Nessuna serata giocata: per ora siete tutti innocenti.</p>}
        <div className="space-y-2">
          {badges.filter((b) => b.winners.length).map((b) => (
            <div key={b.id} className={`card flex items-center gap-3 ${b.tone === 'glory' ? 'border-gold-500/50' : 'border-blood-500/40'}`}>
              <div className="text-4xl">{b.emoji}</div>
              <div className="min-w-0 flex-1">
                <div className={`font-display font-bold ${b.tone === 'glory' ? 'text-gold-400' : 'text-blood-400'}`}>{b.name}</div>
                <div className="text-[11px] italic text-stone-500">{b.blurb}</div>
                {b.winners.map((w) => (
                  <div key={w.player.id} className="mt-1 flex items-center gap-2">
                    <Avatar p={w.player} size={24} />
                    <span className="font-semibold">{w.player.name}</span>
                    <span className="text-xs text-stone-400">{b.stat(w)}</span>
                    <button className="ml-auto text-blood-400" onClick={() => onGufa(w.player)} aria-label="Gufa"><Megaphone size={16} /></button>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="h-title mb-1">🏅 Premi assegnati dall'host</h2>
        {medals.length === 0 ? (
          <p className="card text-sm text-stone-400">Nessun premio ancora. A fine serata puoi assegnare <i>Il Piangina</i>, <i>All-in al buio</i> e altri.</p>
        ) : (
          <div className="space-y-2">
            {medals.map(({ r, items }) => (
              <div key={r.player.id} className="card flex items-center gap-3 !p-3">
                <Avatar p={r.player} />
                <div className="flex-1">
                  <div className="font-bold">{r.player.name}</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {items.map((b) => <span key={b.id} className="chip" title={b.desc}>{b.emoji} {b.name} ×{b.n}</span>)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section>
        <h2 className="h-title mb-2">📣 Gufa qualcuno</h2>
        <div className="flex flex-wrap gap-2">
          {players.map((p) => (
            <button key={p.id} className="btn-red btn-sm" onClick={() => onGufa(p)}>{p.emoji} {p.name}</button>
          ))}
        </div>
      </section>

      <section>
        <h2 className="h-title mb-2 flex items-center gap-2"><Volume2 size={18} /> Soundboard</h2>
        <div className="grid grid-cols-3 gap-2">
          {Object.entries(SOUNDS).filter(([k]) => k !== 'beep').map(([k, s]) => (
            <button key={k} className="card !p-3 text-center active:scale-95" onClick={() => { unlockAudio(); play(k); }}>
              <div className="text-3xl">{s.emoji}</div>
              <div className="mt-1 text-[11px] font-bold text-stone-300">{s.label}</div>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
