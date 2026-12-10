import { useEffect, useMemo, useState } from 'react';
import { ArrowRight, Copy, Check } from 'lucide-react';
import { useStore } from '../lib/store.jsx';
import { entryNet } from '../lib/stats.js';
import { settle } from '../lib/settle.js';
import { Avatar, Empty } from './ui.jsx';
import { dateShort, eur, num, waUrl } from '../lib/util.js';

export default function Settle() {
  const { players, nights, stats } = useStore();
  const [src, setSrc] = useState('last'); // last | season | manual | <nightId>
  const [vals, setVals] = useState({});
  const [step, setStep] = useState(1);
  const [copied, setCopied] = useState(false);

  // saldi di partenza in base alla sorgente scelta
  const base = useMemo(() => {
    const b = {};
    if (src === 'season') stats.rows.forEach((r) => (b[r.player.id] = r.net));
    else if (src === 'manual') players.forEach((p) => (b[p.id] = 0));
    else {
      const n = src === 'last' ? nights[nights.length - 1] : nights.find((x) => x.id === src);
      n?.entries.forEach((e) => (b[e.playerId] = entryNet(n, e)));
    }
    return b;
  }, [src, nights, players, stats]);

  useEffect(() => {
    setVals(Object.fromEntries(Object.entries(base).map(([k, v]) => [k, String(v)])));
  }, [base]);

  const byId = (id) => players.find((p) => p.id === id);
  const balances = Object.fromEntries(Object.entries(vals).map(([k, v]) => [k, num(v)]).filter(([k]) => byId(k)));
  const shown = src === 'manual' ? players.map((p) => p.id) : Object.keys(base).filter(byId);
  const { transfers, adjusted } = useMemo(() => settle(balances, step), [vals, step]);
  const sum = Math.round(Object.values(balances).reduce((a, b) => a + b, 0) * 100) / 100;

  if (!players.length) return <Empty emoji="🧮" title="Nessun giocatore">Aggiungi i giocatori da ⚙️ Impostazioni.</Empty>;

  const text = `💸 Chi deve a chi\n` + (transfers.length ? transfers.map((t) => `• ${byId(t.from)?.name} → ${byId(t.to)?.name}: ${eur(t.amount)}`).join('\n') : 'Tutti pari, che noia.') + '\n\n(Bisca Clandestina ♠)';
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="h-title">🧮 Chi deve a chi</h2>
        <p className="text-xs text-stone-400">Il minimo di bonifici/Satispay per pareggiare i conti.</p>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div>
          <label className="label">Conti di</label>
          <select className="input" value={src} onChange={(e) => setSrc(e.target.value)}>
            {nights.length > 0 && <option value="last">Ultima serata</option>}
            {nights.length > 0 && <option value="season">Intera stagione</option>}
            <option value="manual">Inserimento manuale</option>
            {[...nights].reverse().map((n) => <option key={n.id} value={n.id}>Serata {dateShort(n.date)}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Arrotonda a</label>
          <select className="input" value={step} onChange={(e) => setStep(Number(e.target.value))}>
            <option value={1}>1 € (consigliato)</option>
            <option value={0.5}>0,50 €</option>
            <option value={0.01}>Al centesimo</option>
          </select>
        </div>
      </div>

      <section className="card space-y-2">
        <div className="flex justify-between text-[11px] font-bold uppercase tracking-widest text-gold-400/80"><span>Giocatore</span><span>Saldo € (+ ha vinto / − ha perso)</span></div>
        {shown.map((id) => (
          <div key={id} className="flex items-center gap-2">
            <Avatar p={byId(id)} size={30} />
            <span className="flex-1 truncate font-semibold">{byId(id)?.name}</span>
            <input
              inputMode="decimal"
              className={`input !w-28 text-right ${num(vals[id]) > 0 ? '!text-emerald-400' : num(vals[id]) < 0 ? '!text-blood-400' : ''}`}
              value={vals[id] ?? ''}
              placeholder="0"
              onChange={(e) => setVals((v) => ({ ...v, [id]: e.target.value }))}
            />
          </div>
        ))}
        {Math.abs(sum) > 0.009 && (
          <p className="rounded-lg bg-gold-500/10 p-2 text-xs text-gold-300">I saldi non fanno zero ({eur(sum, { sign: true })}): la differenza viene assorbita dal saldo più grosso.</p>
        )}
      </section>

      <section className="card-felt">
        <h3 className="h-title mb-3">Bonifici da fare ({transfers.length})</h3>
        {transfers.length === 0 ? (
          <p className="text-sm text-stone-300">Nessun pagamento. Tutti pari (o nessuno ha inserito niente).</p>
        ) : (
          <ul className="space-y-2">
            {transfers.map((t, i) => (
              <li key={i} className="flex items-center gap-2 rounded-xl bg-black/35 p-2.5">
                <Avatar p={byId(t.from)} size={30} />
                <span className="font-semibold">{byId(t.from)?.name}</span>
                <ArrowRight size={16} className="text-gold-400" />
                <Avatar p={byId(t.to)} size={30} />
                <span className="flex-1 truncate font-semibold">{byId(t.to)?.name}</span>
                <span className="font-display text-lg font-black text-gold-300">{eur(t.amount)}</span>
              </li>
            ))}
          </ul>
        )}
        {transfers.length > 0 && (
          <div className="mt-3 grid grid-cols-2 gap-2">
            <button className="btn-ghost" onClick={copy}>{copied ? <Check size={16} /> : <Copy size={16} />} {copied ? 'Copiato' : 'Copia'}</button>
            <a className="btn-green" href={waUrl(text)} target="_blank" rel="noreferrer">WhatsApp</a>
          </div>
        )}
        {step !== 0.01 && Object.keys(adjusted).some((k) => Math.abs(adjusted[k] - (balances[k] || 0)) > 0.009) && (
          <p className="mt-2 text-[11px] text-stone-400">Importi arrotondati: scostamenti massimo di {eur(step / 2)} a testa per evitare i resti.</p>
        )}
      </section>
    </div>
  );
}
