import { useCallback, useEffect, useRef, useState } from 'react';
import { Play, Pause, SkipForward, SkipBack, RotateCcw, Settings2, Volume2, VolumeX, Plus, Trash2 } from 'lucide-react';
import { SOUNDS, play, buzz, setMuted, isMuted, unlockAudio } from '../lib/sounds.js';
import Modal from './Modal.jsx';

const LS = 'bisca.v1.timer';
const DEFAULT = {
  levels: [[25, 50], [50, 100], [75, 150], [100, 200], [150, 300], [200, 400], [300, 600], [400, 800], [500, 1000], [750, 1500], [1000, 2000]],
  minutes: 15,
  levelSound: 'cash',
  idx: 0,
  running: false,
  endAt: 0,
  remaining: 15 * 60000,
};

const load = () => {
  try {
    const s = JSON.parse(localStorage.getItem(LS));
    return s ? { ...DEFAULT, ...s } : DEFAULT;
  } catch {
    return DEFAULT;
  }
};
const mmss = (ms) => {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
};

export default function Timer() {
  const [t, setT] = useState(load);
  const [, force] = useState(0);
  const [mute, setMute] = useState(isMuted());
  const [cfg, setCfg] = useState(false);
  const [flash, setFlash] = useState(null);
  const tRef = useRef(t);
  tRef.current = t;
  const lastBeep = useRef(-1);

  useEffect(() => {
    localStorage.setItem(LS, JSON.stringify(t));
  }, [t]);

  const len = t.minutes * 60000;
  const remaining = t.running ? Math.max(0, t.endAt - Date.now()) : t.remaining;

  // tick: avanza i livelli, anche se la scheda era in background
  useEffect(() => {
    if (!t.running) return;
    const iv = setInterval(() => {
      const s = tRef.current;
      if (!s.running) return;
      let { idx, endAt } = s;
      const nowMs = Date.now();
      let changed = false;
      while (nowMs >= endAt && idx < s.levels.length - 1) {
        idx++;
        endAt += s.minutes * 60000;
        changed = true;
      }
      if (nowMs >= endAt && idx >= s.levels.length - 1) {
        // ultimo livello terminato
        setT({ ...s, running: false, remaining: 0 });
        play(s.levelSound);
        buzz([300, 100, 300]);
        setFlash({ title: 'TEMPO!', sub: 'Livello finale concluso' });
        return;
      }
      if (changed) {
        setT({ ...s, idx, endAt });
        play(s.levelSound);
        buzz([200, 80, 200]);
        setFlash({ title: 'BUI SU!', sub: `${s.levels[idx][0]} / ${s.levels[idx][1]}` });
      }
      const left = Math.ceil((endAt - nowMs) / 1000);
      if (left <= 3 && left >= 1 && lastBeep.current !== left) {
        lastBeep.current = left;
        play('beep');
      }
      force((x) => x + 1);
    }, 250);
    return () => clearInterval(iv);
  }, [t.running]);

  useEffect(() => {
    if (!flash) return;
    const h = setTimeout(() => setFlash(null), 1800);
    return () => clearTimeout(h);
  }, [flash]);

  // schermo sempre acceso mentre il timer gira
  useEffect(() => {
    let lock;
    if (t.running && 'wakeLock' in navigator) navigator.wakeLock.request('screen').then((l) => (lock = l)).catch(() => {});
    return () => lock && lock.release().catch(() => {});
  }, [t.running]);

  const toggle = () => {
    unlockAudio();
    setT((s) => (s.running ? { ...s, running: false, remaining: Math.max(0, s.endAt - Date.now()) } : { ...s, running: true, endAt: Date.now() + (s.remaining || s.minutes * 60000) }));
  };
  const goto = useCallback((idx) =>
    setT((s) => {
      const i = Math.min(s.levels.length - 1, Math.max(0, idx));
      return { ...s, idx: i, remaining: s.minutes * 60000, endAt: Date.now() + s.minutes * 60000 };
    }), []);
  const resetLevel = () => setT((s) => ({ ...s, remaining: s.minutes * 60000, endAt: Date.now() + s.minutes * 60000 }));
  const allIn = () => {
    unlockAudio();
    play('allin');
    buzz([100, 50, 100, 50, 300]);
    setFlash({ title: 'ALL-IN!', sub: '🔥 Tutti zitti 🔥', red: true });
  };

  const [sb, bb] = t.levels[t.idx];
  const nextL = t.levels[t.idx + 1];
  const frac = Math.min(1, Math.max(0, remaining / len));
  const low = remaining < 60000 && t.running;
  const R = 128;
  const C = 2 * Math.PI * R;
  const [mm, ss] = mmss(remaining).split(':');

  return (
    <div className="space-y-5">
      <section className="card flex flex-col items-center !py-6">
        <div className="relative h-[300px] w-[300px]">
          <svg viewBox="0 0 300 300" className="absolute inset-0 -rotate-90" aria-hidden="true">
            <defs>
              <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor={`rgb(var(--${low ? 'hot-400' : 'accent-400'}))`} />
                <stop offset="100%" stopColor={`rgb(var(--${low ? 'hot-600' : 'alt-400'}))`} />
              </linearGradient>
            </defs>
            <circle cx="150" cy="150" r={R} fill="none" stroke="rgb(255 255 255 / 0.07)" strokeWidth="14" />
            <circle
              cx="150" cy="150" r={R} fill="none" stroke="url(#ring)" strokeWidth="14" strokeLinecap="round"
              strokeDasharray={C} strokeDashoffset={C * (1 - frac)}
              style={{ transition: 'stroke-dashoffset .25s linear', filter: 'drop-shadow(0 0 8px rgb(var(--accent-500) / .7))' }}
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <div className="font-display text-xs uppercase tracking-[0.4em] text-alt-300">Livello {t.idx + 1}/{t.levels.length}</div>
            <div className={`mt-1 font-display text-[5.2rem] leading-none ${low ? 'text-hot-400' : 'text-white'}`} style={{ textShadow: '0 0 28px rgb(var(--accent-500) / .55)' }}>
              {[...mm].map((c, i) => <span key={`m${i}`} className="digit">{c}</span>)}
              <span className="colon">:</span>
              {[...ss].map((c, i) => <span key={`s${i}`} className="digit">{c}</span>)}
            </div>
            <div className="mt-2 rounded-full bg-white/10 px-4 py-1 font-display text-2xl tracking-wide text-accent-300">{sb} / {bb}</div>
            <div className="mt-2 text-xs font-bold text-stone-400">{nextL ? `Poi ${nextL[0]} / ${nextL[1]}` : 'Ultimo livello: finalissima!'}</div>
          </div>
        </div>

        <div className="mt-4 flex items-center justify-center gap-4">
          <button className="btn-ghost !p-3.5" onClick={() => goto(t.idx - 1)} aria-label="Livello precedente"><SkipBack size={20} /></button>
          <button className={`!rounded-full !p-6 ${t.running ? 'btn-hot' : 'btn-accent'}`} onClick={toggle} aria-label={t.running ? 'Pausa' : 'Avvia'}>{t.running ? <Pause size={30} /> : <Play size={30} />}</button>
          <button className="btn-ghost !p-3.5" onClick={() => goto(t.idx + 1)} aria-label="Livello successivo"><SkipForward size={20} /></button>
        </div>
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          <button className="btn-ghost btn-sm" onClick={resetLevel}><RotateCcw size={14} /> Riavvia livello</button>
          <button className="btn-ghost btn-sm" onClick={() => { setMute(!mute); setMuted(!mute); }}>{mute ? <VolumeX size={14} /> : <Volume2 size={14} />} {mute ? 'Muto' : 'Audio'}</button>
          <button className="btn-ghost btn-sm" onClick={() => setCfg(true)}><Settings2 size={14} /> Bui</button>
        </div>
      </section>

      <button className="btn-hot w-full animate-glow !py-5 font-display text-3xl uppercase tracking-[0.2em]" onClick={allIn}>🔥 All-in 🔥</button>

      <section className="card">
        <h3 className="h-title">Suono a cambio livello</h3>
        <div className="flex flex-wrap gap-2">
          {Object.entries(SOUNDS).filter(([k]) => k !== 'beep').map(([k, s]) => (
            <button key={k} className={`chip !py-2 !text-sm ${t.levelSound === k ? '!border-accent-400 !bg-accent-500/20 text-accent-300' : ''}`} onClick={() => { unlockAudio(); play(k); setT({ ...t, levelSound: k }); }}>
              {s.emoji} {s.label}
            </button>
          ))}
        </div>
      </section>

      {flash && (
        <div className={`pointer-events-none fixed inset-0 z-[70] flex animate-flash flex-col items-center justify-center ${flash.red ? 'bg-hot-600/90' : 'bg-brand-900/90'}`}>
          <div className="animate-pop font-display text-8xl uppercase text-white drop-shadow-lg">{flash.title}</div>
          <div className="mt-2 text-2xl font-bold text-white">{flash.sub}</div>
        </div>
      )}

      {cfg && <LevelsEditor t={t} onClose={() => setCfg(false)} onSave={(n) => { setT({ ...t, ...n, running: false, idx: 0, remaining: n.minutes * 60000 }); setCfg(false); }} />}
    </div>
  );
}

