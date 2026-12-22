import { useState } from 'react';
import { BookOpen, Plus, Play, Eye, Crown, Loader2, CloudOff, Martini } from 'lucide-react';
import { useStore } from '../../lib/store.jsx';
import { usePokerRoom, recheckSetup, SERVER_V } from '../../lib/poker/room.js';
import { onlineStandings } from '../../lib/poker/ledger.js';
import { eur, timeShort, dateShort } from '../../lib/util.js';
import { Avatar } from '../ui.jsx';
import PokerSetup from './Setup.jsx';
import PokerBalance from './Balance.jsx';
import CreateTable from './CreateTable.jsx';
import Rules from './Rules.jsx';
import { MEDAL, chipsShort } from './format.js';
import { usePresence, presenceOf } from '../../lib/presence.js';
import { OnlineStrip, OnlineSheet } from '../Online.jsx';
import { BarSheet, DrinkArt } from '../Drinks.jsx';
import { SettleSection } from './Settle.jsx';

const ago = (ms) => {
  const m = Math.max(0, Math.round((Date.now() - ms) / 60000));
  if (m < 1) return 'adesso';
  if (m < 60) return `${m} min fa`;
  const h = Math.floor(m / 60);
  return h < 24 ? `${h} ${h === 1 ? 'ora' : 'ore'} fa` : dateShort(ms);
};

/** Lo script SQL del gruppo è vecchio: un riquadro che spiega come aggiornarlo (si apre toccandolo) */
function UpdateBanner({ cfg, onRetry, checking }) {
  const [open, setOpen] = useState(false);
  if (open) return <PokerSetup cfg={cfg} onRetry={onRetry} checking={checking} mode="update" />;
  return (
    <button className="card flex w-full items-center gap-3 !border-accent-400/50 text-left" onClick={() => setOpen(true)}>
      <span className="text-3xl" aria-hidden="true">🔀</span>
      <span className="min-w-0 flex-1">
        <span className="block font-extrabold">Aggiorna il gruppo su Supabase</span>
        <span className="block text-xs leading-snug text-stone-400">Account con email e password: nessuno gioca o paga più col tuo nome. Un minuto, una volta sola.</span>
      </span>
      <span className="btn-accent btn-sm shrink-0">Come si fa</span>
    </button>
  );
}

