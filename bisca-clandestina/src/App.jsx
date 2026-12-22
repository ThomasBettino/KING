import { useEffect, useRef, useState } from 'react';
import { CalendarDays, Trophy, Timer as TimerIcon, Spade, Settings as Cog, Cloud, CloudOff, CloudAlert, RefreshCw } from 'lucide-react';
import { useStore } from './lib/store.jsx';
import NextNight from './components/NextNight.jsx';
import Standings from './components/Standings.jsx';
import Timer from './components/Timer.jsx';
import Settings from './components/Settings.jsx';
import ResultForm from './components/ResultForm.jsx';
import Gufa from './components/Gufa.jsx';
import Tutorial from './components/Tutorial.jsx';
import Profile from './components/Profile.jsx';
import WhatsNew from './components/WhatsNew.jsx';
import InstallGuide from './components/InstallGuide.jsx';
import Welcome from './components/Welcome.jsx';
import TicketInvite from './components/TicketInvite.jsx';
import Poker from './components/poker/Poker.jsx';
import PokerTable from './components/poker/PokerTable.jsx';
import { usePokerRoom } from './lib/poker/room.js';
import { usePresenceEngine } from './lib/presence.js';
import { OnlineLine, OnlineSheet } from './components/Online.jsx';
import { BarSheet } from './components/Drinks.jsx';
import { eur } from './lib/util.js';
import { onboardingNeeded } from './lib/onboarding.js';
import { inviteDue, newArrivals, arrivals, arrivalKey } from './lib/tickets.js';
import { CHANGELOG, LATEST, unseenSince } from './lib/changelog.js';
import { newerBuildAvailable } from './lib/update.js';
import { Avatar } from './components/ui.jsx';
import { useCall, leaveCall, callKey } from './lib/call.js';
import { CallBar } from './components/poker/Call.jsx';

const TABS = [
  { id: 'home', label: 'Serata', icon: CalendarDays },
  { id: 'rank', label: 'Classifica', icon: Trophy },
  { id: 'poker', label: 'Poker', icon: Spade },
  { id: 'timer', label: 'Timer', icon: TimerIcon },
];

