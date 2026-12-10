import { useEffect, useState } from 'react';
import { CalendarDays, Trophy, Skull, Timer as TimerIcon, Calculator, Settings as Cog, Cloud, CloudOff, CloudAlert, RefreshCw } from 'lucide-react';
import { useStore } from './lib/store.jsx';
import NextNight from './components/NextNight.jsx';
import Standings from './components/Standings.jsx';
import Shame from './components/Shame.jsx';
import Timer from './components/Timer.jsx';
import Settle from './components/Settle.jsx';
import Settings from './components/Settings.jsx';
import ResultForm from './components/ResultForm.jsx';
import Gufa from './components/Gufa.jsx';
import Modal from './components/Modal.jsx';
import { Avatar } from './components/ui.jsx';

const TABS = [
  { id: 'home', label: 'Serata', icon: CalendarDays },
  { id: 'rank', label: 'Classifica', icon: Trophy },
  { id: 'shame', label: 'Ignorante', icon: Skull },
  { id: 'timer', label: 'Timer', icon: TimerIcon },
  { id: 'settle', label: 'Conti', icon: Calculator },
];

export default function App() {
  const { players, me, setMe, addPlayer, sync, syncEnabled, syncNow, playerById } = useStore();
  const [tab, setTab] = useState(() => localStorage.getItem('bisca.v1.tab') || 'home');
  const [results, setResults] = useState(null); // null | { night? }
  const [settings, setSettings] = useState(false);
  const [gufa, setGufa] = useState(null);
  const [whoAmI, setWhoAmI] = useState(false);
  const [newName, setNewName] = useState('');

  useEffect(() => localStorage.setItem('bisca.v1.tab', tab), [tab]);

  const mePlayer = me ? playerById(me) : null;
  const SyncIcon = !syncEnabled ? CloudOff : sync.status === 'error' ? CloudAlert : sync.status === 'syncing' ? RefreshCw : Cloud;

  return (
    <div className="mx-auto flex min-h-dvh max-w-lg flex-col">
      <header className="safe-t sticky top-0 z-30 border-b border-gold-500/20 bg-ink-950/90 backdrop-blur">
        <div className="flex items-center justify-between px-4 py-3">
          <div>
            <h1 className="font-display text-xl font-black leading-none tracking-wider text-gold-400">♠ BISCA CLANDESTINA</h1>
            <p className="mt-0.5 text-[10px] uppercase tracking-[0.3em] text-stone-500">Il tavolo non perdona</p>
          </div>
          <div className="flex items-center gap-1.5">
            <button
              onClick={() => (syncEnabled ? syncNow() : setSettings(true))}
              className={`rounded-full p-2 ${!syncEnabled ? 'text-stone-500' : sync.status === 'error' ? 'text-blood-400' : 'text-emerald-400'}`}
              aria-label="Stato sincronizzazione"
              title={!syncEnabled ? 'Solo locale: configura la sync' : sync.error || 'Sincronizzato'}
            >
              <SyncIcon size={18} className={sync.status === 'syncing' ? 'animate-spin' : ''} />
            </button>
            <button onClick={() => setWhoAmI(true)} className="rounded-full border border-gold-500/40 p-0.5" aria-label="Chi sei">
              {mePlayer ? <Avatar p={mePlayer} size={30} /> : <span className="flex h-[30px] w-[30px] items-center justify-center text-sm">❓</span>}
            </button>
            <button onClick={() => setSettings(true)} className="rounded-full p-2 text-stone-300" aria-label="Impostazioni"><Cog size={20} /></button>
          </div>
        </div>
      </header>

      <main className="flex-1 px-4 pb-28 pt-4">
        {tab === 'home' && <NextNight onResults={() => setResults({})} onNeedMe={() => setWhoAmI(true)} />}
        {tab === 'rank' && <Standings onGufa={setGufa} onResults={() => setResults({})} onEditNight={(night) => setResults({ night })} />}
        {tab === 'shame' && <Shame onGufa={setGufa} />}
        {tab === 'timer' && <Timer />}
        {tab === 'settle' && <Settle />}
      </main>

      <nav className="safe-b fixed inset-x-0 bottom-0 z-30 border-t border-gold-500/20 bg-ink-950/95 backdrop-blur">
        <div className="mx-auto grid max-w-lg grid-cols-5">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => setTab(id)} className={`flex flex-col items-center gap-0.5 py-2.5 text-[10px] font-bold uppercase tracking-wide transition ${tab === id ? 'text-gold-400' : 'text-stone-500'}`}>
              <Icon size={22} strokeWidth={tab === id ? 2.5 : 1.8} />
              {label}
            </button>
          ))}
        </div>
      </nav>

      {results && <ResultForm night={results.night} onClose={() => setResults(null)} />}
      {settings && <Settings onClose={() => setSettings(false)} />}
      {gufa && <Gufa player={gufa} onClose={() => setGufa(null)} />}

      {whoAmI && (
        <Modal title="Chi sei?" onClose={() => setWhoAmI(false)}>
          <p className="mb-3 text-sm text-stone-400">Scegli il tuo nome per confermare presenze e portare roba. Lo ricorderò su questo telefono.</p>
          <div className="flex flex-wrap gap-2">
            {players.map((p) => (
              <button key={p.id} className={`chip !py-2 !text-sm ${me === p.id ? 'border-gold-500 bg-gold-500/15 text-gold-300' : ''}`} onClick={() => { setMe(p.id); setWhoAmI(false); }}>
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
            <button className="btn-gold">Entra</button>
          </form>
        </Modal>
      )}
    </div>
  );
}
