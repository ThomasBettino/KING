import { useRef, useState } from 'react';
import { Trash2, Download, Upload, Link2, Cloud, UserPlus, Check, BookOpen, Camera, X, Sparkles, Smartphone } from 'lucide-react';
import Modal from './Modal.jsx';
import PhotoCropper from './PhotoCropper.jsx';
import { Avatar } from './ui.jsx';
import { useStore } from '../lib/store.jsx';
import { THEMES, currentTheme, applyTheme } from '../lib/theme.js';
import { parseInvite } from '../lib/remote.js';
import { EMOJIS, randomEmoji } from '../lib/util.js';

export default function Settings({ onClose, onHelp, onNews, onInstall }) {
  const s = useStore();
  const { players, me, setMe, addPlayer, updatePlayer, removePlayer, cfg, setCfg, sync, syncEnabled, invite } = s;
  const [name, setName] = useState('');
  const [emoji, setEmoji] = useState(randomEmoji);
  const [msg, setMsg] = useState('');
  const [copied, setCopied] = useState(false);
  const [theme, setTheme] = useState(currentTheme);
  const [draft, setDraft] = useState({ url: cfg.url || '', key: cfg.key || '', room: cfg.room || '' });
  const [inviteText, setInviteText] = useState('');

  const joinFromLink = () => {
    const c = parseInvite(inviteText.trim());
    if (!c) return setMsg('❌ Link non valido: copia tutto il link ricevuto su WhatsApp');
    const next = { url: c.url, key: c.key, room: c.room };
    setCfg(next);
    setDraft(next);
    setInviteText('');
    setMsg('✅ Collegato: ora vedi i dati del gruppo');
  };
  const file = useRef();
  // foto dei giocatori: chi organizza può metterla anche per gli amici
  const photoInput = useRef();
  const photoFor = useRef(null);
  const [crop, setCrop] = useState(null); // { file, id }
  const pickPhoto = (id) => {
    photoFor.current = id;
    photoInput.current?.click();
  };
  const onPhoto = (e) => {
    const f = e.target.files?.[0];
    e.target.value = '';
    if (f && photoFor.current) setCrop({ file: f, id: photoFor.current });
  };

  const add = (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    const id = addPlayer(name, emoji);
    if (!me) setMe(id);
    setName('');
    setEmoji(randomEmoji());
  };

  const download = () => {
    const blob = new Blob([s.exportJson()], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `i-ludopatici-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  };
  const upload = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      s.importJson(await f.text(), { replace: confirm('OK = SOSTITUISCI tutti i dati attuali.\nAnnulla = UNISCI ai dati esistenti.') });
      setMsg('✅ Import completato');
    } catch (err) {
      setMsg('❌ ' + err.message);
    }
    e.target.value = '';
  };
  const copyInvite = async () => {
    try {
      await navigator.clipboard.writeText(invite);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      prompt('Copia il link:', invite);
    }
  };
  const newRoom = () => Math.random().toString(36).slice(2, 8) + Math.random().toString(36).slice(2, 8);

  return (
    <Modal title="⚙️ Impostazioni" onClose={onClose} wide>
      <div className="space-y-6">
        <div className="grid gap-2">
          <button className="btn-ghost w-full" onClick={onHelp}><BookOpen size={16} /> Come funziona l'app (guida)</button>
          <div className="grid grid-cols-2 gap-2">
            <button className="btn-ghost" onClick={onNews}><Sparkles size={16} /> Novità</button>
            <button className="btn-ghost" onClick={onInstall}><Smartphone size={16} /> Sulla Home</button>
          </div>
        </div>

        <section>
          <h3 className="h-title">Aspetto</h3>
          <div className="grid grid-cols-3 gap-2">
            {THEMES.map((t) => (
              <button
                key={t.id}
                onClick={() => setTheme(applyTheme(t.id))}
                className={`rounded-2xl border p-3 text-center transition active:scale-95 ${theme === t.id ? 'border-accent-400 bg-accent-500/15' : 'border-white/10 bg-white/[0.04]'}`}
              >
                <div className="mb-2 flex justify-center -space-x-2">
                  {t.swatch.map((c) => <span key={c} className="h-6 w-6 rounded-full ring-2 ring-ink-900" style={{ background: c }} />)}
                </div>
                <div className="text-xs font-extrabold">{t.name}</div>
              </button>
            ))}
          </div>
        </section>

        <section>
          <h3 className="h-title">Giocatori</h3>
          <ul className="space-y-2">
            {players.map((p) => (
              <li key={p.id} className="flex items-center gap-2 rounded-xl border border-white/10 bg-ink-800 p-2">
                <div className="relative shrink-0">
                  <button type="button" className="relative block rounded-full" onClick={() => pickPhoto(p.id)} aria-label={`${p.photo ? 'Cambia' : 'Metti'} la foto di ${p.name}`} title="Foto">
                    <Avatar p={p} size={40} />
                    <span className="absolute -bottom-1 -right-1 flex h-[18px] w-[18px] items-center justify-center rounded-full bg-accent-500 text-accent-on ring-2 ring-ink-800"><Camera size={10} /></span>
                  </button>
                  {p.photo && (
                    <button type="button" className="absolute -left-1 -top-1 flex h-[18px] w-[18px] items-center justify-center rounded-full bg-hot-500 text-white ring-2 ring-ink-800" onClick={() => confirm(`Togliere la foto di ${p.name}?`) && updatePlayer(p.id, { photo: '' })} aria-label={`Togli la foto di ${p.name}`}>
                      <X size={11} />
                    </button>
                  )}
                </div>
                <input className="input min-w-0 flex-1 !py-1.5" defaultValue={p.name} onBlur={(e) => e.target.value.trim() && e.target.value !== p.name && updatePlayer(p.id, { name: e.target.value.trim() })} />
                <button className={`btn-sm shrink-0 whitespace-nowrap ${me === p.id ? 'btn-accent' : 'btn-ghost'}`} onClick={() => setMe(p.id)}>{me === p.id ? 'Sei tu' : 'Sono io'}</button>
                <button className="p-1.5 text-stone-500 hover:text-hot-400" onClick={() => confirm(`Rimuovere ${p.name}? (lo storico resta nei conti)`) && removePlayer(p.id)}><Trash2 size={16} /></button>
              </li>
            ))}
          </ul>
          {players.length > 0 && <p className="mt-2 text-[11px] text-stone-500">Tocca la faccina per mettere o cambiare la foto di un giocatore.</p>}
          <input ref={photoInput} type="file" accept="image/*" className="sr-only" tabIndex={-1} aria-hidden="true" onChange={onPhoto} />
          <form onSubmit={add} className="mt-3 space-y-2">
            <div className="no-scrollbar flex gap-1.5 overflow-x-auto">
              {EMOJIS.map((e) => (
                <button type="button" key={e} onClick={() => setEmoji(e)} className={`h-9 w-9 shrink-0 rounded-full text-lg ${emoji === e ? 'bg-accent-500/30 ring-2 ring-accent-500' : 'bg-white/5'}`}>{e}</button>
              ))}
            </div>
            <div className="flex gap-2">
              <input className="input" placeholder="Nome / soprannome" value={name} onChange={(e) => setName(e.target.value)} maxLength={20} />
              <button className="btn-accent"><UserPlus size={16} /> Aggiungi</button>
            </div>
          </form>
        </section>

        <section>
          <h3 className="h-title"><Cloud size={18} /> Sincronizzazione (Supabase)</h3>
          <p className="mb-2 text-xs text-stone-400">
            Senza sync i dati stanno solo su questo telefono. Con Supabase (gratis) tutti vedono gli stessi dati in tempo reale: vedi README, serve 5 minuti.
          </p>
          {!syncEnabled && (
            <div className="mb-3 rounded-2xl border border-alt-400/30 bg-alt-500/10 p-3">
              <div className="text-sm font-bold">Hai ricevuto un link d'invito?</div>
              <div className="mt-2 flex gap-2">
                <input className="input" placeholder="Incolla qui il link" value={inviteText} onChange={(e) => setInviteText(e.target.value)} />
                <button className="btn-accent" type="button" onClick={joinFromLink}>Entra</button>
              </div>
            </div>
          )}
          {syncEnabled && (
            <div className={`mb-3 rounded-xl border p-3 text-sm ${sync.status === 'error' ? 'border-hot-500/40 bg-hot-500/10' : 'border-ok-500/30 bg-ok-500/10'}`}>
              <div className={`font-bold ${sync.status === 'error' ? 'text-hot-400' : 'text-ok-400'}`}>
                {sync.status === 'error' ? '⚠️ Errore di sync' : sync.status === 'syncing' ? '🔄 Sincronizzo…' : '🟢 Sincronizzato'}
              </div>
              {sync.error && <div className="mt-1 break-words text-xs text-stone-200">{sync.error}</div>}
              <button className="btn-accent mt-2 w-full" onClick={copyInvite}>{copied ? <Check size={16} /> : <Link2 size={16} />} {copied ? 'Link copiato!' : 'Copia link invito (per WhatsApp)'}</button>
              <p className="mt-1 text-[11px] text-stone-400">Chi apre il link entra direttamente nella vostra stanza. Non pubblicarlo fuori dal gruppo.</p>
            </div>
          )}
          <div className="space-y-2">
            <input className="input" placeholder="Project URL (https://xxxx.supabase.co)" value={draft.url} onChange={(e) => setDraft({ ...draft, url: e.target.value.trim() })} />
            <input className="input" placeholder="Chiave pubblica (sb_publishable_… o anon)" value={draft.key} onChange={(e) => setDraft({ ...draft, key: e.target.value.trim() })} />
            <div className="flex gap-2">
              <input className="input" placeholder="Codice stanza (es. venerdi-poker-42)" value={draft.room} onChange={(e) => setDraft({ ...draft, room: e.target.value.trim() })} />
              <button className="btn-ghost" type="button" onClick={() => setDraft({ ...draft, room: newRoom() })}>Genera</button>
            </div>
            <div className="flex gap-2">
              <button className="btn-ok flex-1" onClick={() => { setCfg(draft); setMsg('Sync configurata'); }}>Salva e collega</button>
              {syncEnabled && <button className="btn-ghost" onClick={() => { setCfg({ url: '', key: '', room: '' }); setDraft({ url: '', key: '', room: '' }); }}>Scollega</button>}
            </div>
          </div>
        </section>

        <section>
          <h3 className="h-title">Backup dati (JSON)</h3>
          <div className="grid grid-cols-2 gap-2">
            <button className="btn-ghost" onClick={download}><Download size={16} /> Esporta</button>
            <button className="btn-ghost" onClick={() => file.current.click()}><Upload size={16} /> Importa</button>
            <input ref={file} type="file" accept="application/json,.json" className="hidden" onChange={upload} />
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2">
            <button className="btn-ghost btn-sm" onClick={() => { s.loadDemo(); setMsg('✅ Dati demo caricati'); }}>Carica dati demo</button>
            <button className="btn-ghost btn-sm !text-hot-400" onClick={() => confirm('Cancello TUTTO (giocatori, serate, classifica) da questo dispositivo. Sicuro?') && (s.resetAll(), setMsg('Tutto azzerato'))}>Azzera tutto</button>
          </div>
        </section>
        {msg && <p className="text-center text-sm text-accent-300">{msg}</p>}
      </div>
      {crop && <PhotoCropper file={crop.file} onDone={(url) => { updatePlayer(crop.id, { photo: url }); setCrop(null); }} onCancel={() => setCrop(null)} />}
    </Modal>
  );
}
