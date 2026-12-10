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
  const pct = Math.min(100, Math.max(0, 100 - (remaining / len) * 100));
  const low = remaining < 60000 && t.running;

  return (
    <div className="space-y-4">
      <section className="card-felt text-center">
        <div className="text-[11px] font-bold uppercase tracking-[0.3em] text-gold-400">Livello {t.idx + 1} / {t.levels.length}</div>
        <div className={`my-1 font-display text-[5.5rem] font-black leading-none tabular-nums ${low ? 'text-blood-400' : 'text-white'}`}>{mmss(remaining)}</div>
        <div className="mx-auto h-2 max-w-xs overflow-hidden rounded-full bg-black/40">
          <div className="h-full bg-gold-500 transition-all" style={{ width: `${pct}%` }} />
        </div>
        <div className="mt-4 font-display text-3xl font-bold text-gold-300">{sb} <span className="text-stone-400">/</span> {bb}</div>
        <div className="mt-1 text-xs text-stone-300">{nextL ? `Prossimo: ${nextL[0]} / ${nextL[1]}` : 'Ultimo livello: finalissima!'}</div>

        <div className="mt-5 flex items-center justify-center gap-3">
          <button className="btn-ghost !p-3" onClick={() => goto(t.idx - 1)} aria-label="Livello precedente"><SkipBack /></button>
          <button className={`!rounded-full !p-5 ${t.running ? 'btn-red' : 'btn-gold'}`} onClick={toggle} aria-label={t.running ? 'Pausa' : 'Avvia'}>{t.running ? <Pause size={30} /> : <Play size={30} />}</button>
          <button className="btn-ghost !p-3" onClick={() => goto(t.idx + 1)} aria-label="Livello successivo"><SkipForward /></button>
        </div>
        <div className="mt-3 flex justify-center gap-2">
          <button className="btn-ghost btn-sm" onClick={resetLevel}><RotateCcw size={14} /> Riavvia livello</button>
          <button className="btn-ghost btn-sm" onClick={() => { setMute(!mute); setMuted(!mute); }}>{mute ? <VolumeX size={14} /> : <Volume2 size={14} />} {mute ? 'Muto' : 'Audio'}</button>
          <button className="btn-ghost btn-sm" onClick={() => setCfg(true)}><Settings2 size={14} /> Bui</button>
        </div>
      </section>

      <button className="btn-red w-full !py-5 !text-2xl font-display tracking-widest" onClick={allIn}>🔥 ALL-IN 🔥</button>

      <section className="card">
        <h3 className="h-title mb-2">Suono a cambio livello</h3>
        <div className="flex flex-wrap gap-2">
          {Object.entries(SOUNDS).filter(([k]) => k !== 'beep').map(([k, s]) => (
            <button key={k} className={`chip !py-1.5 !text-sm ${t.levelSound === k ? 'border-gold-500 bg-gold-500/15 text-gold-300' : ''}`} onClick={() => { unlockAudio(); play(k); setT({ ...t, levelSound: k }); }}>
              {s.emoji} {s.label}
            </button>
          ))}
        </div>
      </section>

      {flash && (
        <div className={`pointer-events-none fixed inset-0 z-[70] flex animate-flash flex-col items-center justify-center ${flash.red ? 'bg-blood-600/90' : 'bg-felt-900/90'}`}>
          <div className="animate-pop font-display text-7xl font-black text-gold-300 drop-shadow-lg">{flash.title}</div>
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
              <button className="p-1 text-stone-500 hover:text-blood-400" onClick={() => setLevels((ls) => ls.filter((_, k) => k !== i))} disabled={levels.length < 2}><Trash2 size={16} /></button>
            </div>
          ))}
        </div>
        <button className="btn-ghost btn-sm" onClick={() => { const last = levels[levels.length - 1]; setLevels([...levels, [String(Number(last[0]) * 2), String(Number(last[1]) * 2)]]); }}><Plus size={14} /> Aggiungi livello</button>
        <button
          className="btn-gold w-full"
          onClick={() => onSave({ minutes: Math.max(1, parseInt(minutes) || 15), levels: levels.map(([a, b]) => [Number(a) || 0, Number(b) || 0]) })}
        >
          Salva e riparti da livello 1
        </button>
      </div>
    </Modal>
  );
}