/** Scheda Poker: tavoli aperti e in corso, saldo, classifica online */
export default function Poker({ onOpen, onNeedMe, onSettings }) {
  const { cfg, me, syncEnabled, playerById } = useStore();
  const room = usePokerRoom(cfg, { poll: 5000 });
  const [create, setCreate] = useState(false);
  const [rules, setRules] = useState(false);
  const [checking, setChecking] = useState(false);
  const [past, setPast] = useState(false);
  const [bar, setBar] = useState(false);
  const [online, setOnline] = useState(false);
  const pres = usePresence();
  const myDrink = me ? presenceOf(pres, me).drink : null;
  const retry = async () => {
    setChecking(true);
    await recheckSetup(cfg);
    setChecking(false);
  };

  if (!syncEnabled) {
    return (
      <div className="card text-center">
        <CloudOff size={40} className="mx-auto text-stone-500" />
        <h2 className="mt-2 font-display text-2xl uppercase tracking-wide">Serve il gruppo online</h2>
        <p className="mt-1 text-sm text-stone-400">Il poker si gioca ognuno dal suo telefono: prima collega l’app al gruppo con il link d’invito (⚙️ Impostazioni).</p>
        <button className="btn-accent mt-4" onClick={onSettings}>Collega il gruppo</button>
      </div>
    );
  }
  if (room.setup === 'missing') return <PokerSetup cfg={cfg} onRetry={retry} checking={checking} />;
  if (!room.loaded && !room.tables.length) {
    return (
      <div className="flex flex-col items-center gap-3 py-16 text-stone-400">
        <Loader2 className="animate-spin text-accent-400" size={30} />
        <span className="text-sm font-bold">{room.error ? `Non riesco a collegarmi: ${room.error}` : 'Cerco i tavoli…'}</span>
      </div>
    );
  }

  const tables = room.tables;
  const open = tables.filter((t) => t.status === 'open');
  const running = tables.filter((t) => t.status === 'running');
  const finished = tables.filter((t) => t.status === 'done');
  const mineLive = [...running, ...open].filter((t) => me && t.players[me]);
  const standings = onlineStandings(tables);
  const who = (pid, fallback) => playerById(pid) || { name: fallback || '?', emoji: '🃏' };
  const newTable = () => (me ? setCreate(true) : onNeedMe());

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-2">
        <h2 className="h-title !mb-0">Poker online</h2>
        <div className="flex shrink-0 gap-2">
          <button className="btn-ghost btn-sm" onClick={() => setBar(true)}>
            {myDrink ? <DrinkArt id={myDrink.id} size={18} className="-my-1" /> : <Martini size={14} />} Bar
          </button>
          <button className="btn-ghost btn-sm" onClick={() => setRules(true)}>
            <BookOpen size={14} /> Regole
          </button>
        </div>
      </div>

      {room.error && <p className="rounded-2xl bg-hot-500/10 px-3 py-2 text-xs font-bold text-hot-400">📡 {room.error}</p>}

      {room.serverV != null && room.serverV < SERVER_V && <UpdateBanner cfg={cfg} onRetry={retry} checking={checking} />}

      {mineLive.map((t) => (
        <button key={t.tid} onClick={() => onOpen(t.tid)} className="card flex w-full items-center gap-3 !border-accent-400/60 text-left shadow-[0_0_30px_-8px] shadow-accent-500/50">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-accent-600 text-2xl text-accent-on">♠</span>
          <span className="min-w-0 flex-1">
            <span className="block text-[11px] font-extrabold uppercase tracking-[0.16em] text-accent-300">{t.status === 'running' ? 'Stai giocando' : 'Sei seduto'}</span>
            <span className="block truncate font-display text-xl uppercase leading-tight">{t.title}</span>
            <span className="block text-xs text-stone-400">{t.status === 'running' ? `In corso da ${ago(t.startAt).replace(' fa', '')}` : `${Object.keys(t.players).length}/${t.cfg.seats} seduti · si aspetta il via`}</span>
          </span>
          <span className="btn-accent btn-sm shrink-0"><Play size={14} /> Entra</span>
        </button>
      ))}

      <OnlineStrip onAll={() => setOnline(true)} />

      <SettleSection tables={tables} me={me} who={who} onOpen={onOpen} />

      <div className="card">
        <div className="mb-3 flex items-center justify-between">
          <div className="font-display text-xl uppercase tracking-wide">Il tuo saldo</div>
          {me && <Avatar p={playerById(me)} size={30} />}
        </div>
        {me ? <PokerBalance tables={tables} pid={me} limit={3} /> : <p className="text-sm text-stone-400">Registrati per giocare e tenere il conto delle vincite.</p>}
      </div>

      <button className="btn-accent w-full !py-4 text-base" onClick={newTable}>
        <Plus size={18} /> Apri un tavolo
      </button>

      <section>
        <h3 className="h-title">Tavoli aperti</h3>
        {open.length ? (
          <ul className="space-y-2.5">
            {open.map((t) => {
              const ids = Object.keys(t.players);
              const seated = me && t.players[me];
              const full = ids.length >= t.cfg.seats;
              return (
                <li key={t.tid}>
                  <button onClick={() => onOpen(t.tid)} className="card flex w-full items-center gap-3 !p-3 text-left">
                    <div className="min-w-0 flex-1">
                      <div className="truncate font-extrabold">{t.title}</div>
                      <div className="text-xs text-stone-400">
                        {t.byName} · {ago(t.createdAt)} · {ids.length}/{t.cfg.seats} seduti · {chipsShort(t.cfg.chips)} fiches
                      </div>
                      <div className="mt-1.5 flex -space-x-2">
                        {ids.slice(0, 7).map((pid) => (
                          <Avatar key={pid} p={who(pid, t.players[pid].name)} size={26} className="ring-2 ring-ink-800" />
                        ))}
                      </div>
                    </div>
                    <div className="shrink-0 text-right">
                      <div className="font-display text-2xl leading-none text-accent-300">{t.cfg.entry ? eur(t.cfg.entry) : 'Gratis'}</div>
                      <span className={`mt-1.5 inline-flex rounded-full px-3 py-1 text-xs font-extrabold ${seated ? 'bg-white/10 text-stone-200' : full ? 'bg-white/5 text-stone-500' : 'bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on'}`}>
                        {seated ? 'Sei dentro' : full ? 'Pieno' : 'Siediti'}
                      </span>
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="rounded-2xl border border-dashed border-white/15 p-3 text-sm text-stone-400">Nessun tavolo aperto. Aprine uno e manda l’invito su WhatsApp!</p>
        )}
      </section>

      {running.length > 0 && (
        <section>
          <h3 className="h-title">In corso</h3>
          <ul className="space-y-2">
            {running.map((t) => (
              <li key={t.tid}>
                <button onClick={() => onOpen(t.tid)} className="flex w-full items-center gap-3 rounded-2xl border border-white/[0.08] bg-white/[0.04] p-3 text-left">
                  <span className="relative flex h-2.5 w-2.5 shrink-0">
                    <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok-400 opacity-60" />
                    <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-ok-400" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-bold">{t.title}</span>
                    <span className="block text-xs text-stone-400">
                      {Object.keys(t.players).length} giocatori · montepremi {eur(t.pool)} · dalle {timeShort(t.startAt)}
                    </span>
                  </span>
                  <span className="flex shrink-0 items-center gap-1 text-xs font-bold text-stone-300"><Eye size={14} /> Guarda</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {standings.length > 0 && (
        <section>
          <h3 className="h-title">Classifica online</h3>
          <ol className="space-y-1.5">
            {standings.map((r, i) => (
              <li key={r.pid} className={`flex items-center gap-2.5 rounded-2xl px-3 py-2 ${r.pid === me ? 'bg-accent-500/10 ring-1 ring-accent-400/40' : 'bg-white/[0.04]'}`}>
                <span className={`w-6 text-center font-display text-2xl leading-none ${i < 3 ? 'text-gradient' : 'text-stone-500'}`}>{i + 1}</span>
                <Avatar p={who(r.pid, r.name)} size={32} />
                <span className="min-w-0 flex-1">
                  <span className="flex items-center gap-1 truncate font-bold">
                    {who(r.pid, r.name).name} {i === 0 && r.net > 0 && <Crown size={13} className="shrink-0 text-accent-400" />}
                  </span>
                  <span className="block text-[11px] text-stone-400">
                    {r.games} {r.games === 1 ? 'partita' : 'partite'} · {r.wins} {r.wins === 1 ? 'vittoria' : 'vittorie'}
                  </span>
                </span>
                <span className={`font-display text-lg tabular-nums ${r.net > 0 ? 'text-ok-400' : r.net < 0 ? 'text-hot-400' : 'text-stone-300'}`}>{eur(r.balance)}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {finished.length > 0 && (
        <section>
          <button className="h-title w-full" onClick={() => setPast(!past)}>
            Partite finite <span className="ml-auto font-sans text-xs font-bold normal-case tracking-normal text-stone-400">{past ? 'nascondi' : `vedi (${finished.length})`}</span>
          </button>
          {past && (
            <ul className="space-y-2">
              {finished.slice(0, 30).map((t) => {
                const podium = Object.entries(t.players)
                  .filter(([, x]) => x.place && x.place <= 3)
                  .sort((a, b) => a[1].place - b[1].place);
                return (
                  <li key={t.tid}>
                    <button onClick={() => onOpen(t.tid)} className="w-full rounded-2xl border border-white/[0.08] bg-white/[0.04] p-3 text-left">
                      <div className="flex items-baseline justify-between gap-2">
                        <span className="truncate font-bold">{t.title}</span>
                        <span className="shrink-0 text-[11px] text-stone-500">{dateShort(t.endAt || t.createdAt)} · {eur(t.pool)}</span>
                      </div>
                      <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-stone-300">
                        {podium.map(([pid, x]) => (
                          <span key={pid}>
                            {MEDAL[x.place]} {who(pid, x.name).name}
                            {x.prize ? <b className="text-ok-400"> +{eur(x.prize)}</b> : null}
                          </span>
                        ))}
                        {!t.verified && <span className="text-stone-500">· da verificare</span>}
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      )}

      {create && <CreateTable onClose={() => setCreate(false)} onCreated={(tid) => { setCreate(false); onOpen(tid); }} />}
      {rules && <Rules onClose={() => setRules(false)} />}
      {online && (
        <OnlineSheet
          onClose={() => setOnline(false)}
          onBar={() => {
            setOnline(false);
            setBar(true);
          }}
        />
      )}
      {bar && (
        <BarSheet
          onClose={() => setBar(false)}
          onNeedMe={() => {
            setBar(false);
            onNeedMe();
          }}
        />
      )}
    </div>
  );
}
