import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import { uid, now, randomEmoji } from './util.js';
import { core, mergeStates } from './merge.js';
import { syncEnabled, parseInvite, inviteLink, inviteHash } from './remote.js';
import { isStandalone } from './platform.js';
import { syncRound } from './syncer.js';
import { demoState } from './demo.js';
import { computeStats, livePlayers, liveNights } from './stats.js';
import { rsvpEntry, tornEntry, untornEntry } from './tickets.js';
import { subscribeAuth, authSnapshot, sessionFor, signIn, signUp, signOut, tokenMaybeExpired, checkUser } from './auth.js';
import { accessStatus, AUTH_V, cachedServerV, fetchServerV, cachedMember, rememberMember, groupStatus, claimPlayer } from './access.js';

const LS_DATA = 'bisca.v1.data';
const LS_ME = 'bisca.v1.me';
const LS_SYNC = 'bisca.v1.sync';

const readLS = (k, fallback) => {
  try {
    const v = localStorage.getItem(k);
    return v ? JSON.parse(v) : fallback;
  } catch {
    return fallback;
  }
};
const emptyState = { players: [], nights: [], nextNight: null };

const envCfg = () => ({
  url: import.meta.env.VITE_SUPABASE_URL || '',
  key: import.meta.env.VITE_SUPABASE_ANON_KEY || '',
  room: import.meta.env.VITE_ROOM || '',
});

function loadSyncCfg() {
  // 1) link invito (#join=...)  2) salvata in locale  3) variabili d'ambiente di build
  const invite = parseInvite(location.hash);
  if (invite) {
    localStorage.setItem(LS_SYNC, JSON.stringify(invite));
    return invite;
  }
  const saved = readLS(LS_SYNC, null);
  if (saved && saved.url) return saved;
  return envCfg();
}

const Ctx = createContext(null);
export const useStore = () => useContext(Ctx);

