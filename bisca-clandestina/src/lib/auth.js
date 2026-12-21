// Account del gruppo: email e password con Supabase Auth (chiamate REST, nessuna libreria).
// La sessione resta su questo telefono finché non si esce; il token si rinnova da solo prima di scadere.
// Il server (supabase/poker.sql, versione 3) sa chi sei dal token: nessuno gioca o paga col nome di un altro.

const LS = 'bisca.v1.auth'; // { url, key, access_token, refresh_token, expires_at, user: { id, email } }
const LEEWAY = 90 * 1000; // si rinnova un minuto e mezzo prima della scadenza
export const MIN_PASSWORD = 6;

/** Indirizzo del progetto (accetta anche URL senza https:// o con /rest/v1 in fondo) */
export const projectBase = (url) => {
  const u = String(url || '').trim().replace(/\/+$/, '').replace(/\/rest\/v1$/, '');
  return /^https?:\/\//.test(u) ? u : `https://${u}`;
};
const sameProject = (a, b) => !!a && !!b && projectBase(a) === projectBase(b);

export class AuthError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

/** Errori di Supabase Auth → messaggi in italiano (le versioni nuove usano error_code + msg, le vecchie error + error_description) */
export function authError(status, j = {}) {
  const code = String(j.error_code || j.error || '').toLowerCase();
  const msg = String(j.msg || j.message || j.error_description || '');
  const has = (re) => re.test(code) || re.test(msg);
  if (has(/invalid_credentials|invalid login credentials/i) || (code === 'invalid_grant' && /credentials/i.test(msg))) return new AuthError('credentials', 'Email o password sbagliate.');
  if (has(/user_already_exists|email_exists|already registered|already been registered/i)) return new AuthError('exists', 'Con questa email c’è già un account: entra con «Accedi».');
  if (has(/weak_password|password should be|password is too short/i)) return new AuthError('weak', `Password troppo corta: almeno ${MIN_PASSWORD} caratteri.`);
  if (has(/email_not_confirmed|email not confirmed/i)) return new AuthError('confirm', CONFIRM_HELP);
  if (has(/email_address_invalid|invalid format|validate email|email_address_not_authorized/i)) return new AuthError('email', 'Email non valida: controlla di averla scritta bene.');
  if (status === 429 || has(/rate_limit|too many/i)) return new AuthError('rate', 'Troppi tentativi: aspetta un minuto e riprova.');
  if (has(/signup_disabled|signups not allowed/i)) return new AuthError('closed', 'Le registrazioni sono chiuse: chiedi a chi gestisce il gruppo.');
  if (has(/user_not_found|user from sub claim|user not found/i)) return new AuthError('gone', GONE_HELP);
  if (has(/refresh_token|session_not_found|session_expired|jwt expired|bad_jwt/i)) return new AuthError('expired', 'Sessione scaduta: entra di nuovo.');
  return new AuthError('other', `Accesso non riuscito (${status}${msg ? `: ${msg.slice(0, 120)}` : ''}).`);
}

/* ───────────── la sessione su questo telefono ───────────── */

let st = load();
const subs = new Set();
let timer = null;

function load() {
  try {
    const s = JSON.parse(localStorage.getItem(LS));
    return s && s.access_token && s.refresh_token && s.url ? s : null;
  } catch {
    return null;
  }
}
function save() {
  try {
    if (st) localStorage.setItem(LS, JSON.stringify(st));
    else localStorage.removeItem(LS);
  } catch {
    /* memoria piena o privata: la sessione vale finché l'app resta aperta */
  }
}
function emit() {
  for (const f of subs) f();
}
export const subscribeAuth = (f) => {
  subs.add(f);
  return () => subs.delete(f);
};
export const authSnapshot = () => st;

/** La sessione, se è di questo progetto Supabase */
export const sessionFor = (cfg) => (st && cfg && sameProject(st.url, cfg.url) ? st : null);
/** Il token da mettere nelle richieste (null se non sei entrato) */
export const authToken = (cfg) => sessionFor(cfg)?.access_token || null;

function setSession(cfg, j) {
  const expiresAt = j.expires_at ? j.expires_at * 1000 : Date.now() + (Number(j.expires_in) || 3600) * 1000;
  st = {
    url: cfg.url,
    key: cfg.key,
    access_token: j.access_token,
    refresh_token: j.refresh_token,
    expires_at: expiresAt,
    user: { id: j.user?.id || st?.user?.id || null, email: j.user?.email || st?.user?.email || '' },
  };
  save();
  schedule();
  emit();
  return st;
}
export function clearSession() {
  st = null;
  clearTimeout(timer);
  save();
  emit();
}

/* ───────────── chiamate a Supabase Auth ───────────── */

