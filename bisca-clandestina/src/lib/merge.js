// Merge "last-writer-wins" per entità: permette a più telefoni di modificare insieme
// (RSVP, checklist, risultati) senza pestarsi i piedi. Le cancellazioni sono flag `del`.
const tOf = (x) => (x && x.t) || 0;

export function mergeList(a = [], b = []) {
  const m = new Map();
  for (const x of [...b, ...a]) {
    const cur = m.get(x.id);
    if (!cur || tOf(x) >= tOf(cur)) m.set(x.id, x); // a (locale) vince sui pareggi
  }
  return [...m.values()].sort((x, y) => (x.id < y.id ? -1 : 1));
}

function mergeRsvp(a = {}, b = {}) {
  const out = { ...b };
  for (const k of Object.keys(a)) if (!out[k] || tOf(a[k]) >= tOf(out[k])) out[k] = a[k];
  return out;
}

export function mergeNext(a, b) {
  if (!a) return b || null;
  if (!b) return a;
  if (a.id !== b.id) return (a.createdAt || 0) >= (b.createdAt || 0) ? a : b;
  const base = tOf(a) >= tOf(b) ? a : b;
  return { ...base, rsvp: mergeRsvp(a.rsvp, b.rsvp), bring: mergeList(a.bring, b.bring) };
}

export const core = (s) => ({ players: s.players || [], nights: s.nights || [], nextNight: s.nextNight || null });

export function mergeStates(local, remote) {
  const l = core(local);
  const r = core(remote || {});
  return {
    players: mergeList(l.players, r.players),
    nights: mergeList(l.nights, r.nights),
    nextNight: mergeNext(l.nextNight, r.nextNight),
  };
}
