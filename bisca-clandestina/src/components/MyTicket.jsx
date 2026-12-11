import { Scissors, Undo2 } from 'lucide-react';
import Modal from './Modal.jsx';
import Ticket from './Ticket.jsx';
import { useStore } from '../lib/store.jsx';
import { ticketNo, nightNumber } from '../lib/tickets.js';
import { dateLong, timeShort } from '../lib/util.js';
import { play, buzz, unlockAudio } from '../lib/sounds.js';

/** Il tuo biglietto della prossima serata: all'ingresso lo strappi (col dito o col tasto). */
export default function MyTicket({ onClose }) {
  const { next, me, raw, playerById, tearTicket, untearTicket } = useStore();
  const holder = playerById(me);
  const host = playerById(next.hostId);
  const torn = next.rsvp?.[me]?.torn || null;

  const tear = () => {
    const early = new Date(next.date).getTime() - Date.now() > 12 * 3600 * 1000;
    if (early && !confirm(`La serata è ${dateLong(next.date)}: sei già all’ingresso? Il biglietto si strappa quando arrivi.`)) return;
    unlockAudio();
    play('rip');
    buzz([25, 30, 25, 30, 70]);
    tearTicket(me, me);
  };

  return (
    <Modal title="🎟️ Il tuo biglietto" onClose={onClose}>
      <Ticket night={next} host={host} holder={holder} no={ticketNo(next.id, me)} nightNo={nightNumber(raw, next.date)} torn={torn} onTear={tear} className="mx-auto max-w-[340px]" />
      {torn ? (
        <div className="mt-5 text-center">
          <p className="font-display text-2xl uppercase tracking-wide text-ok-300">Dentro alle {timeShort(torn)} 🎉</p>
          <p className="mt-1 text-sm text-stone-300">Tutti vedono che sei alla serata. Il biglietto strappato resta nel tuo profilo.</p>
          <button className="mx-auto mt-3 flex items-center gap-1.5 text-xs font-bold text-stone-500 underline-offset-4 hover:underline" onClick={() => untearTicket(me)}>
            <Undo2 size={13} /> Strappato per sbaglio? Rimettilo a posto
          </button>
        </div>
      ) : (
        <>
          <p className="mt-5 text-center text-sm leading-snug text-stone-300">
            All’ingresso <b className="text-white">tira giù la parte di sotto</b> del biglietto, oppure tocca il tasto: tutti vedranno che sei alla serata.
          </p>
          <button className="btn-accent mt-3 w-full !py-4 text-base" onClick={tear}>
            <Scissors size={18} /> Strappa: sono qui!
          </button>
        </>
      )}
    </Modal>
  );
}