function LevelsEditor({ t, onClose, onSave }) {
  const [levels, setLevels] = useState(t.levels.map((l) => [...l]));
  const [minutes, setMinutes] = useState(String(t.minutes));
  const set = (i, j, v) => setLevels((ls) => ls.map((l, k) => (k === i ? l.map((x, m) => (m === j ? v : x)) : l)));
  return (
    <Modal title="Struttura dei bui" onClose={onClose}>
      <div className="space-y-3">
        <div>
          <label className="label">Minuti per livello</label>
          <input inputMode="numeric" className="input" value={minutes} onChange={(e) => setMinutes(e.target.value)} />
        </div>
        <div className="space-y-2">
          {levels.map((l, i) => (
            <div key={i} className="flex items-center gap-2">
              <span className="w-6 text-right text-xs text-stone-500">{i + 1}</span>
              <input inputMode="numeric" className="input" value={l[0]} onChange={(e) => set(i, 0, e.target.value)} aria-label="Small blind" />
              <span className="text-stone-500">/</span>
              <input inputMode="numeric" className="input" value={l[1]} onChange={(e) => set(i, 1, e.target.value)} aria-label="Big blind" />
              <button className="p-1 text-stone-500 hover:text-hot-400" onClick={() => setLevels((ls) => ls.filter((_, k) => k !== i))} disabled={levels.length < 2}><Trash2 size={16} /></button>
            </div>
          ))}
        </div>
        <button className="btn-ghost btn-sm" onClick={() => { const last = levels[levels.length - 1]; setLevels([...levels, [String(Number(last[0]) * 2), String(Number(last[1]) * 2)]]); }}><Plus size={14} /> Aggiungi livello</button>
        <button
          className="btn-accent w-full"
          onClick={() => onSave({ minutes: Math.max(1, parseInt(minutes) || 15), levels: levels.map(([a, b]) => [Number(a) || 0, Number(b) || 0]) })}
        >
          Salva e riparti da livello 1
        </button>
      </div>
    </Modal>
  );
}
