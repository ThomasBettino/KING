import { useEffect, useState } from 'react';
import { CalendarDays, Trophy, Timer as TimerIcon, Settings as Cog, Cloud, CloudOff, CloudAlert, RefreshCw } from 'lucide-react';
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
import { onboardingNeeded } from './lib/onboarding.js';
import { CHANGELOG, LATEST, unseenSince } from './lib/changelog.js';
import { newerBuildAvailable } from './lib/update.js';
import { Avatar } from './components/ui.jsx';

const TABS = [
  { id: 'home', label: 'Serata', icon: CalendarDays },
  { id: 'rank', label: 'Classifica', icon: Trophy },
  { id: 'timer', label: 'Timer', icon: TimerIcon },
];

const LS_TUTORIAL = 'bisca.v1.tutorial';
const LS_SEEN = 'bisca.v1.seen'; // ultima versione delle novità già vista
const LS_ASKED_PHOTO = 'bisca.v1.askedPhoto'; // la foto l'abbiamo già chiesta (una volta basta)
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
    <div className="scene-layer l-timer" />
    <div className="scene-suits" />
    <div className="scene-vignette" />
  </div>
);

export default function App() {
  const { me, sync, syncEnabled, syncNow, playerById } = useStore();
  const [tab, setTab] = useState(() => {
    const t = localStorage.getItem('bisca.v1.tab');
    return TABS.some((x) => x.id === t) ? t : 'home'; // schede vecchie (ignorante/conti) -> home
  });
  const [results, setResults] = useState(null); // null | { night? }
  const [settings, setSettings] = useState(false);
  const [gufa, setGufa] = useState(null);
  const [whoAmI, setWhoAmI] = useState(false);
  // al primo avvio: registrazione (nome + foto); a chi è registrato senza foto la chiediamo una volta
  const [onboard, setOnboard] = useState(() => onboardingNeeded({ mePlayer: me ? playerById(me) : null, askedPhoto: !!lsGet(LS_ASKED_PHOTO) }));
  // poi la guida, che si apre da sola la prima volta su ogni telefono...
  const [tutorial, setTutorial] = useState(() => !lsGet(LS_TUTORIAL));
  // ...poi, a ogni aggiornamento, il pop-up con le novità non ancora viste
  const [news, setNews] = useState(() => (lsGet(LS_TUTORIAL) ? { list: unseenSince(lsGet(LS_SEEN)), all: false } : null));
  const [install, setInstall] = useState(false);
  const [updateReady, setUpdateReady] = useState(false);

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
    if (a === 'profile') setWhoAmI(true);
    if (a === 'install') setInstall(true);
    if (a === 'tutorial') setTutorial(true);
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
              <h1 className="font-display text-[1.9rem] uppercase leading-none tracking-wide">
                I <span className="text-gradient">Ludopatici</span>
              </h1>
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

        <main className="flex-1 px-4 pb-36 pt-2">
          {tab === 'home' && <NextNight onResults={() => setResults({})} onNeedMe={() => setWhoAmI(true)} onHelp={() => setTutorial(true)} onInstall={() => setInstall(true)} />}
          {tab === 'rank' && <Standings onGufa={setGufa} onResults={() => setResults({})} onEditNight={(night) => setResults({ night })} />}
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
                  <Icon size={20} strokeWidth={on ? 2.6 : 2} />
                  {on && label}
                </button>
              );
            })}
          </div>
        </nav>
      </div>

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
