import { useEffect, useState } from 'react';
import { Send, Download, RefreshCw } from 'lucide-react';
import Modal from './Modal.jsx';
import { useStore } from '../lib/store.jsx';
import { renderTicketImage, shareTicket, downloadBlob, ticketFileName } from '../lib/ticketImage.js';
import { inviteText, nightNumber } from '../lib/tickets.js';
import { dateShort, timeShort } from '../lib/util.js';

/** Manda i biglietti: immagine su WhatsApp (con il link) e invito nell'app per tutti. */
export default function TicketSheet({ onClose, fresh = false }) {
  const { next, players, me, playerById, invite, raw, sendTicket } = useStore();
  const host = playerById(next.hostId);
  const nightNo = nightNumber(raw, next.date);
  const [img, setImg] = useState(null); // { blob, url }
  const [status, setStatus] = useState(''); // '' | 'shared' | 'fallback' | 'error'
  const sender = next.ticketBy ? playerById(next.ticketBy) : null;
  // l'immagine si rifà se cambiano i dettagli della serata
  const key = [next.id, next.title, next.date, next.address, next.hostId, next.buyIn, next.rebuyAllowed, next.rebuyCost, host?.name, host?.photo, host?.emoji, nightNo].join('|');

  useEffect(() => {
    let alive = true;
    let url = '';
    renderTicketImage({ night: next, host, nightNo })
      .then((blob) => {
        if (!alive) return;
        url = URL.createObjectURL(blob);
        setImg({ blob, url });
      })
      .catch(() => alive && setStatus('noimg'));
    return () => {
      alive = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  const send = () => {
    if (!img) return;
    const going = players.filter((p) => next.rsvp?.[p.id]?.v === 'in').length;
    const link = invite || `${location.origin}${location.pathname}`;
    // la condivisione parte subito, dentro il tocco: niente attese prima (iPhone)
    const shared = shareTicket(img.blob, inviteText({ next, host, going, link }), ticketFileName(next));
    sendTicket(me);
    shared.then((r) => setStatus(r === 'cancelled' ? '' : r)).catch(() => setStatus('error'));
  };

  return (
    <Modal title="🎟️ Biglietto d’ingresso" onClose={onClose}>
      {fresh && (
        <p className="mb-4 rounded-2xl border border-ok-500/30 bg-ok-500/10 p-3 text-sm font-bold text-ok-300">✅ Serata creata! Ora manda i biglietti al gruppo.</p>
      )}

      <div className="relative mx-auto aspect-[4/5] w-full max-w-[290px] overflow-hidden rounded-3xl border border-white/10 bg-ink-800 shadow-2xl shadow-black/60">
        {img ? (
          <img src={img.url} alt="Anteprima del biglietto" className="h-full w-full object-cover" />
        ) : status === 'noimg' ? (
          <div className="flex h-full items-center justify-center p-6 text-center text-sm text-stone-400">Su questo telefono non riesco a disegnare il biglietto: l’invito nell’app funziona lo stesso.</div>
        ) : (
          <div className="flex h-full items-center justify-center gap-2 text-sm text-stone-400">
            <RefreshCw size={16} className="animate-spin" /> Preparo il biglietto…
          </div>
        )}
      </div>

      <p className="mt-4 text-sm leading-snug text-stone-300">
        Si apre <b className="text-white">WhatsApp</b> con questa immagine e il link: scegli il gruppo e invia. Nell’app, a tutti compare l’<b className="text-white">invito</b> con il
        loro biglietto personale, da strappare all’ingresso.
      </p>
      {next.ticketAt && (
        <p className="mt-2 text-xs text-stone-400">
          Biglietti mandati {sender ? `da ${sender.name} ` : ''}il {dateShort(next.ticketAt)} alle {timeShort(next.ticketAt)}. Puoi rimandarli quando vuoi.
        </p>
      )}
      {!img && status === 'noimg' && (
        <button className="btn-accent mt-4 w-full" onClick={() => sendTicket(me)} disabled={!!next.ticketAt}>
          {next.ticketAt ? 'Invito già mandato nell’app' : 'Manda solo l’invito nell’app'}
        </button>
      )}

      <button className="btn-ok mt-4 w-full !py-4 text-base" disabled={!img} onClick={send}>
        <Send size={18} /> {next.ticketAt ? 'Rimanda su WhatsApp' : 'Manda su WhatsApp'}
      </button>
      <button className="btn-ghost mt-2.5 w-full" disabled={!img} onClick={() => downloadBlob(img.blob, ticketFileName(next))}>
        <Download size={16} /> Salva l’immagine
      </button>

      {status === 'shared' && <p className="mt-3 text-center text-sm font-bold text-ok-300">✅ Biglietti mandati! Nell’app l’invito arriva a tutti.</p>}
      {status === 'fallback' && (
        <p className="mt-3 rounded-2xl border border-white/10 bg-white/[0.05] p-3 text-sm text-stone-300">
          Ho scaricato l’immagine e aperto WhatsApp con il messaggio: allega l’immagine prima di inviare. Nell’app l’invito arriva comunque a tutti.
        </p>
      )}
      {status === 'error' && (
        <p className="mt-3 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm text-stone-200">
          Non sono riuscito ad aprire la condivisione. Salva l’immagine e mandala a mano su WhatsApp: l’invito nell’app è già partito.
        </p>
      )}
    </Modal>
  );
}
