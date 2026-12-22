import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { MessageCircle, Mic, SendHorizontal, Trash2, Play, Pause, Loader2, X, RotateCcw } from 'lucide-react';
import { QUICK, MAX_TEXT, VOICE_KEEP_MS, sendText, sendVoice, retryMsg, voiceLoader, setChatOpen, markRead } from '../../lib/chat.js';
import {
  VOICE_MAX_S,
  VOICE_MIN_S,
  WAVE_BARS,
  micSupported,
  micError,
  startRecording,
  prepareVoice,
  playVoice,
  stopVoice,
  subscribePlayer,
  playerState,
  voiceClock,
} from '../../lib/voice.js';
import { buzz } from '../../lib/sounds.js';
import { callSnapshot } from '../../lib/call.js';
import { Avatar } from '../ui.jsx';

/** Il tasto della chat in alto al tavolo, con i messaggi non letti */
export function ChatButton({ unread, onClick }) {
  return (
    <button
      onClick={onClick}
      className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] min-[375px]:h-10 min-[375px]:w-10"
      aria-label={unread ? `Chat del tavolo: ${unread} ${unread === 1 ? 'messaggio nuovo' : 'messaggi nuovi'}` : 'Chat del tavolo'}
      title="Chat"
    >
      <MessageCircle size={19} />
      {unread > 0 && (
        <span className="absolute -right-1 -top-1 flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-hot-500 px-1 text-[10px] font-extrabold leading-none text-white ring-2 ring-ink-950">
          {unread > 9 ? '9+' : unread}
        </span>
      )}
    </button>
  );
}

/** Quanto spazio prende la tastiera (iPhone e Android la mettono sopra la pagina, senza rimpicciolirla) */
function useKeyboard() {
  const read = () => {
    const vv = typeof window !== 'undefined' && window.visualViewport;
    if (!vv) return { inset: 0, h: typeof window !== 'undefined' ? window.innerHeight : 800 };
    return { inset: Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop)), h: Math.round(vv.height) };
  };
  const [kb, setKb] = useState(read);
  useEffect(() => {
    const vv = window.visualViewport;
    if (!vv) return undefined;
    const on = () => setKb(read());
    vv.addEventListener('resize', on);
    vv.addEventListener('scroll', on);
    return () => {
      vv.removeEventListener('resize', on);
      vv.removeEventListener('scroll', on);
    };
  }, []);
  return kb;
}

const hhmm = (t) => new Date(t).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });

