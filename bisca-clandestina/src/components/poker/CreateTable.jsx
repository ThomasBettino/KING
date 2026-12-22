import { useState } from 'react';
import Modal from '../Modal.jsx';
import { Stepper } from '../ui.jsx';
import { useStore } from '../../lib/store.jsx';
import { P, keyFor, newTid } from '../../lib/poker/api.js';
import { refreshRoom } from '../../lib/poker/room.js';
import { LEVELS, PAYOUTS, SPEEDS, START_CHIPS, START_CHOICES, TURNS, cleanStartChips } from '../../lib/poker/engine.js';
import { eur, num } from '../../lib/util.js';
import { chips } from './format.js';

const ENTRIES = [0, 5, 10, 20, 50];
const REBUYS = [
  [0, 'No'],
  [2, 'Primi 2 livelli'],
  [4, 'Primi 4 livelli'],
];

const Seg = ({ options, value, onChange }) => (
  <div className="flex gap-1 rounded-2xl border border-white/10 bg-ink-900/80 p-1">
    {options.map(([v, label]) => (
      <button
        key={String(v)}
        type="button"
        onClick={() => onChange(v)}
        className={`min-w-0 flex-1 rounded-xl px-1.5 py-2 text-xs font-extrabold transition ${value === v ? 'bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow shadow-accent-500/40' : 'text-stone-300'}`}
      >
        {label}
      </button>
    ))}
  </div>
);

