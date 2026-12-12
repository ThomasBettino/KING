import { useStore } from '../lib/store.jsx';
import { usePresence, presenceOf, serverNow, seenLabel } from '../lib/presence.js';
import Modal from './Modal.jsx';
import { Avatar } from './ui.jsx';
import { DrinkArt } from './Drinks.jsx';

/** Pallino verde (app aperta adesso) o grigio */
export const Dot = ({ on, className = '' }) => (
  <span
    className={`block h-3 w-3 rounded-full ring-2 ring-ink-900 ${on ? 'bg-ok-400 shadow-[0_0_8px_1px] shadow-ok-400/70' : 'bg-stone-500'} ${className}`}
    title={on ? 'Online: ha l’app aperta' : 'Offline'}
    aria-label={on ? 'online' : 'offline'}
  />
);

/** Gli amici con l'app aperta adesso (io escluso) */
export function useOnlineFriends(every = 0) {
  const { me, players } = useStore();
  const snap = usePresence(every);
  const now = serverNow();
  return { snap, now, list: players.filter((p) => p.id !== me && presenceOf(snap, p.id, now).online) };
}

/** Sotto il nome dell'app: quanti del gruppo hanno l'app aperta adesso */
export function OnlineLine({ onClick }) {
  const { snap, list } = useOnlineFriends();
  const n = list.length;
  const text = !snap.ready ? 'chi è online?' : n ? `${n} online adesso` : 'nessuno online';
  return (
    <button
      onClick={onClick}
      className={`mt-1 flex items-center gap-1.5 text-[11px] font-extrabold uppercase leading-none tracking-[0.14em] ${n ? 'text-ok-400' : 'text-stone-400'}`}
      aria-label={`Chi è online: ${text}`}
    >
      <span className={`h-2 w-2 shrink-0 rounded-full ${n ? 'bg-ok-400 shadow-[0_0_8px_2px] shadow-ok-400/60' : 'bg-stone-500'}`} />
      {text}
    </button>
  );
}

function Row({ x, now }) {
  return (
    <li className={`flex items-center gap-3 rounded-2xl px-3 py-2 ${x.me ? 'bg-accent-500/10 ring-1 ring-accent-400/30' : 'bg-white/[0.04]'}`}>
      <span className="relative shrink-0">
        <Avatar p={x.p} size={40} className={x.online ? '' : 'opacity-50 grayscale'} />
        <Dot on={x.online} className="absolute -bottom-0.5 -right-0.5" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate font-bold">{x.p.name}{x.me ? ' (tu)' : ''}</span>
        <span className={`block text-xs ${x.online ? 'font-bold text-ok-400' : 'text-stone-500'}`}>{x.online ? 'online adesso' : seenLabel(x.lastAt, now)}</span>
      </span>
      {x.drink && <DrinkArt id={x.drink.id} size={34} className={x.online ? '' : 'opacity-60'} />}
    </li>
  );
}

/** "Chi è online": prima chi ha l'app aperta, poi gli altri con l'ultima volta che si sono visti */
export function OnlineSheet({ onClose, onBar }) {
  const { me, players, syncEnabled } = useStore();
  const snap = usePresence(8000);
  const now = serverNow();
  const all = players.map((p) => ({ p, ...presenceOf(snap, p.id, now) }));
  const on = all.filter((x) => x.online).sort((a, b) => (b.me ? 1 : 0) - (a.me ? 1 : 0) || a.p.name.localeCompare(b.p.name));
  const off = all.filter((x) => !x.online).sort((a, b) => (b.lastAt ?? -1) - (a.lastAt ?? -1) || a.p.name.localeCompare(b.p.name));
  const friends = on.filter((x) => !x.me).length;

  return (
    <Modal title="Chi è online" onClose={onClose}>
      {!syncEnabled ? (
        <p className="pb-2 text-sm text-stone-300">Per vedere chi è online serve il gruppo: collega l’app con il link d’invito (⚙️ Impostazioni).</p>
      ) : (
        <>
          {snap.error && <p className="mb-3 rounded-2xl bg-hot-500/10 px-3 py-2 text-xs font-bold text-hot-400">📡 Non riesco a controllare chi c’è: sei senza rete?</p>}
          <div className="label">🟢 Online adesso</div>
          <ul className="space-y-1.5">
            {on.map((x) => (
              <Row key={x.p.id} x={x} now={now} />
            ))}
          </ul>
          {!friends && <p className="mt-2 text-sm text-stone-400">{snap.ready ? 'Nessun altro ha l’app aperta adesso: chiamali sul gruppo!' : 'Guardo chi c’è…'}</p>}
          {off.length > 0 && (
            <>
              <div className="label mt-5">Offline</div>
              <ul className="space-y-1.5">
                {off.map((x) => (
                  <Row key={x.p.id} x={x} now={now} />
                ))}
              </ul>
            </>
          )}
          <p className="mt-4 text-xs leading-snug text-stone-500">Online vuol dire che ha l’app aperta in questo momento. Chi non l’ha ancora aggiornata risulta «non ancora visto».</p>
          {onBar && me && (
            <button className="btn-ghost mt-3 w-full" onClick={onBar}>
              🍸 Ordina da bere
            </button>
          )}
        </>
      )}
    </Modal>
  );
}

/** Nella scheda Poker: chi è online adesso, con la sua bibita */
export function OnlineStrip({ onAll }) {
  const { list, now, snap } = useOnlineFriends(10000);
  return (
    <section>
      <div className="mb-2 flex items-center justify-between">
        <h3 className="h-title !mb-0">Online adesso</h3>
        <button className="text-xs font-bold text-stone-400" onClick={onAll}>
          Chi c’è? →
        </button>
      </div>
      {list.length ? (
        <ul className="-mx-1 flex gap-3 overflow-x-auto px-1 pb-1 pt-1">
          {list.map((p) => {
            const d = presenceOf(snap, p.id, now).drink;
            return (
              <li key={p.id} className="flex w-14 shrink-0 flex-col items-center gap-1">
                <span className="relative">
                  <Avatar p={p} size={48} />
                  <Dot on className="absolute -right-0.5 top-0" />
                  {d && <DrinkArt id={d.id} size={26} className="absolute -bottom-1 -left-2.5 drop-shadow-[0_2px_2px_rgb(0_0_0/0.5)]" />}
                </span>
                <span className="w-full truncate text-center text-[11px] font-bold">{p.name}</span>
              </li>
            );
          })}
        </ul>
      ) : (
        <button onClick={onAll} className="w-full rounded-2xl border border-dashed border-white/15 p-3 text-left text-sm text-stone-400">
          {snap.ready ? 'Nessun altro ha l’app aperta adesso: chiamali sul gruppo!' : 'Guardo chi c’è…'}
        </button>
      )}
    </section>
  );
}
