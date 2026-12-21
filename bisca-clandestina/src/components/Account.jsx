// Prima di entrare nel gruppo: account con email e password, poi "Chi sei?" (una volta sola per account).
// Si vede solo quando lo script SQL del gruppo è alla versione 3 (vedi lib/access.js).

import { useEffect, useState } from 'react';
import { Eye, EyeOff, LogIn, LogOut, RefreshCw, UserPlus, WifiOff, Lock, ArrowLeft } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { Avatar } from './ui.jsx';
import { MIN_PASSWORD, authSettings, takeNotice, setNotice, GONE_HELP } from '../lib/auth.js';
import { uid, sameName } from '../lib/util.js';

export default function AccountGate() {
  const { access } = useStore();
  if (access.status === 'login') return <Login />;
  if (access.status === 'claim') return <Claim />;
  return <Checking />;
}

/* ───────────── contenitore a tutto schermo ───────────── */

function Screen({ label, back, children, footer }) {
  return (
    <div className="fixed inset-0 z-[65] flex flex-col bg-ink-950/[0.97] backdrop-blur-xl" role="dialog" aria-modal="true" aria-label={label}>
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
        <div className="mx-auto my-auto w-full max-w-sm">{children}</div>
      </div>
      {footer && (
        <div className="safe-b px-6 pt-2">
          <div className="mx-auto w-full max-w-sm">{footer}</div>
        </div>
      )}
    </div>
  );
}

const Logo = () => (
  <div className="flex items-center gap-2.5">
    <span className="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-brand-600 text-2xl text-white shadow-xl shadow-accent-500/40">♠</span>
    <span className="font-display text-2xl uppercase tracking-wide">
      I <span className="text-gradient">Ludopatici</span>
    </span>
  </div>
);

/* ───────────── un attimo: chiedo al server ───────────── */

function Checking() {
  const { access } = useStore();
  if (access.error) {
    return (
      <Screen label="Ops" footer={<button className="btn-accent w-full !py-4 text-base" onClick={access.retry}><RefreshCw size={18} /> Riprova</button>}>
        <div className="flex flex-col items-center text-center">
          <WifiOff size={44} className="text-hot-400" />
          <h2 className="mt-5 font-display text-3xl uppercase tracking-wide">Non riesco a collegarmi</h2>
          <p className="mx-auto mt-2 max-w-xs text-[15px] leading-relaxed text-stone-300">Controlla di avere internet e riprova.</p>
          <p className="mx-auto mt-3 max-w-xs break-words text-xs text-stone-500">{access.error}</p>
        </div>
      </Screen>
    );
  }
  return (
    <Screen label="Un attimo">
      <div className="flex flex-col items-center text-center">
        <RefreshCw size={44} className="animate-spin text-accent-400" />
        <h2 className="mt-5 font-display text-3xl uppercase tracking-wide">Mi collego al gruppo…</h2>
      </div>
    </Screen>
  );
}

/* ───────────── accedi / registrati ───────────── */

