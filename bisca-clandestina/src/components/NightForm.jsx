import { useState } from 'react';
import Modal from './Modal.jsx';
import { useStore } from '../lib/store.jsx';
import { defaultNextDate, toLocalInput, num } from '../lib/util.js';

export default function NightForm({ onClose, onCreated }) {
  const { players, next, saveNextNight, me } = useStore();
  const [f, setF] = useState(() => ({
    title: next?.title ?? '',
    date: next ? toLocalInput(next.date) : defaultNextDate(),
    hostId: next?.hostId ?? me ?? '',
    address: next?.address ?? '',
    buyIn: String(next?.buyIn ?? 20),
    rebuyAllowed: next?.rebuyAllowed ?? true,
    rebuyCost: String(next?.rebuyCost ?? next?.buyIn ?? 20),
    maxSeats: String(next?.maxSeats ?? 8),
  }));
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));

  const submit = (e) => {
    e.preventDefault();
    const isNew = !next;
    saveNextNight({
      title: f.title.trim(),
      date: new Date(f.date).toISOString(),
      hostId: f.hostId || null,
      address: f.address.trim(),
      buyIn: num(f.buyIn),
      rebuyAllowed: f.rebuyAllowed,
      rebuyCost: f.rebuyAllowed ? num(f.rebuyCost) : 0,
      maxSeats: Math.max(2, Math.round(num(f.maxSeats)) || 8),
    });
    onClose();
    if (isNew) onCreated?.(); // serata nuova: subito il foglio per mandare i biglietti
  };

  return (
    <Modal title={next ? 'Modifica serata' : 'Nuova serata'} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="label">Titolo (facoltativo)</label>
          <input className="input" placeholder="es. Torneo di Natale" maxLength={40} value={f.title} onChange={(e) => set('title', e.target.value)} />
        </div>
        <div>
          <label className="label">Data e ora</label>
          <input type="datetime-local" required className="input" value={f.date} onChange={(e) => set('date', e.target.value)} />
        </div>
        <div>
          <label className="label">A casa di chi</label>
          <select className="input" value={f.hostId} onChange={(e) => set('hostId', e.target.value)}>
            <option value="">— scegli —</option>
            {players.map((p) => (
              <option key={p.id} value={p.id}>{p.emoji} {p.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">Indirizzo (per Google Maps)</label>
          <input className="input" placeholder="Via Roma 1, Milano" value={f.address} onChange={(e) => set('address', e.target.value)} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="label">Buy-in (€)</label>
            <input inputMode="decimal" className="input" value={f.buyIn} onChange={(e) => set('buyIn', e.target.value)} />
          </div>
          <div>
            <label className="label">Posti max</label>
            <input inputMode="numeric" className="input" value={f.maxSeats} onChange={(e) => set('maxSeats', e.target.value)} />
          </div>
        </div>
        <label className="flex items-center gap-3 rounded-xl border border-white/10 bg-ink-800 p-3">
          <input type="checkbox" className="h-5 w-5 accent-accent-500" checked={f.rebuyAllowed} onChange={(e) => set('rebuyAllowed', e.target.checked)} />
          <span className="flex-1 text-sm font-semibold">Rebuy consentiti</span>
          {f.rebuyAllowed && (
            <input inputMode="decimal" className="input !w-24 text-center" value={f.rebuyCost} onChange={(e) => set('rebuyCost', e.target.value)} aria-label="Costo rebuy" />
          )}
        </label>
        <button className="btn-accent w-full">{next ? 'Salva modifiche' : 'Crea serata'}</button>
      </form>
    </Modal>
  );
}
