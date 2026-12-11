import { useEffect, useRef, useState } from 'react';
import { Camera, ArrowLeft, ArrowRight, Link2, Smartphone, RefreshCw, UserPlus, WifiOff } from 'lucide-react';
import PhotoCropper from './PhotoCropper.jsx';
import { Avatar } from './ui.jsx';
import { useStore } from '../lib/store.jsx';
import { parseInvite } from '../lib/remote.js';
import { randomEmoji, sameName } from '../lib/util.js';
import { firstStep } from '../lib/onboarding.js';

/**
 * Registrazione al primo avvio, a tutto schermo: nome → foto → benvenuto.
 * Se nel gruppo ci sono già dei giocatori si parte da "Chi sei?".
 * mode: 'register' (nessun nome su questo telefono) | 'photo' (registrato ma senza foto)
 */
export default function Welcome({ mode, onDone }) {
  const { players, me, setMe, addPlayer, updatePlayer, playerById, syncEnabled, setCfg, sync, syncNow } = useStore();
  const synced = sync.status === 'ok' || sync.status === 'error';
  const [step, setStep] = useState(() => firstStep({ mode, syncEnabled, players, synced }));
  const [name, setName] = useState('');
  const [photo, setPhoto] = useState('');
  const [isNew, setIsNew] = useState(false);
  const [err, setErr] = useState('');
  const [twin, setTwin] = useState(null);
  const [link, setLink] = useState('');
  const [slow, setSlow] = useState(false);
  const [crop, setCrop] = useState(null);
  const fileRef = useRef(null);
  const mePlayer = me ? playerById(me) : null;
  const sorted = [...players].sort((a, b) => a.name.localeCompare(b.name, 'it'));

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  // il gruppo arriva dalla sync → scelta del nome (così non si creano doppioni).
  // Si aspetta un giro di sync vero: uno stato "ok/errore" rimasto da prima non conta.
  const sawSync = useRef(false);
  const [failed, setFailed] = useState(''); // il collegamento non va: rete assente o link sbagliato
  useEffect(() => {
    if (sync.status === 'syncing') sawSync.current = true;
    else if (sync.status === 'ok') setFailed('');
    else if (sync.status === 'error' && sawSync.current) setFailed(sync.error || 'errore');
  }, [sync.status, sync.error]);
  useEffect(() => {
    if (step !== 'loading') return;
    if (players.length) setStep('who');
    else if (sawSync.current && sync.status === 'ok') setStep('name');
  }, [step, players.length, sync.status]);
  useEffect(() => {
    if (step !== 'loading') return;
    setSlow(false);
    const t = setTimeout(() => setSlow(true), 12000);
    return () => clearTimeout(t);
  }, [step]);

  const choosePhoto = () => fileRef.current?.click();
  const onFile = (e) => {
    const f = e.target.files?.[0];
    e.target.value = '';
    if (f) setCrop(f);
  };

  const join = (e) => {
    e.preventDefault();
    const c = parseInvite(link.trim());
    if (!c) return setErr('Link non valido: copia tutto il link ricevuto su WhatsApp.');
    setErr('');
    setFailed('');
    sawSync.current = false;
    setCfg({ url: c.url, key: c.key, room: c.room });
    setStep('loading');
  };
  const retry = () => {
    setFailed('');
    syncNow();
  };
  const otherLink = () => {
    setCfg({ url: '', key: '', room: '' });
    setFailed('');
    setLink('');
    setStep('join');
  };

  const pick = (p) => {
    setMe(p.id);
    setIsNew(false);
    setErr('');
    setTwin(null);
    setStep(p.photo ? 'done' : 'photo');
  };

  const submitName = (e) => {
    e.preventDefault();
    const n = name.trim();
    if (!n) return;
    const t = players.find((p) => sameName(p.name, n));
    if (t) {
      setTwin(t);
      return setErr(`«${t.name}» c’è già nel gruppo.`);
    }
    setErr('');
    setTwin(null);
    setIsNew(true);
    setStep('photo');
  };

  const finishPhoto = (withPhoto) => {
    const ph = withPhoto ? photo : '';
    if (isNew) {
      setMe(addPlayer(name.trim(), randomEmoji(), ph ? { photo: ph } : {}));
      setStep('done');
      return;
    }
    if (ph && me) updatePlayer(me, { photo: ph });
    if (mode === 'photo') onDone();
    else setStep('done');
  };

  /* ---- contenuto di ogni passo ---- */
  let label = '';
  let back = null;
  let body = null;
  let footer = null;
  const who = isNew ? name.trim() : mePlayer?.name || '';

  if (step === 'join') {
    label = 'Benvenuto';
    body = (
      <>
        <Logo />
        <h2 className="mt-6 font-display text-[2.4rem] uppercase leading-none tracking-wide">Entra nel gruppo</h2>
        <p className="mt-3 text-[15px] leading-relaxed text-stone-300">Incolla il link d’invito che ti hanno mandato su WhatsApp: così vedi serate, classifica e foto degli altri.</p>
        <form id="join-form" onSubmit={join} className="mt-5">
          <input className="input !py-3.5" placeholder="Incolla qui il link" value={link} onChange={(e) => { setLink(e.target.value); setErr(''); }} aria-label="Link d’invito" />
          {err && <p className="mt-2 text-sm font-bold text-hot-400">{err}</p>}
        </form>
      </>
    );
    footer = (
      <>
        <button form="join-form" className="btn-accent w-full !py-4 text-base"><Link2 size={18} /> Collega</button>
        <button className="mx-auto mt-3 block py-1 text-sm font-bold text-stone-400" onClick={() => { setErr(''); setStep('name'); }}>
          Non ho un link: organizzo io
        </button>
      </>
    );
  } else if (step === 'loading' && failed) {
    label = 'Ops';
    body = (
      <div className="flex flex-col items-center text-center">
        <WifiOff size={44} className="text-hot-400" />
        <h2 className="mt-5 font-display text-3xl uppercase tracking-wide">Non riesco a collegarmi</h2>
        <p className="mx-auto mt-2 max-w-xs text-[15px] leading-relaxed text-stone-300">
          Controlla di avere internet e riprova. Se ancora non va, forse il link è sbagliato: fattelo rimandare.
        </p>
        <p className="mx-auto mt-3 max-w-xs break-words text-xs text-stone-500">{failed}</p>
      </div>
    );
    footer = (
      <>
        <button className="btn-accent w-full !py-4 text-base" onClick={retry}><RefreshCw size={18} /> Riprova</button>
        <button className="btn-ghost mt-2.5 w-full" onClick={otherLink}><Link2 size={17} /> Incolla un altro link</button>
        <button className="mx-auto mt-3 block py-1 text-sm font-bold text-stone-400" onClick={() => setStep('name')}>Continua lo stesso</button>
      </>
    );
  } else if (step === 'loading') {
    label = 'Un attimo';
    body = (
      <div className="flex flex-col items-center text-center">
        <RefreshCw size={44} className="animate-spin text-accent-400" />
        <h2 className="mt-5 font-display text-3xl uppercase tracking-wide">Carico il gruppo…</h2>
        <p className="mt-2 text-stone-400">{slow ? 'Ci sta mettendo un po’: controlla la connessione.' : 'Prendo nomi e foto degli altri.'}</p>
      </div>
    );
    footer = slow && (
      <button className="btn-ghost w-full !py-4" onClick={() => setStep(players.length ? 'who' : 'name')}>Continua lo stesso</button>
    );
  } else if (step === 'who') {
    label = 'Registrazione';
    body = (
      <>
        <h2 className="font-display text-[2.6rem] uppercase leading-none tracking-wide">Chi sei?</h2>
        <p className="mt-2 text-[15px] text-stone-300">Se sei già nel gruppo, <b className="text-white">tocca il tuo nome</b>.</p>
        <div className="mt-5 grid grid-cols-3 gap-2.5">
          {sorted.map((p) => (
            <button
              key={p.id}
              onClick={() => pick(p)}
              className="flex min-w-0 flex-col items-center gap-2 rounded-2xl border border-white/[0.08] bg-white/[0.05] px-1 py-3 transition active:scale-95"
            >
              <Avatar p={p} size={56} />
              <span className="w-full truncate text-center text-sm font-bold">{p.name}</span>
            </button>
          ))}
        </div>
      </>
    );
    footer = (
      <button className="btn-ghost w-full !py-4 text-base" onClick={() => { setErr(''); setStep('name'); }}>
        <UserPlus size={18} /> Non ci sono: mi registro
      </button>
    );
  } else if (step === 'name') {
    label = 'Registrazione · 1/2';
    back = players.length ? () => setStep('who') : !syncEnabled ? () => setStep('join') : null;
    body = (
      <form id="name-form" onSubmit={submitName}>
        <Logo small />
        <h2 className="mt-5 font-display text-[2.6rem] uppercase leading-none tracking-wide">Come ti chiami?</h2>
        <p className="mt-2 text-[15px] text-stone-300">Il nome o il soprannome che vedranno gli altri.</p>
        <input
          className="input mt-5 !py-4 !text-lg"
          placeholder="Es. Marco, il Doge, Pippo…"
          value={name}
          onChange={(e) => { setName(e.target.value); setErr(''); setTwin(null); }}
          maxLength={20}
          autoComplete="nickname"
          enterKeyHint="next"
          autoFocus
          aria-label="Il tuo nome"
        />
        {err && (
          <div className="mt-3 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm">
            <b className="text-hot-400">{err}</b>
            {twin && (
              <div className="mt-2 flex items-center gap-2">
                <Avatar p={twin} size={32} />
                <span className="min-w-0 flex-1 text-stone-300">Sei tu? Altrimenti aggiungi un’iniziale.</span>
                <button type="button" className="btn-accent btn-sm shrink-0" onClick={() => pick(twin)}>Sono io</button>
              </div>
            )}
          </div>
        )}
      </form>
    );
    footer = (
      <button form="name-form" className="btn-accent w-full !py-4 text-base" disabled={!name.trim()}>
        Avanti <ArrowRight size={18} />
      </button>
    );
  } else if (step === 'photo') {
    label = isNew ? 'Registrazione · 2/2' : 'La tua foto';
    back = mode === 'photo' ? null : isNew ? () => setStep('name') : () => setStep('who');
    body = (
      <div className="text-center">
        <h2 className="font-display text-[2.3rem] uppercase leading-none tracking-wide">
          {isNew ? 'Ora la tua foto' : `Ciao ${who}!`}
        </h2>
        <p className="mx-auto mt-2 max-w-xs text-[15px] text-stone-300">
          {isNew ? 'Scegline una dal telefono: è la faccia che vedranno tutti in classifica (e nelle gufate).' : 'Manca la tua foto: scegline una dal telefono, la vedranno tutti in classifica.'}
        </p>
        <button
          type="button"
          onClick={choosePhoto}
          className={`relative mx-auto mt-6 flex h-44 w-44 items-center justify-center overflow-hidden rounded-full border-[3px] ${photo ? 'border-solid' : 'border-dashed'} border-accent-400/80 bg-accent-500/10 text-accent-300 shadow-[0_0_50px_-10px] shadow-accent-500/60 transition active:scale-95`}
          aria-label={photo ? 'Cambia foto' : 'Scegli una foto'}
        >
          {photo ? (
            <img src={photo} alt="" className="h-full w-full object-cover" />
          ) : (
            <span className="flex flex-col items-center gap-2">
              <Camera size={42} />
              <span className="text-xs font-extrabold uppercase tracking-wider">Tocca e scegli</span>
            </span>
          )}
        </button>
        {photo && (
          <button className="mt-3 text-sm font-bold text-accent-300 underline underline-offset-4" onClick={choosePhoto}>Cambia foto</button>
        )}
      </div>
    );
    footer = (
      <>
        {photo ? (
          <button className="btn-accent w-full !py-4 text-base" onClick={() => finishPhoto(true)}>
            {isNew ? 'Entra nel gruppo' : 'Salva la foto'} <ArrowRight size={18} />
          </button>
        ) : (
          <button className="btn-accent w-full !py-4 text-base" onClick={choosePhoto}><Camera size={18} /> Scegli una foto</button>
        )}
        <button className="mx-auto mt-3 block py-1 text-sm font-bold text-stone-400" onClick={() => finishPhoto(false)}>
          Salta, la metto dopo
        </button>
      </>
    );
  } else if (step === 'done') {
    label = 'Fatto';
    body = (
      <div className="flex flex-col items-center text-center">
        {mePlayer && <Avatar p={mePlayer} size={128} className="ring-4 !ring-accent-400/70 shadow-[0_0_60px_-10px] shadow-accent-500/70" />}
        <h2 className="mt-6 font-display text-[2.3rem] uppercase leading-none tracking-wide">
          {isNew ? 'Benvenuto nel gruppo!' : `Eccoti, ${who}!`} 🎉
        </h2>
        <p className="mx-auto mt-3 max-w-xs text-[15px] leading-relaxed text-stone-300">
          Il telefono ora si ricorda che sei tu. Per cambiare foto o nome tocca la tua faccina in alto a destra.
        </p>
      </div>
    );
    footer = (
      <>
        <button className="btn-accent w-full !py-4 text-base" onClick={() => onDone()}>Iniziamo <ArrowRight size={18} /></button>
        <button className="btn-ghost mt-2.5 w-full" onClick={() => onDone('install')}><Smartphone size={17} /> Metti l’app sulla Home</button>
      </>
    );
  }

  return (
    <div className="fixed inset-0 z-[65] flex flex-col bg-ink-950/[0.97] backdrop-blur-xl" role="dialog" aria-modal="true" aria-label="Registrazione">
      <div className="safe-t flex items-center justify-between px-5 pt-3">
        {back ? (
          <button onClick={back} className="rounded-full bg-white/[0.08] p-2 text-stone-200" aria-label="Indietro"><ArrowLeft size={18} /></button>
        ) : (
          <span className="h-9 w-9" />
        )}
        <span className="font-display text-sm uppercase tracking-[0.3em] text-alt-300">{label}</span>
        <span className="h-9 w-9" />
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-6 py-4">
        <div className="mx-auto my-auto w-full max-w-sm">{body}</div>
      </div>

      <div className="safe-b px-6 pt-2">
        <div className="mx-auto w-full max-w-sm">{footer}</div>
      </div>

      <input ref={fileRef} type="file" accept="image/*" className="sr-only" tabIndex={-1} aria-hidden="true" onChange={onFile} />
      {crop && <PhotoCropper file={crop} onDone={(url) => { setPhoto(url); setCrop(null); }} onCancel={() => setCrop(null)} />}
    </div>
  );
}

const Logo = ({ small = false }) => (
  <div className={small ? 'flex items-center gap-2.5' : 'flex flex-col items-start gap-4'}>
    <span className={`flex items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-brand-600 text-white shadow-xl shadow-accent-500/40 ${small ? 'h-9 w-9 text-lg' : 'h-16 w-16 text-3xl'}`}>♠</span>
    <span className={`font-display uppercase tracking-wide ${small ? 'text-xl' : 'text-2xl'}`}>
      I <span className="text-gradient">Ludopatici</span>
    </span>
  </div>
);