/** Apri un tavolo: ingresso in euro, posti, velocità dei bui, tempo per mossa, premi, rebuy */
export default function CreateTable({ onClose, onCreated }) {
  const { cfg, me, playerById } = useStore();
  const name = playerById(me)?.name || '';
  const [title, setTitle] = useState(`Tavolo di ${name}`.slice(0, 40));
  const [entry, setEntry] = useState(10);
  const [custom, setCustom] = useState('');
  const [seats, setSeats] = useState(6);
  const [stack, setStack] = useState(START_CHIPS); // fiches di partenza (una delle scelte veloci)
  const [stackCustom, setStackCustom] = useState(''); // …o scritte a mano
  const [speed, setSpeed] = useState('normal');
  const [turn, setTurn] = useState(30);
  const [payout, setPayout] = useState('two');
  const [rebuy, setRebuy] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');

  const fee = custom !== '' ? Math.round(Math.min(1000, Math.max(0, num(custom))) * 100) / 100 : entry;
  const typedChips = stackCustom !== '' ? cleanStartChips(stackCustom) : null; // il numero scritto a mano, sistemato
  const adjusted = typedChips != null && typedChips !== Number(stackCustom.replace(/\./g, '')); // arrotondato o portato a 1.000
  const startChips = typedChips || stack;
  const bigBlinds = Math.floor(startChips / LEVELS[0][1]);
  const length = bigBlinds <= 30 ? 'partita lampo' : bigBlinds <= 75 ? 'partita media' : bigBlinds <= 150 ? 'partita lunga' : 'partita lunghissima';
  const sp = SPEEDS.find((x) => x.id === speed);
  const shares = PAYOUTS.find((x) => x.id === payout).shares;

  const create = async () => {
    setBusy(true);
    setErr('');
    try {
      const tid = newTid();
      const { hash } = await keyFor(tid);
      // "fammi vedere" solo se lo script SQL del gruppo accetta le mosse nuove (versione 2)
      const serverV = await P.version(cfg).then(Number, () => 1);
      const rules = { title: title.trim() || `Tavolo di ${name}`, entry: fee, seats, chips: startChips, levelMin: sp.min, turnSec: turn, payout, rebuy, askShow: serverV >= 2 };
      await P.create(cfg, tid, { pid: me, name, hash, cfg: rules });
      try {
        await P.join(cfg, tid, 1, me, name, hash);
      } catch {
        /* il tavolo c'è: ci si siede dalla sala d'attesa */
      }
      refreshRoom(cfg);
      onCreated(tid);
    } catch (e) {
      setErr(e.code === 'net' ? 'Niente connessione: riprova.' : e.message);
      setBusy(false);
    }
  };

  return (
    <Modal title="Apri un tavolo" onClose={onClose}>
      <div className="space-y-4">
        <div>
          <label className="label" htmlFor="pk-title">Nome del tavolo</label>
          <input id="pk-title" className="input" value={title} maxLength={40} onChange={(e) => setTitle(e.target.value)} />
        </div>

        <div>
          <div className="label">Ingresso (a testa)</div>
          <div className="flex flex-wrap gap-1.5">
            {ENTRIES.map((v) => (
              <button
                key={v}
                type="button"
                onClick={() => {
                  setEntry(v);
                  setCustom('');
                }}
                className={`rounded-full border px-3.5 py-2 text-sm font-extrabold transition ${custom === '' && entry === v ? 'border-accent-400 bg-accent-500/20 text-accent-300' : 'border-white/10 bg-white/[0.05] text-stone-300'}`}
              >
                {v ? eur(v) : 'Gratis'}
              </button>
            ))}
            <input
              className="input !w-24 !rounded-full !py-2 text-center"
              inputMode="decimal"
              placeholder="Altro €"
              value={custom}
              onChange={(e) => setCustom(e.target.value.replace(/[^\d.,]/g, '').slice(0, 7))}
              aria-label="Altro importo in euro"
            />
          </div>
        </div>

        <div className="flex items-center justify-between">
          <div>
            <div className="label !mb-0">Posti</div>
            <p className="text-xs text-stone-500">Da 2 a 9 giocatori</p>
          </div>
          <Stepper value={seats} onChange={setSeats} min={2} max={9} />
        </div>

        <div>
          <div className="label">Fiches a testa</div>
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Fiches a testa">
            {START_CHOICES.map((v) => (
              <button
                key={v}
                type="button"
                onClick={() => {
                  setStack(v);
                  setStackCustom('');
                }}
                aria-pressed={stackCustom === '' && stack === v}
                className={`rounded-full border px-3.5 py-2 text-sm font-extrabold tabular-nums transition ${stackCustom === '' && stack === v ? 'border-accent-400 bg-accent-500/20 text-accent-300' : 'border-white/10 bg-white/[0.05] text-stone-300'}`}
              >
                {v.toLocaleString('it-IT', { useGrouping: 'always' })}
              </button>
            ))}
            <input
              className="input !w-24 !rounded-full !py-2 text-center"
              inputMode="numeric"
              placeholder="Altro"
              value={stackCustom}
              onChange={(e) => setStackCustom(e.target.value.replace(/[^\d.]/g, '').slice(0, 9))}
              aria-label="Altro numero di fiches"
            />
          </div>
          <p className="mt-1.5 text-xs text-stone-500">
            Più fiches, partita più lunga: sceglietele in base a quanti siete e a quanto tempo avete.
            {stackCustom !== '' && !typedChips && <span className="text-hot-400"> Scrivi un numero (da 1.000 in su).</span>}
            {adjusted && <span className="text-accent-300"> Diventano {typedChips.toLocaleString('it-IT', { useGrouping: 'always' })} (da 1.000 in su, a multipli di 100).</span>}
          </p>
        </div>

        <div>
          <div className="label">I bui salgono</div>
          <Seg options={SPEEDS.map((x) => [x.id, `${x.label} · ${x.min}′`])} value={speed} onChange={setSpeed} />
        </div>

        <div>
          <div className="label">Tempo per decidere</div>
          <Seg options={TURNS.map((t) => [t, `${t} secondi`])} value={turn} onChange={setTurn} />
        </div>

        <div>
          <div className="label">Premi</div>
          <Seg options={PAYOUTS.map((x) => [x.id, x.label])} value={payout} onChange={setPayout} />
        </div>

        <div>
          <div className="label">Rebuy (rientro pagando di nuovo)</div>
          <Seg options={REBUYS} value={rebuy} onChange={setRebuy} />
        </div>

        <div className="rounded-2xl border border-white/10 bg-black/25 p-3 text-xs leading-relaxed text-stone-300">
          🃏 Ognuno parte con <b>{startChips.toLocaleString('it-IT', { useGrouping: 'always' })} fiches</b> ({bigBlinds} grandi bui: {length}). Bui iniziali {LEVELS[0][0]}/{LEVELS[0][1]}, salgono ogni <b>{sp.min} minuti</b>.
          <br />
          💶 Con {seats} giocatori il montepremi è <b>{eur(fee * seats)}</b>
          {fee > 0 && <> ({shares.map((x) => `${Math.round(x * 100)}%`).join(' / ')})</>}.
          <br />
          🧾 Niente soldi veri nell’app: ingressi e premi finiscono nel saldo di ognuno.
        </div>

        {err && <p className="text-sm font-bold text-hot-400">❌ {err}</p>}
        <button className="btn-accent w-full !py-3.5 text-base" disabled={busy || !me} onClick={create}>
          {busy ? 'Apro il tavolo…' : `Apri e siediti${fee ? ` · paghi ${eur(fee)}` : ''}`}
        </button>
      </div>
    </Modal>
  );
}
