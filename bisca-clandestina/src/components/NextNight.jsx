import { useState } from 'react';
import { Home, Euro, RefreshCw, Users, Pencil, Trophy, Plus, X, Navigation, BookOpen, Link2, Smartphone, Ticket as TicketIcon, ChevronRight, Scissors, Send } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { Avatar, Empty } from './ui.jsx';
import NightForm from './NightForm.jsx';
import TicketSheet from './TicketSheet.jsx';
import MyTicket from './MyTicket.jsx';
import { countdown, timeShort, mapsUrl, eur } from '../lib/util.js';
import { arrivals, ticketNo } from '../lib/tickets.js';
import { play, buzz, unlockAudio } from '../lib/sounds.js';
import { parseInvite } from '../lib/remote.js';

const SUGGEST = ['🍺 Birre', '🎰 Fiche', '🥔 Patatine', '🍕 Pizza', '🃏 Carte', '🧊 Ghiaccio', '🥤 Bibite'];

export default function NextNight({ onResults, onNeedMe, onHelp, onInstall }) {
  const { next, players, me, setRsvp, playerById, addBring, claimBring, removeBring, syncEnabled, setCfg, sync, tearTicket, untearTicket } = useStore();
  const [edit, setEdit] = useState(false);
  const [send, setSend] = useState(null); // null | { fresh }: foglio per mandare i biglietti
  const [mine, setMine] = useState(false); // il mio biglietto (da strappare)
  const [newItem, setNewItem] = useState('');
  const [joinText, setJoinText] = useState('');
  const [joinErr, setJoinErr] = useState('');

  // App vuota e non collegata (es. appena aggiunta alla Home dell'iPhone): prima si collega al gruppo
  const needJoin = !syncEnabled && players.length === 0;
  const connecting = syncEnabled && players.length === 0 && sync.status !== 'ok' && sync.status !== 'error';
  const join = (e) => {
    e.preventDefault();
    const c = parseInvite(joinText.trim());
    if (!c) return setJoinErr('Link non valido: copia tutto il link ricevuto su WhatsApp.');
    setCfg({ url: c.url, key: c.key, room: c.room });
    setJoinText('');
    setJoinErr('');
  };
  const joinCard = needJoin ? (
    <form onSubmit={join} className="card !border-alt-400/50 shadow-[0_0_28px_-8px] shadow-alt-500/50">
      <div className="flex items-center gap-2 font-display text-lg uppercase tracking-wide"><Link2 size={18} className="text-alt-300" /> Collega l’app al gruppo</div>
      <p className="mt-1 text-sm text-stone-300">Incolla il link d’invito che ti hanno mandato su WhatsApp: vedrai serate, classifica e foto del gruppo.</p>
      <div className="mt-3 flex gap-2">
        <input className="input" placeholder="Incolla qui il link" value={joinText} onChange={(e) => { setJoinText(e.target.value); setJoinErr(''); }} aria-label="Link d’invito" />
        <button className="btn-accent">Collega</button>
      </div>
      {joinErr && <p className="mt-2 text-xs font-bold text-hot-400">{joinErr}</p>}
    </form>
  ) : connecting ? (
    <p className="card text-center text-sm font-bold text-alt-300">⏳ Mi collego al gruppo…</p>
  ) : null;

  const whoBanner = !me && !joinCard && (
    <button onClick={onNeedMe} className="card flex w-full items-center gap-3 !border-accent-400/60 text-left shadow-[0_0_28px_-8px] shadow-accent-500/60">
      <span className="text-3xl">👋</span>
      <span className="min-w-0 flex-1">
        <span className="block font-display text-lg uppercase tracking-wide">Chi sei?</span>
        <span className="block text-sm text-stone-300">Tocca qui: scegli il tuo nome o registrati con nome e foto.</span>
      </span>
      <span className="btn-accent btn-sm shrink-0">Registrati</span>
    </button>
  );
  // sempre in fondo alla Serata: guida dell'app e come metterla sulla Home
  const helpLink = (
    <div className="grid grid-cols-2 gap-2.5">
      <button className="card flex flex-col items-start gap-2.5 !p-4 text-left transition active:scale-95" onClick={onHelp}>
        <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-brand-700 text-white shadow-lg"><BookOpen size={19} /></span>
        <span>
          <b className="block text-sm leading-tight">Come funziona l’app</b>
          <span className="mt-0.5 block text-xs text-stone-400">La guida passo passo</span>
        </span>
      </button>
      <button className="card flex flex-col items-start gap-2.5 !border-alt-400/40 !p-4 text-left transition active:scale-95" onClick={onInstall}>
        <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-alt-400 to-brand-600 text-white shadow-lg"><Smartphone size={19} /></span>
        <span>
          <b className="block text-sm leading-tight">Mettila sulla Home</b>
          <span className="mt-0.5 block text-xs text-stone-400">Passo passo per iPhone e Android</span>
        </span>
      </button>
    </div>
  );

  if (!next) {
    return (
      <div className="space-y-5">
        {joinCard}
        {whoBanner}
        <Empty emoji="🌙" title="Nessuna serata in programma">
          Qualcuno deve pur organizzare. Tocca a te?
          <div className="mt-4">
            <button className="btn-accent" onClick={() => setEdit(true)}><Plus size={16} /> Organizza la prossima serata</button>
          </div>
        </Empty>
        {helpLink}
        {edit && <NightForm onClose={() => setEdit(false)} onCreated={() => setSend({ fresh: true })} />}
      </div>
    );
  }

  const d = new Date(next.date);
  const host = playerById(next.hostId);
  const rsvp = next.rsvp || {};
  const going = players.filter((p) => rsvp[p.id]?.v === 'in');
  const flaked = players.filter((p) => rsvp[p.id]?.v === 'out');
  const silent = players.filter((p) => !rsvp[p.id]);
  const myV = me ? rsvp[me]?.v : null;
  const full = going.length >= next.maxSeats;
  const cd = countdown(next.date);
  const query = next.address || (host ? `${host.name}` : '');

  // biglietti: chi è entrato (strappato) e chi aspettiamo tra i confermati
  const sent = !!next.ticketAt;
  const entered = arrivals(next)
    .map((a) => ({ ...a, p: playerById(a.id) }))
    .filter((a) => a.p && !a.p.del);
  const inside = new Set(entered.map((a) => a.id));
  const waiting = going.filter((p) => !inside.has(p.id));
  const myTorn = me ? rsvp[me]?.torn || null : null;
  const letIn = (p) => {
    if (!confirm(`Segno l’arrivo di ${p.name}? Il suo biglietto verrà strappato.`)) return;
    unlockAudio();
    play('rip');
    buzz(40);
    tearTicket(p.id, me);
  };
  const letOut = (p) => {
    if (confirm(`Rimettere a posto il biglietto di ${p.name}? Tornerà tra quelli da strappare.`)) untearTicket(p.id);
  };

  const answer = (v) => {
    if (!me) return onNeedMe();
    unlockAudio();
    setRsvp(me, myV === v ? null : v);
    if (v === 'in' && myV !== 'in') { play('cash'); buzz(80); }
    if (v === 'out' && myV !== 'out') { play('trombone'); buzz([60, 40, 60]); }
  };


  const submitItem = (label) => {
    const l = (label ?? newItem).trim();
    if (!l) return;
    addBring(l);
    setNewItem('');
  };

  return (
    <div className="space-y-5">
      {joinCard}
      {whoBanner}
      {/* Biglietto della serata */}
      <section className="ticket">
        <div className="ticket-top px-5 pb-8 pt-5 text-white">
          <div className="flex items-center justify-between gap-2">
            <span className="font-display text-sm uppercase tracking-[0.32em] text-white/80">Prossima serata</span>
            <span className={`chip !border-white/25 ${cd.tone === 'live' ? '!bg-hot-500 text-white' : '!bg-black/25 text-white'}`}>{cd.label}</span>
          </div>
          {next.title && (
            <h2 className="mt-3 break-words font-display text-[2.2rem] uppercase leading-[0.95] tracking-wide drop-shadow-[0_3px_0_rgb(0_0_0/0.18)]">{next.title}</h2>
          )}
          <div className="mt-4 flex items-end gap-4">
            <div className="font-display text-[7rem] leading-[0.78] drop-shadow-[0_6px_0_rgb(0_0_0/0.18)]">{d.getDate()}</div>
            <div className="min-w-0 pb-0.5">
              <div className="font-display text-[2rem] uppercase leading-none">{d.toLocaleDateString('it-IT', { month: 'long' })}</div>
              <div className="mt-1 text-sm font-extrabold uppercase tracking-[0.2em] text-white/80">{d.toLocaleDateString('it-IT', { weekday: 'long' })}</div>
              <div className="mt-2 inline-block rounded-xl bg-black/30 px-3 py-1 font-display text-4xl leading-none tracking-wide">{timeShort(next.date)}</div>
            </div>
          </div>
        </div>

        <div className="ticket-bottom px-5 pb-5 pt-6">
          <div className="grid grid-cols-2 gap-2.5">
            <Info icon={<Home size={14} />} label="A casa di" value={host ? <><Avatar p={host} size={20} className="-mt-0.5 mr-1.5" />{host.name}</> : '—'} />
            <Info icon={<Euro size={14} />} label="Buy-in" value={eur(next.buyIn)} />
            <Info icon={<RefreshCw size={14} />} label="Rebuy" value={next.rebuyAllowed ? `Sì · ${eur(next.rebuyCost)}` : 'No'} />
            <Info icon={<Users size={14} />} label="Posti" value={`${going.length}/${next.maxSeats}${full ? ' · PIENO' : ''}`} />
          </div>

          <div className="mt-3 h-2 overflow-hidden rounded-full bg-black/40">
            <div className={`h-full rounded-full ${full ? 'bg-hot-500' : 'bg-gradient-to-r from-accent-400 to-alt-400'}`} style={{ width: `${Math.min(100, (going.length / next.maxSeats) * 100)}%` }} />
          </div>

          <div className="mt-4 flex gap-2">
            <a
              className={`btn-accent flex-1 ${query ? '' : 'pointer-events-none opacity-40'}`}
              href={query ? mapsUrl(query) : undefined}
              target="_blank"
              rel="noreferrer"
            >
              <Navigation size={16} /> <span className="truncate">{next.address ? next.address.split(',')[0] : 'Apri Maps'}</span>
            </a>
            <button className="btn-ghost" onClick={() => setSend({})} aria-label="Biglietto d’ingresso da mandare su WhatsApp">
              <TicketIcon size={16} /> Biglietto
            </button>
            <button className="btn-ghost !px-3.5" onClick={() => setEdit(true)} aria-label="Modifica serata"><Pencil size={16} /></button>
          </div>
        </div>
      </section>

      {/* Biglietti d'ingresso */}
      <section className="card">
        <div className="mb-3 flex items-center justify-between gap-2">
          <h3 className="h-title !mb-0">Biglietti</h3>
          {(going.length > 0 || entered.length > 0) ? (
            (sent || entered.length > 0) && (
              <span className="chip shrink-0 !border-ok-500/40 !bg-ok-500/10 text-ok-300">🎟️ Dentro {entered.length}/{Math.max(going.length, entered.length)}</span>
            )
          ) : (
            sent && <span className="chip shrink-0 !border-ok-500/40 !bg-ok-500/10 text-ok-300">🎟️ Mandati</span>
          )}
        </div>

        {!sent && (
          <div className="rounded-2xl border border-accent-400/40 bg-accent-500/10 p-3.5">
            <p className="text-sm leading-snug text-stone-200">
              Manda a tutti il <b className="text-white">biglietto d’ingresso</b>: arriva su WhatsApp con l’immagine e qui nell’app come invito.
            </p>
            <button className="btn-accent mt-3 w-full" onClick={() => setSend({})}>
              <TicketIcon size={17} /> Manda i biglietti
            </button>
          </div>
        )}

        {me && (
          <button onClick={() => setMine(true)} className={`${sent ? '' : 'mt-3'} flex w-full items-stretch overflow-hidden rounded-2xl text-left shadow-lg shadow-black/30 transition active:scale-[0.98]`}>
            <span className="flex w-[5.5rem] shrink-0 flex-col items-center justify-center bg-gradient-to-br from-[rgb(var(--hero-a))] to-[rgb(var(--hero-b))] py-3 text-white">
              <TicketIcon size={22} />
              <span className="mt-1 font-display text-lg leading-none tracking-wider">{ticketNo(next.id, me)}</span>
            </span>
            <span className="flex min-w-0 flex-1 items-center gap-2 border-l-2 border-dashed border-white/25 bg-white/[0.06] px-3 py-2.5">
              <span className="min-w-0 flex-1">
                <b className="block text-sm">{myTorn ? `Strappato alle ${timeShort(myTorn)} ✅` : 'Il tuo biglietto'}</b>
                <span className="block text-xs leading-snug text-stone-400">{myTorn ? 'È salvato nel tuo profilo' : 'Aprilo e strappalo quando arrivi'}</span>
              </span>
              <ChevronRight size={18} className="shrink-0 text-stone-400" />
            </span>
          </button>
        )}

        {entered.length > 0 && (
          <div className="mt-4">
            <div className="mb-2 text-[11px] font-extrabold uppercase tracking-[0.18em] text-stone-400">Dentro · {entered.length}</div>
            <div className="flex flex-wrap gap-1.5">
              {entered.map((a) => (
                <button key={a.id} onClick={() => letOut(a.p)} className={`chip !pl-1 !border-ok-500/40 !bg-ok-500/10 ${a.id === me ? 'ring-2 ring-accent-400' : ''}`}>
                  <Avatar p={a.p} size={22} /> {a.p.name} <span className="font-extrabold text-ok-300">✓ {timeShort(a.at)}</span>
                </button>
              ))}
            </div>
          </div>
        )}
        {(sent || entered.length > 0) && waiting.length > 0 && (
          <div className="mt-4">
            <div className="mb-2 text-[11px] font-extrabold uppercase tracking-[0.18em] text-stone-400">
              Da strappare · {waiting.length} <span className="normal-case tracking-normal text-stone-500">· tocca chi arriva</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {waiting.map((p) => (
                <button key={p.id} onClick={() => letIn(p)} className={`chip !pl-1 text-stone-300 ${p.id === me ? 'ring-2 ring-accent-400' : ''}`}>
                  <Avatar p={p} size={22} className="opacity-80" /> {p.name} <Scissors size={12} className="text-stone-500" />
                </button>
              ))}
            </div>
          </div>
        )}
        {sent && entered.length === 0 && waiting.length === 0 && (
          <p className="mt-3 text-xs leading-snug text-stone-400">
            Chi risponde <b className="text-stone-300">Ci sono</b> compare qui: all’ingresso tocca il suo nome e il biglietto si strappa.
          </p>
        )}
        {sent && (
          <button className="btn-ghost btn-sm mt-4" onClick={() => setSend({})}>
            <Send size={14} /> Rimanda su WhatsApp
          </button>
        )}
      </section>

      {/* Ci sono / Pacco */}
      <section className="card">
        <h3 className="h-title">Ci sei o fai pacco?</h3>
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => answer('in')}
            disabled={full && myV !== 'in'}
            className={`rounded-3xl py-5 text-center font-display text-2xl uppercase tracking-wide transition active:scale-95 disabled:opacity-40 ${myV === 'in' ? 'bg-gradient-to-br from-ok-300 to-ok-500 text-ink-950 shadow-[0_0_34px] shadow-ok-500/50 ring-2 ring-ok-300' : 'bg-ok-500/15 text-ok-300 ring-1 ring-ok-500/40'}`}
          >
            <div className="text-4xl">🔥</div>
            Ci sono
          </button>
          <button
            onClick={() => answer('out')}
            className={`rounded-3xl py-5 text-center font-display text-2xl uppercase tracking-wide transition active:scale-95 ${myV === 'out' ? 'bg-gradient-to-br from-hot-400 to-hot-600 text-white shadow-[0_0_34px] shadow-hot-500/50 ring-2 ring-hot-400' : 'bg-hot-500/15 text-hot-400 ring-1 ring-hot-500/40'}`}
          >
            <div className="text-4xl">📦</div>
            Pacco
          </button>
        </div>
        {!me && <p className="mt-3 text-center text-xs text-stone-400">Prima dì chi sei: tocca un pulsante.</p>}
        {full && myV !== 'in' && <p className="mt-3 text-center text-xs text-hot-400">Posti finiti! Chiedi all'host di allargare il tavolo.</p>}

        <ChipList title={`Confermati · ${going.length}`} list={going} tone="ok" me={me} />
        <ChipList title={`Paccari · ${flaked.length}`} list={flaked} tone="ko" me={me} />
        <ChipList title={`Zitti zitti · ${silent.length}`} list={silent} tone="mute" me={me} />
      </section>

      {/* Chi porta cosa */}
      <section className="card">
        <h3 className="h-title">Chi porta cosa?</h3>
        <ul className="space-y-2">
          {next.bring.map((b) => {
            const by = playerById(b.by);
            const mine = b.by && b.by === me;
            return (
              <li key={b.id} className="flex items-center gap-2 rounded-2xl border border-white/[0.08] bg-black/25 p-2 pl-4">
                <span className="flex-1 text-sm font-bold">{b.label}</span>
                {by ? (
                  <button className={`chip !pl-1 ${mine ? '!border-accent-400 !bg-accent-500/20 text-accent-300' : ''}`} onClick={() => (mine ? claimBring(b.id, null) : null)} title={mine ? 'Tocca per rinunciare' : ''}>
                    <Avatar p={by} size={20} /> {by.name}{mine && <X size={12} />}
                  </button>
                ) : (
                  <button className="btn-accent btn-sm" onClick={() => (me ? claimBring(b.id, me) : onNeedMe())}>Lo porto io</button>
                )}
                <button className="p-1.5 text-stone-500 hover:text-hot-400" onClick={() => removeBring(b.id)} aria-label="Rimuovi">
                  <X size={16} />
                </button>
              </li>
            );
          })}
          {next.bring.length === 0 && <li className="text-sm text-stone-500">Niente da portare? Strano.</li>}
        </ul>
        <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); submitItem(); }}>
          <input className="input" placeholder="Aggiungi (es. 🍫 Cioccolata)" value={newItem} onChange={(e) => setNewItem(e.target.value)} />
          <button className="btn-ghost !px-4" aria-label="Aggiungi"><Plus size={18} /></button>
        </form>
        <div className="no-scrollbar mt-2.5 flex gap-2 overflow-x-auto pb-1">
          {SUGGEST.filter((s) => !next.bring.some((b) => b.label === s)).map((s) => (
            <button key={s} className="chip shrink-0 hover:border-accent-400" onClick={() => submitItem(s)}>+ {s}</button>
          ))}
        </div>
      </section>

      <button className="btn-accent w-full !py-4 text-base" onClick={onResults}>
        <Trophy size={18} /> Serata finita? Inserisci i risultati
      </button>

      {helpLink}

      {edit && <NightForm onClose={() => setEdit(false)} onCreated={() => setSend({ fresh: true })} />}
      {send && <TicketSheet fresh={send.fresh} onClose={() => setSend(null)} />}
      {mine && me && <MyTicket onClose={() => setMine(false)} />}
    </div>
  );
}

const Info = ({ icon, label, value }) => (
  <div className="rounded-2xl border border-white/[0.08] bg-black/25 px-3.5 py-2.5">
    <div className="flex items-center gap-1.5 text-[10px] font-extrabold uppercase tracking-[0.18em] text-alt-300/90">{icon}{label}</div>
    <div className="mt-0.5 truncate font-bold text-white">{value}</div>
  </div>
);

function ChipList({ title, list, tone, me }) {
  if (!list.length) return null;
  const cls = tone === 'ok' ? '!border-ok-500/40 !bg-ok-500/10' : tone === 'ko' ? '!border-hot-500/40 !bg-hot-500/10 line-through decoration-hot-400/70' : 'opacity-60';
  return (
    <div className="mt-5">
      <div className="mb-2 text-[11px] font-extrabold uppercase tracking-[0.18em] text-stone-400">{title}</div>
      <div className="flex flex-wrap gap-1.5">
        {list.map((p) => (
          <span key={p.id} className={`chip !pl-1 ${cls} ${p.id === me ? 'ring-2 ring-accent-400' : ''}`}>
            <Avatar p={p} size={22} /> {p.name}
          </span>
        ))}
      </div>
    </div>
  );
}
