import { useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import { ArrowLeft, BookOpen, Coffee, Hand, Play, LogOut, Ban, KeyRound, Share2, X, Crown, Trophy, Eye, EllipsisVertical, Users, Loader2, Martini, Undo2 } from 'lucide-react';
import { useStore } from '../../lib/store.jsx';
import { TableClient } from '../../lib/poker/client.js';
import { usePokerRoom } from '../../lib/poker/room.js';
import { ledger } from '../../lib/poker/ledger.js';
import { legal, levelInfo, buildPots, prizeTable, pool, nextSys, askWindow, PAYOUTS, SPEEDS, REBUY_MS, T } from '../../lib/poker/engine.js';
import { bestHand } from '../../lib/poker/cards.js';
import { inviteLink } from '../../lib/remote.js';
import { play, buzz, unlockAudio } from '../../lib/sounds.js';
import { eur, waUrl } from '../../lib/util.js';
import { Avatar } from '../ui.jsx';
import { PlayingCard, HoleMini, ChipStack, ChipPile, Chip, CHIP_VALUES } from './Cards.jsx';
import { chips, chipsShort, moveLabel, clock, MEDAL } from './format.js';
import Rules from './Rules.jsx';
import { tableLayout } from './layout.js';
import { usePresence, presenceOf, serverNow, drinkById } from '../../lib/presence.js';
import { DrinkArt, BarSheet } from '../Drinks.jsx';
import { Dot } from '../Online.jsx';
import { useTableChat, unreadOf } from '../../lib/chat.js';
import { voiceClock } from '../../lib/voice.js';
import { ChatButton, ChatSheet } from './Chat.jsx';
import { useCall, useCallRoster } from '../../lib/call.js';
import { CallButton, CallSheet, MicToggle, VoiceMark, TalkRing, callAt, useCallToasts } from './Call.jsx';
import { settleState } from '../../lib/poker/settle.js';
import { quickBets, betKind } from '../../lib/poker/bets.js';
import { TableSettle } from './Settle.jsx';

/* ───────────── collegamento al tavolo ───────────── */

function useTable(cfg, tid, me) {
  const ref = useRef(null);
  if (!ref.current || ref.current.tid !== tid || ref.current.me !== me) ref.current = new TableClient(cfg, tid, me);
  const c = ref.current;
  useSyncExternalStore(c.subscribe, c.getVersion);
  useEffect(() => {
    c.start();
    return () => c.stop();
  }, [c]);
  return c;
}

function useTick(ms) {
  const [, set] = useState(0);
  useEffect(() => {
    const iv = setInterval(() => set((x) => x + 1), ms);
    return () => clearInterval(iv);
  }, [ms]);
}

/** Link da mandare su WhatsApp: apre l'app (e collega il gruppo) direttamente su questo tavolo */
export const tableLink = (cfg, tid) => `${inviteLink(cfg)}&poker=${encodeURIComponent(tid)}`;

/* ───────────── pagina del tavolo ───────────── */

export default function PokerTable({ tid, onClose, onNeedMe }) {
  const { cfg, me, playerById, syncEnabled } = useStore();
  const c = useTable(cfg, tid, me);
  useTick(250);
  const s = c.s;
  const now = c.now();
  const [menu, setMenu] = useState(false);
  const [rules, setRules] = useState(false);
  const [bar, setBar] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [callOpen, setCallOpen] = useState(false);
  const [toasts, setToasts] = useState([]);
  // chi è online e cosa beve (al tavolo si controlla spesso)
  const pres = usePresence(6000);
  const pnow = serverNow();
  const presOf = (pid) => presenceOf(pres, pid, pnow);
  const myDrink = me ? presOf(me).drink : null;

  const playerOf = (pid) => playerById(pid) || { name: s.ps.find((p) => p.pid === pid)?.name || '?', emoji: '🃏' };
  const nameOf = (pid) => (pid === me ? 'Tu' : playerById(pid)?.name || s.ps.find((p) => p.pid === pid)?.name || s.byName || '?');
  const toast = (text, tone = 'info', onTap = null) => {
    const id = Math.random();
    setToasts((t) => [...t.slice(-2), { id, text, tone, onTap }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), onTap ? 5000 : 3800);
  };
  const run = async (fn) => {
    unlockAudio();
    try {
      await fn();
    } catch (e) {
      toast(e.message || 'Qualcosa è andato storto', 'bad');
    }
  };

  // la chat del tavolo (scritta e vocale)
  const chat = useTableChat(cfg, tid, syncEnabled && c.loaded && s.status !== 'none');
  const unread = chatOpen ? 0 : unreadOf(chat.msgs, me, chat.readAt);

  // la chiamata del tavolo: chi c'è dentro, e se ci sono anch'io (la chiamata vive anche fuori dal tavolo)
  const callOn = syncEnabled && c.loaded && s.status !== 'none';
  const roster = useCallRoster(cfg, tid, callOn);
  const callNow = useCall();
  const { here: inCall, joining: callJoining, elsewhere: callElsewhere } = callAt(callNow, cfg, tid);
  const voiceOf = (pid) => {
    if (inCall) {
      const p = callNow.peers.find((x) => x.pid === pid);
      return p ? { talking: p.talking, mute: p.mute } : null;
    }
    const e = roster.list.find((x) => x.pid === pid);
    return e ? { talking: false, mute: e.mute } : null;
  };

  useTableEvents(c, me, nameOf, toast, now);
  useCallToasts({ call: callNow, roster, here: inCall, me, nameOf, toast, onOpen: () => setCallOpen(true) });
  useDrinkToasts(s, me, pres, nameOf, toast);
  useChatToasts(chat, me, chatOpen, (pid, m) => (pid === me ? 'Tu' : playerById(pid)?.name || m.name || nameOf(pid)), toast, () => setChatOpen(true));

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  const lv = levelInfo(s, now);
  const cfgT = s.cfg;
  const seated = s.ps.find((p) => p.pid === me);
  let sub = '';
  if (s.status === 'open') sub = `In attesa · ${s.ps.length}/${cfgT.seats} seduti · ingresso ${eur(cfgT.entry)}`;
  else if (s.status === 'running') sub = `Livello ${lv.level + 1} · bui ${chipsShort(lv.blinds[0])}/${chipsShort(lv.blinds[1])}${lv.msLeft ? ` · salgono tra ${clock(lv.msLeft)}` : ''}`;
  else if (s.status === 'done') sub = 'Partita finita';
  else if (s.status === 'cancelled') sub = 'Tavolo annullato';

  return (
    <div className="fixed inset-0 z-50 flex flex-col overflow-hidden bg-ink-950" role="dialog" aria-modal="true" aria-label="Tavolo di poker">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(90%_60%_at_50%_35%,rgb(var(--brand-800)/0.55),transparent_75%)]" />
      <header className="safe-t relative z-20 flex items-center gap-1.5 px-3 pb-1 pt-2 min-[375px]:gap-2">
        <button onClick={onClose} className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] min-[375px]:h-10 min-[375px]:w-10" aria-label="Torna ai tavoli">
          <ArrowLeft size={19} />
        </button>
        <div className="min-w-0 flex-1 text-center">
          <div className="truncate font-display text-xl uppercase leading-tight tracking-wide">{cfgT?.title || 'Tavolo'}</div>
          <div className="truncate text-[11px] font-bold text-stone-400">{sub}</div>
        </div>
        {callOn && <CallButton roster={roster} here={inCall} joining={callJoining} elsewhere={callElsewhere} onClick={() => setCallOpen(true)} />}
        {c.loaded && s.status !== 'none' && <ChatButton unread={unread} onClick={() => setChatOpen(true)} />}
        <button onClick={() => setBar(true)} className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] min-[375px]:h-10 min-[375px]:w-10" aria-label="Bar: ordina da bere" title="Bar">
          {myDrink ? <DrinkArt id={myDrink.id} size={28} /> : <Martini size={18} />}
        </button>
        <button onClick={() => setMenu(true)} className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] min-[375px]:h-10 min-[375px]:w-10" aria-label="Menu del tavolo">
          <EllipsisVertical size={19} />
        </button>
      </header>

      {c.error && c.loaded && (
        <div className="relative z-20 mx-3 mt-1 rounded-xl bg-hot-500/15 px-3 py-1.5 text-center text-xs font-bold text-hot-400">📡 {c.error === 'Connessione assente' ? 'Connessione persa: riprovo da solo…' : c.error}</div>
      )}

      <div className="pointer-events-none absolute inset-x-0 top-[calc(env(safe-area-inset-top)+4.2rem)] z-40 flex flex-col items-center gap-1.5 px-4">
        {toasts.map((t) => {
          const cls = `max-w-sm animate-toast-in rounded-2xl px-3.5 py-2 text-center text-sm font-bold shadow-xl shadow-black/50 backdrop-blur ${t.tone === 'bad' ? 'bg-hot-600/90 text-white' : 'bg-ink-800/95 text-stone-100 ring-1 ring-white/10'}`;
          return t.onTap ? (
            <button
              key={t.id}
              className={`pointer-events-auto ${cls}`}
              onClick={() => {
                setToasts((x) => x.filter((y) => y.id !== t.id));
                t.onTap();
              }}
            >
              {t.text}
            </button>
          ) : (
            <div key={t.id} className={cls}>
              {t.text}
            </div>
          );
        })}
      </div>

      {!c.loaded ? (
        <Center>{c.missing ? <MissingSql /> : <Loading text={c.error ? 'Non riesco a collegarmi… riprovo' : 'Mi siedo al tavolo…'} />}</Center>
      ) : s.status === 'none' ? (
        <Center>
          <div className="text-5xl">🕳️</div>
          <p className="mt-3 font-display text-2xl uppercase">Tavolo non trovato</p>
          <button className="btn-ghost mt-4" onClick={onClose}>Torna ai tavoli</button>
        </Center>
      ) : s.status === 'open' ? (
        <WaitingRoom s={s} c={c} me={me} playerOf={playerOf} presOf={presOf} run={run} onNeedMe={onNeedMe} onClose={onClose} />
      ) : s.status === 'cancelled' ? (
        <Center>
          <div className="text-5xl">🛑</div>
          <p className="mt-3 font-display text-2xl uppercase">Tavolo annullato</p>
          <p className="mt-1 max-w-xs text-sm text-stone-400">{s.byName || 'Chi l’ha creato'} ha annullato il tavolo: a tutti è tornato quello che avevano pagato.</p>
          <button className="btn-ghost mt-4" onClick={onClose}>Torna ai tavoli</button>
        </Center>
      ) : (
        <>
          <div className="relative min-h-0 flex-1">
            <Felt s={s} c={c} me={me} now={now} playerOf={playerOf} nameOf={nameOf} presOf={presOf} myDrink={myDrink} onBar={() => setBar(true)} voiceOf={voiceOf} />
          </div>
          <MyPanel s={s} c={c} me={me} now={now} seated={seated} playerOf={playerOf} nameOf={nameOf} run={run} call={inCall ? callNow : null} />
          {s.status === 'done' && <GameOver s={s} me={me} playerOf={playerOf} onClose={onClose} />}
        </>
      )}

      {menu && (
        <TableMenu
          s={s}
          c={c}
          me={me}
          seated={seated}
          nameOf={nameOf}
          run={run}
          onRules={() => setRules(true)}
          onClose={() => setMenu(false)}
          onLeaveTable={onClose}
        />
      )}
      {rules && <Rules onClose={() => setRules(false)} />}
      {chatOpen && <ChatSheet chat={chat} me={me} playerOf={playerOf} nameOf={nameOf} onClose={() => setChatOpen(false)} onNeedMe={() => { setChatOpen(false); onNeedMe(); }} />}
      {callOpen && callOn && (
        <CallSheet
          cfg={cfg}
          tid={tid}
          title={cfgT?.title || 'Tavolo'}
          roster={roster}
          me={me}
          myName={me ? playerOf(me).name : ''}
          playerOf={playerOf}
          nameOf={(pid) => (pid === me ? 'Tu' : playerById(pid)?.name || s.ps.find((p) => p.pid === pid)?.name || '')}
          onClose={() => setCallOpen(false)}
          onNeedMe={() => {
            setCallOpen(false);
            onNeedMe();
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

const Center = ({ children }) => <div className="relative z-10 flex flex-1 flex-col items-center justify-center px-6 text-center">{children}</div>;
const Loading = ({ text }) => (
  <div className="flex flex-col items-center gap-3 text-stone-300">
    <Loader2 size={32} className="animate-spin text-accent-400" />
    <span className="text-sm font-bold">{text}</span>
  </div>
);
const MissingSql = () => (
  <div>
    <div className="text-5xl">🧰</div>
    <p className="mt-3 font-display text-2xl uppercase">Manca un passaggio</p>
    <p className="mt-1 max-w-xs text-sm text-stone-400">Il poker online va attivato una volta su Supabase: torna ai tavoli e segui le istruzioni.</p>
  </div>
);

/* ───────────── suoni, vibrazione e avvisi ───────────── */

function useTableEvents(c, me, nameOf, toast, now) {
  const s = c.s;
  const seen = useRef(null);
  const myTurn = !!(s.hand && s.hand.phase === 'bet' && s.hand.toAct === me);
  const lv = levelInfo(s, now).level;
  const lvRef = useRef(null);

  useEffect(() => {
    if (!c.loaded) return;
    const last = s.feed.length ? s.feed[s.feed.length - 1].seq : -1;
    if (seen.current == null) {
      seen.current = last; // la storia già scritta non suona
      return;
    }
    const fresh = s.feed.filter((f) => f.seq > seen.current);
    seen.current = Math.max(seen.current, last);
    for (const f of fresh) {
      const who = nameOf(f.pid);
      if (f.type === 'deal') play('deal');
      else if (f.type === 'board') play('card');
      else if (f.type === 'act' && f.move === 'allin') {
        // il mio all-in ha già suonato quando ho toccato il tasto
        if (f.pid !== me) {
          play('allin');
          toast(`🔥 ${who} va all-in!`);
        }
      } else if (f.type === 'act' || f.type === 'timeout') play(f.move === 'fold' ? 'fold' : f.move === 'check' || f.move === 'timeout' ? 'knock' : 'chip');
      else if (f.type === 'ask') {
        const w = s.last ? Object.keys(s.last.won || {})[0] : null;
        if (w === me) {
          toast(`🙏 ${who} vuole vedere le tue carte!`);
          play('turn');
          buzz(80);
        } else if (f.pid !== me) toast(`🙏 ${who} chiede a ${nameOf(w)} di mostrare le carte`);
      } else if (f.type === 'show' && f.own) {
        if (f.pid !== me) play('card'); // niente avviso: coprirebbe le carte appena scoperte
      } else if (f.type === 'pass') {
        const L = s.last;
        if (L && f.pid !== me && Object.keys(L.won || {})[0] === f.pid && L.noshow === f.at) toast(`🙈 ${who} non mostra le carte`);
      }
      else if (f.type === 'join' && f.pid !== me) toast(`🪑 ${who} si siede`);
      else if (f.type === 'leave' && f.pid !== me) toast(`🚶 ${who} si alza`);
      else if (f.type === 'rebuy') toast(f.pid === me ? '🔁 Rientri in gioco: fiches piene!' : `🔁 ${who} rientra con un rebuy`);
      else if (f.type === 'away' && f.pid !== me) toast(`💤 ${who} si è assentato`);
      else if (f.type === 'back' && f.pid !== me) toast(`👋 ${who} è tornato`);
      else if (f.type === 'rekey') toast(`🔑 ${who} ora gioca da un altro telefono`);
      else if (f.type === 'start') {
        toast('🃏 Si gioca! Buona fortuna');
        play('deal');
      } else if (f.type === 'end') play('win');
    }
  }, [s.lastSeq, c.loaded]); // eslint-disable-line react-hooks/exhaustive-deps

  // chi esce dal torneo
  const outKey = s.ps.filter((p) => p.out).map((p) => p.pid).join(',');
  const outRef = useRef(null);
  useEffect(() => {
    if (!c.loaded) return;
    const prev = outRef.current;
    outRef.current = new Set(outKey ? outKey.split(',') : []);
    if (!prev) return;
    for (const p of s.ps) if (p.out && !prev.has(p.pid)) toast(p.pid === me ? `💀 Sei fuori: ${p.place}° posto` : `💀 ${nameOf(p.pid)} è fuori: ${p.place}° posto`);
  }, [outKey, c.loaded]); // eslint-disable-line react-hooks/exhaustive-deps

  // mano annullata
  const tamperN = s.tamper.length;
  const tamperRef = useRef(null);
  useEffect(() => {
    if (!c.loaded) return;
    if (tamperRef.current != null && tamperN > tamperRef.current) toast(`⚠️ Mano annullata: ${s.tamper[tamperN - 1].why}`, 'bad');
    tamperRef.current = tamperN;
  }, [tamperN, c.loaded]); // eslint-disable-line react-hooks/exhaustive-deps

  // tocca a me
  useEffect(() => {
    if (myTurn) {
      play('turn');
      buzz([60, 40, 60]);
    }
  }, [myTurn, s.hand?.n, s.hand?.street]);

  // salgono i bui
  useEffect(() => {
    if (s.status !== 'running') return;
    if (lvRef.current != null && lv > lvRef.current) {
      const b = levelInfo(s, now).blinds;
      toast(`⬆️ Salgono i bui: ${chips(b[0])}/${chips(b[1])}`);
      play('beep');
    }
    lvRef.current = lv;
  }, [lv, s.status]); // eslint-disable-line react-hooks/exhaustive-deps
}

/** Al tavolo si vede chi ordina da bere */
function useDrinkToasts(s, me, pres, nameOf, toast) {
  const known = useRef(null);
  const now = serverNow();
  const cur = s.ps.filter((p) => p.pid !== me).map((p) => [p.pid, presenceOf(pres, p.pid, now).drink]);
  const sig = pres.ready ? cur.map(([pid, d]) => `${pid}:${d ? d.at : 0}`).join('|') : '';
  useEffect(() => {
    if (!pres.ready) return;
    const prev = known.current;
    known.current = new Map(cur.map(([pid, d]) => [pid, d ? d.at : 0]));
    if (!prev) return; // quello che bevevano già prima non fa notizia
    for (const [pid, d] of cur) {
      if (!d || !prev.has(pid) || prev.get(pid) === d.at || serverNow() - d.at > 120000) continue;
      const k = drinkById(d.id);
      toast(`${k.emoji} ${nameOf(pid)} ${k.act}`);
      play('clink');
    }
  }, [sig]); // eslint-disable-line react-hooks/exhaustive-deps
}

/** I messaggi della chat che arrivano mentre si gioca: avviso (che apre la chat) e un "plop" */
function useChatToasts(chat, me, open, whoOf, toast, onOpen) {
  const known = useRef(null);
  const last = chat.msgs.length ? chat.msgs[chat.msgs.length - 1].id : '';
  useEffect(() => {
    if (!chat.ready) return;
    const prev = known.current;
    known.current = new Set(chat.msgs.map((m) => m.id));
    if (!prev) return; // i messaggi già scritti prima di entrare non suonano
    const fresh = chat.msgs.filter((m) => !prev.has(m.id) && m.pid !== me && !m.local);
    if (!fresh.length) return;
    play('msg');
    if (open) return;
    buzz(30);
    for (const m of fresh.slice(-2)) {
      const who = whoOf(m.pid, m);
      const text = m.k === 'v' ? `🎤 ${who} ha mandato un vocale (${voiceClock(m.dur)})` : `💬 ${who}: ${m.text.length > 70 ? `${m.text.slice(0, 68)}…` : m.text}`;
      toast(text, 'info', onOpen);
    }
  }, [chat.ready, chat.msgs.length, last]); // eslint-disable-line react-hooks/exhaustive-deps
}

/* ───────────── il tavolo verde ───────────── */

/** misura di un elemento, aggiornata quando cambia (ad esempio quando si apre il pannello del rilancio) */
function useSize() {
  const ref = useRef(null);
  const [size, setSize] = useState(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const measure = () => {
      const w = el.clientWidth;
      const h = el.clientHeight;
      setSize((old) => (old && old.w === w && old.h === h ? old : { w, h }));
    };
    measure();
    if (typeof ResizeObserver === 'undefined') {
      window.addEventListener('resize', measure);
      return () => window.removeEventListener('resize', measure);
    }
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, size];
}

const Dealer = ({ className = '' }) => (
  <span className={`flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full bg-white text-[10px] font-black leading-none text-ink-950 shadow ring-2 ring-black/25 ${className}`} title="Mazziere" aria-label="Mazziere">
    D
  </span>
);

function Felt({ s, c, me, now, playerOf, nameOf, presOf, myDrink, onBar, voiceOf }) {
  const [ref, size] = useSize();
  const h = s.hand;
  const L = !h ? s.last : null; // tra una mano e l'altra si vede com'è andata
  const board = h ? h.board : L?.board || [];
  const inView = (p) => !p.out || (h && h.pids.includes(p.pid)) || (L && L.pids.includes(p.pid));
  const people = s.ps.filter(inView);
  const myIdx = people.findIndex((p) => p.pid === me);
  const spectator = myIdx < 0;
  const k = people.length;
  const lay = useMemo(() => (size && size.w > 0 && size.h > 0 ? tableLayout(size.w, size.h, k, { spectator }) : null), [size, k, spectator]);
  const winners = new Set(L ? Object.keys(L.won || {}) : []);
  const winCards = new Set();
  if (L && L.hands) for (const pid of winners) (L.hands[pid]?.cards || []).forEach((x) => winCards.add(x));
  // il piatto già raccolto (le puntate di questo giro sono ancora davanti ai giocatori)
  const pots = h ? buildPots({ ...h, total: Object.fromEntries(h.pids.map((p) => [p, h.total[p] - h.bet[p]])) }) : [];
  const collected = pots.reduce((t, p) => t + p.amount, 0);

  return (
    <div ref={ref} className="absolute inset-0">
      {lay && (
        <>
          <div
            className="absolute rounded-full"
            style={{
              left: lay.felt.x,
              top: lay.felt.y,
              width: lay.felt.w,
              height: lay.felt.h,
              background: 'radial-gradient(ellipse at 50% 42%, rgb(var(--brand-500)) 0%, rgb(var(--brand-700)) 55%, rgb(var(--brand-900)) 100%)',
              boxShadow: '0 0 0 9px rgb(var(--ink-700)), 0 0 0 11px rgb(255 255 255 / 0.09), 0 28px 60px -8px rgb(0 0 0 / 0.85), inset 0 0 70px rgb(0 0 0 / 0.55)',
            }}
          />
          <div className="pointer-events-none absolute inset-x-0 -translate-y-1/2 text-center font-display text-lg uppercase tracking-[0.35em] text-white/[0.08]" style={{ top: lay.markY }}>
            I Ludopatici
          </div>

          {/* piatto e carte in tavola */}
          <div className="absolute left-1/2 flex -translate-x-1/2 flex-col items-center" style={{ top: lay.boardY - lay.card[1] / 2 - 32 }}>
            <div className="mb-2 flex h-6 items-end justify-center" style={{ maxWidth: lay.potW }}>
              {h && collected > 0 && (
                <span className="flex min-w-0 items-end gap-1.5" aria-label={`Piatto: ${chips(collected)}`}>
                  <ChipPile amount={collected} size={16} cols={3} per={3} />
                  <span className="truncate rounded-full bg-black/55 px-2.5 py-0.5 text-[13px] font-extrabold leading-5 text-stone-200">
                    Piatto <span className="text-[15px] tabular-nums text-accent-300">{chips(collected)}</span>
                    {pots.length > 1 && lay.potW >= 190 && <span className="text-stone-400"> · {pots.length - 1} {pots.length > 2 ? 'laterali' : 'laterale'}</span>}
                  </span>
                </span>
              )}
            </div>
            <div className="flex gap-[3px]">
              {[0, 1, 2, 3, 4].map((i) =>
                board[i] ? (
                  <PlayingCard key={`${h?.dseq ?? L?.dseq}-${board[i]}`} c={board[i]} size={lay.card} deal={!!h} hi={winCards.has(board[i])} style={{ animationDelay: `${(i < 3 ? i : 0) * 90}ms` }} />
                ) : (
                  <span key={i} className="rounded-[5px] border border-dashed border-white/15 bg-black/10" style={{ width: lay.card[0], height: lay.card[1] }} />
                )
              )}
            </div>
          </div>
          {L && (
            <div className="absolute left-1/2 flex -translate-x-1/2 justify-center" style={{ top: lay.bannerTop, width: lay.bannerW }}>
              <HandResult L={L} nameOf={nameOf} />
            </div>
          )}

          {/* la mia bibita, sul panno davanti a me (toccandola si apre il Bar) */}
          {!spectator && lay.myDrink && (
            <button
              onClick={onBar}
              className="absolute z-10 flex items-center justify-center"
              style={{ left: lay.myDrink.x - lay.myDrink.size / 2, top: lay.myDrink.y - lay.myDrink.size / 2, width: lay.myDrink.size, height: lay.myDrink.size }}
              aria-label={myDrink ? `La tua bibita: ${drinkById(myDrink.id).name}. Tocca per il Bar` : 'Bar: ordina da bere'}
            >
              {myDrink ? (
                <DrinkArt key={myDrink.at} id={myDrink.id} size={lay.myDrink.size} className="animate-pop drop-shadow-[0_5px_4px_rgb(0_0_0/0.55)]" />
              ) : (
                <span className="flex h-[80%] w-[80%] items-center justify-center rounded-full border-2 border-dashed border-white/20 bg-black/10 text-white/40">
                  <Martini size={Math.round(lay.myDrink.size * 0.4)} />
                </span>
              )}
            </button>
          )}

          {people.map((p, i) => {
            const pos = spectator ? i : (i - myIdx + k) % k;
            return (
              <SeatOnFelt
                key={p.pid}
                p={p}
                pr={presOf(p.pid)}
                xy={lay.seats[pos]}
                chip={lay.chips[pos]}
                cs={lay.chipScale}
                mine={!lay.shown[pos]}
                sc={lay.sc}
                s={s}
                now={now}
                playerOf={playerOf}
                nameOf={nameOf}
                winners={winners}
                winCards={winCards}
                voice={voiceOf(p.pid)}
              />
            );
          })}
        </>
      )}
    </div>
  );
}

function HandResult({ L, nameOf }) {
  if (L.void) return <p className="rounded-2xl bg-black/45 px-3 py-1.5 text-center text-xs font-bold text-hot-400">⚠️ Mano annullata: {L.void}. Fiches restituite.</p>;
  const lines = (L.pots || []).map((pot, i) => {
    const names = pot.winners.map(nameOf);
    const who = names.length > 1 ? `${names.slice(0, -1).join(', ')} e ${names[names.length - 1]}` : names[0];
    const verb = names.length > 1 ? 'si dividono' : names[0] === 'Tu' ? 'vinci' : 'vince';
    return (
      <p key={i} className="text-[13px] font-bold leading-snug">
        🏆 {who} {verb} <span className="text-accent-300">{chips(pot.amount)}</span>
        {!L.fold && pot.name && <span className="text-stone-300"> con {pot.name.charAt(0).toLowerCase() + pot.name.slice(1)}</span>}
        {L.pots.length > 1 && <span className="text-stone-500"> ({i === 0 ? 'piatto' : 'laterale'})</span>}
      </p>
    );
  });
  return <div className="animate-pop rounded-2xl bg-black/45 px-3 py-1.5 text-center">{lines}</div>;
}

function SeatOnFelt({ p, pr, xy, chip, cs, mine, sc, s, now, playerOf, nameOf, winners, winCards, voice }) {
  const h = s.hand;
  const L = !h ? s.last : null;
  const inHand = h && h.pids.includes(p.pid);
  const folded = inHand && h.folded.includes(p.pid);
  const allin = inHand && h.allin.includes(p.pid);
  const acting = h && h.phase === 'bet' && h.toAct === p.pid;
  const bet = inHand ? h.bet[p.pid] : 0;
  const move = inHand ? h.moves[p.pid] : null;
  const shown = (h && h.shown[p.pid]) || (L && L.shown?.[p.pid]) || null;
  const isBtn = s.button != null && p.seat === s.button && (h || L);
  const won = L?.won?.[p.pid] || 0;
  const turnMs = acting ? (p.away ? T.away : s.cfg.turnSec * 1000) : 0;
  const left = acting ? Math.max(0, h.turnAt + turnMs - now) : 0;
  const frac = acting ? left / turnMs : 0;

  return (
    <>
      {bet > 0 && (
        <div className="absolute z-10" style={{ left: chip.x, top: chip.y, transform: `translate(-50%, -50%) scale(${cs})` }}>
          <ChipStack amount={bet} />
        </div>
      )}
      {mine ? null : (
        <div className="absolute z-20 flex w-[80px] flex-col items-center" style={{ left: xy.x, top: xy.y, transform: `translate(-50%, -50%) scale(${sc})` }}>
          <div className="mb-0.5 h-4">
            {move && !acting && (
              <span className={`whitespace-nowrap rounded-full px-1.5 py-px text-[10px] font-extrabold uppercase ${move.move === 'fold' ? 'bg-black/50 text-stone-400' : move.move === 'allin' ? 'bg-hot-500 text-white' : 'bg-black/60 text-alt-300'}`}>
                {moveLabel(move)}
              </span>
            )}
            {acting && <span className="rounded-full bg-accent-500 px-1.5 py-px text-[10px] font-extrabold tabular-nums text-accent-on">{clock(left)}</span>}
          </div>
          <div className="relative">
            <Ring on={acting} frac={frac} win={winners.has(p.pid)}>
              <Avatar p={playerOf(p.pid)} size={44} className={folded || p.out || p.bust ? 'opacity-40 grayscale' : ''} />
            </Ring>
            <TalkRing on={!!voice?.talking} inset={-2} />
            {shown ? (
              // carte scoperte (showdown o mostrate): grandi, sopra la faccina
              <span data-shown={p.pid} className="absolute left-1/2 top-1/2 z-30 -translate-x-1/2 -translate-y-1/2 drop-shadow-[0_4px_6px_rgb(0_0_0/0.6)]">
                <HoleMini cards={shown} size={SHOWN_CARD} dim={folded} hi={[...winCards]} />
              </span>
            ) : inHand && !folded ? (
              <span className="absolute -bottom-1 left-[58%]">
                <HoleMini cards={null} />
              </span>
            ) : null}
            {isBtn && <Dealer className="absolute -right-2 top-0" />}
            {p.away && !p.out ? <span className="absolute -left-1 -top-1 text-sm" title="Assente">💤</span> : <Dot on={pr.online} className="absolute left-0 top-1.5" />}
            {pr.drink && (
              <span className="absolute -left-4 bottom-1 z-10">
                <DrinkArt key={pr.drink.at} id={pr.drink.id} size={27} className="animate-pop drop-shadow-[0_2px_2px_rgb(0_0_0/0.6)]" />
              </span>
            )}
            {won > 0 && <span className="absolute -top-5 left-1/2 -translate-x-1/2 animate-float-up whitespace-nowrap font-display text-lg text-ok-300 drop-shadow">+{chipsShort(won)}</span>}
          </div>
          <div className="z-10 -mt-1 w-full rounded-lg bg-ink-900/90 px-1 py-0.5 text-center ring-1 ring-white/10">
            <div className="truncate text-[11px] font-bold leading-tight">
              <VoiceMark v={voice} />
              {nameOf(p.pid)}
            </div>
            <div className={`text-[13px] font-extrabold tabular-nums leading-tight ${allin ? 'text-hot-400' : 'text-accent-300'}`}>
              {p.out ? `${p.place}°` : p.bust ? 'a secco' : allin ? 'ALL-IN' : chipsShort(p.chips)}
            </div>
          </div>
        </div>
      )}
    </>
  );
}

const Ring = ({ on, frac, win, children }) => (
  <span
    className={`relative inline-flex rounded-full p-[3px] ${on ? 'animate-turn-glow' : ''} ${win ? 'shadow-[0_0_22px_4px] shadow-ok-400/60' : ''}`}
    style={{
      background: on
        ? `conic-gradient(rgb(var(${frac < 0.25 ? '--hot-400' : '--accent-400'})) ${frac * 360}deg, rgb(255 255 255 / 0.12) 0)`
        : win
          ? 'rgb(var(--ok-400))'
          : 'rgb(255 255 255 / 0.14)',
    }}
  >
    {children}
  </span>
);

/* ───────────── la mia parte: carte, fiches, bottoni ───────────── */

const MY_CARD = [70, 98]; // le mie carte, ben leggibili
const SHOWN_CARD = [38, 53]; // le carte scoperte degli altri, sul tavolo (sopra la faccina)

function MyPanel({ s, c, me, now, seated, playerOf, nameOf, run, call }) {
  const h = s.hand;
  const L = !h ? s.last : null;
  const p = seated;
  const inHand = !!(h && p && h.pids.includes(me));
  const lastHand = !!(L && p && L.pids.includes(me));
  const dseq = inHand ? h.dseq : lastHand ? L.dseq : null;
  const hole = dseq != null ? c.holes[dseq] : null;
  const folded = inHand && h.folded.includes(me);
  const board = h ? h.board : L?.board || [];
  const best = useMemo(() => (hole ? bestHand([...hole, ...board]) : null), [hole, board]);
  const Lg = legal(s, me);
  const isBtn = !!(p && s.button != null && p.seat === s.button && (h || L));
  const won = L?.won?.[me] || 0;
  const winCards = (won > 0 && L?.hands?.[me]?.cards) || [];

  const act = (move, to) => run(() => c.act(move, to));

  if (!p) {
    return (
      <div className="safe-b relative z-20 flex items-center gap-3 border-t border-white/10 bg-ink-900/90 px-4 pt-3 backdrop-blur">
        <div className="min-w-0 flex-1 text-center">
          <p className="text-sm font-bold text-stone-300">👀 Stai guardando la partita</p>
          <p className="text-xs text-stone-500">Ti siedi al prossimo tavolo: le carte degli altri le vedi solo allo showdown.</p>
        </div>
        {call && <MicToggle call={call} size={38} />}
      </div>
    );
  }

  const busted = p.bust && !p.bust.declined && now < p.bust.at + REBUY_MS && s.status === 'running';
  const due = !h && s.status === 'running' ? nextSys(s, now) : null;
  const myCards = hole || (inHand ? [null, null] : null);
  const canShow = lastHand && hole && L && !L.void && !(L.shown && L.shown[me]) && s.status === 'running';
  const askW = !h && s.status === 'running' ? askWindow(s) : null; // tavoli nuovi: mano vinta senza showdown

  return (
    <div className="safe-b relative z-30 rounded-t-[28px] border-t border-white/10 bg-ink-900/95 px-3 pt-2.5 shadow-[0_-18px_40px_-12px_rgb(0_0_0/0.8)] backdrop-blur">
      {c.needKey && (
        <div className="mb-2 flex items-center gap-2 rounded-2xl border border-accent-400/40 bg-accent-500/10 p-2.5">
          <KeyRound size={18} className="shrink-0 text-accent-300" />
          <p className="min-w-0 flex-1 text-xs leading-snug text-stone-300">Questo telefono non ha la tua chiave del tavolo (hai cambiato telefono?).</p>
          <button className="btn-accent btn-sm shrink-0" disabled={!!c.busy} onClick={() => run(() => c.rekey())}>Gioca da qui</button>
        </div>
      )}
      {p.away && !p.out && s.status === 'running' && (
        <div className="mb-2 flex items-center gap-2 rounded-2xl border border-alt-400/30 bg-alt-500/10 p-2.5">
          <span className="text-lg">💤</span>
          <p className="min-w-0 flex-1 text-xs leading-snug text-stone-300">Sei in pausa: fai check o lasci in automatico.</p>
          <button className="btn-accent btn-sm shrink-0" disabled={!!c.busy} onClick={() => run(() => c.send({ type: 'back' }))}>Sono qui!</button>
        </div>
      )}

      <div className="flex items-center gap-3">
        <div className="relative flex shrink-0">
          {myCards ? (
            myCards.map((x, i) => (
              <PlayingCard key={`${dseq}-${i}-${x}`} c={x} size={MY_CARD} deal dim={folded} hi={!!x && winCards.includes(x)} className={i ? 'ml-1 rotate-[2deg]' : '-rotate-[2deg]'} style={{ animationDelay: `${i * 120}ms` }} />
            ))
          ) : (
            <span className="relative">
              <Avatar p={playerOf(me)} size={54} className={p.out ? 'grayscale' : ''} />
            </span>
          )}
          {won > 0 && <span className="absolute -top-4 left-1/2 -translate-x-1/2 animate-float-up whitespace-nowrap font-display text-2xl text-ok-300 drop-shadow">+{chipsShort(won)}</span>}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-baseline justify-between gap-2">
            <span className="flex min-w-0 items-center gap-1.5 self-center">
              <span className="truncate text-sm font-extrabold">{playerOf(me).name}</span>
              {isBtn && <Dealer />}
              {call && <MicToggle call={call} size={28} />}
            </span>
            <span className={`font-display text-2xl tabular-nums leading-none ${p.out ? 'text-stone-500' : 'text-accent-300'}`}>{p.out ? `${p.place}°` : chips(p.chips)}</span>
          </div>
          <div className="mt-0.5 flex items-center justify-between gap-2 text-xs">
            <span className={`truncate font-bold ${folded ? 'text-stone-500' : 'text-alt-300'}`}>{folded ? 'Hai lasciato' : best?.name || (inHand ? 'Carte in arrivo…' : '')}</span>
          </div>
        </div>
      </div>

      <div className="mt-2.5 pb-1">
        {busted ? (
          <RebuyBox s={s} p={p} now={now} c={c} run={run} />
        ) : p.out ? (
          <p className="py-2 text-center text-sm font-bold text-stone-300">
            {p.place === 1 ? '🏆 Hai vinto!' : `💀 Sei fuori: ${p.place}° posto.`} <span className="font-normal text-stone-500">Resta a guardare la fine.</span>
          </p>
        ) : Lg ? (
          // una scelta nuova (mano, giro o puntata da pareggiare diversi) riparte da zero: niente fiches rimaste lì
          <MyTurn key={`${h.n}:${h.street}:${h.current}`} L={Lg} h={h} p={p} busy={!!c.busy} act={act} />
        ) : askW ? (
          <ShowAsk W={askW} s={s} me={me} now={now} nameOf={nameOf} c={c} run={run} canShow={canShow} />
        ) : (
          <Waiting s={s} h={h} now={now} me={me} nameOf={nameOf} due={due} canShow={canShow} onShow={() => run(() => c.showMine())} busy={!!c.busy} />
        )}
      </div>
    </div>
  );
}

/**
 * Mano vinta senza showdown (tavoli nuovi): chi ha perso chiede di mostrare le carte, chi ha vinto le mostra
 * (10 secondi per guardarle) o no (si riparte subito). C'è sempre «Passa alla mano successiva».
 */
function ShowAsk({ W, s, me, now, nameOf, c, run, canShow }) {
  const busy = !!c.busy;
  const iWon = me === W.winner;
  const inHand = W.pids.includes(me) && !s.ps.find((p) => p.pid === me)?.out;
  const passed = W.passed.includes(me);
  const asked = W.asks.includes(me);
  const wName = nameOf(W.winner);
  const list = (pids) => {
    const n = pids.map(nameOf);
    return n.length > 1 ? `${n.slice(0, -1).join(', ')} e ${n[n.length - 1]}` : n[0];
  };
  const others = W.asks.filter((pid) => pid !== me);
  const send = (type) => run(() => c.send({ type }));
  const show = () => run(() => c.showMine());
  const big = 'flex-1 !px-2 !py-2.5 text-[13px] leading-tight';
  const passBtn = (
    <button key="pass" className={`btn-ghost ${big}`} disabled={busy} onClick={() => send('pass')}>
      ⏭ Passa alla mano successiva
    </button>
  );
  let text;
  const buttons = [];
  if (W.showAt) {
    text = iWon ? '👀 Hai mostrato le tue carte' : `👀 ${wName} mostra le carte`;
    if (inHand && !passed) buttons.push(passBtn);
    else if (inHand) text += ': aspetto gli altri';
  } else if (W.noshow) {
    text = iWon ? '🙈 Non le hai mostrate' : `🙈 ${wName} non le mostra`;
  } else if (iWon) {
    text = W.asks.length ? `🙏 ${list(W.asks)} ${W.asks.length > 1 ? 'vogliono' : 'vuole'} vedere le tue carte!` : 'Hai vinto senza mostrare le carte';
    buttons.push(
      <button key="show" className={`btn-accent ${big}`} disabled={busy} onClick={show}>
        👀 Mostra le carte
      </button>,
    );
    buttons.push(
      W.asks.length ? (
        <button key="no" className={`btn-ghost ${big}`} disabled={busy} onClick={() => send('pass')}>
          🙈 No, prossima mano
        </button>
      ) : (
        passBtn
      ),
    );
  } else if (inHand) {
    if (passed) text = '✓ Pronto: aspetto gli altri';
    else if (asked) text = `🙏 Hai chiesto a ${wName} di mostrarle…`;
    else if (others.length) text = `🙏 ${list(others)} ${others.length > 1 ? 'hanno' : 'ha'} chiesto a ${wName} di mostrarle`;
    else text = `${wName} ha vinto senza mostrare le carte`;
    if (!asked && !passed && !W.winnerAway && now < W.askEnd) {
      buttons.push(
        <button key="ask" className={`btn-accent ${big}`} disabled={busy} onClick={() => send('ask')}>
          🙏 Chiedi di mostrare le carte
        </button>,
      );
    }
    if (!passed) buttons.push(passBtn);
  } else {
    text = W.asks.length ? `🙏 ${list(W.asks)} ${W.asks.length > 1 ? 'hanno' : 'ha'} chiesto a ${wName} di mostrare le carte` : `${wName} ha vinto senza mostrare le carte`;
  }
  return (
    <div>
      <div className="flex items-center justify-center gap-2 py-1">
        <p className="min-w-0 text-center text-sm font-bold leading-snug text-stone-300">
          {text}
          <span className="whitespace-nowrap font-semibold tabular-nums text-stone-500"> · {W.next > now ? `prossima mano tra ${clock(W.next - now)}` : 'si mescola…'}</span>
        </p>
        {canShow && !iWon && (
          <button className="btn-ghost btn-sm shrink-0 !px-2.5" disabled={busy} onClick={show}>
            <Eye size={14} /> Mostra le mie
          </button>
        )}
      </div>
      {buttons.length > 0 && <div className="mt-1.5 flex gap-2">{buttons}</div>}
    </div>
  );
}

function Waiting({ s, h, now, me, nameOf, due, canShow, onShow, busy }) {
  let text = '';
  if (h && h.phase === 'bet') {
    const p = s.ps.find((x) => x.pid === h.toAct);
    const left = h.turnAt + (p?.away ? T.away : s.cfg.turnSec * 1000) - now;
    text = `Tocca a ${nameOf(h.toAct)} · ${clock(left)}`;
  } else if (h && h.phase === 'board') text = h.runout ? 'Tutti all-in: si girano le carte…' : 'Arrivano le carte…';
  else if (h && h.phase === 'show') text = 'Showdown: si scoprono le carte!';
  else if (due?.kind === 'wait') {
    const pend = s.ps.filter((p) => !p.out && p.bust && !p.bust.declined && now < p.bust.at + REBUY_MS && p.pid !== me);
    text = pend.length ? `${pend.map((p) => nameOf(p.pid)).join(', ')} ${pend.length > 1 ? 'decidono' : 'decide'} se rientrare… ${clock(due.at - now)}` : 'Un attimo…';
  } else if (due?.kind === 'deal') text = due.at > now ? `Prossima mano tra ${clock(due.at - now)}` : 'Si mescola…';
  else if (due?.kind === 'end') text = 'Fine della partita!';
  return (
    <div className="flex items-center justify-center gap-2 py-1.5">
      <p className="text-center text-sm font-bold text-stone-300">{text}</p>
      {canShow && (
        <button className="btn-ghost btn-sm shrink-0" disabled={busy} onClick={onShow}>
          <Eye size={14} /> Mostra
        </button>
      )}
    </div>
  );
}

function RebuyBox({ s, p, now, c, run }) {
  const left = p.bust.at + REBUY_MS - now;
  return (
    <div className="rounded-2xl border border-accent-400/40 bg-accent-500/10 p-3 text-center">
      <p className="font-display text-xl uppercase">💸 Sei a secco!</p>
      <p className="mt-0.5 text-xs text-stone-300">
        Rientri per <b>{eur(s.cfg.entry)}</b> e riparti con {chips(s.cfg.chips)} fiches? <span className="tabular-nums text-accent-300">{clock(left)}</span>
      </p>
      <div className="mt-2 flex gap-2">
        <button className="btn-ghost flex-1" disabled={!!c.busy} onClick={() => run(() => c.send({ type: 'norebuy' }))}>No, esco</button>
        <button className="btn-accent flex-1" disabled={!!c.busy} onClick={() => run(() => c.send({ type: 'rebuy' }))}>Rientro!</button>
      </div>
    </div>
  );
}

/** Quando tocca a me: lascia, check o chiama, e le puntate con le fiches colorate o coi tasti veloci */
function MyTurn({ L, h, p, busy, act }) {
  const [taps, setTaps] = useState([]); // fiches messe davanti, in ordine (si tolgono una alla volta)
  const [open, setOpen] = useState(false); // fiches aperte
  const [sure, setSure] = useState(false); // "Lascia" quando potresti fare check: prima chiede
  const toCall = L.current - L.mine;
  const added = taps.reduce((t, v) => t + v, 0);
  const to = Math.min(L.maxTo, L.mine + added);
  const kind = betKind(L, added);
  const quick = quickBets(L, h.blinds[1]);
  const close = () => {
    setTaps([]);
    setOpen(false);
  };
  const add = (v) => {
    const room = L.maxTo - L.mine - added;
    if (room <= 0) return;
    setTaps([...taps, Math.min(v, room)]);
    play('chip');
  };
  const allin = () => {
    play('allin');
    buzz([60, 40, 140]);
    act('allin');
  };
  const go = () => {
    if (!kind || kind === 'small') return;
    if (kind === 'allin') allin();
    else if (kind === 'call') act('call');
    else act(kind, to);
    close(); // la puntata parte: il pannello torna subito com'era
  };
  let label = 'Tocca le fiches';
  if (kind === 'allin') label = `All-in ${chips(L.maxTo)}`;
  else if (kind === 'call') label = `Chiama ${chips(toCall)}`;
  else if (kind === 'bet') label = `Punta ${chips(to)}`;
  else if (kind === 'raise') label = `Rilancia a ${chips(to)}`;
  else if (kind === 'small') label = to < L.current ? `Per chiamare servono ${chips(toCall)}` : L.isBet ? `Puntata minima ${chips(L.minTo)}` : `Rilancio minimo a ${chips(L.minTo)}`;

  return (
    <div>
      {open && (
        <div className="mb-2 flex animate-pop items-center justify-between" role="group" aria-label="Fiches">
          {[...CHIP_VALUES].reverse().map((v) => (
            <button
              key={v}
              className="h-11 w-11 rounded-full transition active:scale-90 disabled:opacity-30 min-[375px]:h-12 min-[375px]:w-12"
              disabled={busy || to >= L.maxTo}
              onClick={() => add(v)}
              aria-label={`Metti una fiche da ${chips(v)}`}
            >
              <Chip value={v} size="100%" className="drop-shadow-[0_3px_3px_rgb(0_0_0/0.5)]" />
            </button>
          ))}
        </div>
      )}
      {quick.length > 0 && (
        <div className="mb-2 grid grid-cols-3 gap-1.5">
          {quick.map((q) => {
            const on = open && added > 0 && q.to != null && to === q.to;
            const hot = q.id === 'allin';
            const tone = hot
              ? on ? 'border-hot-400 bg-hot-500 text-white' : 'border-hot-400/50 bg-hot-500/15 text-hot-400'
              : on ? 'border-accent-400 bg-accent-500/25 text-accent-300' : 'border-white/10 bg-white/[0.06] text-stone-100';
            return (
              <button
                key={q.id}
                className={`rounded-2xl border px-1 py-1.5 leading-tight transition active:scale-95 disabled:opacity-35 ${tone}`}
                disabled={busy || q.to == null}
                onClick={() => {
                  setTaps([q.to - L.mine]);
                  setOpen(true);
                }}
              >
                <span className="block text-[13px] font-extrabold">{q.title}</span>
                <span className="block text-[11px] font-bold tabular-nums opacity-80">
                  {q.sub ? `${q.sub} · ` : ''}
                  {q.to == null ? 'troppo poco' : chipsShort(q.to)}
                </span>
              </button>
            );
          })}
        </div>
      )}
      {open ? (
        <div className="flex gap-2">
          <button className="btn-ghost shrink-0 !px-3" disabled={!taps.length} onClick={() => setTaps(taps.slice(0, -1))} aria-label="Togli l’ultima fiche">
            <Undo2 size={17} />
          </button>
          <button className="btn-ghost shrink-0 !px-3" onClick={close} aria-label="Annulla la puntata">
            <X size={17} />
          </button>
          <button
            className={`${kind === 'allin' ? 'btn-hot' : kind === 'call' ? 'btn-ok' : 'btn-accent'} min-w-0 flex-1 !px-2 text-[15px]`}
            disabled={busy || !kind || kind === 'small'}
            onClick={go}
          >
            {added > 0 && <ChipPile amount={added} size={16} cols={3} per={3} />}
            <span className="truncate">{label}</span>
          </button>
        </div>
      ) : (
        <div className="flex gap-2">
          <button
            className={`btn flex-1 !px-2 ${sure ? 'bg-hot-500 text-white' : 'border border-hot-400/40 bg-hot-500/10 text-hot-400'}`}
            disabled={busy}
            onClick={() => (L.canCheck && !sure ? (setSure(true), setTimeout(() => setSure(false), 2500)) : act('fold'))}
          >
            {sure ? 'Sicuro?' : 'Lascia'}
          </button>
          {L.canCheck ? (
            <button className="btn-ghost flex-1 !px-2" disabled={busy} onClick={() => act('check')}>Check</button>
          ) : L.toCall >= p.chips ? (
            <button className="btn-hot flex-1 !px-2" disabled={busy} onClick={allin}>All-in {chipsShort(L.toCall)}</button>
          ) : (
            <button className="btn-ok flex-1 !px-2" disabled={busy} onClick={() => act('call')}>Chiama {chipsShort(L.toCall)}</button>
          )}
          {L.canRaise && (
            <button className="btn-accent flex-1 !px-2" disabled={busy} onClick={() => setOpen(true)}>
              {L.isBet ? 'Punta' : 'Rilancia'}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

/* ───────────── sala d'attesa ───────────── */

function WaitingRoom({ s, c, me, playerOf, presOf, run, onNeedMe, onClose }) {
  const { cfg: sync, playerById } = useStore();
  const cf = s.cfg;
  const seated = s.ps.some((p) => p.pid === me);
  const isBoss = s.by === me;
  const full = s.ps.length >= cf.seats;
  const speed = SPEEDS.find((x) => x.min === cf.levelMin)?.label || `${cf.levelMin} min`;
  const payout = PAYOUTS.find((x) => x.id === cf.payout)?.label || '';
  const pot = pool(s);
  const prizes = prizeTable({ ...s, n0: Math.max(2, s.ps.length) });
  const myName = playerById(me)?.name || '';
  const room = usePokerRoom(sync);
  const wallet = me && room.loaded && !room.error ? ledger(room.tables, me).balance : null;
  const share = () => {
    const text = `♠️ ${s.byName || 'Qualcuno'} ha aperto un tavolo di poker: «${cf.title}»\n💶 Ingresso ${eur(cf.entry)} · ${chips(cf.chips)} fiches · ${cf.seats} posti\n\nSiediti qui 👉 ${tableLink(sync, s.tid)}`;
    window.open(waUrl(text), '_blank');
  };
  const seats = Array.from({ length: cf.seats }, (_, i) => s.ps.find((p) => p.seat === i) || null);

  return (
    <div className="relative z-10 min-h-0 flex-1 overflow-y-auto px-4 pb-8 pt-2">
      <div className="card">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="text-[11px] font-extrabold uppercase tracking-[0.18em] text-alt-300">Sala d’attesa</div>
            <div className="truncate font-display text-3xl uppercase leading-tight">{cf.title}</div>
            <div className="text-xs text-stone-400">Aperto da {s.byName || '?'}</div>
          </div>
          <span className="chip shrink-0 !border-accent-400/50 !bg-accent-500/15 text-accent-300">{cf.entry ? eur(cf.entry) : 'Gratis'}</span>
        </div>
        <div className="mt-3 grid grid-cols-3 gap-2 text-center">
          <Tile label="Seduti" value={`${s.ps.length}/${cf.seats}`} />
          <Tile label="Montepremi" value={eur(pot)} />
          <Tile label="Fiches" value={chipsShort(cf.chips)} />
        </div>
        <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
          <span className="chip">⏫ Bui: {speed}</span>
          <span className="chip">⏱ {cf.turnSec}s a mossa</span>
          <span className="chip">🏆 {payout}</span>
          <span className="chip">{cf.rebuy ? `🔁 Rebuy nei primi ${cf.rebuy} livelli` : '🚫 Niente rebuy'}</span>
        </div>
        {s.ps.length >= 2 && cf.entry > 0 && (
          <p className="mt-2 text-xs text-stone-400">
            Se si parte adesso:{' '}
            {Object.entries(prizes).map(([pl, v], i) => (
              <span key={pl}>{i ? ' · ' : ''}{MEDAL[pl]} {eur(v)}</span>
            ))}
          </p>
        )}
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2">
        {seats.map((p, i) =>
          p ? (
            <div key={i} className={`flex flex-col items-center gap-1 rounded-2xl border p-2.5 ${p.pid === me ? 'border-accent-400/60 bg-accent-500/10' : 'border-white/10 bg-white/[0.04]'}`}>
              <span className="relative">
                <Avatar p={playerOf(p.pid)} size={46} />
                <Dot on={presOf(p.pid).online} className="absolute -right-0.5 top-0" />
                {presOf(p.pid).drink && <DrinkArt id={presOf(p.pid).drink.id} size={26} className="absolute -bottom-1.5 -left-3 drop-shadow-[0_2px_2px_rgb(0_0_0/0.5)]" />}
              </span>
              <span className="w-full truncate text-center text-xs font-bold">{p.pid === me ? 'Tu' : playerOf(p.pid).name}</span>
              {p.pid === s.by && <span className="text-[10px] font-bold text-accent-300"><Crown size={10} className="-mt-0.5 inline" /> capotavola</span>}
            </div>
          ) : (
            <div key={i} className="flex flex-col items-center justify-center gap-1 rounded-2xl border border-dashed border-white/12 p-2.5 text-stone-600">
              <span className="flex h-[46px] w-[46px] items-center justify-center rounded-full border border-dashed border-white/15 text-lg">🪑</span>
              <span className="text-xs font-bold">Libero</span>
            </div>
          )
        )}
      </div>

      <div className="mt-5 space-y-2">
        {!seated && (
          me ? (
            <div>
              <button className="btn-accent w-full !py-3.5 text-base" disabled={full || !!c.busy} onClick={() => run(() => c.join(myName))}>
                {full ? 'Tavolo pieno' : `🪑 Siediti · ${cf.entry ? `paghi ${eur(cf.entry)}` : 'gratis'}`}
              </button>
              {!full && cf.entry > 0 && wallet != null && (
                <p className="mt-1.5 text-center text-xs text-stone-400">
                  Il tuo saldo: <b className="text-stone-200">{eur(wallet)}</b> → <b className={wallet - cf.entry < 0 ? 'text-hot-400' : 'text-stone-200'}>{eur(wallet - cf.entry)}</b> dopo l’ingresso
                </p>
              )}
            </div>
          ) : (
            <button className="btn-accent w-full !py-3.5" onClick={onNeedMe}>Registrati per sederti</button>
          )
        )}
        {isBoss && (
          <button className="btn-ok w-full !py-3.5 text-base" disabled={s.ps.length < 2 || !!c.busy} onClick={() => run(() => c.send({ type: 'start' }))}>
            <Play size={18} /> {s.ps.length < 2 ? 'Aspetta almeno un altro giocatore' : `Inizia la partita (${s.ps.length})`}
          </button>
        )}
        {!isBoss && seated && <p className="py-1 text-center text-sm text-stone-400">Aspetta che {s.byName || 'chi ha aperto il tavolo'} faccia partire la partita…</p>}
        <button className="btn-ghost w-full" onClick={share}>
          <Share2 size={16} /> Invita su WhatsApp
        </button>
        {seated && (
          <button className="btn-ghost w-full" disabled={!!c.busy} onClick={() => run(() => c.send({ type: 'leave' }))}>
            <LogOut size={16} /> Alzati {cf.entry ? `(ti ridò ${eur(cf.entry)})` : ''}
          </button>
        )}
        {isBoss && (
          <button
            className="btn w-full text-hot-400"
            disabled={!!c.busy}
            onClick={() => confirm('Annullare il tavolo? A chi si è seduto torna quello che ha pagato.') && run(async () => (await c.send({ type: 'cancel' })) && onClose())}
          >
            <Ban size={16} /> Annulla il tavolo
          </button>
        )}
      </div>
      {c.needKey && seated && (
        <div className="mt-3 flex items-center gap-2 rounded-2xl border border-accent-400/40 bg-accent-500/10 p-2.5">
          <KeyRound size={18} className="shrink-0 text-accent-300" />
          <p className="min-w-0 flex-1 text-xs leading-snug text-stone-300">Ti sei seduto da un altro telefono.</p>
          <button className="btn-accent btn-sm shrink-0" disabled={!!c.busy} onClick={() => run(() => c.rekey())}>Gioca da qui</button>
        </div>
      )}
    </div>
  );
}

const Tile = ({ label, value }) => (
  <div className="rounded-2xl bg-black/25 px-1 py-2">
    <div className="font-display text-xl leading-none">{value}</div>
    <div className="mt-1 text-[10px] font-extrabold uppercase tracking-wider text-stone-500">{label}</div>
  </div>
);

/* ───────────── menu del tavolo ───────────── */

function TableMenu({ s, c, me, seated, nameOf, run, onRules, onClose, onLeaveTable }) {
  const isBoss = s.by === me;
  const live = s.status === 'running';
  const standings = [...s.ps].sort((a, b) => (a.out === b.out ? b.chips - a.chips : a.out ? 1 : -1) || (a.place || 0) - (b.place || 0));
  const prizes = s.status === 'running' || s.status === 'done' ? prizeTable(s) : {};
  const close = (fn) => () => {
    onClose();
    fn();
  };
  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center sm:items-center" role="dialog" aria-modal="true">
      <div className="absolute inset-0 bg-ink-950/75 backdrop-blur-sm" onClick={onClose} />
      <div className="safe-b relative max-h-[85dvh] w-full max-w-lg animate-pop overflow-y-auto rounded-t-[30px] border border-white/10 bg-ink-900 px-5 pt-4 sm:rounded-[30px]">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-display text-2xl uppercase tracking-wide text-gradient">{s.cfg?.title || 'Tavolo'}</h2>
          <button onClick={onClose} className="rounded-full bg-white/[0.06] p-2 text-stone-300" aria-label="Chiudi"><X size={18} /></button>
        </div>

        {(live || s.status === 'done') && (
          <div className="mb-4">
            <div className="label flex items-center gap-1.5"><Users size={12} /> Classifica del tavolo</div>
            <ol className="space-y-1">
              {standings.map((p, i) => (
                <li key={p.pid} className={`flex items-center gap-2 rounded-xl px-3 py-1.5 text-sm ${p.pid === me ? 'bg-accent-500/10' : 'bg-white/[0.04]'}`}>
                  <span className="w-6 font-display text-lg text-stone-400">{p.out ? `${p.place}°` : i + 1}</span>
                  <span className={`min-w-0 flex-1 truncate font-bold ${p.out ? 'text-stone-500 line-through decoration-1' : ''}`}>{nameOf(p.pid)}</span>
                  {p.buys > 1 && <span className="text-[10px] font-bold text-stone-500">🔁×{p.buys - 1}</span>}
                  <span className="font-display tabular-nums text-accent-300">{p.out ? (s.prizes[p.pid] ? eur(s.prizes[p.pid]) : '—') : chips(p.chips)}</span>
                </li>
              ))}
            </ol>
            <p className="mt-2 text-xs text-stone-400">
              Montepremi {eur(pool(s))}:{' '}
              {Object.entries(prizes).map(([pl, v], i) => (
                <span key={pl}>{i ? ' · ' : ''}{MEDAL[pl] || `${pl}°`} {eur(v)}</span>
              ))}
            </p>
          </div>
        )}

        <div className="grid gap-2">
          <button className="btn-ghost w-full justify-start" onClick={close(onRules)}><BookOpen size={16} /> Regole del Texas Hold’em</button>
          {live && seated && !seated.out && (
            seated.away ? (
              <button className="btn-ghost w-full justify-start" disabled={!!c.busy} onClick={close(() => run(() => c.send({ type: 'back' })))}><Hand size={16} /> Sono tornato</button>
            ) : (
              <button className="btn-ghost w-full justify-start" disabled={!!c.busy} onClick={close(() => run(() => c.send({ type: 'away' })))}><Coffee size={16} /> Mi assento un attimo</button>
            )
          )}
          {seated && c.needKey && (
            <button className="btn-ghost w-full justify-start" disabled={!!c.busy} onClick={close(() => run(() => c.rekey()))}><KeyRound size={16} /> Gioca da questo telefono</button>
          )}
          {isBoss && (s.status === 'open' || live) && (
            <button
              className="btn w-full justify-start border border-hot-500/30 bg-hot-500/10 text-hot-400"
              disabled={!!c.busy}
              onClick={() => confirm(live ? 'Annullare la partita in corso? Non vince nessuno e a tutti torna quello che hanno pagato.' : 'Annullare il tavolo? A chi si è seduto torna quello che ha pagato.') && close(() => run(() => c.send({ type: 'cancel' })))()}
            >
              <Ban size={16} /> {live ? 'Annulla la partita' : 'Annulla il tavolo'}
            </button>
          )}
          <button className="btn-ghost w-full justify-start" onClick={close(onLeaveTable)}><ArrowLeft size={16} /> Torna ai tavoli</button>
        </div>
        <p className="mt-3 pb-1 text-center text-[11px] leading-snug text-stone-500">
          Se chiudi l’app la partita va avanti: quando tocca a te, dopo {s.cfg?.turnSec || 30} secondi il banco fa check o lascia per te.
        </p>
      </div>
    </div>
  );
}

/* ───────────── fine partita ───────────── */

function GameOver({ s, me, playerOf, onClose }) {
  const [hide, setHide] = useState(false);
  // chi deve a chi (solo tavoli a soldi finiti dopo l'aggiornamento); dopo la fine il registro non cambia più
  const st = useMemo(() => settleState(s), [s.lastSeq]); // eslint-disable-line react-hooks/exhaustive-deps
  const ranking = [...s.ps].sort((a, b) => (a.place || 99) - (b.place || 99));
  const mineNet = s.money.filter((m) => m.pid === me).reduce((t, m) => t + m.amount, 0);
  const winner = ranking[0];
  const free = pool(s) === 0;
  if (hide) {
    return (
      <button className="btn-accent fixed bottom-28 left-1/2 z-40 -translate-x-1/2 shadow-2xl" onClick={() => setHide(false)}>
        <Trophy size={16} /> {st ? 'Classifica e conti' : 'Classifica finale'}
      </button>
    );
  }
  return (
    <div className="fixed inset-0 z-[55] flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="Fine partita">
      <div className="absolute inset-0 bg-ink-950/80 backdrop-blur-sm" />
      <div className="relative max-h-[calc(100dvh-2rem)] w-full max-w-sm animate-pop overflow-y-auto overscroll-contain rounded-[30px] border border-accent-400/40 bg-ink-900 px-5 pt-5 text-center shadow-2xl shadow-accent-500/20">
        <div className="text-5xl">🏆</div>
        <div className="mt-1 font-display text-3xl uppercase leading-tight">
          {winner?.pid === me ? 'Hai vinto il torneo!' : <>Vince <span className="text-gradient">{playerOf(winner?.pid).name}</span></>}
        </div>
        <ol className={`mt-4 text-left ${st ? 'space-y-1' : 'space-y-1.5'}`}>
          {ranking.map((p) => (
            <li key={p.pid} className={`flex items-center gap-2.5 rounded-2xl px-3 ${st ? 'py-1.5' : 'py-2'} ${p.pid === me ? 'bg-accent-500/15 ring-1 ring-accent-400/50' : 'bg-white/[0.05]'}`}>
              <span className="w-7 text-center text-lg">{MEDAL[p.place] || <span className="font-display text-base text-stone-500">{p.place}°</span>}</span>
              <Avatar p={playerOf(p.pid)} size={st ? 26 : 30} />
              <span className="min-w-0 flex-1 truncate font-bold">{p.pid === me ? 'Tu' : playerOf(p.pid).name}</span>
              <span className={`font-display text-lg ${s.prizes[p.pid] ? 'text-ok-400' : 'text-stone-500'}`}>{s.prizes[p.pid] ? `+${eur(s.prizes[p.pid])}` : '—'}</span>
            </li>
          ))}
        </ol>
        {st ? (
          <TableSettle st={st} me={me} playerOf={playerOf} />
        ) : free ? (
          <p className="mt-3 text-sm text-stone-300">Si giocava gratis: nessuno deve niente a nessuno 😇</p>
        ) : (
          s.ps.some((p) => p.pid === me) && (
            <p className="mt-3 text-sm text-stone-300">
              Il tuo conto su questo tavolo: <b className={mineNet > 0 ? 'text-ok-400' : mineNet < 0 ? 'text-hot-400' : ''}>{eur(mineNet, { sign: true })}</b>
            </p>
          )
        )}
        <div className="sticky bottom-0 -mx-5 mt-1 flex gap-2 bg-ink-900 px-5 pb-5 pt-3">
          <button className="btn-ghost flex-1" onClick={() => setHide(true)}>Guarda il tavolo</button>
          <button className="btn-accent flex-1" onClick={onClose}>Ai tavoli</button>
        </div>
      </div>
    </div>
  );
}
