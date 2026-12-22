import Modal from '../Modal.jsx';
import { PlayingCard } from './Cards.jsx';

const HANDS = [
  ['Scala reale', 'Asso, re, donna, jack e 10 dello stesso seme. Imbattibile.', ['As', 'Ks', 'Qs', 'Js', 'Ts']],
  ['Scala colore', 'Cinque carte in fila dello stesso seme.', ['9h', '8h', '7h', '6h', '5h']],
  ['Poker', 'Quattro carte uguali.', ['8s', '8h', '8d', '8c', 'Kd']],
  ['Full', 'Un tris più una coppia.', ['Kh', 'Kd', 'Kc', '7s', '7h']],
  ['Colore', 'Cinque carte dello stesso seme, non in fila.', ['Ad', 'Jd', '9d', '6d', '3d']],
  ['Scala', 'Cinque carte in fila di semi diversi. L’asso vale anche 1: A-2-3-4-5.', ['Ts', '9h', '8d', '7c', '6s']],
  ['Tris', 'Tre carte uguali.', ['Qs', 'Qh', 'Qd', '9c', '4s']],
  ['Doppia coppia', 'Due coppie diverse.', ['Ah', 'Ad', '7s', '7c', 'Jh']],
  ['Coppia', 'Due carte uguali.', ['Jc', 'Jd', 'As', '8h', '4c']],
  ['Carta alta', 'Niente di niente: conta la carta più alta.', ['Ah', 'Jd', '8s', '6c', '2h']],
];

const Sec = ({ title, children }) => (
  <section className="mt-5 first:mt-0">
    <h3 className="h-title !mb-2 !text-lg">{title}</h3>
    <div className="space-y-2 text-sm leading-relaxed text-stone-300">{children}</div>
  </section>
);