function Login() {
  const { access, cfg } = useStore();
  const [mode, setMode] = useState('login'); // 'login' | 'signup'
  const [settings, setSettings] = useState(null); // impostazioni pubbliche di Supabase Auth
  const [notice] = useState(takeNotice); // es. "il tuo account non c'è più"
  useEffect(() => {
    let alive = true;
    authSettings(cfg).then((s) => alive && setSettings(s));
    return () => {
      alive = false;
    };
  }, [cfg.url, cfg.key]); // eslint-disable-line react-hooks/exhaustive-deps
  const [email, setEmail] = useState('');
  const [pw, setPw] = useState('');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [forgot, setForgot] = useState(false);
  const signup = mode === 'signup';

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return setErr('Scrivi la tua email.');
    if (pw.length < MIN_PASSWORD) return setErr(`La password deve avere almeno ${MIN_PASSWORD} caratteri.`);
    setBusy(true);
    setErr('');
    try {
      if (signup) await access.register(email, pw);
      else await access.login(email, pw);
    } catch (x) {
      setErr(x.message || 'Qualcosa è andato storto: riprova.');
      if (x.code === 'exists') setMode('login');
    } finally {
      setBusy(false);
    }
  };
  const switchMode = (m) => {
    setMode(m);
    setErr('');
    setForgot(false);
  };

  return (
    <Screen
      label={signup ? 'Registrati' : 'Accedi'}
      footer={
        <button form="account-form" className="btn-accent w-full !py-4 text-base" disabled={busy}>
          {busy ? <RefreshCw size={18} className="animate-spin" /> : signup ? <UserPlus size={18} /> : <LogIn size={18} />} {signup ? 'Crea l’account' : 'Entra'}
        </button>
      }
    >
      <Logo />
      <h2 className="mt-5 font-display text-[2.4rem] uppercase leading-none tracking-wide">{signup ? 'Crea il tuo account' : 'Entra nel gruppo'}</h2>
      <p className="mt-2 text-[15px] leading-relaxed text-stone-300">
        Da oggi ognuno ha il suo account: <b className="text-white">nessuno può più giocare, pagare o scrivere col tuo nome</b>. Su ogni telefono nuovo si entra con email e password.
      </p>

      <div className="mt-5 grid grid-cols-2 gap-1 rounded-full border border-white/10 bg-white/[0.04] p-1" role="tablist">
        {[
          ['login', 'Ho un account'],
          ['signup', 'Sono nuovo'],
        ].map(([m, l]) => (
          <button key={m} type="button" role="tab" aria-selected={mode === m} onClick={() => switchMode(m)} className={`rounded-full py-2 text-sm font-extrabold transition ${mode === m ? 'bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on' : 'text-stone-400'}`}>
            {l}
          </button>
        ))}
      </div>

      {notice && (
        <div className="mt-4 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm font-bold leading-snug text-hot-400" role="alert">
          {notice}
        </div>
      )}
      {settings?.confirm && (
        <div className="mt-4 rounded-2xl border border-alt-400/50 bg-alt-500/10 p-3 text-sm leading-snug text-stone-200" role="note">
          <b className="text-alt-300">⚠️ Su Supabase è accesa la conferma via email</b>: chi si registra adesso resta bloccato (le email di Supabase arrivano solo a chi gestisce il progetto).
          Chi gestisce il gruppo: <b>Authentication → Sign In / Providers → Email</b>, spegni <b>«Confirm email»</b> e salva.
        </div>
      )}
      {settings?.closed && (
        <div className="mt-4 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm font-bold text-hot-400" role="note">
          Le registrazioni nuove sono chiuse su Supabase: chi ha già un account può entrare.
        </div>
      )}

      <form id="account-form" onSubmit={submit} className="mt-4 space-y-2.5" noValidate>
        <input className="input !py-3.5" type="email" inputMode="email" autoComplete="email" placeholder="La tua email" value={email} onChange={(e) => { setEmail(e.target.value); setErr(''); }} aria-label="Email" />
        <div className="relative">
          <input
            className="input !py-3.5 pr-12"
            type={show ? 'text' : 'password'}
            autoComplete={signup ? 'new-password' : 'current-password'}
            placeholder={signup ? `Una password (almeno ${MIN_PASSWORD} caratteri)` : 'La tua password'}
            value={pw}
            onChange={(e) => { setPw(e.target.value); setErr(''); }}
            aria-label="Password"
          />
          <button type="button" onClick={() => setShow(!show)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full p-2 text-stone-400" aria-label={show ? 'Nascondi la password' : 'Mostra la password'}>
            {show ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>
        {err && <p className="rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm font-bold text-hot-400" role="alert">{err}</p>}
      </form>

      {!signup && (
        <button type="button" className="mt-3 text-sm font-bold text-stone-400 underline-offset-2 hover:underline" onClick={() => setForgot(!forgot)}>
          Password dimenticata?
        </button>
      )}
      {forgot && (
        <p className="mt-2 rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-sm leading-snug text-stone-300">
          Chiedi a chi gestisce il gruppo su Supabase: cancella il tuo account (Authentication → Users) e tu ti registri di nuovo con «Sono nuovo»,
          poi riprendi il tuo nome. Partite, serate e saldo restano.
        </p>
      )}
    </Screen>
  );
}

/* ───────────── chi sei? (una volta sola per account) ───────────── */

const lastMe = () => {
  try {
    return JSON.parse(localStorage.getItem('bisca.v1.me'));
  } catch {
    return null;
  }
};

function Claim() {
  const { access } = useStore();
  const g = access.group;
  const [pick, setPick] = useState(null); // giocatore da confermare
  const [isNew, setIsNew] = useState(false);
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');

  if (!g) return <Checking />;
  const claimed = new Set(g.claimed || []);
  const hint = lastMe();
  // prima "sei tu?" (chi era su questo telefono), poi i nomi liberi, in fondo quelli già presi
  const rank = (p) => (p.id === hint && !claimed.has(p.id) ? 0 : claimed.has(p.id) ? 2 : 1);
  const players = [...(g.players || [])].sort((a, b) => rank(a) - rank(b) || String(a.name).localeCompare(String(b.name), 'it'));

  const run = async (fn) => {
    setBusy(true);
    setErr('');
    try {
      await fn();
    } catch (x) {
      // l'account di questo telefono è stato cancellato su Supabase: si esce e ci si registra di nuovo
      if (/members_user_id_fkey|foreign key/i.test(x.message || '')) {
        setNotice(GONE_HELP);
        access.logout();
        return;
      }
      setErr(x.message || 'Qualcosa è andato storto: riprova.');
      access.retry();
    } finally {
      setBusy(false);
    }
  };
  const confirm = () => run(() => access.claim(pick.id, pick.name));
  const createNew = (e) => {
    e.preventDefault();
    const n = name.trim();
    if (!n) return setErr('Scrivi il tuo nome.');
    const twin = (g.players || []).find((p) => sameName(p.name, n));
    if (twin) return setErr(`«${twin.name}» c’è già: se sei tu, sceglilo dalla lista; altrimenti aggiungi un’iniziale o un soprannome.`);
    return run(() => access.claim(uid(), n, true));
  };
  const logout = <button className="mx-auto mt-3 flex items-center gap-1.5 py-1 text-sm font-bold text-stone-400" onClick={access.logout}><LogOut size={15} /> Esci ({access.email})</button>;

  if (pick) {
    return (
      <Screen
        label="Chi sei?"
        back={() => setPick(null)}
        footer={
          <>
            <button className="btn-accent w-full !py-4 text-base" onClick={confirm} disabled={busy}>
              {busy ? <RefreshCw size={18} className="animate-spin" /> : null} Sì, sono {pick.name}
            </button>
            <button className="btn-ghost mt-2.5 w-full" onClick={() => setPick(null)} disabled={busy}>No, torna indietro</button>
          </>
        }
      >
        <div className="flex flex-col items-center text-center">
          <Avatar p={pick} size={120} className="ring-4 !ring-accent-400/70" />
          <h2 className="mt-5 font-display text-[2.3rem] uppercase leading-none tracking-wide">Sei proprio {pick.name}?</h2>
          <p className="mx-auto mt-3 max-w-xs text-[15px] leading-relaxed text-stone-300">
            Da adesso <b className="text-white">{pick.name}</b> è legato a <b className="text-white">{access.email}</b>: nessun altro potrà usarlo, e non si cambia.
          </p>
          {err && <p className="mt-3 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm font-bold text-hot-400" role="alert">{err}</p>}
        </div>
      </Screen>
    );
  }

  if (isNew) {
    return (
      <Screen
        label="Sono nuovo"
        back={() => { setIsNew(false); setErr(''); }}
        footer={
          <button form="new-form" className="btn-accent w-full !py-4 text-base" disabled={busy || !name.trim()}>
            {busy ? <RefreshCw size={18} className="animate-spin" /> : <UserPlus size={18} />} Entra nel gruppo
          </button>
        }
      >
        <form id="new-form" onSubmit={createNew}>
          <h2 className="font-display text-[2.5rem] uppercase leading-none tracking-wide">Come ti chiami?</h2>
          <p className="mt-2 text-[15px] text-stone-300">Il nome o il soprannome che vedranno gli altri. La foto la metti subito dopo.</p>
          <input className="input mt-5 !py-4 !text-lg" placeholder="Es. Marco, il Doge, Pippo…" value={name} onChange={(e) => { setName(e.target.value); setErr(''); }} maxLength={20} autoComplete="nickname" autoFocus aria-label="Il tuo nome" />
          {err && <p className="mt-3 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm font-bold text-hot-400" role="alert">{err}</p>}
        </form>
      </Screen>
    );
  }

  return (
    <Screen
      label="Chi sei?"
      footer={
        <>
          <button className="btn-ghost w-full !py-4 text-base" onClick={() => { setIsNew(true); setErr(''); }}><UserPlus size={18} /> Non ci sono: sono nuovo</button>
          {logout}
        </>
      }
    >
      <h2 className="font-display text-[2.6rem] uppercase leading-none tracking-wide">Chi sei?</h2>
      <p className="mt-2 text-[15px] leading-relaxed text-stone-300">
        Tocca il tuo nome: <b className="text-white">resta legato al tuo account</b> e nessun altro potrà usarlo. Quelli col lucchetto hanno già il loro account.
      </p>
      {err && <p className="mt-3 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm font-bold text-hot-400" role="alert">{err}</p>}
      {players.length ? (
        <div className="mt-5 grid grid-cols-3 gap-2.5">
          {players.map((p) => {
            const taken = claimed.has(p.id);
            return (
              <button
                key={p.id}
                disabled={taken || busy}
                onClick={() => { setPick(p); setErr(''); }}
                className={`relative flex min-w-0 flex-col items-center gap-2 rounded-2xl border px-1 py-3 transition active:scale-95 disabled:active:scale-100 ${taken ? 'border-white/[0.05] bg-white/[0.02] opacity-45' : p.id === hint ? 'border-accent-400 bg-accent-500/15' : 'border-white/[0.08] bg-white/[0.05]'}`}
                aria-label={taken ? `${p.name}: ha già un account` : `Sono ${p.name}`}
              >
                <Avatar p={p} size={56} />
                <span className="w-full truncate text-center text-sm font-bold">{p.name}</span>
                {taken && <Lock size={14} className="absolute right-2 top-2 text-stone-400" aria-hidden="true" />}
                {!taken && p.id === hint && <span className="absolute -top-2 rounded-full bg-accent-500 px-2 py-0.5 text-[10px] font-extrabold uppercase text-accent-on">Sei tu?</span>}
              </button>
            );
          })}
        </div>
      ) : (
        <p className="mt-5 rounded-2xl border border-dashed border-white/15 p-3 text-sm text-stone-400">Il gruppo è vuoto: sei il primo! Tocca «Sono nuovo».</p>
      )}
    </Screen>
  );
}