const LS_TUTORIAL = 'bisca.v1.tutorial';
const LS_SEEN = 'bisca.v1.seen'; // ultima versione delle novità già vista
const LS_ASKED_PHOTO = 'bisca.v1.askedPhoto'; // la foto l'abbiamo già chiesta (una volta basta)
const LS_TICKET_SEEN = 'bisca.v1.ticketSeen'; // serata di cui si è già visto l'invito col biglietto
// link a un tavolo di poker (#join=...&poker=<id>, vedi tableLink): l'app si apre lì
const linkedTable = () => {
  const m = /[#&]poker=([^&]+)/.exec(location.hash || '');
  try {
    return m ? decodeURIComponent(m[1]) : null;
  } catch {
    return null;
  }
};
const lsGet = (k) => {
  try {
    return localStorage.getItem(k);
  } catch {
    return null;
  }
};
const lsSet = (k, v) => {
  try {
    localStorage.setItem(k, String(v));
  } catch {
    /* ignore */
  }
};

const Scene = () => (
  <div className="scene" aria-hidden="true">
    <div className="scene-layer l-home" />
    <div className="scene-layer l-rank" />
    <div className="scene-layer l-poker" />
    <div className="scene-layer l-timer" />
    <div className="scene-suits" />
    <div className="scene-vignette" />
  </div>
);

export default function App() {
  const { me, sync, syncEnabled, syncNow, playerById, next, cfg, players, access } = useStore();
  // la chiamata del tavolo resta accesa anche fuori dal tavolo; si chiude se cambio gruppo o giocatore, o se esco
  const callNow = useCall();
  useEffect(() => {
    if (callNow.status === 'off') return;
    if (!syncEnabled || callNow.key !== callKey(cfg) || (callNow.me && callNow.me.pid !== me)) leaveCall();
  }, [syncEnabled, cfg.url, cfg.room, me, callNow.status]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => leaveCall(), []);
  const locked = access.status === 'ok'; // con l'account: il tuo giocatore lo decide il server
  // chi è online: un battito ogni 30 secondi finché l'app è aperta (vedi lib/presence.js)
  usePresenceEngine(cfg, me, players.map((p) => p.id));
  const [online, setOnline] = useState(false);
  const [bar, setBar] = useState(false);
  const [pokerTid, setPokerTid] = useState(linkedTable);
  const [tab, setTab] = useState(() => {
    if (linkedTable()) return 'poker';
    const t = localStorage.getItem('bisca.v1.tab');
    return TABS.some((x) => x.id === t) ? t : 'home'; // schede vecchie (ignorante/conti) -> home
  });
  const [results, setResults] = useState(null); // null | { night? }
  const [settings, setSettings] = useState(false);
  const [gufa, setGufa] = useState(null);
  const [whoAmI, setWhoAmI] = useState(false);
  // al primo avvio: registrazione (nome + foto); a chi è registrato senza foto la chiediamo una volta
  const [onboard, setOnboard] = useState(() => {
    const need = onboardingNeeded({ mePlayer: me ? playerById(me) : null, askedPhoto: !!lsGet(LS_ASKED_PHOTO) });
    return locked && need === 'register' ? null : need; // con l'account il nome si è già scelto entrando
  });
  // poi la guida, che si apre da sola la prima volta su ogni telefono...
  const [tutorial, setTutorial] = useState(() => !lsGet(LS_TUTORIAL));
  // ...poi, a ogni aggiornamento, il pop-up con le novità non ancora viste
  const [news, setNews] = useState(() => (lsGet(LS_TUTORIAL) ? { list: unseenSince(lsGet(LS_SEEN)), all: false } : null));
  const [install, setInstall] = useState(false);
  const [updateReady, setUpdateReady] = useState(false);
  // biglietti: l'invito compare una volta per serata, gli arrivi si annunciano a chi ha l'app aperta
  const [ticketSeen, setTicketSeen] = useState(() => lsGet(LS_TICKET_SEEN));
  const [arrived, setArrived] = useState(null); // { ids, k }
  const known = useRef(null);
  // poker: fuori dalla scheda si controlla ogni tanto se qualcuno ha aperto un tavolo
  const room = usePokerRoom(cfg, { poll: pokerTid || tab === 'poker' ? 0 : 20000 });
  const [pokerNews, setPokerNews] = useState(null); // { t, k }
  const knownTables = useRef(null);

  const closeOnboarding = (next) => {
    lsSet(LS_ASKED_PHOTO, '1');
    setOnboard(null);
    if (next === 'install') setInstall(true);
  };
  const closeTutorial = () => {
    lsSet(LS_TUTORIAL, '1');
    lsSet(LS_SEEN, LATEST); // chi ha appena visto la guida non ha bisogno delle novità vecchie
    setTutorial(false);
  };
  const closeNews = () => {
    lsSet(LS_SEEN, LATEST);
    setNews(null);
  };
  const newsAction = (a) => {
    closeNews();
    if (a === 'profile' || a === 'tickets' || a === 'balance') setWhoAmI(true);
    if (a === 'install') setInstall(true);
    if (a === 'tutorial') setTutorial(true);
    if (a === 'poker') setTab('poker');
    if (a === 'online') setOnline(true);
    if (a === 'bar') setBar(true);
  };

  // App rimasta aperta (o ripresa dalla Home dell'iPhone): controlla se c'è una versione nuova
  useEffect(() => {
    if (!import.meta.env.PROD) return;
    let alive = true;
    const check = async () => {
      if (alive && document.visibilityState === 'visible' && (await newerBuildAvailable())) setUpdateReady(true);
    };
    const first = setTimeout(check, 20000);
    const iv = setInterval(check, 5 * 60 * 1000);
    const onVis = () => document.visibilityState === 'visible' && check();
    document.addEventListener('visibilitychange', onVis);
    return () => {
      alive = false;
      clearTimeout(first);
      clearInterval(iv);
      document.removeEventListener('visibilitychange', onVis);
    };
  }, []);

  useEffect(() => localStorage.setItem('bisca.v1.tab', tab), [tab]);

  // con l'account, appena arriva il tuo giocatore (telefono nuovo: dopo la prima sincronizzazione) chiediamo la foto se manca
  const mePlayerNow = me ? playerById(me) : null;
  useEffect(() => {
    if (locked && mePlayerNow && !mePlayerNow.photo && !lsGet(LS_ASKED_PHOTO) && !onboard) setOnboard('photo');
  }, [locked, !!mePlayerNow, mePlayerNow?.photo]); // eslint-disable-line react-hooks/exhaustive-deps

  // qualcuno ha appena strappato il biglietto: lo vedono tutti quelli con l'app aperta
  useEffect(() => {
    if (!next) return;
    if (!known.current) {
      known.current = new Set(arrivals(next).map((a) => arrivalKey(next, a)));
      return;
    }
    const fresh = newArrivals(next, known.current, { me });
    if (fresh.length) setArrived({ ids: fresh.map((a) => a.id), k: Date.now() });
  }, [next, me]);
  useEffect(() => {
    if (!arrived) return undefined;
    const tm = setTimeout(() => setArrived(null), 4500);
    return () => clearTimeout(tm);
  }, [arrived]);

  // un amico ha appena aperto un tavolo di poker: lo vede chi ha l'app aperta
  useEffect(() => {
    if (!room.loaded || room.setup !== 'ok') return;
    if (!knownTables.current) {
      knownTables.current = new Set(room.tables.map((t) => t.tid));
      return;
    }
    const fresh = room.tables.filter((t) => !knownTables.current.has(t.tid) && t.status === 'open' && t.by !== me);
    room.tables.forEach((t) => knownTables.current.add(t.tid));
    if (fresh.length) setPokerNews({ t: fresh[0], k: Date.now() });
  }, [room.tables, room.loaded, room.setup, me]);
  useEffect(() => {
    if (!pokerNews) return undefined;
    const tm = setTimeout(() => setPokerNews(null), 9000);
    return () => clearTimeout(tm);
  }, [pokerNews]);
  // pallino sulla scheda Poker: un tavolo aperto dove non sei seduto, o una partita in cui giochi
  const pokerDot = room.tables.some((t) => (t.status === 'open' && !(me && t.players[me])) || (t.status === 'running' && me && t.players[me]));
  const closeInvite = () => {
    if (!next) return;
    lsSet(LS_TICKET_SEEN, next.id);
    setTicketSeen(next.id);
  };
  const overlay = onboard || tutorial || news?.list || install || whoAmI || settings || results || gufa || pokerTid || online || bar;
  // fuori dal tavolo: la barra verde della chiamata sopra le schede (gli avvisi salgono sopra di lei)
  const callBar = !pokerTid && callNow.status !== 'off';
  const toastBottom = `calc(max(env(safe-area-inset-bottom), 14px) + ${callBar ? '9.4rem' : '5.5rem'})`;
  const showInvite = !overlay && inviteDue({ next, me, seen: ticketSeen });
  const arrivedPlayers = (arrived?.ids || []).map((id) => playerById(id)).filter(Boolean);

  const mePlayer = me ? playerById(me) : null;
  const SyncIcon = !syncEnabled ? CloudOff : sync.status === 'error' ? CloudAlert : sync.status === 'syncing' ? RefreshCw : Cloud;
  const round = 'flex h-10 w-10 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] backdrop-blur';

  return (
    <div data-tab={tab} className="min-h-dvh">
      <Scene />
      <div className="mx-auto flex min-h-dvh max-w-lg flex-col">
        <header className="safe-t sticky top-0 z-30 bg-gradient-to-b from-ink-950/80 to-transparent backdrop-blur-md">
          <div className="flex items-center justify-between px-5 pb-3 pt-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-brand-600 text-xl text-white shadow-lg shadow-accent-500/40">♠</span>
              <div className="min-w-0">
                <h1 className="whitespace-nowrap font-display text-[1.65rem] uppercase leading-none tracking-wide min-[375px]:text-[1.9rem]">
                  I <span className="text-gradient">Ludopatici</span>
                </h1>
                {syncEnabled && <OnlineLine onClick={() => setOnline(true)} />}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => (syncEnabled ? syncNow() : setSettings(true))}
                className={`${round} ${!syncEnabled ? 'text-stone-500' : sync.status === 'error' ? 'text-hot-400' : 'text-ok-400'}`}
                aria-label="Stato sincronizzazione"
                title={!syncEnabled ? 'Solo locale: configura la sync' : sync.error || 'Sincronizzato'}
              >
                <SyncIcon size={17} className={sync.status === 'syncing' ? 'animate-spin' : ''} />
              </button>
              <button onClick={() => setWhoAmI(true)} className="rounded-full ring-2 ring-accent-400/70" aria-label={mePlayer ? 'Il tuo profilo' : 'Chi sei'}>
                {mePlayer ? <Avatar p={mePlayer} size={40} /> : <span className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 text-base">❓</span>}
              </button>
              <button onClick={() => setSettings(true)} className={`${round} text-stone-200`} aria-label="Impostazioni"><Cog size={18} /></button>
            </div>
          </div>
        </header>

        <main className={`flex-1 px-4 pt-2 ${callBar ? 'pb-52' : 'pb-36'}`}>
          {tab === 'home' && <NextNight onResults={() => setResults({})} onNeedMe={() => setWhoAmI(true)} onHelp={() => setTutorial(true)} onInstall={() => setInstall(true)} />}
          {tab === 'rank' && <Standings onGufa={setGufa} onResults={() => setResults({})} onEditNight={(night) => setResults({ night })} />}
          {tab === 'poker' && <Poker onOpen={setPokerTid} onNeedMe={() => setWhoAmI(true)} onSettings={() => setSettings(true)} />}
          {tab === 'timer' && <Timer />}
        </main>

        <nav className="pointer-events-none fixed inset-x-0 bottom-0 z-40 flex justify-center px-4" style={{ paddingBottom: 'max(env(safe-area-inset-bottom), 14px)' }}>
          <div className="pointer-events-auto flex w-full max-w-sm items-center gap-1 rounded-full border border-white/10 bg-ink-900/80 p-1.5 shadow-2xl shadow-black/70 backdrop-blur-xl">
            {TABS.map(({ id, label, icon: Icon }) => {
              const on = tab === id;
              return (
                <button
                  key={id}
                  onClick={() => setTab(id)}
                  aria-label={label}
                  className={`flex items-center justify-center gap-2 rounded-full py-3 text-sm font-extrabold uppercase tracking-wide transition-all duration-300 ${on ? 'flex-[2.2] bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow-lg shadow-accent-500/40' : 'flex-1 text-stone-400'}`}
                >
                  <span className="relative">
                    <Icon size={20} strokeWidth={on ? 2.6 : 2} />
                    {id === 'poker' && pokerDot && !on && <span className="absolute -right-1 -top-1 h-2.5 w-2.5 rounded-full bg-accent-400 ring-2 ring-ink-900" />}
                  </span>
                  {on && label}
                </button>
              );
            })}
          </div>
        </nav>
      </div>

      {pokerTid && !onboard && !tutorial && <PokerTable tid={pokerTid} onClose={() => setPokerTid(null)} onNeedMe={() => setWhoAmI(true)} />}
      {!pokerTid && <CallBar onOpen={() => callNow.tid && setPokerTid(callNow.tid)} bottom="calc(max(env(safe-area-inset-bottom), 14px) + 5.2rem)" />}
      {results && <ResultForm night={results.night} onClose={() => setResults(null)} />}
      {settings && (
        <Settings
          onClose={() => setSettings(false)}
          onHelp={() => { setSettings(false); setTutorial(true); }}
          onNews={() => { setSettings(false); setNews({ list: CHANGELOG, all: true }); }}
          onInstall={() => { setSettings(false); setInstall(true); }}
        />
      )}
      {gufa && <Gufa player={gufa} onClose={() => setGufa(null)} />}
      {onboard && <Welcome mode={onboard} onDone={closeOnboarding} />}
      {tutorial && !onboard && !install && <Tutorial hasName={!!me} onClose={closeTutorial} onName={() => { closeTutorial(); setWhoAmI(true); }} />}

      {whoAmI && <Profile onClose={() => setWhoAmI(false)} />}
      {news?.list && !tutorial && !onboard && !install && <WhatsNew releases={news.list} all={news.all} onClose={closeNews} onAction={newsAction} />}
      {install && <InstallGuide onClose={() => setInstall(false)} />}
      {online && <OnlineSheet onClose={() => setOnline(false)} onBar={() => { setOnline(false); setBar(true); }} />}
      {bar && <BarSheet onClose={() => setBar(false)} onNeedMe={() => { setBar(false); setWhoAmI(true); }} />}
      {showInvite && <TicketInvite onClose={closeInvite} />}

      {arrivedPlayers.length > 0 && (
        <div
          key={arrived.k}
          role="status"
          className="pointer-events-none fixed inset-x-4 z-[45] mx-auto flex max-w-sm animate-toast-in items-center gap-3 rounded-2xl border border-ok-400/50 bg-ink-900/95 p-3 shadow-2xl shadow-black/60 backdrop-blur"
          style={{ bottom: toastBottom }}
        >
          <Avatar p={arrivedPlayers[0]} size={38} />
          <span className="min-w-0 flex-1 text-sm leading-snug">
            🎟️ <b>{arrivedPlayers.map((p) => p.name).join(', ').replace(/, ([^,]*)$/, ' e $1')}</b>{' '}
            {arrivedPlayers.length === 1 ? 'ha strappato il biglietto: è alla serata!' : 'hanno strappato il biglietto: sono alla serata!'}
          </span>
        </div>
      )}

      {pokerNews && !pokerTid && !overlay && (
        <button
          key={pokerNews.k}
          onClick={() => {
            setPokerTid(pokerNews.t.tid);
            setPokerNews(null);
          }}
          className="fixed inset-x-4 z-[45] mx-auto flex max-w-sm animate-toast-in items-center gap-3 rounded-2xl border border-accent-400/50 bg-ink-900/95 p-3 text-left shadow-2xl shadow-black/60 backdrop-blur"
          style={{ bottom: toastBottom }}
        >
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-accent-600 text-xl text-accent-on">♠</span>
          <span className="min-w-0 flex-1 text-sm leading-snug">
            <b>{playerById(pokerNews.t.by)?.name || pokerNews.t.byName}</b> ha aperto un tavolo di poker: «{pokerNews.t.title}», {pokerNews.t.cfg.entry ? eur(pokerNews.t.cfg.entry) : 'gratis'}
          </span>
          <span className="btn-accent btn-sm shrink-0">Siediti</span>
        </button>
      )}

      {updateReady && (
        <button
          onClick={() => location.reload()}
          className="fixed inset-x-4 top-[calc(env(safe-area-inset-top)+4.5rem)] z-[45] mx-auto flex max-w-sm animate-pop items-center gap-3 rounded-2xl border border-accent-400/60 bg-ink-900/95 p-3 text-left shadow-2xl shadow-accent-500/30 backdrop-blur"
        >
          <span className="text-2xl">🎉</span>
          <span className="min-w-0 flex-1">
            <b className="block text-sm">C’è un aggiornamento!</b>
            <span className="text-xs text-stone-400">Tocca per aggiornare e vedere le novità</span>
          </span>
          <span className="btn-accent btn-sm shrink-0">Aggiorna</span>
        </button>
      )}
    </div>
  );
}
