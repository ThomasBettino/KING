import { useState } from 'react';
import { CalendarDays, MapPin, Home, Euro, RefreshCw, Users, Pencil, Trophy, Plus, X, Share2, Navigation } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { Avatar, Empty } from './ui.jsx';
import NightForm from './NightForm.jsx';
import { countdown, dateLong, timeShort, mapsUrl, waUrl, eur } from '../lib/util.js';
import { play, buzz, unlockAudio } from '../lib/sounds.js';

const SUGGEST = ['🍺 Birre', '🎰 Fiche', '🥔 Patatine', '🍕 Pizza', '🃏 Carte', '🧊 Ghiaccio', '🥤 Bibite'];

export default function NextNight({ onResults, onNeedMe }) {
  const { next, players, me, setRsvp, playerById, addBring, claimBring, removeBring, invite } = useStore();
  const [edit, setEdit] = useState(false);
  const [newItem, setNewItem] = useState('');

  if (!next) {
    return (
      <>
        <Empty emoji="🌙" title="Nessuna serata in programma">
          Qualcuno deve pur organizzare. Tocca a te?
          <div className="mt-4">
            <button className="btn-gold" onClick={() => setEdit(true)}><Plus size={16} /> Organizza la prossima serata</button>
          </div>
        </Empty>
        {edit && <NightForm onClose={() => setEdit(false)} />}
      </>
    );
  }

  const host = playerById(next.hostId);
  const rsvp = next.rsvp || {};
  const going = players.filter((p) => rsvp[p.id]?.v === 'in');
  const flaked = players.filter((p) => rsvp[p.id]?.v === 'out');
  const silent = players.filter((p) => !rsvp[p.id]);
  const myV = me ? rsvp[me]?.v : null;
  const full = going.length >= next.maxSeats;
  const cd = countdown(next.date);
  const query = next.address || (host ? `${host.name}` : '');

  const answer = (v) => {
    if (!me) return onNeedMe();
    unlockAudio();
    setRsvp(me, myV === v ? null : v);
    if (v === 'in' && myV !== 'in') { play('cash'); buzz(80); }
    if (v === 'out' && myV !== 'out') { play('trombone'); buzz([60, 40, 60]); }
  };

  const shareText = () =>
    `♠️ BISCA CLANDESTINA ♠️\n📅 ${dateLong(next.date)} ore ${timeShort(next.date)}\n🏠 ${host ? host.name : 'da definire'}${next.address ? ` (${next.address})` : ''}\n💶 Buy-in ${eur(next.buyIn)}${next.rebuyAllowed ? ` · rebuy ${eur(next.rebuyCost)}` : ' · niente rebuy'}\n🪑 ${going.length}/${next.maxSeats} confermati\n\nConferma qui (Ci sono / Pacco): ${invite || location.origin + location.pathname}`;

  const submitItem = (label) => {
    const l = (label ?? newItem).trim();
    if (!l) return;
    addBring(l);
    setNewItem('');
  };

  return (
    <div className="space-y-4">
      {/* Card principale */}
      <section className="card-felt">
        <div className="flex items-start justify-between gap-2">
          <div>
            <div className="text-[11px] font-bold uppercase tracking-[0.25em] text-gold-400/90">Prossima serata</div>
            <div className="mt-1 flex items-center gap-2 font-display text-2xl font-bold capitalize leading-tight text-white">
              <CalendarDays className="shrink-0 text-gold-400" size={22} />
              {dateLong(next.date)}
            </div>
            <div className="mt-0.5 font-display text-4xl font-black text-gold-400">{timeShort(next.date)}</div>
          </div>
          <div className="text-right">
            <span className={`chip ${cd.tone === 'live' ? 'border-blood-400 bg-blood-500/30 text-white' : 'border-gold-500/50 text-gold-300'}`}>{cd.label}</span>
            <button className="mt-2 flex items-center gap-1 text-xs text-stone-300 underline-offset-2 hover:underline" onClick={() => setEdit(true)}>
              <Pencil size={12} /> modifica
            </button>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-2 text-sm">
          <Info icon={<Home size={16} />} label="A casa di" value={host ? `${host.emoji} ${host.name}` : '—'} />
          <Info icon={<Euro size={16} />} label="Buy-in" value={eur(next.buyIn)} />
          <Info icon={<RefreshCw size={16} />} label="Rebuy" value={next.rebuyAllowed ? `Sì · ${eur(next.rebuyCost)}` : 'No'} />
          <Info icon={<Users size={16} />} label="Posti" value={`${going.length}/${next.maxSeats}${full ? ' · PIENO' : ''}`} />
        </div>

        <div className="mt-2 h-2 overflow-hidden rounded-full bg-black/40">
          <div className={`h-full rounded-full ${full ? 'bg-blood-500' : 'bg-gold-500'}`} style={{ width: `${Math.min(100, (going.length / next.maxSeats) * 100)}%` }} />
        </div>

        <div className="mt-4 flex gap-2">
          <a
            className={`btn-ghost flex-1 ${query ? '' : 'pointer-events-none opacity-40'}`}
            href={query ? mapsUrl(query) : undefined}
            target="_blank"
            rel="noreferrer"
          >
            <Navigation size={16} /> {next.address ? next.address.split(',')[0] : 'Apri Maps'}
          </a>
          <a className="btn-ghost" href={waUrl(shareText())} target="_blank" rel="noreferrer" aria-label="Condividi su WhatsApp">
            <Share2 size={16} /> Invita
          </a>
        </div>
      </section>

      {/* Ci sono / Pacco */}
      <section className="card">
        <h3 className="h-title mb-3">Ci sei o fai pacco?</h3>
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => answer('in')}
            disabled={full && myV !== 'in'}
            className={`btn !py-4 !text-base ${myV === 'in' ? 'bg-emerald-500 text-black ring-4 ring-emerald-300/40' : 'btn-green'}`}
          >
            🔥 Ci sono
          </button>
          <button
            onClick={() => answer('out')}
            className={`btn !py-4 !text-base ${myV === 'out' ? 'bg-blood-500 text-white ring-4 ring-blood-400/40' : 'btn-red'}`}
          >
            📦 Pacco
          </button>
        </div>
        {!me && <p className="mt-2 text-center text-xs text-stone-400">Prima dì chi sei: tocca un pulsante.</p>}
        {full && myV !== 'in' && <p className="mt-2 text-center text-xs text-blood-400">Posti finiti! Chiedi all'host di allargare il tavolo.</p>}

        <ChipList title={`Confermati (${going.length})`} list={going} tone="ok" me={me} />
        <ChipList title={`Paccari (${flaked.length})`} list={flaked} tone="ko" me={me} />
        <ChipList title={`Zitti zitti (${silent.length})`} list={silent} tone="mute" me={me} />
      </section>

      {/* Chi porta cosa */}
      <section className="card">
        <h3 className="h-title mb-3">Chi porta cosa?</h3>
        <ul className="space-y-2">
          {next.bring.map((b) => {
            const by = playerById(b.by);
            const mine = b.by && b.by === me;
            return (
              <li key={b.id} className="flex items-center gap-2 rounded-xl border border-white/10 bg-ink-900 p-2 pl-3">
                <span className="flex-1 text-sm font-semibold">{b.label}</span>
                {by ? (
                  <button className={`chip ${mine ? 'border-gold-500 text-gold-300' : ''}`} onClick={() => (mine ? claimBring(b.id, null) : null)} title={mine ? 'Tocca per rinunciare' : ''}>
                    {by.emoji} {by.name}{mine && <X size={12} />}
                  </button>
                ) : (
                  <button className="btn-gold btn-sm" onClick={() => (me ? claimBring(b.id, me) : onNeedMe())}>Lo porto io</button>
                )}
                <button className="p-1 text-stone-500 hover:text-blood-400" onClick={() => removeBring(b.id)} aria-label="Rimuovi">
                  <X size={16} />
                </button>
              </li>
            );
          })}
          {next.bring.length === 0 && <li className="text-sm text-stone-500">Niente da portare? Strano.</li>}
        </ul>
        <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); submitItem(); }}>
          <input className="input" placeholder="Aggiungi (es. 🍫 Cioccolata)" value={newItem} onChange={(e) => setNewItem(e.target.value)} />
          <button className="btn-ghost" aria-label="Aggiungi"><Plus size={18} /></button>
        </form>
        <div className="no-scrollbar mt-2 flex gap-2 overflow-x-auto pb-1">
          {SUGGEST.filter((s) => !next.bring.some((b) => b.label === s)).map((s) => (
            <button key={s} className="chip shrink-0 hover:border-gold-500" onClick={() => submitItem(s)}>+ {s}</button>
          ))}
        </div>
      </section>

      <button className="btn-gold w-full !py-3.5" onClick={onResults}>
        <Trophy size={18} /> Serata finita? Inserisci i risultati
      </button>

      {edit && <NightForm onClose={() => setEdit(false)} />}
    </div>
  );
}

const Info = ({ icon, label, value }) => (
  <div className="rounded-xl bg-black/30 px-3 py-2">
    <div className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-widest text-gold-400/80">{icon}{label}</div>
    <div className="mt-0.5 truncate font-semibold text-white">{value}</div>
  </div>
);

function ChipList({ title, list, tone, me }) {
  if (!list.length) return null;
  const cls = tone === 'ok' ? 'border-emerald-500/40 bg-emerald-500/10' : tone === 'ko' ? 'border-blood-500/40 bg-blood-500/10 line-through decoration-blood-400/70' : 'opacity-60';
  return (
    <div className="mt-4">
      <div className="mb-1.5 text-[11px] font-bold uppercase tracking-widest text-stone-400">{title}</div>
      <div className="flex flex-wrap gap-1.5">
        {list.map((p) => (
          <span key={p.id} className={`chip ${cls} ${p.id === me ? 'ring-1 ring-gold-500' : ''}`}>
            <Avatar p={p} size={18} /> {p.name}
          </span>
        ))}
      </div>
    </div>
  );
}
