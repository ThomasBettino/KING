import { useRef, useState } from 'react';
import { Camera, ImagePlus, Trash2, Users, X, Check, LogOut } from 'lucide-react';
import Modal from './Modal.jsx';
import PhotoCropper from './PhotoCropper.jsx';
import { Avatar } from './ui.jsx';
import { TicketStub } from './Ticket.jsx';
import { useStore } from '../lib/store.jsx';
import { EMOJIS, randomEmoji, sameName } from '../lib/util.js';
import { ticketsOf } from '../lib/tickets.js';
import { usePokerRoom } from '../lib/poker/room.js';
import PokerBalance from './poker/Balance.jsx';

/**
 * Registrazione e profilo.
 * - "Chi sei?": tocchi il tuo nome se ci sei già, altrimenti ti registri con nome e (se vuoi) una foto dal telefono.
 * - "Il tuo profilo": cambi o togli la foto, l'emoji e il nome.
 */
export default function Profile({ onClose }) {
  const { players, me, setMe, addPlayer, updatePlayer, playerById, access } = useStore();
  const locked = access?.status === 'ok'; // con l'account il giocatore è quello legato all'account: non si cambia
  const mePlayer = me ? playerById(me) : null;
  const [mode, setMode] = useState(mePlayer ? 'me' : 'pick');
  const [welcome, setWelcome] = useState('');
  const [name, setName] = useState('');
  const [photo, setPhoto] = useState('');
  const [error, setError] = useState('');
  const [crop, setCrop] = useState(null); // { file, target: 'new' | 'me' }
  const fileRef = useRef(null);
  const target = useRef('new');

  const choosePhoto = (t) => {
    target.current = t;
    fileRef.current?.click();
  };
  const onFile = (e) => {
    const f = e.target.files?.[0];
    e.target.value = '';
    if (f) setCrop({ file: f, target: target.current });
  };
  const onCropped = (url) => {
    if (crop.target === 'me' && me) updatePlayer(me, { photo: url });
    else setPhoto(url);
    setCrop(null);
  };

  const choose = (p) => {
    setMe(p.id);
    setWelcome(`Ciao ${p.name}! Il telefono ora si ricorda che sei tu.`);
    setMode('me');
  };

  const register = (e) => {
    e.preventDefault();
    const n = name.trim();
    if (!n) return setError('Scrivi il tuo nome.');
    const twin = players.find((p) => sameName(p.name, n));
    if (twin) return setError(`“${twin.name}” c’è già: se sei tu toccalo qui sopra, altrimenti aggiungi un’iniziale o un soprannome.`);
    setMe(addPlayer(n, randomEmoji(), photo ? { photo } : {}));
    setName('');
    setPhoto('');
    setError('');
    setWelcome(`Benvenuto nel gruppo, ${n}! 🎉`);
    setMode('me');
  };

  const showMe = mode === 'me' && mePlayer;
  const sorted = [...players].sort((a, b) => a.name.localeCompare(b.name, 'it'));

  return (
    <>
      <Modal title={showMe || locked ? 'Il tuo profilo' : 'Chi sei?'} onClose={onClose}>
        {showMe ? (
          <MeView key={mePlayer.id} p={mePlayer} welcome={welcome} onPhoto={() => choosePhoto('me')} onSwitch={() => { setWelcome(''); setMode('pick'); }} onClose={onClose} />
        ) : locked ? (
          <p className="py-6 text-center text-sm text-stone-400">Carico il tuo profilo… (serve la connessione la prima volta)</p>
        ) : (
          <div>
            {sorted.length > 0 && (
              <>
                <p className="mb-3 text-sm text-stone-400">
                  Sei già nel gruppo? <b className="text-stone-200">Tocca il tuo nome.</b>
                </p>
                <div className="grid grid-cols-4 gap-2">
                  {sorted.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => choose(p)}
                      className={`flex min-w-0 flex-col items-center gap-1.5 rounded-2xl border px-1 py-2.5 transition active:scale-95 ${me === p.id ? 'border-accent-400 bg-accent-500/15' : 'border-white/[0.08] bg-white/[0.04]'}`}
                    >
                      <Avatar p={p} size={48} />
                      <span className="w-full truncate text-center text-xs font-bold">{p.name}</span>
                    </button>
                  ))}
                </div>
              </>
            )}

            <form onSubmit={register} className={`${sorted.length ? 'mt-5' : ''} rounded-3xl border border-accent-400/30 bg-accent-500/[0.07] p-4`}>
              <div className="font-display text-xl uppercase tracking-wide">{sorted.length ? 'Sei nuovo? Registrati' : 'Registrati'}</div>
              <p className="mt-0.5 text-xs text-stone-400">Scegli una foto dal telefono (se vuoi) e scrivi il tuo nome.</p>
              <div className="mt-3 flex items-center gap-3">
                <PhotoSlot photo={photo} onPick={() => choosePhoto('new')} onClear={() => setPhoto('')} />
                <div className="min-w-0 flex-1 space-y-2">
                  <input
                    className="input"
                    placeholder="Nome o soprannome"
                    value={name}
                    onChange={(e) => { setName(e.target.value); setError(''); }}
                    maxLength={20}
                    autoComplete="nickname"
                    enterKeyHint="go"
                    aria-label="Il tuo nome"
                  />
                  <button className="btn-accent w-full" disabled={!name.trim()}>Entra</button>
                </div>
              </div>
              {error && <p className="mt-2 text-xs font-bold text-hot-400">{error}</p>}
            </form>
          </div>
        )}
        <input ref={fileRef} type="file" accept="image/*" className="sr-only" tabIndex={-1} aria-hidden="true" onChange={onFile} />
      </Modal>
      {crop && <PhotoCropper file={crop.file} onDone={onCropped} onCancel={() => setCrop(null)} />}
    </>
  );
}

