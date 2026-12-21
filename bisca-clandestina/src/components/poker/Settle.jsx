// Chi deve a chi: a fine partita chi ha perso manda la sua parte a chi ha vinto (i soldi non passano dall'app).
// Qui si vede chi deve mandare quanto a chi, e chi paga o chi riceve lo segna.

import { useMemo, useState } from 'react';
import { Check, ChevronDown, LoaderCircle, Undo2 } from 'lucide-react';
import { useStore } from '../../lib/store.jsx';
import { usePaidMarks, markPaid, isPaid, sideOf, settleList } from '../../lib/poker/settle.js';
import { eur } from '../../lib/util.js';
import { buzz, play } from '../../lib/sounds.js';
import { Avatar } from '../ui.jsx';

const when = (ms) => new Date(ms).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });

/** Segnare (o togliere il segno a) un pagamento, con l'errore da mostrare */
function useMarker(me) {
  const { cfg } = useStore();
  const [busy, setBusy] = useState(null);
  const [err, setErr] = useState(null);
  const mark = async (x, ok) => {
    if (busy || !me) return;
    if (!ok && !confirm('Segnarlo di nuovo come da pagare?')) return;
    setBusy(x.key);
    setErr(null);
    try {
      await markPaid(cfg, x.key, ok, me, x.amount);
      if (ok) {
        play('chip');
        buzz(25);
      }
    } catch {
      setErr('Non sono riuscito a segnarlo: controlla la connessione e riprova.');
    } finally {
      setBusy(null);
    }
  };
  return { busy, err, mark };
}

/** Un pagamento: "Devi mandare 10€ a Luca" / "Marco ti deve mandare 10€" / "Marco deve mandare 10€ a Luca" */
function Row({ x, me, marks, loaded, playerOf, act }) {
  const paid = isPaid(marks, x.key);
  const m = marks[x.key];
  const mineOut = x.from === me;
  const mineIn = x.to === me;
  const mine = mineOut || mineIn;
  const name = (pid) => (pid === me ? 'te' : playerOf(pid).name);
  const other = mineOut ? x.to : x.from;
  const saving = act.busy === x.key || m?.saving;
  const money = (cls) => <b className={cls}>{eur(x.amount)}</b>;
  let text;
  if (mineOut) text = paid ? <>Hai mandato {money()} a <b>{name(x.to)}</b></> : <>Devi mandare {money('text-hot-400')} a <b>{name(x.to)}</b></>;
  else if (mineIn) text = paid ? <><b>{name(x.from)}</b> ti ha mandato {money()}</> : <><b>{name(x.from)}</b> ti deve mandare {money('text-ok-400')}</>;
  else text = paid ? <><b>{name(x.from)}</b> ha mandato {money()} a <b>{name(x.to)}</b></> : <><b>{name(x.from)}</b> deve mandare {money()} a <b>{name(x.to)}</b></>;
  const by = m?.by ? (m.by === me ? 'l’hai segnato tu' : `l’ha segnato ${playerOf(m.by).name}`) : '';
  const status = (
    <span className={`text-[11px] font-bold ${paid ? 'text-ok-400' : 'text-stone-500'}`}>
      {!loaded ? 'controllo…' : paid ? `✓ Pagato${by ? ` · ${by}` : ''}` : 'Da pagare'}
    </span>
  );
  return (
    <li className={`rounded-2xl px-3 py-2 text-left ${mine && !paid ? 'bg-accent-500/10 ring-1 ring-accent-400/40' : 'bg-white/[0.05]'} ${paid ? 'opacity-80' : ''}`}>
      <div className="flex items-center gap-2.5">
        <Avatar p={playerOf(other)} size={mine ? 34 : 28} />
        <div className="min-w-0 flex-1">
          <div className={`text-sm leading-snug ${mine ? '' : 'text-stone-300'}`}>{text}</div>
          {!mine && <div className="mt-0.5">{status}</div>}
        </div>
        {!mine && loaded && <span className={`shrink-0 text-lg ${paid ? 'text-ok-400' : 'text-stone-600'}`} aria-hidden="true">{paid ? '✓' : '⏳'}</span>}
      </div>
      {mine && (
        <div className="mt-1.5 flex min-h-[32px] items-center justify-between gap-2 pl-[44px]">
          {status}
          {loaded && !paid && (
            <button className="btn-accent btn-sm shrink-0 !px-3" disabled={!!act.busy || !me} onClick={() => act.mark(x, true)}>
              {saving ? <LoaderCircle size={14} className="animate-spin" /> : <Check size={14} />} {mineOut ? 'Li ho mandati' : 'Ricevuti'}
            </button>
          )}
          {loaded && paid && (
            <button className="btn-ghost btn-sm shrink-0 !px-2.5 text-stone-400" disabled={!!act.busy || saving} onClick={() => act.mark(x, false)} aria-label="Segna di nuovo da pagare">
              {saving ? <LoaderCircle size={14} className="animate-spin" /> : <Undo2 size={14} />}
            </button>
          )}
        </div>
      )}
    </li>
  );
}

