// "Chi deve a chi": trasferimenti minimi per pareggiare i conti.

/**
 * @param balances  { id: euro }  positivo = deve ricevere, negativo = deve pagare
 * @param step      arrotondamento in euro (1, 0.5, 0.01)
 * @returns { transfers: [{from,to,amount}], adjusted: {id: euro} }
 */
export function settle(balances, step = 1) {
  const stepC = Math.max(1, Math.round(step * 100));
  const ids = Object.keys(balances);
  const cents = {};
  ids.forEach((id) => (cents[id] = Math.round(Math.round((Number(balances[id]) || 0) * 100) / stepC) * stepC));

  // Il totale deve fare 0: il residuo (dovuto agli arrotondamenti o a un incasso errato) va sul saldo più grande.
  const residual = ids.reduce((a, id) => a + cents[id], 0);
  if (residual !== 0 && ids.length) {
    const target = ids.reduce((m, id) => (Math.abs(cents[id]) > Math.abs(cents[m]) ? id : m), ids[0]);
    cents[target] -= residual;
  }

  const debtors = ids.filter((id) => cents[id] < 0).map((id) => ({ id, amt: -cents[id] }));
  const creditors = ids.filter((id) => cents[id] > 0).map((id) => ({ id, amt: cents[id] }));
  const transfers = [];
  const pay = (d, c, amt) => {
    transfers.push({ from: d.id, to: c.id, amount: amt / 100 });
    d.amt -= amt;
    c.amt -= amt;
  };

  // 1) abbina importi identici: 1 bonifico chiude due persone
  for (const d of debtors) {
    const c = creditors.find((x) => x.amt > 0 && x.amt === d.amt);
    if (d.amt > 0 && c) pay(d, c, d.amt);
  }
  // 2) greedy: il più grande debitore paga il più grande creditore
  for (;;) {
    const ds = debtors.filter((d) => d.amt > 0).sort((a, b) => b.amt - a.amt);
    const cs = creditors.filter((c) => c.amt > 0).sort((a, b) => b.amt - a.amt);
    if (!ds.length || !cs.length) break;
    pay(ds[0], cs[0], Math.min(ds[0].amt, cs[0].amt));
  }

  const adjusted = {};
  ids.forEach((id) => (adjusted[id] = cents[id] / 100));
  return { transfers, adjusted };
}
