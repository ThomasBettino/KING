import { useEffect, useRef, useState } from 'react';
import { Phone, PhoneOff, Mic, MicOff, X, Loader2, Volume2, Headphones, LifeBuoy, ChevronLeft, Eye, EyeOff } from 'lucide-react';
import { useCall, joinCall, leaveCall, setMute, resumeAudio, clearCallNotice, callKey, CALL_MAX, readTurn, saveTurn, testTurn, parseTurnInput, turnHost } from '../../lib/call.js';
import { unlockAudio, play, buzz } from '../../lib/sounds.js';
import { Avatar } from '../ui.jsx';

/** La mia chiamata, vista da un tavolo: ci sono dentro (here), sto entrando (joining), sono in un altro tavolo (elsewhere) */
export function callAt(call, cfg, tid) {
  const same = call.key === callKey(cfg) && call.tid === tid;
  return { here: same && call.status === 'on', joining: same && call.status === 'joining', elsewhere: call.status !== 'off' && !same };
}

const listNames = (names) => (names.length > 1 ? `${names.slice(0, -1).join(', ')} e ${names[names.length - 1]}` : names[0] || '');

/** Il tasto della chiamata in alto al tavolo: verde se sono dentro, col numero di chi c'è */
export function CallButton({ roster, here, joining, elsewhere, onClick }) {
  const n = roster.list.length;
  const live = !here && !joining && n > 0;
  return (
    <button
      onClick={onClick}
      className={`relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full border min-[375px]:h-10 min-[375px]:w-10 ${
        here ? 'border-ok-300/70 bg-ok-500 text-white shadow-lg shadow-ok-500/40' : live ? 'border-ok-400/60 bg-ok-500/15 text-ok-300' : 'border-white/10 bg-white/[0.06]'
      }`}
      aria-label={
        here ? `Sei in chiamata (${n} ${n === 1 ? 'persona' : 'persone'})` : n ? `Chiamata del tavolo: ${n} ${n === 1 ? 'persona' : 'persone'} dentro` : elsewhere ? 'Chiamata del tavolo (sei in chiamata a un altro tavolo)' : 'Chiamata del tavolo'
      }
      title="Chiamata"
    >
      {live && <span className="absolute inset-0 animate-ping rounded-full bg-ok-400/30" />}
      {joining ? <Loader2 size={18} className="animate-spin" /> : <Phone size={17} className={here ? 'fill-current' : ''} />}
      {elsewhere && !n && <span className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full bg-ok-400 ring-2 ring-ink-950" />}
      {n > 0 && (
        <span className={`absolute -right-1 -top-1 flex h-[18px] min-w-[18px] items-center justify-center rounded-full px-1 text-[10px] font-extrabold leading-none ring-2 ring-ink-950 ${here ? 'bg-ink-900 text-ok-300' : 'bg-ok-500 text-white'}`}>
          {n}
        </span>
      )}
    </button>
  );
}

/** Il microfono acceso o spento (accanto al mio nome al tavolo, e nella barra fuori dal tavolo) */
export function MicToggle({ call, size = 34, className = '' }) {
  const on = !call.mute;
  return (
    <button
      onClick={() => {
        unlockAudio();
        resumeAudio();
        setMute(on);
        buzz(15);
      }}
      className={`relative flex shrink-0 items-center justify-center rounded-full transition-shadow ${on ? 'bg-ok-500 text-white' : 'bg-hot-600 text-white'} ${on && call.talking ? 'shadow-[0_0_0_3px_rgb(var(--ok-300)),0_0_16px_3px_rgb(var(--ok-400)/0.6)]' : ''} ${className}`}
      style={{ width: size, height: size }}
      aria-label={on ? 'Microfono acceso: tocca per il muto' : 'Sei in muto: tocca per parlare'}
      aria-pressed={!on}
      title={on ? 'Muto' : 'Riattiva il microfono'}
    >
      {on ? <Mic size={Math.round(size * 0.5)} /> : <MicOff size={Math.round(size * 0.5)} />}
    </button>
  );
}

/** Il segno sul posto al tavolo: in chiamata (cuffie) o in muto */
export const VoiceMark = ({ v }) =>
  v ? (
    v.mute ? (
      <MicOff size={10} className="-mt-px mr-0.5 inline text-hot-400" aria-label="in chiamata, in muto" />
    ) : (
      <Headphones size={10} className="-mt-px mr-0.5 inline text-ok-300" aria-label="in chiamata" />
    )
  ) : null;

/** Chi parla si illumina (anello verde intorno alla faccina) */
export const TalkRing = ({ on, inset = -3 }) => (
  <span
    data-talk={on ? '1' : '0'}
    className={`pointer-events-none absolute rounded-full transition-opacity duration-150 ${on ? 'opacity-100' : 'opacity-0'}`}
    style={{ inset, boxShadow: '0 0 0 3px rgb(var(--ok-400)), 0 0 16px 4px rgb(var(--ok-400) / 0.55)' }}
  />
);

const stateText = { connected: 'in linea', connecting: 'mi collego…', failed: 'non si collega · riprovo' };
const routeText = { direct: ' · diretto', relay: ' · via server' };

/** La chiamata del tavolo: chi c'è, entra, muto, riattacca */
export function CallSheet({ cfg, tid, title, roster, me, myName, playerOf, nameOf, onClose, onNeedMe }) {
  const call = useCall();
  const { here, joining, elsewhere } = callAt(call, cfg, tid);
  const [view, setView] = useState('call'); // 'call' | 'turn' (server di appoggio)
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && close.current();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, []);

  const join = () => {
    if (!me) {
      onNeedMe();
      return;
    }
    unlockAudio();
    joinCall(cfg, tid, { pid: me, name: myName }, { title });
  };
  const hangUp = () => {
    leaveCall();
    play('callout');
    buzz(30);
  };
  const others = roster.list.filter((e) => e.pid !== me);
  const failed = here ? call.peers.filter((p) => p.state === 'failed') : [];

  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center sm:items-center" role="dialog" aria-modal="true" aria-label="Chiamata del tavolo">
      <div className="absolute inset-0 bg-ink-950/70 backdrop-blur-sm" onClick={onClose} />
      <div className="safe-b relative flex max-h-[85vh] w-full flex-col rounded-t-[32px] border border-white/10 bg-ink-900 shadow-2xl shadow-black animate-pop sm:max-w-md sm:rounded-[32px]">
        <div className="mx-auto mt-2.5 h-1.5 w-10 shrink-0 rounded-full bg-white/20 sm:hidden" />
        <div className="flex shrink-0 items-center justify-between px-5 pb-1 pt-2">
          <h2 className="font-display text-2xl uppercase tracking-wide text-gradient">Chiamata del tavolo</h2>
          <button onClick={onClose} className="rounded-full bg-white/[0.06] p-2 text-stone-300 hover:bg-white/10" aria-label="Chiudi">
            <X size={20} />
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 pb-4">
          {view === 'turn' ? (
            <TurnSetup cfg={cfg} me={me} myName={myName} onBack={() => setView('call')} />
          ) : here ? (
            <>
              <p className={`text-sm font-bold ${call.net ? 'text-hot-400' : 'text-ok-300'}`}>
                {call.net ? '📡 Connessione persa: riprovo da solo… (chi è già in linea si sente lo stesso)' : `🟢 In chiamata · ${1 + call.peers.length} ${call.peers.length ? 'persone' : 'persona'}`}
              </p>
              {call.needTap && (
                <button className="btn-accent mt-3 w-full" onClick={() => resumeAudio()}>
                  <Volume2 size={18} /> Tocca per sentire gli altri
                </button>
              )}
              {call.micOff && (
                <button className="btn-ghost mt-3 w-full !border-hot-400/50 text-hot-400" onClick={() => resumeAudio()}>
                  <MicOff size={18} /> Il microfono si è spento: tocca per riaccenderlo
                </button>
              )}
              <ul className="mt-3 space-y-1.5">
                <li className="flex items-center gap-3 rounded-2xl bg-white/[0.04] p-2.5">
                  <span className="relative">
                    <Avatar p={playerOf(me)} size={42} />
                    <TalkRing on={call.talking && !call.mute} />
                  </span>
                  <span className="min-w-0 flex-1">
                    <b className="block truncate text-sm">Tu</b>
                    <span className={`text-xs font-bold ${call.mute ? 'text-hot-400' : 'text-stone-400'}`}>{call.mute ? '🔇 Sei in muto: non ti sentono' : call.talking ? '🗣️ Ti sentono' : '🎤 Microfono acceso'}</span>
                  </span>
                </li>
                {call.peers.map((p) => (
                  <li key={p.pid} className="flex items-center gap-3 rounded-2xl bg-white/[0.04] p-2.5" data-peer={p.pid} data-state={p.state}>
                    <span className="relative">
                      <Avatar p={playerOf(p.pid)} size={42} className={p.state === 'connected' ? '' : 'opacity-50'} />
                      <TalkRing on={p.talking} />
                    </span>
                    <span className="min-w-0 flex-1">
                      <b className="block truncate text-sm">{nameOf(p.pid) || p.name}</b>
                      <span className={`text-xs font-bold ${p.state === 'failed' ? 'text-hot-400' : p.state === 'connected' ? 'text-ok-300' : 'text-stone-400'}`} data-route={p.route || ''}>
                        {p.state !== 'connected' && <Loader2 size={11} className="-mt-px mr-1 inline animate-spin" />}
                        {stateText[p.state]}
                        {p.state === 'connected' && p.route ? routeText[p.route] : ''}
                      </span>
                    </span>
                    {p.mute && <MicOff size={18} className="shrink-0 text-hot-400" aria-label="in muto" />}
                  </li>
                ))}
              </ul>
              {!call.peers.length && <p className="mt-3 text-center text-sm text-stone-400">Per ora ci sei solo tu: appena entra qualcuno vi sentite. Intanto chiamali su WhatsApp! 😄</p>}
              {failed.length > 0 && (
                <div className="mt-3 rounded-2xl bg-hot-500/10 p-3 text-xs leading-snug text-stone-300" data-failbox="">
                  {call.relay ? (
                    <p>
                      😕 Con {listNames(failed.map((p) => nameOf(p.pid) || p.name))} non si collega neanche passando dal server di appoggio: controllate la connessione, o che i dati del server siano giusti. Intanto riprovo da solo.
                    </p>
                  ) : (
                    <>
                      <p>
                        😕 Con {listNames(failed.map((p) => nameOf(p.pid) || p.name))} la voce non trova una strada diretta. Succede con i ripetitori Wi-Fi, i dati del telefono o le reti che isolano i dispositivi (anche nella stessa casa).
                        La soluzione è il <b>server di appoggio</b>: gratis, si imposta una volta e vale per tutto il gruppo.
                      </p>
                      <button className="btn-accent btn-sm mt-2 w-full" onClick={() => setView('turn')}>
                        <LifeBuoy size={15} /> Attiva il server di appoggio
                      </button>
                    </>
                  )}
                  {failed.map((p) =>
                    p.why ? (
                      <p key={p.pid} className="mt-1.5 text-[10px] text-stone-500">
                        Strade · tu: {p.why.mine} · {nameOf(p.pid) || p.name}: {p.why.theirs}
                      </p>
                    ) : null,
                  )}
                </div>
              )}
            </>
          ) : (
            <>
              {others.length ? (
                <div>
                  <p className="text-sm font-bold text-ok-300">🟢 In chiamata adesso</p>
                  <div className="mt-2 flex flex-wrap gap-3">
                    {others.map((e) => (
                      <span key={e.pid} className="flex w-16 flex-col items-center gap-1 text-center">
                        <span className="relative">
                          <Avatar p={playerOf(e.pid)} size={46} />
                          {e.mute && <MicOff size={14} className="absolute -bottom-0.5 -right-0.5 rounded-full bg-ink-900 p-0.5 text-hot-400" />}
                        </span>
                        <span className="w-full truncate text-[11px] font-bold">{nameOf(e.pid) || e.name}</span>
                      </span>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="text-sm font-bold text-stone-300">Nessuno in chiamata: aprila tu, gli altri ti sentono appena entrano.</p>
              )}
              <p className="mt-3 text-sm leading-snug text-stone-400">
                📞 Una telefonata di gruppo con chi è a questo tavolo: parli e senti tutti, e intanto giochi. Puoi chiudere questa finestra, uscire dal tavolo o mettere il muto: la chiamata resta accesa finché non riattacchi.
              </p>
              {elsewhere && (
                <p className="mt-3 rounded-2xl bg-accent-500/10 p-3 text-xs leading-snug text-stone-300">
                  Sei già in chiamata {call.title ? `al tavolo «${call.title}»` : 'a un altro tavolo'}: entrando qui chiudi quella.
                </p>
              )}
              {call.error && <p className="mt-3 rounded-2xl bg-hot-500/15 p-3 text-sm font-bold leading-snug text-hot-400">{call.error}</p>}
              {others.length >= CALL_MAX && <p className="mt-3 text-sm font-bold text-hot-400">La chiamata è piena: al massimo {CALL_MAX} persone.</p>}
            </>
          )}
        </div>

        <div className={`shrink-0 border-t border-white/10 px-5 pb-3 pt-3 ${view === 'turn' ? 'hidden' : ''}`}>
          {here ? (
            <div className="flex gap-2">
              <button className={`flex-1 ${call.mute ? 'btn-accent' : 'btn-ghost'}`} onClick={() => { unlockAudio(); resumeAudio(); setMute(!call.mute); buzz(15); }}>
                {call.mute ? <Mic size={18} /> : <MicOff size={18} />} {call.mute ? 'Riattiva il microfono' : 'Muto'}
              </button>
              <button className="btn-hot flex-1" onClick={hangUp}>
                <PhoneOff size={18} /> Riattacca
              </button>
            </div>
          ) : joining ? (
            <div className="flex gap-2">
              <button className="btn-ok flex-[2]" disabled>
                <Loader2 size={18} className="animate-spin" /> Accendo il microfono…
              </button>
              <button className="btn-ghost flex-1" onClick={() => leaveCall()}>
                Annulla
              </button>
            </div>
          ) : (
            <button className="btn-ok w-full" onClick={join} disabled={others.length >= CALL_MAX}>
              <Phone size={18} className="fill-current" /> {elsewhere ? 'Sposta la chiamata qui' : others.length ? 'Entra in chiamata' : 'Apri la chiamata'}
            </button>
          )}
          {here && <p className="mt-2 text-center text-[11px] leading-snug text-stone-500">🎧 Con le cuffie niente eco. Su iPhone tieni l’app aperta: in secondo piano il microfono si ferma.</p>}
          <button onClick={() => setView('turn')} className="mx-auto mt-1.5 flex items-center gap-1.5 text-[11px] font-bold text-stone-400 underline-offset-2 hover:underline">
            <LifeBuoy size={13} /> Server di appoggio{here ? (call.relay ? ': attivo' : ': spento') : ''}
          </button>
        </div>
      </div>
    </div>
  );
}

const TURN_WHY = {
  timeout: 'Il server non risponde: controlla l’indirizzo (e che la rete non lo blocchi).',
  refused: 'Il server non accetta utente e password: ricopiali (occhio agli spazi).',
  error: 'Questo telefono non riesce a provarlo: riprova da Safari o Chrome.',
};

/** Il server di appoggio (TURN) del gruppo: quando due telefoni non si trovano, la voce passa da lì */
function TurnSetup({ cfg, me, myName, onBack }) {
  const [cur, setCur] = useState(undefined); // undefined = carico, null = mai impostato
  const [edit, setEdit] = useState(false);
  const [server, setServer] = useState('');
  const [user, setUser] = useState('');
  const [pass, setPass] = useState('');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null); // { ok: true | false | null, text }
  useEffect(() => {
    let on = true;
    readTurn(cfg).then(
      (t) => on && setCur(t),
      () => on && setCur(null),
    );
    return () => {
      on = false;
    };
  }, [cfg.url, cfg.room]); // eslint-disable-line react-hooks/exhaustive-deps
  const active = !!(cur && cur.servers.length);
  const who = { pid: me, name: myName };

  const save = async () => {
    if (!me) {
      setMsg({ ok: false, text: 'Prima dimmi chi sei (dal profilo).' });
      return;
    }
    let servers;
    try {
      servers = parseTurnInput({ server, username: user, password: pass });
    } catch (e) {
      setMsg({ ok: false, text: e.message });
      return;
    }
    setBusy(true);
    setMsg({ ok: null, text: 'Provo il server…' });
    const r = await testTurn(servers);
    if (!r.ok) {
      setMsg({ ok: false, text: TURN_WHY[r.why] || TURN_WHY.error });
      setBusy(false);
      return;
    }
    try {
      setCur(await saveTurn(cfg, servers, who));
      setEdit(false);
      setServer('');
      setUser('');
      setPass('');
      setMsg({ ok: true, text: '✅ Funziona! Da ora, quando due telefoni non si trovano, la voce passa da qui.' });
    } catch {
      setMsg({ ok: false, text: 'Non riesco a salvarlo: controlla la connessione e riprova.' });
    }
    setBusy(false);
  };
  const check = async () => {
    setBusy(true);
    setMsg({ ok: null, text: 'Provo il server…' });
    const r = await testTurn(cur.servers);
    setMsg(r.ok ? { ok: true, text: '✅ Il server risponde.' } : { ok: false, text: TURN_WHY[r.why] || TURN_WHY.error });
    setBusy(false);
  };
  const remove = async () => {
    if (!window.confirm('Togliere il server di appoggio per tutto il gruppo?')) return;
    setBusy(true);
    try {
      setCur(await saveTurn(cfg, [], who));
      setMsg({ ok: true, text: 'Tolto: le chiamate provano solo la strada diretta.' });
    } catch {
      setMsg({ ok: false, text: 'Non riesco a toglierlo: riprova.' });
    }
    setBusy(false);
  };

  return (
    <div data-turn="">
      <button onClick={onBack} className="mb-1 inline-flex items-center gap-1 text-sm font-bold text-stone-400">
        <ChevronLeft size={16} /> Torna alla chiamata
      </button>
      <h3 className="flex items-center gap-2 font-display text-xl uppercase tracking-wide">
        <LifeBuoy size={20} className="text-accent-300" /> Server di appoggio
      </h3>
      <p className="mt-1 text-sm leading-snug text-stone-400">
        Se due telefoni restano su «mi collego…» non trovano una strada diretta (ripetitori Wi-Fi, dati del telefono, reti che isolano i dispositivi): allora la voce passa da un server di appoggio. Si imposta una volta e vale per tutto il gruppo. La voce resta cifrata da telefono a telefono: il server la passa senza poterla ascoltare.
      </p>

      {cur === undefined ? (
        <p className="mt-3 flex items-center gap-2 text-sm text-stone-400">
          <Loader2 size={16} className="animate-spin" /> Guardo se c’è già…
        </p>
      ) : active && !edit ? (
        <div className="mt-3 rounded-2xl border border-ok-400/40 bg-ok-500/10 p-3">
          <p className="text-sm font-bold text-ok-300">🟢 Attivo: {turnHost(cur)}</p>
          <p className="text-xs text-stone-400">
            Impostato da {cur.name || 'qualcuno del gruppo'}
            {cur.at ? ` il ${new Date(cur.at).toLocaleDateString('it-IT', { day: 'numeric', month: 'short' })}` : ''}
          </p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            <button className="btn-ghost btn-sm" onClick={check} disabled={busy}>
              Prova
            </button>
            <button className="btn-ghost btn-sm" onClick={() => setEdit(true)} disabled={busy}>
              Cambia
            </button>
            <button className="btn-ghost btn-sm text-hot-400" onClick={remove} disabled={busy}>
              Togli
            </button>
          </div>
        </div>
      ) : (
        <>
          <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-sm leading-snug text-stone-300">
            <li>
              Vai su{' '}
              <a href="https://www.expressturn.com/" target="_blank" rel="noreferrer" className="font-bold text-accent-300 underline">
                expressturn.com
              </a>{' '}
              e crea un account gratis (il piano gratuito dà 1 TB al mese: centinaia di ore di chiamate).
            </li>
            <li>
              Nella tua pagina trovi il <b>server</b> (tipo relay1.expressturn.com:3478), l’<b>utente</b> e la <b>password</b>: copiali qui sotto.
            </li>
            <li>
              Tocca <b>Salva e prova</b>: l’app controlla che funzioni.
            </li>
          </ol>
          <label className="label mt-3" htmlFor="turn-server">
            Server
          </label>
          <textarea id="turn-server" className="input min-h-[3rem] resize-none py-2.5 text-sm" rows={1} value={server} onChange={(e) => setServer(e.target.value)} placeholder="relay1.expressturn.com:3478" autoCapitalize="none" autoCorrect="off" spellCheck={false} />
          <label className="label mt-2.5" htmlFor="turn-user">
            Utente
          </label>
          <input id="turn-user" className="input py-2.5 text-sm" value={user} onChange={(e) => setUser(e.target.value)} autoCapitalize="none" autoCorrect="off" spellCheck={false} autoComplete="off" />
          <label className="label mt-2.5" htmlFor="turn-pass">
            Password
          </label>
          <span className="relative block">
            <input id="turn-pass" className="input py-2.5 pr-11 text-sm" type={show ? 'text' : 'password'} value={pass} onChange={(e) => setPass(e.target.value)} autoCapitalize="none" autoCorrect="off" spellCheck={false} autoComplete="off" />
            <button type="button" onClick={() => setShow(!show)} className="absolute right-3 top-1/2 -translate-y-1/2 text-stone-400" aria-label={show ? 'Nascondi la password' : 'Mostra la password'}>
              {show ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </span>
          <div className="mt-3 flex gap-2">
            {edit && (
              <button className="btn-ghost flex-1" onClick={() => setEdit(false)} disabled={busy}>
                Annulla
              </button>
            )}
            <button className="btn-ok flex-[2]" onClick={save} disabled={busy}>
              {busy ? <Loader2 size={17} className="animate-spin" /> : <LifeBuoy size={17} />} Salva e prova
            </button>
          </div>
          <p className="mt-2 text-[11px] leading-snug text-stone-500">
            Va bene anche un altro servizio TURN (per esempio Metered): nel campo Server puoi incollare tutto il pezzo «iceServers» che ti dà il sito. Utente e password li vede solo chi è del gruppo.
          </p>
        </>
      )}
      {msg && (
        <p className={`mt-3 rounded-2xl p-3 text-sm font-bold leading-snug ${msg.ok === false ? 'bg-hot-500/15 text-hot-400' : msg.ok ? 'bg-ok-500/15 text-ok-300' : 'bg-white/[0.05] text-stone-300'}`} role="status">
          {msg.text}
        </p>
      )}
    </div>
  );
}

/** Fuori dal tavolo: la barra verde della chiamata in corso (tocca per tornare al tavolo) */
export function CallBar({ onOpen, bottom }) {
  const call = useCall();
  // la chiamata si è chiusa da sola (un altro telefono): lo si dice qui
  useEffect(() => {
    if (!call.notice || call.status !== 'off') return undefined;
    const t = setTimeout(clearCallNotice, 6000);
    return () => clearTimeout(t);
  }, [call.notice, call.status]);
  if (call.status === 'off') {
    if (!call.notice) return null;
    return (
      <button onClick={clearCallNotice} className="fixed inset-x-4 z-[46] mx-auto flex max-w-sm animate-toast-in items-center gap-3 rounded-2xl border border-white/10 bg-ink-900/95 p-3 text-left text-sm shadow-2xl backdrop-blur" style={{ bottom }}>
        <span className="text-xl">📴</span>
        <span className="min-w-0 flex-1 leading-snug">{call.notice}</span>
      </button>
    );
  }
  const n = 1 + call.peers.length;
  return (
    <div className="fixed inset-x-4 z-[46] mx-auto flex max-w-sm animate-toast-in items-center gap-2 rounded-full border border-ok-300/50 bg-ok-500/95 p-1.5 pl-2 text-white shadow-2xl shadow-black/60 backdrop-blur" style={{ bottom }} role="status" data-callbar="">
      <button onClick={onOpen} className="flex min-w-0 flex-1 items-center gap-2 text-left" aria-label="Torna al tavolo della chiamata">
        <span className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/20">
          {call.status === 'joining' ? <Loader2 size={17} className="animate-spin" /> : <Phone size={16} className="fill-current" />}
        </span>
        <span className="min-w-0">
          <b className="block truncate text-sm leading-tight">{call.status === 'joining' ? 'Entro in chiamata…' : `In chiamata · ${n} ${n === 1 ? 'persona' : 'persone'}`}</b>
          <span className="block truncate text-[11px] leading-tight text-white/85">{call.title ? `«${call.title}» · ` : ''}tocca per tornare al tavolo</span>
        </span>
      </button>
      {call.status === 'on' && <MicToggle call={call} size={36} className="ring-2 ring-white/40" />}
      <button
        onClick={() => {
          leaveCall();
          play('callout');
        }}
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-hot-600 text-white ring-2 ring-white/40"
        aria-label="Riattacca"
        title="Riattacca"
      >
        <PhoneOff size={17} />
      </button>
    </div>
  );
}

/** Al tavolo: avvisi e suoni della chiamata (chi la apre, chi entra, chi esce, chi non si collega) */
export function useCallToasts({ call, roster, here, me, nameOf, toast, onOpen }) {
  // fuori dalla chiamata: c'è qualcuno dentro, o qualcuno la apre
  const known = useRef(null);
  const ids = roster.list.map((e) => e.pid).filter((p) => p !== me);
  const sig = roster.ready ? ids.join(',') : null;
  useEffect(() => {
    if (sig == null) return;
    const prev = known.current;
    known.current = new Set(ids);
    if (here || call.status === 'joining') return;
    if (prev == null) {
      if (ids.length) toast(`📞 In chiamata: ${listNames(ids.map(nameOf))}. Entra anche tu!`, 'info', onOpen);
      return;
    }
    if (!prev.size && ids.length) {
      toast(`📞 ${nameOf(ids[0])} ha aperto la chiamata del tavolo: entra!`, 'info', onOpen);
      play('ring');
      buzz([40, 60, 40]);
    }
  }, [sig, here]); // eslint-disable-line react-hooks/exhaustive-deps

  // in chiamata: entro io, entra o esce qualcuno, qualcuno non si collega
  const peers = useRef(null);
  const failed = useRef(new Set());
  const wasIn = useRef(null); // ero già in chiamata quando ho aperto il tavolo: niente "sei in chiamata"
  if (wasIn.current === null) wasIn.current = here;
  const psig = here ? call.peers.map((p) => `${p.pid}:${p.state}`).join(',') : null;
  useEffect(() => {
    if (psig == null) {
      peers.current = null;
      failed.current = new Set();
      return;
    }
    const cur = new Set(call.peers.map((p) => p.pid));
    const prev = peers.current;
    peers.current = cur;
    if (!prev) {
      if (!wasIn.current) {
        toast(cur.size ? '📞 Sei in chiamata: parla pure!' : '📞 Chiamata aperta: aspetto gli altri…');
        play('callin');
      }
      wasIn.current = false;
      return;
    }
    for (const pid of cur) {
      if (!prev.has(pid)) {
        toast(`📞 ${nameOf(pid)} è in chiamata`);
        play('callin');
      }
    }
    for (const pid of prev) {
      if (!cur.has(pid)) {
        toast(`📴 ${nameOf(pid)} ha lasciato la chiamata`);
        play('callout');
      }
    }
    for (const p of call.peers) {
      if (p.state === 'failed' && !failed.current.has(p.pid)) {
        failed.current.add(p.pid);
        toast(call.relay ? `😕 Con ${nameOf(p.pid)} la chiamata non si collega: riprovo` : `😕 Con ${nameOf(p.pid)} la voce non trova la strada: tocca qui`, 'bad', onOpen);
      } else if (p.state === 'connected') failed.current.delete(p.pid);
    }
  }, [psig]); // eslint-disable-line react-hooks/exhaustive-deps

  // la chiamata si è chiusa da sola, o non è partita (microfono bloccato…)
  useEffect(() => {
    if (!call.notice) return;
    toast(call.notice, 'bad');
    clearCallNotice();
  }, [call.notice]); // eslint-disable-line react-hooks/exhaustive-deps
}
