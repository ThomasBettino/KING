import Modal from './Modal.jsx';
import { ACTIONS } from '../lib/changelog.js';

/** Pop-up "Novità": cosa è cambiato dall'ultima volta che hai aperto l'app. */
export default function WhatsNew({ releases, all = false, onClose, onAction }) {
  return (
    <Modal title="🎉 Novità" onClose={onClose}>
      <p className="-mt-1 mb-4 text-sm text-stone-400">
        {all ? 'Tutto quello che è arrivato nell’app, dal più recente.' : 'L’app è stata aggiornata. Ecco cosa c’è di nuovo:'}
      </p>
      <div className="space-y-5">
        {releases.map((r, k) => (
          <section key={r.v}>
            <div className="mb-2 flex items-center gap-2">
              <h3 className="font-display text-lg uppercase tracking-wide text-gradient">{r.title}</h3>
              {k === 0 && !all && <span className="chip !border-accent-400/50 !bg-accent-500/15 !px-2 !py-0.5 text-[10px] uppercase tracking-wider text-accent-300">Nuovo</span>}
            </div>
            <ul className="space-y-2">
              {r.items.map((it) => (
                <li key={it.title} className="flex gap-3 rounded-2xl border border-white/[0.08] bg-white/[0.04] p-3">
                  <span className="text-2xl leading-none" aria-hidden="true">{it.icon}</span>
                  <div className="min-w-0 flex-1">
                    <div className="font-bold">{it.title}</div>
                    <p className="mt-0.5 text-sm leading-snug text-stone-300">{it.text}</p>
                    {it.action && ACTIONS[it.action] && (
                      <button className="btn-ghost btn-sm mt-2" onClick={() => onAction(it.action)}>{ACTIONS[it.action]}</button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <button className="btn-accent mt-6 w-full !py-3.5" onClick={onClose}>Ho capito, andiamo!</button>
    </Modal>
  );
}