/** Cerchio "Foto" del modulo di registrazione */
function PhotoSlot({ photo, onPick, onClear }) {
  return (
    <div className="relative shrink-0">
      <button
        type="button"
        onClick={onPick}
        className="flex h-[84px] w-[84px] flex-col items-center justify-center overflow-hidden rounded-full border-2 border-dashed border-accent-400/70 bg-accent-500/10 text-accent-300 transition active:scale-95"
        aria-label={photo ? 'Cambia foto' : 'Aggiungi una foto'}
      >
        {photo ? (
          <img src={photo} alt="" className="h-full w-full object-cover" />
        ) : (
          <>
            <Camera size={24} />
            <span className="mt-1 text-[10px] font-extrabold uppercase tracking-wider">Foto</span>
          </>
        )}
      </button>
      {photo && (
        <button type="button" onClick={onClear} className="absolute -right-1 -top-1 flex h-7 w-7 items-center justify-center rounded-full bg-hot-500 text-white ring-2 ring-ink-900" aria-label="Togli la foto">
          <X size={14} />
        </button>
      )}
    </div>
  );
}

function MeView({ p, welcome, onPhoto, onSwitch, onClose }) {
  const { players, updatePlayer, raw, playerById, cfg, syncEnabled, access } = useStore();
  const locked = access?.status === 'ok';
  const logout = () => {
    if (!confirm(`Esci dall’account ${access.email}? Per rientrare su questo telefono servono email e password.`)) return;
    onClose();
    access.logout();
  };
  const tickets = ticketsOf(raw, p.id);
  const room = usePokerRoom(cfg);
  const [draft, setDraft] = useState(p.name);
  const [err, setErr] = useState('');

  const saveName = () => {
    const n = draft.trim();
    if (!n || n === p.name) {
      setDraft(p.name);
      setErr('');
      return true;
    }
    if (players.some((x) => x.id !== p.id && sameName(x.name, n))) {
      setErr(`C’è già un “${n}” nel gruppo: scegli un altro nome.`);
      return false;
    }
    updatePlayer(p.id, { name: n });
    setErr('');
    return true;
  };

  return (
    <div>
      <div className="flex flex-col items-center text-center">
        <button type="button" onClick={onPhoto} className="relative rounded-full transition active:scale-95" aria-label={p.photo ? 'Cambia foto' : 'Aggiungi una foto'}>
          <Avatar p={p} size={112} />
          <span className="absolute bottom-0.5 right-0.5 flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow-lg ring-4 ring-ink-900">
            <Camera size={17} />
          </span>
        </button>
        <div className="mt-3 max-w-full truncate font-display text-3xl uppercase tracking-wide">{p.name}</div>
        {welcome && <p className="mt-1 text-sm font-bold text-ok-300">{welcome}</p>}
      </div>

      <div className="mt-5 grid gap-2">
        <button type="button" className="btn-accent w-full" onClick={onPhoto}>
          <ImagePlus size={16} /> {p.photo ? 'Cambia foto' : 'Carica una foto dal telefono'}
        </button>
        {p.photo && (
          <button type="button" className="btn-ghost w-full" onClick={() => updatePlayer(p.id, { photo: '' })}>
            <Trash2 size={16} /> Togli la foto
          </button>
        )}
      </div>

      <div className="mt-5">
        <div className="label flex items-center justify-between">
          <span>🎟️ I tuoi biglietti</span>
          {tickets.length > 0 && <span className="text-stone-400">{tickets.length}</span>}
        </div>
        {tickets.length ? (
          <div className="no-scrollbar -mx-5 flex gap-3 overflow-x-auto px-5 pb-2 pt-1">
            {tickets.map((t) => (
              <TicketStub key={t.key} t={t} host={playerById(t.hostId)} />
            ))}
          </div>
        ) : (
          <p className="rounded-2xl border border-dashed border-white/15 p-3 text-sm leading-snug text-stone-400">
            Ancora nessuno. Alla prossima serata strappa il biglietto all’ingresso: lo ritrovi qui, in collezione.
          </p>
        )}
      </div>

      {syncEnabled && (room.setup === 'ok' || room.tables.length > 0) && (
        <div className="mt-5">
          <div className="label">♠️ Poker online</div>
          <PokerBalance tables={room.tables} pid={p.id} limit={5} title={false} />
        </div>
      )}

      {!p.photo && (
        <div className="mt-4">
          <div className="label">Niente foto? Scegli un’emoji</div>
          <div className="no-scrollbar flex gap-1.5 overflow-x-auto pb-1">
            {EMOJIS.map((e) => (
              <button
                type="button"
                key={e}
                onClick={() => updatePlayer(p.id, { emoji: e })}
                className={`h-9 w-9 shrink-0 rounded-full text-lg ${p.emoji === e ? 'bg-accent-500/30 ring-2 ring-accent-500' : 'bg-white/5'}`}
                aria-label={`Emoji ${e}`}
              >
                {e}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="mt-4">
        <label className="label" htmlFor="me-name">Il tuo nome</label>
        <input id="me-name" className="input" value={draft} maxLength={20} onChange={(e) => setDraft(e.target.value)} onBlur={saveName} />
        {err && <p className="mt-1 text-xs font-bold text-hot-400">{err}</p>}
      </div>

      <p className="mt-4 text-center text-xs text-stone-500">
        Foto e nome li vede tutto il gruppo.{locked && <> Sei entrato come <b className="text-stone-400">{access.email}</b>.</>}
      </p>
      <div className="mt-3 flex gap-2">
        {locked ? (
          <button type="button" className="btn-ghost min-w-0 flex-1 !px-3" onClick={logout}>
            <LogOut size={16} className="shrink-0" /> <span className="truncate">Esci</span>
          </button>
        ) : (
          <button type="button" className="btn-ghost min-w-0 flex-1 !px-3" onClick={onSwitch}>
            <Users size={16} className="shrink-0" /> <span className="truncate">Non sei tu?</span>
          </button>
        )}
        <button type="button" className="btn-ok flex-1" onClick={() => saveName() && onClose()}>
          <Check size={16} /> Fatto
        </button>
      </div>
    </div>
  );
}