/** Quello che riguarda me in un tavolo: quanto ho vinto, o chi ha vinto e quanto devo mandare */
function MyResult({ st, me, playerOf }) {
  const side = sideOf(st, me);
  if (!side) return null;
  const first = st.people[0];
  if (side.net > 0) {
    return (
      <div className="text-center">
        <div className="text-[11px] font-extrabold uppercase tracking-[0.16em] text-ok-400">{side.place === 1 ? 'Hai vinto' : `${side.place}° posto: hai vinto`}</div>
        <div className="font-display text-5xl leading-none text-ok-400">{eur(side.net)}</div>
        <div className="mt-1 text-xs text-stone-400">
          premio {eur(side.prize)} meno {side.buys > 1 ? `i tuoi ${eur(side.paid)} tra ingresso e rebuy` : `i tuoi ${eur(side.paid)} d’ingresso`}
        </div>
      </div>
    );
  }
  if (side.net < 0) {
    const total = side.owe.reduce((t, x) => t + x.amount, 0);
    return (
      <div className="text-center">
        <div className="text-sm text-stone-300">
          Ha vinto <b className="text-stone-100">{playerOf(first.pid).name}</b>
          {first.net > 0 && <> e ha guadagnato <b className="text-ok-400">{eur(first.net)}</b></>}
        </div>
        <div className="mt-2 text-[11px] font-extrabold uppercase tracking-[0.16em] text-hot-400">Devi mandare</div>
        <div className="font-display text-5xl leading-none text-hot-400">{eur(total)}</div>
      </div>
    );
  }
  return <p className="text-center text-sm font-bold text-stone-300">Sei in pari: non devi niente a nessuno e nessuno ti deve niente 😌</p>;
}

const HOW = 'I soldi ve li passate voi (contanti, bonifico…): poi chi li manda tocca «Li ho mandati», chi li riceve «Ricevuti».';

/** Il conto di un tavolo appena finito (nel riquadro di fine partita) */
export function TableSettle({ st, me, playerOf }) {
  const { cfg } = useStore();
  const keys = st.transfers.map((x) => x.key);
  const { marks, loaded, error } = usePaidMarks(cfg, keys, { poll: 6000 });
  const act = useMarker(me);
  const rows = [...st.transfers].sort((a, b) => Number(b.from === me || b.to === me) - Number(a.from === me || a.to === me));
  const left = st.transfers.filter((x) => !isPaid(marks, x.key)).length;
  return (
    <section className="mt-4 rounded-3xl border border-white/10 bg-black/25 p-3.5 text-left" aria-label="Chi deve a chi">
      <div className="mb-3 flex items-center justify-between gap-2">
        <span className="font-display text-xl uppercase tracking-wide">💸 Chi deve a chi</span>
        {loaded && <span className={`text-[11px] font-extrabold ${left ? 'text-stone-400' : 'text-ok-400'}`}>{left ? `${left} da pagare` : '✓ tutto pagato'}</span>}
      </div>
      <MyResult st={st} me={me} playerOf={playerOf} />
      <ul className="mt-3 space-y-1.5">
        {rows.map((x) => (
          <Row key={x.key} x={x} me={me} marks={marks} loaded={loaded} playerOf={playerOf} act={act} />
        ))}
      </ul>
      {!st.balanced && <p className="mt-2 text-xs font-bold text-hot-400">⚠️ I premi non tornano con il piatto: controllate i conti a mano.</p>}
      {act.err && <p className="mt-2 text-xs font-bold text-hot-400">{act.err}</p>}
      {error && !act.err && <p className="mt-2 text-xs font-bold text-stone-400">📡 Non riesco a vedere chi ha già pagato: riprovo da solo.</p>}
      <p className="mt-2.5 text-[11px] leading-snug text-stone-500">{HOW}</p>
    </section>
  );
}

