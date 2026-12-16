import React from 'react';
import { ArrowRight } from 'lucide-react';
import { fmtMoney } from '../api';

/* Rounds a month count to something a person would actually say out loud. */
function runwayWords(months) {
  if (months >= 999) return 'not running out';
  if (months < 1) return `${Math.max(1, Math.round(months * 4.3))} weeks`;
  if (months < 4) return `${Math.round(months * 4.3)} weeks`;
  return `${Math.round(months)} months`;
}

export default function ResultsOverview({ simData, onSeeLeaks, onBackToIdea }) {
  const { twin, baseline, market_average, stressed, breakeven_path: path } = simData;
  const curr = twin.currency;
  const cash = twin.starting_cash;
  const money = (v) => fmtMoney(v, curr);

  const orders = baseline.orders_shipped || 1;
  const perOrder = Math.abs(baseline.profit_per_order);
  const price = baseline.gross_sales / orders;

  // One order, broken into what it costs. A profitable store needs this at least as
  // much as a failing one: it is the whole answer to "where is my money going", and
  // the profitable screen used to show nothing at all.
  const perOrderCosts = [
    { label: 'Product', v: baseline.product_costs / orders, c: 'var(--c6)' },
    { label: 'Marketing', v: baseline.ad_spend / orders, c: 'var(--c5)' },
    { label: 'Returns', v: (baseline.money_lost_to_returns + baseline.return_handling_total + baseline.cod_rto_loss_total) / orders, c: 'var(--c4)' },
    { label: 'Shipping', v: baseline.forward_shipping_total / orders, c: 'var(--c3)' },
    { label: 'Bills', v: baseline.monthly_bills / orders, c: 'var(--c2)' },
    { label: 'Card fees', v: baseline.card_and_platform_fees / orders, c: 'var(--c1)' },
  ].filter((d) => d.v > 0);
  const totalCost = perOrderCosts.reduce((a, d) => a + d.v, 0);
  const BAR_X = 150, BAR_W = 520;
  const scale = BAR_W / Math.max(price, totalCost);

  // A store that makes money gets the same depth as one that does not. It used to get
  // a headline, one sentence and two buttons - no breakdown, no cushion, no comparison
  // - which is the least useful moment to go quiet.
  if (!path || path.is_profitable) {
    const profit = baseline.net_monthly_profit;
    const margin = baseline.gross_sales > 0 ? profit / baseline.gross_sales : 0;
    // A thin margin rounded to "0% of what you charge" directly under "You keep 2,452 a
    // month", which reads as a contradiction and is the case that most needs reading
    // accurately: 0.4% of the price is the whole story on this store. Keep a decimal
    // until the figure is big enough not to need one.
    const marginPct = margin * 100 < 10 ? `${(margin * 100).toFixed(1)}%` : `${Math.round(margin * 100)}%`;
    const breakeven = baseline.breakeven_orders;
    // How far orders can fall before the month stops paying for itself. This is the
    // number a profitable founder actually wants: not "are you up", but "by how much".
    const cushionPct =
      breakeven != null && breakeven > 0 && orders > breakeven
        ? Math.round(((orders - breakeven) / orders) * 100)
        : null;
    const vsMarket = profit - (market_average?.net_monthly_profit ?? 0);
    const stressProfit = stressed?.net_monthly_profit;

    return (
      <div className="ro">
        {/* ---------- the answer ---------- */}
        <section className="ro-hero">
          <div className="ro-aura" />
          <div className="ro-badge">
            <span className="ro-badge-ico">&#10022;</span>
            <span>{String(twin.category || 'STORE').toUpperCase()} &middot; {orders} ORDERS A MONTH</span>
          </div>
          <h1 className="ro-h1">You keep {money(profit)} a month.</h1>
          <p className="ro-lede">
            Every order you ship leaves <b>{money(baseline.profit_per_order)}</b> behind after
            everything it costs you &mdash; <b>{marginPct} of what you charge</b>.
            So here, selling more earns more.
          </p>

          <div className="ro-tiles">
            <div className="ro-tile">
              <p className="ro-k">KEPT EACH MONTH</p>
              <p className="ro-v pos">{money(profit)}</p>
              <p className="ro-n">{money(baseline.profit_per_order)} an order</p>
            </div>
            <div className="ro-tile">
              <p className="ro-k">OF WHAT YOU CHARGE</p>
              <p className="ro-v pos">{marginPct}</p>
              <p className="ro-n">is still yours at the end</p>
            </div>
            <div className="ro-tile">
              <p className="ro-k">ORDERS A MONTH</p>
              <p className="ro-v">{orders}</p>
              <p className="ro-n">{money(price)} each</p>
            </div>
            <div className="ro-tile">
              <p className="ro-k">ROOM TO FALL</p>
              <p className="ro-v pos">{cushionPct != null ? `${cushionPct}%` : '\u2014'}</p>
              <p className="ro-n">
                {cushionPct != null ? `before you stop breaking even` : 'breakeven not reached'}
              </p>
            </div>
          </div>
        </section>

        {/* ---------- where each rupee of the price goes ---------- */}
        <div className="ro-card">
          <h2 className="ro-h2">Where the money goes on one order</h2>
          <p className="ro-hint">
            One order, at your own numbers. The price bar is longer than the costs bar, and
            the difference is what you keep.
          </p>
          <svg viewBox="0 0 800 150" role="img"
               aria-label={`One order sells for ${money(price)} and costs ${money(totalCost)}, leaving ${money(price - totalCost)}.`}>
            <text className="ro-bl" x={BAR_X - 14} y={38} textAnchor="end">You charge</text>
            <rect x={BAR_X} y={20} width={price * scale} height={30} rx="5" fill="var(--c3)" />
            <text className="ro-bv" x={BAR_X + price * scale + 12} y={40}>{money(price)}</text>

            <text className="ro-bl" x={BAR_X - 14} y={90} textAnchor="end">It costs you</text>
            {perOrderCosts.map((d, i) => {
              const x = BAR_X + perOrderCosts.slice(0, i).reduce((a, q) => a + q.v, 0) * scale;
              const w = d.v * scale;
              return (
                <g key={d.label}>
                  <rect x={x} y={72} width={Math.max(0, w - 2)} height={30} rx="3" fill={d.c} />
                  {w > 56 && (
                    <text className="ro-seg" x={x + w / 2 - 1} y={91} textAnchor="middle">{d.label}</text>
                  )}
                </g>
              );
            })}
            <text className="ro-bv" x={BAR_X + totalCost * scale + 12} y={92}>{money(totalCost)}</text>

            <line x1={BAR_X + totalCost * scale} y1={16} x2={BAR_X + totalCost * scale} y2={118}
                  stroke="var(--emerald)" strokeWidth="2" strokeDasharray="5 4" />
            <text className="ro-keep" x={BAR_X + ((price + totalCost) / 2) * scale} y={136}
                  textAnchor="middle">
              {money(price - totalCost)} kept on every order
            </text>
          </svg>
          <p className="ro-note">
            <b>Your biggest cost is {perOrderCosts.slice().sort((a, b) => b.v - a.v)[0].label.toLowerCase()}</b>,
            at {money(perOrderCosts.slice().sort((a, b) => b.v - a.v)[0].v)} an order. That is where
            a change is worth the most, in either direction.
          </p>
        </div>

        {/* ---------- how safe is it ---------- */}
        <div className="ro-card">
          <h2 className="ro-h2">How much has to go wrong before this stops working</h2>
          <p className="ro-hint">
            Being up this month is not the same as being safe. Here is what the margin
            survives.
          </p>
          <table className="ro-table">
            <tbody>
              <tr>
                <td>
                  Orders fall to break-even
                  <small>
                    {breakeven != null ? `${breakeven} orders a month, against ${orders} today` : 'not reached at these numbers'}
                  </small>
                </td>
                <td className={cushionPct != null && cushionPct >= 25 ? 'ok' : 'bad'}>
                  {cushionPct != null ? `${cushionPct}% of your orders can go` : '\u2014'}
                </td>
              </tr>
              {stressProfit != null && (
                <tr>
                  <td>
                    A bad month &mdash; {stressed.subtitle || 'costs up, conversion down'}
                    <small>the same store under pressure</small>
                  </td>
                  <td className={stressProfit > 0 ? 'ok' : 'bad'}>
                    {stressProfit > 0 ? `still keeps ${money(stressProfit)}` : `loses ${money(Math.abs(stressProfit))}`}
                  </td>
                </tr>
              )}
              {/* A founder running on category averages IS the category average, so this
                  row resolved to "you keep 0.00 less" - a comparison with no content
                  dressed as a shortfall. Say what it means instead. */}
              <tr>
                <td>
                  A typical {twin.category} seller, same size
                  <small>
                    {Math.abs(vsMarket) < 1
                      ? 'you are running on the category figures, so this is you'
                      : 'the category average, on the same traffic'}
                  </small>
                </td>
                <td className={Math.abs(vsMarket) < 1 ? '' : vsMarket > 0 ? 'ok' : 'bad'}>
                  {Math.abs(vsMarket) < 1
                    ? 'level with you'
                    : vsMarket > 0
                      ? `you keep ${money(vsMarket)} more`
                      : `you keep ${money(Math.abs(vsMarket))} less`}
                </td>
              </tr>
              {baseline.bottleneck_hit && (
                <tr className="ro-win">
                  <td>
                    <b>You cannot pack what you are selling</b>
                    <small>
                      {baseline.unfulfilled_orders} orders a month go unshipped at{' '}
                      {twin.daily_packing_limit?.nominal ?? '?'} a day
                    </small>
                  </td>
                  <td className="bad">growth is capped here, not by demand</td>
                </tr>
              )}
            </tbody>
          </table>
          {baseline.startup_payback_months != null && baseline.startup_payback_months > 0 && (
            <p className="ro-note">
              At this rate your setup costs are paid back in{' '}
              <b>{Math.round(baseline.startup_payback_months)} months</b>.
            </p>
          )}
        </div>

        <div className="ro-actions">
          <button type="button" className="btn-secondary" onClick={onBackToIdea}>Change my answers</button>
          <button type="button" className="btn-primary" onClick={onSeeLeaks}>
            See where cash is going <ArrowRight size={14} />
          </button>
        </div>
      </div>
    );
  }

  const gap = path.monthly_gap;

  // Three futures, each as months of cash left. Runway is cash over the monthly
  // loss, so a smaller loss is a longer line.
  const runway = (loss) => (loss > 0 ? cash / loss : Infinity);
  const futures = [
    { key: 'now', label: 'as you are', color: 'var(--s1)', months: runway(gap) },
    { key: 'best', label: 'best single fix', color: 'var(--s2)', months: runway(path.best_single_remaining_gap) },
    { key: 'combo', label: 'all three fixes', color: 'var(--s3)', months: runway(Math.abs(Math.min(0, path.combo_net))) },
  ];
  // Scale the horizon to the lines that actually run out, not to the one that
  // survives — otherwise a 35-month line squashes a 9-week one into the margin.
  // Anything outliving the horizon leaves the right edge instead of being bent
  // down to zero, which would contradict its own label.
  const finite = futures.filter((f) => Number.isFinite(f.months)).map((f) => f.months).sort((a, b) => a - b);
  const ref = finite.length ? finite[Math.floor(finite.length / 2)] : 6;
  const HORIZON = Math.min(24, Math.max(6, Math.ceil(ref * 1.8)));

  // Chart geometry. x maps months to px, y maps cash to px.
  const X0 = 64, X1 = 756, Y0 = 20, Y1 = 250;
  const xAt = (m) => X0 + (Math.min(m, HORIZON) / HORIZON) * (X1 - X0);
  const yAt = (c) => Y1 - (Math.max(0, c) / cash) * (Y1 - Y0);

  return (
    <div className="ro">
      {/* ---------- the answer, before any chart ---------- */}
      <section className="ro-hero">
        <div className="ro-aura" />
        <div className="ro-badge">
          <span className="ro-badge-ico">&#10022;</span>
          <span>{String(twin.category || 'STORE').toUpperCase()} &middot; {orders} ORDERS A MONTH</span>
        </div>
        <h1 className="ro-h1">Your money runs out in {runwayWords(baseline.cash_runway_months)}.</h1>
        <p className="ro-lede">
          You have <b>{money(cash)}</b> and lose <b>{money(gap)}</b> a month. That is{' '}
          <b>{money(perOrder)} gone on every order you ship</b> &mdash; so the more you sell, the
          faster it goes.
        </p>

        <div className="ro-tiles">
          <div className="ro-tile">
            <p className="ro-k">CASH TODAY</p>
            <p className="ro-v">{money(cash)}</p>
            <p className="ro-n">as you entered it</p>
          </div>
          <div className="ro-tile">
            <p className="ro-k">LOST EACH MONTH</p>
            <p className="ro-v neg">{money(-gap)}</p>
            <p className="ro-n">{money(perOrder)} an order</p>
          </div>
          <div className="ro-tile">
            <p className="ro-k">RUNS OUT IN</p>
            <p className="ro-v neg">{runwayWords(baseline.cash_runway_months)}</p>
            <p className="ro-n">at this rate</p>
          </div>
          <div className="ro-tile">
            <p className="ro-k">ORDERS A MONTH</p>
            <p className="ro-v">{orders}</p>
            <p className="ro-n">{money(price)} each</p>
          </div>
        </div>
      </section>

      {/* ---------- where the cash goes ---------- */}
      <div className="ro-card">
        <h2 className="ro-h2">What happens to your cash</h2>
        <p className="ro-hint">
          Three futures from today. Even fixing everything you can control only buys you
          time &mdash; none of these lines stays up.
        </p>
        <div className="ro-legend">
          {futures.map((f) => (
            <span key={f.key}><i style={{ background: f.color }} />{f.label}</span>
          ))}
        </div>
        <svg viewBox="0 0 800 280" role="img"
             aria-label={`Cash over time. As you are, it reaches zero in ${runwayWords(futures[0].months)}. With the best single fix, ${runwayWords(futures[1].months)}. With all three fixes, ${runwayWords(futures[2].months)}.`}>
          {[0, 0.25, 0.5, 0.75, 1].map((t) => (
            <line key={t} className="ro-gl" x1={X0} y1={yAt(cash * t)} x2={X1} y2={yAt(cash * t)} />
          ))}
          <g className="ro-tk" textAnchor="end">
            {[0, 0.5, 1].map((t) => (
              <text key={t} x={X0 - 10} y={yAt(cash * t) + 4}>{t === 0 ? '0' : money(cash * t)}</text>
            ))}
          </g>
          <line x1={X0} y1={Y1} x2={X1} y2={Y1} stroke="var(--border-strong)" strokeWidth="1.5" />
          <g className="ro-tk" textAnchor="middle">
            {Array.from({ length: HORIZON + 1 }, (_, i) => i)
              .filter((i) => i % Math.ceil(HORIZON / 6) === 0)
              .map((i) => (
                <text key={i} x={xAt(i)} y={Y1 + 20}>{i === 0 ? 'today' : `${i} mo`}</text>
              ))}
          </g>
          {futures.map((f) => {
            const offChart = f.months > HORIZON;
            // A line that outlives the chart leaves the right edge part-way up
            // rather than being bent down to zero.
            const endY = offChart ? yAt(cash * (1 - HORIZON / f.months)) : Y1;
            const endX = offChart ? X1 : xAt(f.months);
            return (
              <g key={f.key}>
                <path className="ro-serie" stroke={f.color}
                      d={`M${X0},${yAt(cash)} L${endX},${endY}`} />
                {!offChart && (
                  <circle cx={endX} cy={endY} r="4.5" fill={f.color}
                          stroke="var(--bg-card)" strokeWidth="2" />
                )}
              </g>
            );
          })}
          {futures.map((f, i) => {
            const offChart = f.months > HORIZON;
            const endY = offChart ? yAt(cash * (1 - HORIZON / f.months)) : Y1;
            const endX = offChart ? X1 : xAt(f.months);
            return (
              <text key={f.key} className="ro-dl" fill={f.color}
                    x={endX + 7}
                    y={offChart ? endY + 4 : endY - 9}
                    textAnchor="start">
                {Number.isFinite(f.months) ? runwayWords(f.months) : 'holds'}
              </text>
            );
          })}
        </svg>
      </div>

      {/* ---------- why ---------- */}
      <div className="ro-card">
        <h2 className="ro-h2">Why: every order costs more than it sells for</h2>
        <p className="ro-hint">
          One order, at your own numbers. The costs bar is taller than the price bar, and the
          difference is what you pay for the privilege of making the sale.
        </p>
        <svg viewBox="0 0 800 150" role="img"
             aria-label={`One order sells for ${money(price)} but costs ${money(totalCost)}, a loss of ${money(perOrder)}.`}>
          <text className="ro-bl" x={BAR_X - 14} y={38} textAnchor="end">You charge</text>
          <rect x={BAR_X} y={20} width={price * scale} height={30} rx="5" fill="var(--c3)" />
          <text className="ro-bv" x={BAR_X + price * scale + 12} y={40}>{money(price)}</text>

          <text className="ro-bl" x={BAR_X - 14} y={90} textAnchor="end">It costs you</text>
          {perOrderCosts.map((d, i) => {
            const x = BAR_X + perOrderCosts.slice(0, i).reduce((a, p) => a + p.v, 0) * scale;
            const w = d.v * scale;
            return (
              <g key={d.label}>
                <rect x={x} y={72} width={Math.max(0, w - 2)} height={30} rx="3" fill={d.c} />
                {w > 56 && (
                  <text className="ro-seg" x={x + w / 2 - 1} y={91} textAnchor="middle">{d.label}</text>
                )}
              </g>
            );
          })}
          <text className="ro-bv" x={BAR_X + totalCost * scale + 12} y={92}>{money(totalCost)}</text>

          <line x1={BAR_X + price * scale} y1={16} x2={BAR_X + price * scale} y2={118}
                stroke="var(--critical)" strokeWidth="2" strokeDasharray="5 4" />
          <text className="ro-loss" x={BAR_X + ((price + totalCost) / 2) * scale} y={136}
                textAnchor="middle">
            {money(perOrder)} lost on every order
          </text>
        </svg>
        <p className="ro-note">
          <b>So selling more makes it worse.</b> Winning 30% more customers would cost you a
          further <b>{money(Math.abs(path.growth_delta))}</b> a month, not earn it. Fix the order
          first, then grow.
        </p>
      </div>

      {/* ---------- what it takes ---------- */}
      <div className="ro-card">
        <h2 className="ro-h2">What it actually takes</h2>
        <p className="ro-hint">
          No single change is enough on its own. Here is the honest arithmetic.
        </p>
        <table className="ro-table">
          <tbody>
            <tr>
              <td>
                Best single fix &mdash; {path.best_single_label.toLowerCase()}
                <small>recovers {money(path.best_single_recovers)} a month</small>
              </td>
              <td className="bad">still {money(path.best_single_remaining_gap)} short</td>
            </tr>
            <tr>
              <td>
                All three cost fixes together
                <small>recovers {money(path.combo_recovers)} a month</small>
              </td>
              <td className="bad">still {money(Math.abs(path.combo_net))} short</td>
            </tr>
            {path.price_only_breakeven && (
              <tr>
                <td>
                  Raise the price and change nothing else
                  <small>you would have to charge {money(path.price_only_breakeven)}</small>
                </td>
                <td className="bad">{Math.round(path.price_only_pct)}% more &mdash; not realistic</td>
              </tr>
            )}
            {path.combo_price_breakeven && (
              <tr className="ro-win">
                <td>
                  <b>All three fixes, then raise the price</b>
                  <small>you would charge {money(path.combo_price_breakeven)}</small>
                </td>
                <td className="ok">{Math.round(path.combo_price_pct)}% more &mdash; breaks even</td>
              </tr>
            )}
          </tbody>
        </table>
        <p className="ro-note">
          Raising the price alone needs <b>{Math.round(path.price_only_pct)}%</b> because your
          product cost is a share of the price &mdash; put the price up and that cost rises with
          it. Cut the costs first and the same break-even needs only{' '}
          <b>{Math.round(path.combo_price_pct)}%</b>.
        </p>
      </div>

      <div className="ro-actions">
        <button type="button" className="btn-secondary" onClick={onBackToIdea}>Change my answers</button>
        <button type="button" className="btn-primary" onClick={onSeeLeaks}>
          See where cash is going <ArrowRight size={14} />
        </button>
      </div>
    </div>
  );
}