/** La chat del tavolo: messaggi, frasi pronte, testo e vocali */
export function ChatSheet({ chat, me, playerOf, nameOf, onClose, onNeedMe }) {
  const kb = useKeyboard();
  const list = useRef(null);
  const atEnd = useRef(true);
  const close = useRef(onClose);
  close.current = onClose;

  useEffect(() => {
    setChatOpen(true);
    const esc = (e) => e.key === 'Escape' && close.current();
    window.addEventListener('keydown', esc);
    return () => {
      setChatOpen(false);
      window.removeEventListener('keydown', esc);
    };
  }, []);

  // i messaggi nuovi sono letti (la chat è aperta) e si scende in fondo, se ero già in fondo
  const last = chat.msgs.length ? chat.msgs[chat.msgs.length - 1] : null;
  const lastKey = last ? `${last.id}:${last.state || ''}` : '';
  useEffect(() => {
    markRead();
    const el = list.current;
    if (el && atEnd.current) el.scrollTop = el.scrollHeight;
  }, [lastKey, chat.msgs.length, kb.h]);

  const onScroll = () => {
    const el = list.current;
    if (el) atEnd.current = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
  };
  const toEnd = () => {
    atEnd.current = true;
    requestAnimationFrame(() => {
      const el = list.current;
      if (el) el.scrollTop = el.scrollHeight;
    });
  };

  // sopra resta visibile un pezzo di tavolo; con la tastiera aperta si stringe
  const height = Math.min(kb.h - 12, Math.round((typeof window !== 'undefined' ? window.innerHeight : 800) * 0.72), 640);

  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center sm:items-center" role="dialog" aria-modal="true" aria-label="Chat del tavolo">
      <div className="absolute inset-0 bg-ink-950/70 backdrop-blur-sm" onClick={onClose} />
      <div
        className="relative flex w-full flex-col rounded-t-[32px] border border-white/10 bg-ink-900 shadow-2xl shadow-black animate-pop sm:max-w-lg sm:rounded-[32px]"
        style={{ height, marginBottom: kb.inset }}
      >
        <div className="mx-auto mt-2.5 h-1.5 w-10 shrink-0 rounded-full bg-white/20 sm:hidden" />
        <div className="flex shrink-0 items-center justify-between px-5 pb-1 pt-2">
          <h2 className="font-display text-2xl uppercase tracking-wide text-gradient">Chat del tavolo</h2>
          <button onClick={onClose} className="rounded-full bg-white/[0.06] p-2 text-stone-300 hover:bg-white/10" aria-label="Chiudi la chat">
            <X size={20} />
          </button>
        </div>

        <div ref={list} onScroll={onScroll} className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 pb-2 pt-1" aria-live="polite">
          {!chat.ready && !chat.msgs.length ? (
            <div className="flex h-full items-center justify-center text-stone-400">
              <Loader2 size={24} className="animate-spin" />
            </div>
          ) : !chat.msgs.length ? (
            <div className="flex h-full flex-col items-center justify-center px-6 text-center">
              <div className="text-5xl">💬</div>
              <p className="mt-2 font-display text-xl uppercase tracking-wide">Silenzio al tavolo</p>
              <p className="mt-1 text-sm text-stone-400">Rompi il ghiaccio: scrivi qualcosa, tocca una frase pronta o manda un vocale col microfono 🎤</p>
            </div>
          ) : (
            <Messages msgs={chat.msgs} me={me} playerOf={playerOf} nameOf={nameOf} />
          )}
        </div>

        {chat.error && chat.ready && <div className="mx-4 mb-1 rounded-xl bg-hot-500/15 px-3 py-1 text-center text-[11px] font-bold text-hot-400">📡 Connessione persa: riprovo da solo…</div>}

        <div className="safe-b shrink-0 border-t border-white/[0.07] px-3 pb-3 pt-2">
          {me ? (
            <Composer me={me} name={playerOf(me).name} onSent={toEnd} />
          ) : (
            <div className="flex items-center justify-between gap-3 px-1 py-1">
              <p className="text-sm text-stone-300">Per scrivere al tavolo dicci prima chi sei.</p>
              {onNeedMe && (
                <button className="btn-accent btn-sm shrink-0" onClick={onNeedMe}>
                  Chi sei?
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/** I messaggi, raggruppati per chi scrive */
function Messages({ msgs, me, playerOf, nameOf }) {
  return (
    <ul className="flex flex-col gap-1">
      {msgs.map((m, i) => {
        const prev = msgs[i - 1];
        const first = !prev || prev.pid !== m.pid || m.t - prev.t > 5 * 60000;
        const mine = m.pid === me;
        const p = playerOf(m.pid);
        // chi non è (ancora) nella lista del gruppo ha comunque il nome scritto nel messaggio
        const name = mine ? 'Tu' : p.name && p.name !== '?' ? p.name : m.name || nameOf(m.pid);
        return (
          <li key={m.id} className={`flex items-end gap-2 ${first ? 'mt-2' : ''} ${mine ? 'flex-row-reverse' : ''}`}>
            {!mine && (first ? <Avatar p={p} size={28} /> : <span className="w-7 shrink-0" />)}
            <div className={`flex min-w-0 max-w-[78%] flex-col ${mine ? 'items-end' : 'items-start'}`}>
              {first && (
                <span className="mb-0.5 px-1 text-[11px] font-bold text-stone-400">
                  {!mine && <span className="text-alt-300">{name} · </span>}
                  {hhmm(m.t)}
                </span>
              )}
              <div
                className={`rounded-2xl ${mine ? 'rounded-br-md bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on' : 'rounded-bl-md bg-white/[0.08] text-stone-100'} ${
                  m.state === 'sending' ? 'opacity-70' : ''
                } ${m.k === 'v' ? 'px-2 py-1.5' : 'px-3 py-2'}`}
              >
                {m.k === 'v' ? <Voice m={m} mine={mine} /> : <p className="whitespace-pre-wrap break-words text-[15px] leading-snug">{m.text}</p>}
              </div>
              {m.state === 'sending' && <span className="mt-0.5 px-1 text-[10px] font-bold text-stone-500">invio…</span>}
              {m.state === 'failed' && (
                <button className="mt-0.5 flex items-center gap-1 px-1 text-[11px] font-bold text-hot-400" onClick={() => retryMsg(m.id)}>
                  <RotateCcw size={12} /> Non inviato: tocca per riprovare
                </button>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

const usePlayer = () => useSyncExternalStore(subscribePlayer, playerState);

/** Un vocale: play, disegno dell'onda che si colora mentre suona, durata */
function Voice({ m, mine }) {
  const p = usePlayer();
  const on = p.id === m.id;
  const state = on ? p.state : 'idle';
  const frac = on && m.dur ? Math.min(1, p.pos / m.dur) : 0;
  const bars = (m.w || '').padEnd(WAVE_BARS, '3').slice(0, WAVE_BARS);
  const label = state === 'playing' || state === 'paused' ? voiceClock(p.pos) : voiceClock(m.dur);
  // dopo 30 giorni l'audio non c'è più (resta solo il messaggio)
  const expired = !m.local && Date.now() - m.t > VOICE_KEEP_MS;
  const tap = () => playVoice(m.id, m.dur, voiceLoader(m.id));
  return (
    <div className="flex items-center gap-2">
      <button
        onClick={tap}
        disabled={expired}
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full disabled:opacity-40 ${mine ? 'bg-black/20 text-accent-on' : 'bg-accent-500 text-accent-on'}`}
        aria-label={expired ? 'Vocale scaduto' : state === 'playing' ? 'Pausa' : `Ascolta il vocale di ${voiceClock(m.dur)}`}
      >
        {state === 'loading' ? <Loader2 size={17} className="animate-spin" /> : state === 'playing' ? <Pause size={17} fill="currentColor" /> : <Play size={17} fill="currentColor" className="translate-x-px" />}
      </button>
      <div className="flex flex-col">
        <div className="flex h-6 items-center gap-[2px]" aria-hidden="true">
          {[...bars].map((c, i) => (
            <span
              key={i}
              className={`w-[3px] rounded-full ${(i + 0.5) / WAVE_BARS <= frac ? (mine ? 'bg-black/70' : 'bg-accent-300') : mine ? 'bg-black/25' : 'bg-white/30'}`}
              style={{ height: 4 + Number(c) * 2.2 }}
            />
          ))}
        </div>
        <span className={`text-[11px] font-bold tabular-nums ${mine ? 'text-black/60' : 'text-stone-400'}`}>
          {expired ? `🎤 ${label} · scaduto` : state === 'error' ? 'Non parte: tocca di nuovo' : `🎤 ${label}`}
        </span>
      </div>
    </div>
  );
}

/** Scrivere, frasi pronte e registrazione */
function Composer({ me, name, onSent }) {
  const [text, setText] = useState('');
  const [rec, setRec] = useState(null); // { r, phase: 'asking' | 'on' }
  const [level, setLevel] = useState(0);
  const [err, setErr] = useState('');
  const [, tick] = useState(0);
  const lastSend = useRef(0);
  const recRef = useRef(null);
  recRef.current = rec;
  const who = { pid: me, name };

  // mentre si registra: il tempo che scorre
  useEffect(() => {
    if (!rec || rec.phase !== 'on') return undefined;
    const iv = setInterval(() => tick((x) => x + 1), 200);
    return () => clearInterval(iv);
  }, [rec]);

  // si esce dal tavolo o si cambia app: la registrazione si butta
  useEffect(() => {
    const away = () => document.visibilityState === 'hidden' && recRef.current && cancel();
    document.addEventListener('visibilitychange', away);
    return () => {
      document.removeEventListener('visibilitychange', away);
      if (recRef.current) recRef.current.r.cancel();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const send = (t) => {
    const now = Date.now();
    if (now - lastSend.current < 600) return false;
    if (!sendText(t, who)) return false;
    lastSend.current = now;
    setErr('');
    onSent();
    return true;
  };
  const submit = (e) => {
    e.preventDefault();
    if (send(text)) setText('');
  };

  const startRec = () => {
    setErr('');
    if (!micSupported()) {
      setErr('Da qui non si possono registrare vocali: apri l’app da Safari o Chrome.');
      return;
    }
    // in chiamata il microfono è già acceso (e su iPhone un secondo microfono spegnerebbe la chiamata)
    if (callSnapshot().status !== 'off') {
      setErr('Sei in chiamata: parla e basta, ti sentono già tutti! 📞');
      return;
    }
    stopVoice();
    let r;
    try {
      r = startRecording({ onLevel: setLevel, onMax: () => finish(r) });
    } catch (e) {
      setErr(micError(e));
      return;
    }
    setRec({ r, phase: 'asking' });
    setLevel(0);
    r.ready.then(
      () => {
        setRec((x) => (x && x.r === r ? { r, phase: 'on' } : x));
        buzz(25);
      },
      (e) => {
        setRec((x) => (x && x.r === r ? null : x));
        if (e && e.name !== 'AbortError') setErr(micError(e));
      },
    );
  };
  const cancel = () => {
    const x = recRef.current;
    recRef.current = null;
    if (x) x.r.cancel();
    setRec(null);
  };
  function finish(r) {
    const x = recRef.current;
    if (!x || x.r !== r) return;
    recRef.current = null; // subito: il limite dei 30 secondi e il tocco su "manda" possono arrivare insieme
    setRec(null);
    const { raw, rate } = r.stop();
    const v = prepareVoice(raw, rate);
    if (!v) setErr('Non ho sentito niente: controlla il microfono e riprova.');
    else if (v.dur < VOICE_MIN_S) setErr('Troppo corto: tieni il microfono acceso e parla.');
    else if (sendVoice(v, who)) {
      setErr('');
      onSent();
    }
  }

  if (rec) {
    const secs = rec.phase === 'on' ? rec.r.seconds() : 0;
    const left = Math.max(0, VOICE_MAX_S - secs);
    return (
      <div>
        <div className="flex items-center gap-2">
          <button onClick={cancel} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] text-stone-300" aria-label="Butta il vocale">
            <Trash2 size={19} />
          </button>
          <div className="flex h-11 min-w-0 flex-1 items-center gap-2 rounded-full border border-hot-500/40 bg-hot-500/10 px-3" role="status">
            <span className={`h-2.5 w-2.5 shrink-0 rounded-full bg-hot-500 ${rec.phase === 'on' ? 'animate-pulse' : 'opacity-40'}`} />
            <span className="font-display text-lg tabular-nums tracking-wide">{rec.phase === 'on' ? voiceClock(secs) : '…'}</span>
            <span className="flex h-6 min-w-0 flex-1 items-center gap-[3px] overflow-hidden" aria-hidden="true">
              {Array.from({ length: 14 }, (_, i) => (
                <span key={i} className="w-[3px] shrink-0 rounded-full bg-hot-400/80 transition-[height] duration-100" style={{ height: 3 + Math.round(level * 20 * (0.45 + 0.55 * Math.abs(Math.sin(i * 1.7 + secs * 6)))) }} />
              ))}
            </span>
            <span className="shrink-0 text-[11px] font-bold text-stone-400">{rec.phase === 'on' ? (left <= 5 ? `ancora ${Math.ceil(left)} s` : 'registro…') : 'accendo il microfono…'}</span>
          </div>
          <button
            onClick={() => finish(rec.r)}
            disabled={rec.phase !== 'on'}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow-lg shadow-accent-500/40 disabled:opacity-40"
            aria-label="Manda il vocale"
          >
            <SendHorizontal size={19} />
          </button>
        </div>
        <p className="mt-1.5 text-center text-[11px] text-stone-500">Parla pure: al massimo {VOICE_MAX_S} secondi, poi parte da solo.</p>
      </div>
    );
  }

  return (
    <div>
      <div className="-mx-3 mb-2 flex gap-1.5 overflow-x-auto px-3 pb-0.5 [scrollbar-width:none]">
        {QUICK.map((q) => (
          <button key={q} onClick={() => send(q)} className="chip shrink-0 whitespace-nowrap py-1.5 active:scale-95">
            {q}
          </button>
        ))}
      </div>
      <form onSubmit={submit} className="flex items-center gap-2">
        <button type="button" onClick={startRec} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] text-stone-200 active:scale-95" aria-label="Registra un vocale">
          <Mic size={20} />
        </button>
        <input
          className="input h-11 min-w-0 flex-1 rounded-full py-2"
          value={text}
          onChange={(e) => setText(e.target.value.slice(0, MAX_TEXT))}
          placeholder="Scrivi al tavolo…"
          maxLength={MAX_TEXT}
          enterKeyHint="send"
          autoComplete="off"
          aria-label="Messaggio"
        />
        <button
          type="submit"
          disabled={!text.trim()}
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow-lg shadow-accent-500/40 disabled:opacity-40 disabled:shadow-none"
          aria-label="Invia"
        >
          <SendHorizontal size={19} />
        </button>
      </form>
      {err && <p className="mt-2 text-center text-xs font-bold text-hot-400">{err}</p>}
    </div>
  );
}
