import { useMemo, useState } from 'react';
import { Trash2, Plus, Wand2 } from 'lucide-react';
import Modal from './Modal.jsx';
import { Avatar, Stepper } from './ui.jsx';
import { useStore } from '../lib/store.jsx';
import { MANUAL_BADGES } from '../lib/stats.js';
import { eur, num, toLocalInput, uid } from '../lib/util.js';

const PRESETS = [
  { label: 'Vince tutto', shares: [1] },
  { label: '70 / 30', shares: [0.7, 0.3] },
  { label: '50 / 30 / 20', shares: [0.5, 0.3, 0.2] },
  { label: '40/30/20/10', shares: [0.4, 0.3, 0.2, 0.1] },
];

/** Inserimento (o modifica) dei risultati di una serata */
export default function ResultForm({ night, onClose }) {
  const { players, next, saveNight, deleteNight } = useStore();
  const editing = !!night;
  const rsvp = next?.rsvp || {};

  const [date, setDate] = useState(() => toLocalInput(night?.date || next?.date || new Date()));
  const [buyIn, setBuyIn] = useState(String(night?.buyIn ?? next?.buyIn ?? 20));
  const [rebuyCost, setRebuyCost] = useState(String(night?.rebuyCost ?? next?.rebuyCost ?? night?.buyIn ?? next?.buyIn ?? 20));
  const [hostId] = useState(night?.host ?? next?.hostId ?? null);
  const [rows, setRows] = useState(() => {
    if (night) return night.entries.map((e) => ({ playerId: e.playerId, rebuys: e.rebuys || 0, payout: String(e.payout ?? 0), position: e.position, manual: true }));
    return players.filter((p) => rsvp[p.id]?.v === 'in').map((p) => ({ playerId: p.id, rebuys: 0, payout: '', position: 0, manual: false }));
  });
  const [awards, setAwards] = useState(night?.awards || []);
  const [err, setErr] = useState('');

  // posizioni effettive: automatiche (per incasso) finché non vengono toccate a mano
  const eff = useMemo(() => {
    if (rows.length && rows.every((r) => r.manual)) return rows.map((r) => r.position);
    const order = rows.map((r, i) => ({ i, v: num(r.payout) })).sort((a, b) => b.v - a.v || a.i - b.i);
    const out = [];
    order.forEach((o, rank) => (out[o.i] = rank + 1));
    return out;
  }, [rows]);

  const bi = num(buyIn);
  const rc = num(rebuyCost);
  const pot = rows.reduce((a, r) => a + bi + r.rebuys * rc, 0);
  const paid = rows.reduce((a, r) => a + num(r.payout), 0);
  const diff = Math.round((pot - paid) * 100) / 100;

  const toggle = (p) =>
    setRows((rs) => (rs.some((r) => r.playerId === p.id) ? rs.filter((r) => r.playerId !== p.id) : [...rs, { playerId: p.id, rebuys: 0, payout: '', position: 0, manual: false }]).map((r) => ({ ...r, manual: false })));
  const patch = (i, o) => setRows((rs) => rs.map((r, k) => (k === i ? { ...r, ...o } : r)));
  const setPos = (i, p) =>
    setRows((rs) => {
      const cur = eff[i];
      const j = eff.findIndex((x, k) => k !== i && x === p);
      return rs.map((r, k) => ({ ...r, manual: true, position: k === i ? p : k === j ? cur : eff[k] }));
    });

  const applyPreset = (shares) => {
    if (!rows.length) return;
    const sh = shares.slice(0, rows.length);
    const tot = sh.reduce((a, b) => a + b, 0);
    let left = Math.round(pot);
    const byPos = sh.map((s, k) => {
      const v = k === sh.length - 1 ? left : Math.round((pot * s) / tot);
      left -= v;
      return v;
    });
    setRows((rs) => rs.map((r, i) => ({ ...r, payout: String(byPos[eff[i] - 1] ?? 0) })));
  };

  const addAward = () => setAwards((a) => [...a, { playerId: rows[0]?.playerId || players[0]?.id, badge: MANUAL_BADGES[0].id }]);

  const save = () => {
    setErr('');
    if (rows.length < 2) return setErr('Servono almeno 2 giocatori.');
    if (new Set(eff).size !== rows.length) return setErr('Due giocatori hanno la stessa posizione.');
    if (Math.abs(diff) > 0.01 && !confirm(`Gli incassi non tornano col piatto (${eur(pot)} vs ${eur(paid)}, differenza ${eur(diff)}). Salvo comunque?`)) return;
    const playing = new Set(rows.map((r) => r.playerId));
    const pacchi = night?.pacchi ?? players.filter((p) => !playing.has(p.id) && rsvp[p.id]).map((p) => p.id);
    saveNight(
      {
        id: night?.id || uid(),
        date: new Date(date).toISOString(),
        host: hostId,
        buyIn: bi,
        rebuyCost: rc,
        entries: rows.map((r, i) => ({ playerId: r.playerId, rebuys: r.rebuys, payout: num(r.payout), position: eff[i] })).sort((a, b) => a.position - b.position),
        pacchi,
        awards: awards.filter((a) => a.playerId),
      },
      { closeNext: !editing && !!next }
    );
    onClose();
  };

  const byId = (id) => players.find((p) => p.id === id);

  return (
    <Modal title={editing ? 'Modifica serata' : 'Risultati della serata'} onClose={onClose} wide>
      <div className="space-y-4">
        <div className="grid grid-cols-3 gap-2">
          <div className="col-span-3 sm:col-span-1">
            <label className="label">Data</label>
            <input type="datetime-local" className="input" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div>
            <label className="label">Buy-in €</label>
            <input inputMode="decimal" className="input" value={buyIn} onChange={(e) => setBuyIn(e.target.value)} />
          </div>
          <div>
            <label className="label">Rebuy €</label>
            <input inputMode="decimal" className="input" value={rebuyCost} onChange={(e) => setRebuyCost(e.target.value)} />
          </div>
        </div>

        <div>
          <label className="label">Chi ha giocato</label>
          <div className="flex flex-wrap gap-2">
            {players.map((p) => {
              const on = rows.some((r) => r.playerId === p.id);
              return (
                <button key={p.id} type="button" onClick={() => toggle(p)} className={`chip !py-1.5 !text-sm ${on ? 'border-gold-500 bg-gold-500/15 text-gold-300' : 'text-stone-400'}`}>
                  {p.emoji} {p.name}
                </button>
              );
            })}
          </div>
          {players.length === 0 && <p className="text-sm text-stone-500">Aggiungi prima i giocatori (⚙️ in alto).</p>}
        </div>

        {rows.length > 0 && (
          <div className="space-y-2">
            {rows.map((r, i) => {
              const p = byId(r.playerId);
              const net = num(r.payout) - bi - r.rebuys * rc;
              return (
                <div key={r.playerId} className="rounded-xl border border-white/10 bg-ink-800 p-3">
                  <div className="flex items-center gap-2">
                    <Avatar p={p} size={32} />
                    <span className="flex-1 truncate font-bold">{p?.name}</span>
                    <span className={`text-sm font-bold tabular-nums ${net > 0 ? 'text-emerald-400' : net < 0 ? 'text-blood-400' : 'text-stone-400'}`}>{eur(net, { sign: true })}</span>
                  </div>
                  <div className="mt-2 grid grid-cols-[auto_1fr_5.5rem] items-end gap-2">
                    <div>
                      <div className="label">Rebuy</div>
                      <Stepper value={r.rebuys} onChange={(v) => patch(i, { rebuys: v })} />
                    </div>
                    <div>
                      <div className="label">Incasso €</div>
                      <input inputMode="decimal" placeholder="0" className="input" value={r.payout} onChange={(e) => patch(i, { payout: e.target.value })} />
                    </div>
                    <div>
                      <div className="label">Posizione</div>
                      <select className="input" value={eff[i]} onChange={(e) => setPos(i, Number(e.target.value))}>
                        {rows.map((_, k) => (
                          <option key={k} value={k + 1}>{k + 1}°</option>
                        ))}
                      </select>
                    </div>
                  </div>
                </div>
              );
            })}

            <div className="rounded-xl border border-gold-500/30 bg-gold-500/5 p-3">
              <div className="flex items-center justify-between text-sm">
                <span>Piatto totale <b className="text-gold-300">{eur(pot)}</b></span>
                <span>Incassato <b>{eur(paid)}</b></span>
                <span className={Math.abs(diff) > 0.01 ? 'font-bold text-blood-400' : 'font-bold text-emerald-400'}>{Math.abs(diff) > 0.01 ? `Δ ${eur(diff, { sign: true })}` : '✓ Quadra'}</span>
              </div>
              <div className="mt-2 flex items-center gap-1.5 overflow-x-auto no-scrollbar">
                <Wand2 size={14} className="shrink-0 text-gold-400" />
                {PRESETS.map((pr) => (
                  <button key={pr.label} type="button" className="chip shrink-0 hover:border-gold-500" onClick={() => applyPreset(pr.shares)}>{pr.label}</button>
                ))}
              </div>
              <p className="mt-1 text-[11px] text-stone-500">Metti la posizione (o l'incasso) e i preset dividono il piatto per te.</p>
            </div>
          </div>
        )}

        <div>
          <label className="label">Premi ignoranti (facoltativo)</label>
          {awards.map((a, i) => (
            <div key={i} className="mb-2 flex gap-2">
              <select className="input" value={a.badge} onChange={(e) => setAwards((x) => x.map((y, k) => (k === i ? { ...y, badge: e.target.value } : y)))}>
                {MANUAL_BADGES.map((b) => <option key={b.id} value={b.id}>{b.emoji} {b.name}</option>)}
              </select>
              <select className="input" value={a.playerId} onChange={(e) => setAwards((x) => x.map((y, k) => (k === i ? { ...y, playerId: e.target.value } : y)))}>
                {players.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <button type="button" className="p-2 text-stone-500 hover:text-blood-400" onClick={() => setAwards((x) => x.filter((_, k) => k !== i))}><Trash2 size={18} /></button>
            </div>
          ))}
          <button type="button" className="btn-ghost btn-sm" onClick={addAward} disabled={!players.length}><Plus size={14} /> Assegna un premio</button>
        </div>

        {err && <p className="rounded-lg bg-blood-500/20 p-2 text-sm text-blood-400">{err}</p>}
        <div className="flex gap-2">
          {editing && (
            <button className="btn-ghost !text-blood-400" onClick={() => { if (confirm('Eliminare questa serata dallo storico?')) { deleteNight(night.id); onClose(); } }}>
              <Trash2 size={16} />
            </button>
          )}
          <button className="btn-gold flex-1 !py-3" onClick={save}>{editing ? 'Salva modifiche' : 'Salva serata e aggiorna classifica'}</button>
        </div>
      </div>
    </Modal>
  );
}
