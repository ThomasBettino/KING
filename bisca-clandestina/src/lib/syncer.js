// Un giro di sincronizzazione con Supabase.
// Prima chiede solo la data dell'ultima modifica (pochi byte) e scarica tutti i dati,
// foto comprese, solo se è cambiata: così il controllo ogni 8 secondi non consuma
// né i giga del telefono né la banda gratuita di Supabase.
import { core, mergeStates } from './merge.js';
import { stamp as getStamp, pull, push } from './remote.js';
import { stable } from './util.js';

/**
 * @param cfg   configurazione { url, key, room }
 * @param local stato locale
 * @param cache ultimo stato remoto visto: { key, stamp, data }
 * @returns { remote, merged, localChanged, pushed, downloaded, cache }
 */
export async function syncRound(cfg, local, cache, io = { stamp: getStamp, pull, push }) {
  const key = `${cfg.url}|${cfg.room}`;
  let c = cache && cache.key === key ? cache : { key, stamp: null, data: null };

  const st = await io.stamp(cfg);
  let remote;
  let downloaded = false;
  if (st && st === c.stamp) {
    remote = c.data; // niente di nuovo sul server
  } else {
    const got = await io.pull(cfg);
    remote = got.data;
    c = { key, stamp: got.stamp, data: remote };
    downloaded = true;
  }

  const merged = mergeStates(local, remote);
  const localChanged = stable(merged) !== stable(core(local));
  let pushed = false;
  if (!remote || stable(merged) !== stable(core(remote))) {
    const ns = await io.push(cfg, merged);
    c = { key, stamp: ns, data: merged };
    pushed = true;
  }
  return { remote, merged, localChanged, pushed, downloaded, cache: c };
}
