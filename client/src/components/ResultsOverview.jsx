import React from 'react';
import { ArrowRight } from 'lucide-react';
import { fmtMoney } from '../api';
import Projection12MPanel from './Projection12MPanel';

/* Rounds a month count to something a person would actually say out loud. */
export function runwayWords(months, { cash = 1, isProfitable = false, netProfit = -1 } = {}) {
  if (months >= 999) {
    if (!isProfitable && Math.abs(netProfit) < 0.01) return 'breaking even';
    return 'not running out';
  }
  if (cash <= 0 && netProfit < 0) return '0 days';
  if (months < 4) {
    const w = Math.max(1, Math.round(months * 4.3));
    return `${w} week${w === 1 ? '' : 's'}`;
  }
  const m = Math.round(months);
  return `${m} month${m === 1 ? '' : 's'}`;
}

/* How much longer a fix buys you. This needs its own wording rather than
   runwayWords, which floors anything under a week up to "1 week" because a runway
   of two days is still a runway. A *difference* of two days is not: between two
   futures that land within a day of each other it would promise an extra week that
   is not there, which is exactly the pair a reader most needs the truth about.
   Below half a week there is nothing worth claiming, so the label is dropped. */
export function gainWords(months) {
  if (!Number.isFinite(months) || months < 0.115) return null;
  if (months < 4) {
    const w = Math.round(months * 4.3);
    return `${w} week${w === 1 ? '' : 's'}`;
  }
  const m = Math.round(months);
  return `${m} month${m === 1 ? '' : 's'}`;
}