export function StoreProvider({ children }) {
  const [data, setData] = useState(() => ({ ...emptyState, ...readLS(LS_DATA, {}) }));
  const [me, setMeState] = useState(() => readLS(LS_ME, null));
  const [cfg, setCfgState] = useState(loadSyncCfg);
  const [sync, setSync] = useState({ status: 'off', last: null, error: null });
  const dataRef = useRef(data);
  dataRef.current = data;

  useEffect(() => {
    localStorage.setItem(LS_DATA, JSON.stringify(data));
  }, [data]);

  const setMe = (id) => {
    setMeState(id);
    localStorage.setItem(LS_ME, JSON.stringify(id));
  };
  const setCfg = (c) => {
    setCfgState(c);
    localStorage.setItem(LS_SYNC, JSON.stringify(c));
  };

  /* ---------- mutazioni ---------- */
  const mutate = useCallback((fn) => {
    setData((prev) => {
      const next = structuredClone(prev);
      fn(next);
      return next;
    });
  }, []);

  const api = useMemo(() => {
    const t = () => now();
    return {
      /** extra: campi in più, es. { photo } con la foto profilo */
      addPlayer(name, emoji = '🃏', extra = {}) {
        const id = extra.id || uid();
        mutate((s) => s.players.push({ ...extra, id, name: name.trim(), emoji, t: t() }));
        return id;
      },
      updatePlayer(id, patch) {
        mutate((s) => {
          const p = s.players.find((x) => x.id === id);
          if (p) Object.assign(p, patch, { t: t() });
        });
      },
      removePlayer(id) {
        mutate((s) => {
          const p = s.players.find((x) => x.id === id);
          if (p) Object.assign(p, { del: true, t: t() });
        });
      },
      saveNextNight(fields) {
        mutate((s) => {
          const cur = s.nextNight && !s.nextNight.closed ? s.nextNight : null;
          if (cur) Object.assign(cur, fields, { t: t() });
          else {
            s.nextNight = {
              id: uid(), createdAt: t(), t: t(), rsvp: {}, closed: false, ...fields,
              bring: ['🍺 Birre', '🎰 Fiche', '🥔 Patatine'].map((label) => ({ id: uid(), label, by: null, t: t() })),
            };
          }
        });
      },
      setRsvp(playerId, v) {
        mutate((s) => {
          if (!s.nextNight) return;
          s.nextNight.rsvp ||= {};
          s.nextNight.rsvp[playerId] = rsvpEntry(s.nextNight.rsvp[playerId], v, t());
        });
      },
      /** biglietti mandati: a tutti compare l'invito (si segna solo la prima volta) */
      sendTicket(by) {
        mutate((s) => {
          const n = s.nextNight;
          if (n && !n.closed && !n.ticketAt) Object.assign(n, { ticketAt: t(), ticketBy: by ?? null, t: t() });
        });
      },
      /** biglietto strappato all'ingresso (da chi arriva, o da chi lo fa entrare) */
      tearTicket(playerId, by) {
        mutate((s) => {
          const n = s.nextNight;
          if (!n || n.closed) return;
          n.rsvp ||= {};
          n.rsvp[playerId] = tornEntry(n.rsvp[playerId], by, t());
        });
      },
      untearTicket(playerId) {
        mutate((s) => {
          const n = s.nextNight;
          if (!n || n.closed || !n.rsvp?.[playerId]) return;
          n.rsvp[playerId] = untornEntry(n.rsvp[playerId], t());
        });
      },
      addBring(label) {
        mutate((s) => s.nextNight && s.nextNight.bring.push({ id: uid(), label: label.trim(), by: null, t: t() }));
      },
      claimBring(id, by) {
        mutate((s) => {
          const b = s.nextNight?.bring.find((x) => x.id === id);
          if (b) Object.assign(b, { by, t: t() });
        });
      },
      removeBring(id) {
        mutate((s) => {
          const b = s.nextNight?.bring.find((x) => x.id === id);
          if (b) Object.assign(b, { del: true, t: t() });
        });
      },
      /** salva (o modifica) una serata conclusa; se closeNext chiude la "prossima serata" */
      saveNight(night, { closeNext = false } = {}) {
        mutate((s) => {
          const i = s.nights.findIndex((n) => n.id === night.id);
          const rec = { ...night, t: t() };
          if (i >= 0) s.nights[i] = rec;
          else s.nights.push(rec);
          if (closeNext && s.nextNight) Object.assign(s.nextNight, { closed: true, t: t() });
        });
      },
      deleteNight(id) {
        mutate((s) => {
          const n = s.nights.find((x) => x.id === id);
          if (n) Object.assign(n, { del: true, t: t() });
        });
      },
      exportJson: () => JSON.stringify({ app: 'i-ludopatici', version: 1, exportedAt: new Date().toISOString(), ...core(dataRef.current) }, null, 2),
      importJson(text, { replace = false } = {}) {
        const j = JSON.parse(text);
        if (!j || !Array.isArray(j.players) || !Array.isArray(j.nights)) throw new Error('File non valido');
        const incoming = { players: j.players, nights: j.nights, nextNight: j.nextNight || null };
        setData((prev) => (replace ? { ...incoming } : { ...prev, ...mergeStates(prev, incoming) }));
      },
      loadDemo() {
        setData((prev) => ({ ...prev, ...mergeStates(prev, demoState()) }));
      },
      resetAll() {
        setData({ ...emptyState });
        setMe(null);
      },
    };
  }, [mutate]);

  /* ---------- accesso: account e "questo sono io" (script SQL versione 3) ---------- */
  const enabled = syncEnabled(cfg);
  useSyncExternalStore(subscribeAuth, authSnapshot);
  const session = sessionFor(cfg);
  const userId = session?.user?.id || null;
  const [serverV, setServerV] = useState(() => cachedServerV(cfg));
  const [member, setMember] = useState(() => cachedMember(cfg, session)); // undefined = non ancora chiesto
  const [group, setGroup] = useState(null); // giocatori e nomi già presi, per "Chi sei?"
  const [accessErr, setAccessErr] = useState(null);
  const status = accessStatus({ enabled, serverV, session, member });
  const cfgRefAccess = useRef(cfg);
  cfgRefAccess.current = cfg;

  const checkVersion = useCallback(async () => {
    const c = cfgRefAccess.current;
    if (!syncEnabled(c)) return;
    try {
      setServerV(await fetchServerV(c));
      setAccessErr(null);
    } catch (e) {
      setAccessErr(String(e.message || e));
    }
  }, []);
  const checkGroup = useCallback(async () => {
    const c = cfgRefAccess.current;
    const sess = sessionFor(c);
    if (!syncEnabled(c) || !sess) return;
    // account cancellato su Supabase mentre il telefono era dentro: si torna all'accesso (con l'avviso)
    if ((await checkUser(c)) === 'gone') return;
    try {
      const j = await groupStatus(c);
      setGroup(j);
      setMember(j.me ? { pid: j.me } : null);
      rememberMember(c, sess, j.me || null);
      setAccessErr(null);
    } catch (e) {
      if (e.code === 'auth') tokenMaybeExpired();
      setAccessErr(String(e.message || e));
    }
  }, []);
  // gruppo o account cambiati: si riparte da quello che il telefono ricorda, poi si chiede al server
  useEffect(() => {
    setServerV(cachedServerV(cfg));
    setGroup(null);
    if (!enabled) return undefined;
    checkVersion();
    const onVis = () => document.visibilityState === 'visible' && checkVersion();
    document.addEventListener('visibilitychange', onVis);
    return () => document.removeEventListener('visibilitychange', onVis);
  }, [enabled, cfg.url, cfg.key, cfg.room, checkVersion]);
  useEffect(() => {
    setMember(cachedMember(cfg, sessionFor(cfg)));
    if (enabled && serverV >= AUTH_V && userId) checkGroup();
  }, [enabled, serverV, userId, cfg.url, cfg.room, checkGroup]); // eslint-disable-line react-hooks/exhaustive-deps

  const access = {
    status,
    serverV,
    email: session?.user?.email || '',
    group,
    error: accessErr,
    retry: () => (serverV >= AUTH_V && session ? checkGroup() : checkVersion()),
    login: (email, password) => signIn(cfg, email, password),
    register: (email, password) => signUp(cfg, email, password),
    async logout() {
      rememberMember(cfg, session, null);
      setMember(undefined); // l'app si chiude e dice "offline" col token ancora valido...
      setGroup(null);
      await new Promise((r) => setTimeout(r, 60));
      await signOut(); // ...poi si esce davvero
    },
    /** "questo sono io": un giocatore che c'è già, oppure uno nuovo (isNew) col nome scelto */
    async claim(pid, name, isNew = false) {
      const j = await claimPlayer(cfg, pid, name);
      if (isNew && j.me === pid) api.addPlayer(name, randomEmoji(), { id: pid });
      setMember({ pid: j.me });
      rememberMember(cfg, session, j.me);
      return j.me;
    },
  };
  const canSync = enabled && (status === 'open' || status === 'ok');

  /* ---------- sincronizzazione ---------- */
  const busy = useRef(false);
  const again = useRef(false);
  const remoteCache = useRef(null); // ultimo stato remoto visto, per non riscaricarlo
  const cfgRef = useRef(cfg);
  cfgRef.current = cfg;

  const canSyncRef = useRef(canSync);
  canSyncRef.current = canSync;
  const recheckRef = useRef(null);
  recheckRef.current = () => (serverV >= AUTH_V ? checkGroup() : checkVersion());

  const syncNow = useCallback(async () => {
    const c = cfgRef.current;
    if (!syncEnabled(c) || !canSyncRef.current) return;
    if (busy.current) {
      again.current = true;
      return;
    }
    busy.current = true;
    setSync((s) => ({ ...s, status: 'syncing' }));
    try {
      const res = await syncRound(c, dataRef.current, remoteCache.current);
      remoteCache.current = res.cache;
      if (res.localChanged) setData((prev) => ({ ...prev, ...mergeStates(prev, res.remote) }));
      setSync({ status: 'ok', last: Date.now(), error: null });
    } catch (e) {
      const msg = String(e.message || e);
      setSync({ status: 'error', last: null, error: msg });
      // il server ora vuole l'account (script aggiornato) o il token è scaduto: si ricontrolla l'accesso
      if (/Supabase 40[13]|JWT|permission denied/i.test(msg)) recheckRef.current?.();
    } finally {
      busy.current = false;
      if (again.current) {
        again.current = false;
        setTimeout(syncNow, 300);
      }
    }
  }, []);

  // L'invito resta nell'indirizzo (#join=...): sull'iPhone l'icona sulla Home ha una memoria
  // separata da Safari e così, aggiungendo l'app alla Home, si porta dietro il collegamento.
  useEffect(() => {
    if (isStandalone()) return;
    const want = enabled ? inviteHash(cfg) : '';
    const has = /[#&]join=/.test(location.hash) ? location.hash : '';
    if (has !== want) history.replaceState(null, '', location.pathname + location.search + want);
  }, [enabled, cfg.url, cfg.key, cfg.room]);

  useEffect(() => {
    if (!canSync) {
      setSync({ status: 'off', last: null, error: null });
      return;
    }
    syncNow();
    const iv = setInterval(syncNow, 8000);
    const onVis = () => document.visibilityState === 'visible' && syncNow();
    document.addEventListener('visibilitychange', onVis);
    return () => {
      clearInterval(iv);
      document.removeEventListener('visibilitychange', onVis);
    };
  }, [canSync, cfg.url, cfg.key, cfg.room, syncNow]);

  // push (debounced) dopo ogni modifica locale
  useEffect(() => {
    if (!canSync) return;
    const h = setTimeout(syncNow, 700);
    return () => clearTimeout(h);
  }, [data, canSync, syncNow]);

  /* ---------- selettori ---------- */
  const view = useMemo(() => {
    const players = livePlayers(data);
    const nights = liveNights(data);
    const nn = data.nextNight && !data.nextNight.closed ? data.nextNight : null;
    const next = nn ? { ...nn, bring: (nn.bring || []).filter((b) => !b.del) } : null;
    return { players, nights, next, stats: computeStats(data) };
  }, [data]);

  const locked = status === 'ok'; // con l'account il tuo giocatore è quello legato all'account
  const value = {
    ...view,
    raw: data,
    me: locked ? member.pid : view.players.find((p) => p.id === me) ? me : null,
    setMe: locked ? () => {} : setMe,
    access,
    cfg,
    setCfg,
    sync,
    syncNow,
    syncEnabled: enabled,
    invite: enabled ? inviteLink(cfg) : null,
    ...api,
    playerById: (id) => view.players.find((p) => p.id === id) || (data.players || []).find((p) => p.id === id),
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
