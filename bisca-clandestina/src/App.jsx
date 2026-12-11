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
import Modal from './components/Modal.jsx';
import { Avatar } from './components/ui.jsx';

const TABS = [
  { id: 'home', label: 'Serata', icon: CalendarDays },
  { id: 'rank', label: 'Classifica', icon: Trophy },
  { id: 'timer', label: 'Timer', icon: TimerIcon },
];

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
  const { players, me, setMe, addPlayer, sync, syncEnabled, syncNow, playerById } = useStore();
  const [tab, setTab] = useState(() => {
    const t = localStorage.getItem('bisca.v1.tab');
    return TABS.some((x) => x.id === t) ? t : 'home'; // schede vecchie (ignorante/conti) -> home
  });
  const [results, setResults] = useState(null); // null | { night? }
  const [settings, setSettings] = useState(false);
  const [gufa, setGufa] = useState(null);
  const [whoAmI, setWhoAmI] = useState(false);
  const [newName, setNewName] = useState('');
  // la guida si apre da sola la prima volta su ogni telefono
  const [tutorial, setTutorial] = useState(() => {
    try {
      return !localStorage.getItem('bisca.v1.tutorial');
    } catch {
      return false;
    }
  });
  const closeTutorial = () => {
    try {
      localStorage.setItem('bisca.v1.tutorial', '1');
    } catch {
      /* ignore */
    }
    setTutorial(false);
  };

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
              <button onClick={() => setWhoAmI(true)} className="rounded-full ring-2 ring-accent-400/70" aria-label="Chi sei">
                {mePlayer ? <Avatar p={mePlayer} size={40} /> : <span className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 text-base">❓</span>}
              </button>
              <button onClick={() => setSettings(true)} className={`${round} text-stone-200`} aria-label="Impostazioni"><Cog size={18} /></button>
            </div>
          </div>
        </header>

        <main className="flex-1 px-4 pb-36 pt-2">
          {tab === 'home' && <NextNight onResults={() => setResults({})} onNeedMe={() => setWhoAmI(true)} onHelp={() => setTutorial(true)} />}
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
      {settings && <Settings onClose={() => setSettings(false)} onHelp={() => { setSettings(false); setTutorial(true); }} />}
      {gufa && <Gufa player={gufa} onClose={() => setGufa(null)} />}
      {tutorial && <Tutorial hasName={!!me} onClose={closeTutorial} onName={() => { closeTutorial(); setWhoAmI(true); }} />}

      {whoAmI && (
        <Modal title="Chi sei?" onClose={() => setWhoAmI(false)}>
          <p className="mb-3 text-sm text-stone-400">Se il tuo nome c'è già, toccalo. Se non c'è, scrivilo qui sotto e premi <b className="text-stone-200">Entra</b>. Il telefono se lo ricorda.</p>
          <div className="flex flex-wrap gap-2">
            {players.map((p) => (
              <button key={p.id} className={`chip !py-2 !text-sm ${me === p.id ? 'border-accent-400 bg-accent-500/20 text-accent-300' : ''}`} onClick={() => { setMe(p.id); setWhoAmI(false); }}>
                {p.emoji} {p.name}
              </button>
            ))}
          </div>
          <form
            className="mt-4 flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              if (!newName.trim()) return;
              setMe(addPlayer(newName, ['🦈', '🐺', '🎩', '🦊', '🐍', '🤡', '🐷', '🦁'][Math.floor(Math.random() * 8)]));
              setNewName('');
              setWhoAmI(false);
            }}
          >
            <input className="input" placeholder="Non ci sono? Scrivi il tuo nome" value={newName} onChange={(e) => setNewName(e.target.value)} maxLength={20} />
            <button className="btn-accent">Entra</button>
          </form>
        </Modal>
      )}
    </div>
  );
}
