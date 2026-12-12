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
  const { twin, baseline, breakeven_path: path } = simData;
  const curr = twin.currency;
  const cash = twin.starting_cash;
  const money = (v) => fmtMoney(v, curr);

  // Profitable stores get a short, honest version of this screen rather than a
  // crisis layout with the numbers flipped.
  if (!path || path.is_profitable) {
    return (
      <div>
        <section className="ro-hero">
          <div className="ro-aura" />
          <div className="ro-badge">
            <span className="ro-badge-ico">&#10022;</span>
            <span>{String(twin.category || 'STORE').toUpperCase()} &middot; {baseline.orders_shipped} ORDERS</span>
          </div>
          <h1 className="ro-h1">You are making money each month.</h1>
          <p className="ro-lede">
            Your store clears <b>{money(baseline.net_monthly_profit)}</b> a month, or{' '}
            <b>{money(baseline.profit_per_order)}</b> on every order.
          </p>
        </section>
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
  const perOrder = Math.abs(baseline.profit_per_order);
  const orders = baseline.orders_shipped || 1;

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

  const perOrderCosts = [
    { label: 'Product', v: baseline.product_costs / orders, c: 'var(--c6)' },
    { label: 'Ads', v: baseline.ad_spend / orders, c: 'var(--c5)' },
    { label: 'Returns', v: (baseline.money_lost_to_returns + baseline.return_handling_total + baseline.cod_rto_loss_total) / orders, c: 'var(--c4)' },
    { label: 'Shipping', v: baseline.forward_shipping_total / orders, c: 'var(--c3)' },
    { label: 'Bills', v: baseline.monthly_bills / orders, c: 'var(--c2)' },
    { label: 'Card fees', v: baseline.card_and_platform_fees / orders, c: 'var(--c1)' },
  ].filter((d) => d.v > 0);

  const price = baseline.gross_sales / orders;
  const totalCost = perOrderCosts.reduce((a, d) => a + d.v, 0);
  const BAR_X = 150, BAR_W = 520;
  const scale = BAR_W / Math.max(price, totalCost);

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