async function gotrue(cfg, path, { method = 'POST', body, token } = {}) {
  let r;
  try {
    r = await fetch(`${projectBase(cfg.url)}/auth/v1/${path}`, {
      method,
      headers: { apikey: cfg.key, 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new AuthError('net', 'Niente connessione: riprova.');
  }
  const j = r.status === 204 ? {} : await r.json().catch(() => ({}));
  if (!r.ok) throw authError(r.status, j);
  return j;
}

const cleanEmail = (e) => String(e || '').trim().toLowerCase();

/**
 * Le impostazioni pubbliche di Supabase Auth: { confirm } vero se chi si registra deve confermare l'email
 * («Confirm email» acceso), { closed } vero se le registrazioni sono chiuse. null se non si riesce a chiedere.
 */
export async function authSettings(cfg) {
  try {
    const j = await gotrue(cfg, 'settings', { method: 'GET' });
    return { confirm: j.mailer_autoconfirm === false, closed: j.disable_signup === true };
  } catch {
    return null;
  }
}

/** La sessione di questo telefono non vale più (account cancellato su Supabase o sessione chiusa): si rientra */
export const GONE_HELP = 'Devi entrare di nuovo: la sessione di questo telefono non vale più. Se il tuo account è stato cancellato su Supabase, registrati di nuovo con «Sono nuovo» (anche con la stessa email).';

let notice = null;
/** Un avviso da far vedere una volta sola nella schermata d'accesso */
export const setNotice = (text) => (notice = text);
export const takeNotice = () => {
  const n = notice;
  notice = null;
  return n;
};

/**
 * L'account della sessione c'è ancora? 'ok', 'gone' (cancellato: si esce, con l'avviso) o 'unknown' (rete o altro).
 * Un token scaduto prima si rinnova.
 */
export async function checkUser(cfg) {
  const user = () => gotrue(cfg, 'user', { method: 'GET', token: sessionFor(cfg)?.access_token });
  if (!sessionFor(cfg)) return 'gone';
  try {
    await user();
    return 'ok';
  } catch (e) {
    let err = e;
    if (err.code === 'expired') {
      try {
        await refreshSession();
        await user();
        return 'ok';
      } catch (e2) {
        err = e2;
      }
    }
    if (err.code !== 'gone' && err.code !== 'expired') return 'unknown';
    notice = GONE_HELP;
    clearSession();
    return 'gone';
  }
}

/** Cosa fare quando un account è rimasto da confermare (la conferma era accesa quando si è registrato) */
export const CONFIRM_HELP =
  'L’account è stato creato ma resta da confermare. Chi gestisce il gruppo su Supabase: spegne «Confirm email» (Authentication → Sign In / Providers → Email), poi cancella questo account in Authentication → Users; tu ti registri di nuovo con «Sono nuovo». Se invece ti arriva l’email di Supabase, tocca il link e poi entra con «Ho un account».';

/** Nuovo account. Se Supabase chiede la conferma via email non c'è ancora una sessione: lo diciamo chiaro. */
export async function signUp(cfg, email, password) {
  if (String(password || '').length < MIN_PASSWORD) throw new AuthError('weak', `Password troppo corta: almeno ${MIN_PASSWORD} caratteri.`);
  const j = await gotrue(cfg, 'signup', { body: { email: cleanEmail(email), password } });
  if (j.access_token) return setSession(cfg, j);
  throw new AuthError('confirm', CONFIRM_HELP);
}

export async function signIn(cfg, email, password) {
  const j = await gotrue(cfg, 'token?grant_type=password', { body: { email: cleanEmail(email), password } });
  return setSession(cfg, j);
}

let refreshing = null;
/** Rinnova il token (una richiesta alla volta). Sessione non più valida → si esce. */
export function refreshSession() {
  if (!st) return Promise.resolve(null);
  if (refreshing) return refreshing;
  const cur = st;
  refreshing = (async () => {
    try {
      const j = await gotrue({ url: cur.url, key: cur.key }, 'token?grant_type=refresh_token', { body: { refresh_token: cur.refresh_token } });
      return setSession({ url: cur.url, key: cur.key }, j);
    } catch (e) {
      if (e.code === 'expired' || e.code === 'credentials') clearSession();
      else schedule(15000); // rete assente: si riprova tra poco
      throw e;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

export async function signOut() {
  const cur = st;
  clearSession();
  // solo questo telefono: gli altri telefoni dello stesso account restano dentro
  if (cur) await gotrue({ url: cur.url, key: cur.key }, 'logout?scope=local', { token: cur.access_token }).catch(() => {});
}

/** Rinnovo automatico: poco prima della scadenza, e appena l'app torna in primo piano se manca poco */
function schedule(ms) {
  clearTimeout(timer);
  if (!st || typeof window === 'undefined') return;
  const wait = ms ?? Math.max(5000, st.expires_at - LEEWAY - Date.now());
  timer = setTimeout(() => refreshSession().catch(() => {}), Math.min(wait, 2 ** 31 - 1));
}
/** Da chiamare quando una richiesta torna 401: il token è scaduto mentre il telefono dormiva */
export function tokenMaybeExpired() {
  if (st && st.expires_at - Date.now() < LEEWAY * 2) refreshSession().catch(() => {});
}
if (typeof document !== 'undefined') {
  schedule();
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && st && st.expires_at - Date.now() < 5 * 60 * 1000) refreshSession().catch(() => {});
  });
}
