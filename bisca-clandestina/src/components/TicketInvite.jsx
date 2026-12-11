import { useEffect } from 'react';
import Ticket from './Ticket.jsx';
import { useStore } from '../lib/store.jsx';
import { ticketNo, nightNumber } from '../lib/tickets.js';
import { play, buzz, unlockAudio } from '../lib/sounds.js';

/** Pop-up per tutti quando arrivano i biglietti: il tuo biglietto e Ci sono / Pacco. */
export default function TicketInvite({ onClose }) {
  const { next, me, raw, players, playerById, setRsvp } = useStore();
  const holder = playerById(me);
  const host = playerById(next.hostId);
  const sender = next.ticketBy ? playerById(next.ticketBy) : null;
  const rsvp = next.rsvp || {};
  const myV = rsvp[me]?.v || null;
  const going = players.filter((p) => rsvp[p.id]?.v === 'in').length;
  const full = going >= next.maxSeats && myV !== 'in';

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  const answer = (v) => {
    unlockAudio();
    if (myV !== v) {
      setRsvp(me, v);
      if (v === 'in') {
        play('cash');
        buzz(80);
      } else {
        play('trombone');
        buzz([60, 40, 60]);
      }
    }
    onClose();
  };

  return (
    <div className="fixed inset-0 z-[55] flex flex-col overflow-y-auto bg-ink-950/90 px-5 backdrop-blur-xl" role="dialog" aria-modal="true" aria-label="Invito alla serata">
      <div className="safe-t" />
      <div className="m-auto w-full max-w-[340px] py-6">
        <div className="animate-pop text-center">
          <div className="font-display text-sm uppercase tracking-[0.3em] text-alt-300">Hai un invito</div>
          <h2 className="mt-1 font-display text-[2.6rem] uppercase leading-none tracking-wide">C’è un biglietto per te! 🎟️</h2>
          <p className="mt-2 text-sm text-stone-300">
            {sender ? <b className="text-white">{sender.name}</b> : 'Qualcuno'} ha mandato i biglietti per la prossima serata. Questo è il tuo.
          </p>
        </div>

        <Ticket
          night={next}
          host={host}
          holder={holder}
          no={ticketNo(next.id, me)}
          nightNo={nightNumber(raw, next.date)}
          torn={rsvp[me]?.torn || null}
          className="mt-5 animate-ticket-in"
        />

        <div className="mt-6 grid grid-cols-2 gap-2.5">
          <button className="btn-ok !py-4 text-base" onClick={() => answer('in')} disabled={full}>
            🔥 {myV === 'in' ? 'Ci sono già' : 'Ci sono'}
          </button>
          <button className="btn-hot !py-4 text-base" onClick={() => answer('out')}>
            📦 Pacco
          </button>
        </div>
        {full && <p className="mt-2 text-center text-xs text-hot-400">Posti finiti! Chiedi all’host di allargare il tavolo.</p>}
        <button className="mx-auto mt-3 block py-1 text-sm font-bold text-stone-400" onClick={onClose}>
          Decido dopo
        </button>
        <p className="mt-1 text-center text-xs text-stone-500">Il biglietto lo ritrovi nella scheda Serata: all’ingresso si strappa.</p>
      </div>
      <div className="safe-b" />
    </div>
  );
}