export default function ResultsOverview({ simData, onSeeLeaks, onBackToIdea }) {
  const { twin, baseline, market_average, stressed, breakeven_path: path } = simData;
  const curr = twin.currency;
  // The headline, the tiles and the runway chart have to divide the same cash.
  // starting_cash is what the founder typed in; available_cash is what is left once
  // the money a launch spends before it sells anything is gone, and that is what
  // cash_runway_months is computed from. Dividing the typed figure here put a
  // nineteen-month first bar directly under a ten-month headline.
  const cash = baseline.available_cash;
  const spentUpFront = baseline.starting_cash - baseline.available_cash;
  const assumedCash = (twin.assumed_fields || []).includes('starting_cash');
  const money = (v) => fmtMoney(v, curr);

  const orders = baseline.orders_shipped || 1;
  const perOrder = Math.abs(baseline.profit_per_order);
  const price = baseline.gross_sales / orders;
  const recoveredStock = baseline.returned_stock_recovered || 0;
  const grossProductCost = baseline.product_costs + recoveredStock;
  const netReturnsRto = Math.max(
    0,
    baseline.money_lost_to_returns + baseline.return_handling_total + baseline.cod_rto_loss_total - recoveredStock,
  );
  const discountsPerOrder = (baseline.discounts_total || 0) / orders;
  const gstPerOrder = (baseline.gst_collected || 0) / orders;
  const proj12mBase = simData.projections_12m?.baseline;

  // One order, broken into what it costs. A profitable store needs this at least as
  // much as a failing one: it is the whole answer to "where is my money going", and
  // the profitable screen used to show nothing at all.
  const perOrderCosts = [
    { label: 'Product', v: grossProductCost / orders, c: 'var(--c6)' },
    { label: 'Marketing', v: baseline.ad_spend / orders, c: 'var(--c5)' },
    { label: 'Returns', v: netReturnsRto / orders, c: 'var(--c4)' },
    { label: 'Shipping', v: baseline.forward_shipping_total / orders, c: 'var(--c3)' },
    { label: 'Bills', v: baseline.monthly_bills / orders, c: 'var(--c2)' },
    { label: 'Card fees', v: baseline.card_and_platform_fees / orders, c: 'var(--c1)' },
    ...(discountsPerOrder > 0 ? [{ label: 'Discounts', v: discountsPerOrder, c: 'var(--amber)' }] : []),
    ...(gstPerOrder > 0 ? [{ label: 'GST', v: gstPerOrder, c: 'var(--brand-accent)' }] : []),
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
                    {/* "against 324 today" told a founder who has not opened yet what
                        they are selling today, which is nothing. The figure is the
                        rate the plan is built on, reached in month 4. */}
                    {breakeven != null
                      ? `${breakeven} orders a month, against ${orders} ${twin.mode === 'new_idea' ? 'at your full rate' : 'today'}`
                      : 'not reached at these numbers'}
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

        <Projection12MPanel simData={simData} />
      </div>
    );
  }

  const gap = path.monthly_gap;

  // Three futures, each as months of cash left. Runway is cash over the monthly
  // loss, so a smaller loss is a longer wait.
  //
  // This was three lines on a cash-over-time chart, and the form fought the data.
  // Every line starts at the same cash on the same day, so they necessarily leave
  // the left edge on top of each other - the closer two futures are, the more of
  // their length is spent overlapping, which is exactly when telling them apart
  // matters most. Their end labels collided for the same reason. And the lines were
  // perfectly straight, because the burn rate is constant: all the information was
  // in three end points, drawn as three hundred pixels of slope.
  //
  // So: three bars on one weeks axis. A row each, so nothing can overlap or merge,
  // the name sits beside its own bar rather than in a legend, and the thing a
  // founder actually wants - how much longer each fix buys - is the difference in
  // length, read directly.
  const runway = (loss) => (loss > 0 ? cash / loss : Infinity);
  const futures = [
    { key: 'now', label: 'as you are', note: 'nothing changes', months: runway(gap) },
    { key: 'best', label: 'best single fix', note: path.best_single_label, months: runway(path.best_single_remaining_gap) },
    { key: 'combo', label: 'all three fixes', note: 'everything at once', months: runway(Math.abs(Math.min(0, path.combo_net))) },
  ];
  // A sequential ramp, lightest to darkest in one hue: these are not three unrelated
  // things but one scale, from no change to every change. Monotonic in lightness,
  // which is the check that governs a sequential ramp; the categorical colour-distance
  // floor does not apply, and does not need to, because every bar is named on its own
  // row and labelled with its own figure. Colour here orders, it does not identify.
  const RAMP = ['var(--run1)', 'var(--run2)', 'var(--run3)'];

  const base = futures[0].months;
  const finite = futures.filter((f) => Number.isFinite(f.months)).map((f) => f.months);
  const longest = finite.length ? Math.max(...finite) : 6;
  // The axis is sized to the longest bar that ends, with a margin so its label has
  // somewhere to sit. One that never runs out gets the full width and an open end.
  const SPAN = Math.max(longest * 1.15, 1);

  const ROW_H = 54, BAR_H = 24, LANE_X = 188, LANE_W = 548, TOP = 16;
  const wAt = (m) => Math.max(3, (Math.min(m, SPAN) / SPAN) * LANE_W);
  const CHART_H = TOP + futures.length * ROW_H + 34;

  // Months are what the engine holds; weeks are what a founder counts in when the
  // answer is this short, so the axis follows the same rule the labels do.
  const inWeeks = SPAN < 4;
  const tickCount = 4;
  const ticks = Array.from({ length: tickCount + 1 }, (_, i) => (SPAN / tickCount) * i);
  const tickText = (m) =>
    m === 0 ? 'today' : inWeeks ? `${Math.round(m * 4.3)} wk` : `${Math.round(m)} mo`;

  const runOutDate = (months) => {
    if (!Number.isFinite(months)) return null;
    const d = new Date();
    d.setDate(d.getDate() + Math.round(months * 30.4));
    return d.toLocaleDateString(curr === 'INR' ? 'en-IN' : 'en-US', { day: 'numeric', month: 'short' });
  };

  return (
    <div className="ro">
      {/* ---------- the answer, before any chart ---------- */}
      <section className="ro-hero">
        <div className="ro-aura" />
        <div className="ro-badge">
          <span className="ro-badge-ico">&#10022;</span>
          <span>{String(twin.category || 'STORE').toUpperCase()} &middot; {orders} ORDERS A MONTH</span>
        </div>
        <h1 className="ro-h1">
          {cash <= 0 && gap > 0
            ? 'You have no trading cash left after setup.'
            : `Your money runs out in ${runwayWords(baseline.cash_runway_months, {
                cash,
                isProfitable: baseline.is_profitable,
                netProfit: baseline.net_monthly_profit,
              })}.`}
        </h1>
        <p className="ro-lede">
          You have <b>{money(cash)}</b> and lose <b>{money(gap)}</b> a month. That is{' '}
          <b>{money(perOrder)} gone on every order you ship</b> &mdash; so the more you sell, the
          faster it goes.
          {assumedCash && (
            <> (Starting cash of {money(baseline.starting_cash)} was assumed &mdash; update it on Our Understanding.)</>
          )}
        </p>

        <div className="ro-tiles">
          <div className="ro-tile">
            <p className="ro-k">CASH TODAY</p>
            <p className="ro-v">{money(cash)}</p>
            <p className="ro-n">
              {spentUpFront > 0 ? `after ${money(spentUpFront)} of setup` : 'as you entered it'}
            </p>
          </div>
          <div className="ro-tile">
            <p className="ro-k">LOST EACH MONTH</p>
            <p className="ro-v neg">{money(-gap)}</p>
            <p className="ro-n">{money(perOrder)} an order</p>
          </div>
          <div className="ro-tile">
            <p className="ro-k">RUNS OUT IN</p>
            <p className="ro-v neg">
              {runwayWords(baseline.cash_runway_months, {
                cash,
                isProfitable: baseline.is_profitable,
                netProfit: baseline.net_monthly_profit,
              })}
            </p>
            <p className="ro-n">{assumedCash ? 'against assumed starting cash' : 'at this rate'}</p>
          </div>
          <div className="ro-tile">
            <p className="ro-k">ORDERS A MONTH</p>
            <p className="ro-v">{orders}</p>
            <p className="ro-n">
              {proj12mBase && proj12mBase.peak_funding_need > 0
                ? `12M peak shortfall ${money(proj12mBase.peak_funding_need)}`
                : `${money(price)} each`}
            </p>
          </div>
        </div>
      </section>

      {/* ---------- where the cash goes ---------- */}
      <div className="ro-card">
        <h2 className="ro-h2">How long the money lasts</h2>
        <p className="ro-hint">
          The same cash, under three futures.{' '}
          {Number.isFinite(futures[2].months) && Number.isFinite(base) && gainWords(futures[2].months - base)
            ? `Even fixing everything you can control only buys you ${gainWords(futures[2].months - base)} — it does not turn the business around.`
            : Number.isFinite(futures[2].months)
              ? 'Even fixing everything you can control barely moves the date — it does not turn the business around.'
              : 'Fixing everything you can control is what it takes to stop the bleeding.'}
        </p>
        <svg
          viewBox={`0 0 800 ${CHART_H}`}
          role="img"
          aria-label={`How long your cash lasts. ${futures
            .map((f) => `${f.label}: ${Number.isFinite(f.months) ? runwayWords(f.months) : 'does not run out'}`)
            .join('. ')}.`}
        >
          {/* Grid first, so the bars sit on top of it rather than under it. */}
          {ticks.map((m, i) => (
            <line
              key={i}
              className="ro-gl"
              x1={LANE_X + (LANE_W / tickCount) * i}
              y1={TOP - 4}
              x2={LANE_X + (LANE_W / tickCount) * i}
              y2={TOP + futures.length * ROW_H - 12}
            />
          ))}

          {futures.map((f, i) => {
            const y = TOP + i * ROW_H;
            const endless = !Number.isFinite(f.months);
            const w = endless ? LANE_W : wAt(f.months);
            const gained = Number.isFinite(f.months) && Number.isFinite(base) ? gainWords(f.months - base) : null;
            const date = runOutDate(f.months);
            return (
              <g key={f.key} className="ro-runrow">
                <title>
                  {f.label}: {endless ? 'does not run out' : `${runwayWords(f.months, { cash, netProfit: -1 })} (${date ? `around ${date}` : 'today'})`}
                </title>

                <text className="ro-runname" x={LANE_X - 16} y={y + 15} textAnchor="end">
                  {f.label}
                </text>
                <text className="ro-runnote" x={LANE_X - 16} y={y + 31} textAnchor="end">
                  {f.note}
                </text>

                {/* The track shows how little of the axis each bar wins. */}
                <rect className="ro-runtrack" x={LANE_X} y={y} width={LANE_W} height={BAR_H} rx="5" />
                <rect x={LANE_X} y={y} width={w} height={BAR_H} rx="5" fill={RAMP[i]} />

                {endless ? (
                  // Inline, not a fill attribute: .ro-runval sets fill in CSS, and a
                  // class beats a presentation attribute, so the attribute was being
                  // ignored and this label printed dark on the darkest bar.
                  <text
                    className="ro-runval"
                    x={LANE_X + LANE_W - 10}
                    y={y + 17}
                    textAnchor="end"
                    style={{ fill: 'var(--bg-card)' }}
                  >
                    does not run out
                  </text>
                ) : (
                  <>
                    <text className="ro-runval" x={LANE_X + w + 11} y={y + 17}>
                      {runwayWords(f.months, { cash, netProfit: -1 })}
                    </text>
                    {i > 0 && gained && (
                      <text className="ro-rungain" x={LANE_X + w + 11} y={y + 31}>
                        +{gained}
                      </text>
                    )}
                  </>
                )}
              </g>
            );
          })}

          {/* Axis last so its ticks read over the track. */}
          <line
            x1={LANE_X}
            y1={TOP + futures.length * ROW_H - 12}
            x2={LANE_X + LANE_W}
            y2={TOP + futures.length * ROW_H - 12}
            stroke="var(--border-strong)"
            strokeWidth="1.5"
          />
          <g className="ro-tk" textAnchor="middle">
            {ticks.map((m, i) => (
              <text key={i} x={LANE_X + (LANE_W / tickCount) * i} y={TOP + futures.length * ROW_H + 8}>
                {tickText(m)}
              </text>
            ))}
          </g>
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
              <tr className={path.price_only_viable ? 'ro-win' : undefined}>
                <td>
                  {path.price_only_viable ? <b>Raise the price and change nothing else</b> : 'Raise the price and change nothing else'}
                  <small>you would have to charge {money(path.price_only_breakeven)}</small>
                </td>
                <td className={path.price_only_viable ? 'ok' : 'bad'}>
                  {Math.round(path.price_only_pct)}% more &mdash; {path.price_only_viable ? 'breaks even' : 'not realistic'}
                </td>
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
        {path.price_only_pct != null && path.combo_price_pct != null && (
          <p className="ro-note">
            Holding supplier unit cost fixed, raising the price alone takes{' '}
            <b>{Math.round(path.price_only_pct)}%</b> to break even. Cut the other costs first and
            the same break-even needs only <b>{Math.round(path.combo_price_pct)}%</b>.
          </p>
        )}
      </div>

      <div className="ro-actions">
        <button type="button" className="btn-secondary" onClick={onBackToIdea}>Change my answers</button>
        <button type="button" className="btn-primary" onClick={onSeeLeaks}>
          See where cash is going <ArrowRight size={14} />
        </button>
      </div>

      <Projection12MPanel simData={simData} />
    </div>
  );
}