/** Le regole del Texas Hold'em, spiegate semplici */
export default function Rules({ onClose }) {
  return (
    <Modal title="♠️ Regole" onClose={onClose}>
      <Sec title="Lo scopo">
        <p>
          Fare la <b>mano migliore di 5 carte</b> usando le tue <b>2 carte coperte</b> e le <b>5 carte in tavola</b> (che sono di tutti), oppure convincere gli altri a lasciare.
          Si gioca a <b>Texas Hold’em No Limit</b>: puoi puntare quanto vuoi, fino a tutte le tue fiches (all-in).
        </p>
      </Sec>

      <Sec title="Come va una mano">
        <ol className="list-decimal space-y-1.5 pl-5">
          <li>Il <b>mazziere</b> (il dischetto <b className="rounded-full bg-white px-1.5 text-ink-950">D</b>) cambia a ogni mano, in senso orario. I due alla sua sinistra mettono i <b>bui</b>: piccolo e grande.</li>
          <li>Ognuno riceve <b>2 carte coperte</b>. Primo giro di puntate: parla chi è dopo il grande buio.</li>
          <li><b>Flop</b>: si girano 3 carte in tavola. Secondo giro, parla il primo a sinistra del mazziere.</li>
          <li><b>Turn</b>: la quarta carta. Terzo giro.</li>
          <li><b>River</b>: la quinta carta. Ultimo giro.</li>
          <li><b>Showdown</b>: chi è rimasto scopre le carte e vince la mano più alta. Se è pari, il piatto si divide.</li>
        </ol>
        <p>Se tutti lasciano tranne uno, quello vince il piatto senza mostrare niente (se vuole, può farle vedere col tasto «Mostra»).</p>
      </Sec>

      <Sec title="Le mosse">
        <ul className="space-y-1">
          <li><b className="text-stone-100">Check</b>: non punti e passi la parola, se nessuno ha puntato.</li>
          <li><b className="text-stone-100">Punta</b>: metti fiches per primo (almeno il grande buio).</li>
          <li><b className="text-stone-100">Chiama</b>: metti quanto l’ultima puntata.</li>
          <li><b className="text-stone-100">Rilancia</b>: alzi la puntata, almeno di quanto era l’ultimo rilancio.</li>
          <li><b className="text-stone-100">Lascia</b>: butti le carte e perdi quello che hai già messo.</li>
          <li><b className="text-stone-100">All-in</b>: dentro tutto. Se gli altri hanno più fiches di te, vinci al massimo quanto hai messo (il resto va in un piatto laterale).</li>
        </ul>
        <p className="text-xs text-stone-400">
          Per puntare tocca <b>Punta</b> o <b>Rilancia</b> e metti le fiches: bianca 100, rossa 500, blu 1.000, verde 5.000, nera 10.000 (se ne tocchi una più grande di quello che ti resta, metti tutto). Oppure i tasti veloci: <b>Raise</b> (il doppio del buio grande, o il rilancio minimo se qualcuno ha già rilanciato di più),
          <b> 3-bet</b> (tre volte il piatto) e <b>All-in</b>.
        </p>
      </Sec>

      <Sec title="Le combinazioni">
        <p className="text-xs text-stone-400">Dalla più forte alla più debole. Attenzione: nel Texas il <b>full batte il colore</b> (al contrario del poker all’italiana).</p>
        <ol className="space-y-2">
          {HANDS.map(([name, text, cards], i) => (
            <li key={name} className="rounded-2xl border border-white/[0.07] bg-white/[0.04] p-2.5">
              <div className="flex items-baseline gap-2">
                <span className="w-5 font-display text-lg text-stone-500">{i + 1}</span>
                <span className="font-bold text-stone-100">{name}</span>
              </div>
              <div className="mt-1.5 flex gap-1 pl-7">
                {cards.map((c) => (
                  <PlayingCard key={c} c={c} size="sm" />
                ))}
              </div>
              <p className="mt-1.5 pl-7 text-xs text-stone-400">{text}</p>
            </li>
          ))}
        </ol>
        <p className="text-xs text-stone-400">A parità di combinazione vince chi ha le carte più alte (es. coppia di re batte coppia di donne; con la stessa coppia conta la carta più alta che resta).</p>
      </Sec>

      <Sec title="Il torneo">
        <p>
          Ognuno paga l’<b>ingresso</b> deciso da chi apre il tavolo e riceve le stesse fiches (quante, lo sceglie chi apre il tavolo). I <b>bui salgono</b> a ogni livello, così prima o poi qualcuno deve rischiare.
          Chi resta senza fiches è fuori, a meno che il tavolo preveda il <b>rebuy</b>: nei primi livelli puoi rientrare pagando di nuovo l’ingresso (hai 30 secondi per decidere).
        </p>
        <p>Si va avanti finché uno solo ha tutte le fiches. Il <b>montepremi</b> (ingressi + rebuy) va ai primi, come scelto all’apertura: tutto al primo, 70/30 o 60/30/10.</p>
      </Sec>

      <Sec title="Il tempo">
        <p>
          Quando tocca a te hai qualche secondo (lo decide il tavolo). Se scade, il banco fa <b>check</b> per te se si può, altrimenti <b>lascia</b>, e ti mette in pausa: nelle mani dopo fa lo stesso finché non tocchi «Sono qui!».
          Puoi anche chiudere l’app: la partita va avanti senza di te.
        </p>
      </Sec>

      <Sec title="Soldi e saldo">
        <p>
          L’app tiene il conto in euro: nel tuo profilo e nella scheda Poker vedi ingressi, rebuy e premi, con il <b>saldo prima e dopo</b> ogni movimento.
          I soldi veri non passano dall’app: si sistemano tra voi, come alle serate.
        </p>
        <p>
          A fine partita c’è <b>Chi deve a chi</b>: chi ha vinto vede quanto ha guadagnato e chi gli deve mandare quanto, chi ha perso vede quanto deve mandare e a chi (con meno pagamenti possibile).
          Chi manda i soldi tocca «Li ho mandati», chi li riceve «Ricevuti»: i conti ancora aperti restano nella scheda Poker.
        </p>
      </Sec>

      <Sec title="Fammi vedere!">
        <p>
          Se una mano finisce senza showdown (tutti hanno lasciato), chi era in mano ha <b>40 secondi</b> per toccare «Chiedi di mostrare le carte».
          Chi ha vinto sceglie: le mostra (restano scoperte <b>2 secondi</b>, poi la mano nuova parte da sola) oppure no, e si riparte subito.
          Finché non le ha mostrate c’è «Passa alla mano successiva»: quando l’hanno toccato tutti, la mano nuova parte senza aspettare.
        </p>
      </Sec>

      <Sec title="Niente trucchi">
        <p>
          Il mazzo lo mescola il server con l’algoritmo da manuale (Fisher–Yates, con numeri casuali sicuri): ogni ordine delle 52 carte ha la stessa probabilità. Ognuno vede solo le sue carte. Le carte in tavola e quelle dello showdown escono solo quando è il momento: se qualcuno prova a scoprirle prima, la mano viene annullata
          (fiches restituite) e lo vedono tutti.
        </p>
      </Sec>
      <button className="btn-accent mt-6 w-full" onClick={onClose}>Ho capito, si gioca!</button>
    </Modal>
  );
}