/** Scheda Poker: i conti delle partite a soldi recenti, prima quelli ancora aperti */
export function SettleSection({ tables, me, who, onOpen }) {
  const { cfg } = useStore();
  const list = useMemo(() => settleList(tables), [tables]);
  const keys = list.flatMap((st) => st.transfers.map((x) => x.key));
  const { marks, loaded, error } = usePaidMarks(cfg, keys, { poll: 10000 });
  const act = useMarker(me);
  const [showDone, setShowDone] = useState(false);
  const open = (st) => st.transfers.some((x) => !isPaid(marks, x.key));
  const pending = loaded ? list.filter(open) : list;
  const done = loaded ? list.filter((st) => !open(st)) : [];
  const sumOf = (pick) => pending.flatMap((st) => st.transfers).filter((x) => pick(x) && !isPaid(marks, x.key)).reduce((t, x) => t + x.amount, 0);
  const owe = me ? sumOf((x) => x.from === me) : 0;
  const get = me ? sumOf((x) => x.to === me) : 0;

  return (
    <section className="card" aria-label="Chi deve a chi">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-display text-xl uppercase tracking-wide">💸 Chi deve a chi</h3>
        {loaded && list.length > 0 && !pending.length && <span className="text-xs font-extrabold text-ok-400">✓ tutti in pari</span>}
      </div>

      {!list.length && <p className="mt-2 text-sm leading-snug text-stone-400">Quando finisce una partita a soldi, qui vedi chi deve mandare quanto a chi. {HOW}</p>}

      {loaded && (owe > 0 || get > 0) && (
        <div className="mt-3 grid grid-cols-2 gap-2 text-center">
          <div className="rounded-2xl bg-black/25 px-1 py-2.5">
            <div className={`font-display text-2xl leading-none ${owe ? 'text-hot-400' : 'text-stone-500'}`}>{eur(owe)}</div>
            <div className="mt-1 text-[10px] font-extrabold uppercase tracking-wider text-stone-500">Devi mandare</div>
          </div>
          <div className="rounded-2xl bg-black/25 px-1 py-2.5">
            <div className={`font-display text-2xl leading-none ${get ? 'text-ok-400' : 'text-stone-500'}`}>{eur(get)}</div>
            <div className="mt-1 text-[10px] font-extrabold uppercase tracking-wider text-stone-500">Ti devono</div>
          </div>
        </div>
      )}

      {pending.map((st) => (
        <TableBlock key={st.tid} st={st} me={me} who={who} marks={marks} loaded={loaded} act={act} onOpen={onOpen} />
      ))}

      {done.length > 0 && (
        <div className="mt-3">
          <button className="flex w-full items-center justify-between text-xs font-bold text-stone-400" onClick={() => setShowDone(!showDone)}>
            <span>✓ Partite già saldate ({done.length})</span>
            <ChevronDown size={14} className={showDone ? 'rotate-180' : ''} />
          </button>
          {showDone && done.map((st) => <TableBlock key={st.tid} st={st} me={me} who={who} marks={marks} loaded={loaded} act={act} onOpen={onOpen} />)}
        </div>
      )}

      {act.err && <p className="mt-2 text-xs font-bold text-hot-400">{act.err}</p>}
      {error && !act.err && list.length > 0 && <p className="mt-2 text-xs font-bold text-stone-400">📡 Non riesco a vedere chi ha già pagato: riprovo da solo.</p>}
    </section>
  );
}

function TableBlock({ st, me, who, marks, loaded, act, onOpen }) {
  const playerOf = (pid) => who(pid, st.people.find((p) => p.pid === pid)?.name);
  const first = st.people[0];
  const rows = [...st.transfers].sort((a, b) => Number(b.from === me || b.to === me) - Number(a.from === me || a.to === me));
  return (
    <div className="mt-3 border-t border-white/[0.07] pt-3">
      <button className="mb-2 flex w-full items-baseline justify-between gap-2 text-left" onClick={() => onOpen(st.tid)}>
        <span className="min-w-0 truncate font-bold">{st.title}</span>
        <span className="shrink-0 text-[11px] text-stone-500">{when(st.endAt)}</span>
      </button>
      <div className="-mt-1 mb-2 text-xs text-stone-400">
        🏆 {first.pid === me ? <>Hai vinto <b className="text-stone-200">tu</b></> : <>Ha vinto <b className="text-stone-200">{playerOf(first.pid).name}</b></>}
        {first.net > 0 && <> · <b className="text-ok-400">+{eur(first.net)}</b></>} · piatto {eur(st.pool)}
      </div>
      <ul className="space-y-1.5">
        {rows.map((x) => (
          <Row key={x.key} x={x} me={me} marks={marks} loaded={loaded} playerOf={playerOf} act={act} />
        ))}
      </ul>
    </div>
  );
}
