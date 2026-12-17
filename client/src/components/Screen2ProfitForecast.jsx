import React from 'react';
import { AlertTriangle, ArrowRight } from 'lucide-react';
import { fmtMoney } from '../api';
import Projection12MPanel from './Projection12MPanel';

export default function Screen2ProfitForecast({ simData, onGoToLeaks, onBackToIdea }) {
  const { twin, baseline, market_average, stressed } = simData;
  const curr = twin.currency;
  const isNew = twin.mode === 'new_idea';
  const assumed = twin.assumed_fields || [];
  const assumedCash = assumed.includes('starting_cash');

  const scenarios = [baseline, market_average, stressed];

  // Until the founder overrides a parameter their plan *is* the category
  // benchmark, so the two scenarios coincide and a "vs. market average" line
  // would just repeat the headline figure.
  const marketDiffers = Math.round(baseline.net_monthly_profit) !== Math.round(market_average.net_monthly_profit);

  return (
    <div>
      <div className="page-header">
        <div>
          <span className="pill pill-blue" style={{ marginBottom: 6 }}>
            Screen 02 // Profit Forecast · {isNew ? 'Pre-Launch Projection' : '30-Day Store Forecast'}
          </span>
          <h1 className="page-title">{twin.venture_name}</h1>
        </div>
        <div className="mono" style={{ fontSize: 13 }}>
          STARTING CASH: <strong>{fmtMoney(twin.starting_cash, curr)}</strong>
        </div>
      </div>

      {/* Top 3 KPI Summary Cards */}
      <div className="grid-3" style={{ marginBottom: 20 }}>
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="section-label" style={{ margin: 0 }}>
              {isNew ? 'Projected Monthly Profit / Loss' : 'Monthly Profit / Loss'}
            </span>
            <span className={`pill ${baseline.is_profitable ? 'pill-green' : 'pill-red'}`}>
              {baseline.is_profitable ? 'Profitable' : 'Cash Burn'}
            </span>
          </div>
          <div
            className={`tnum ${baseline.net_monthly_profit >= 0 ? 'text-green' : 'text-red'}`}
            style={{ fontSize: 28, fontWeight: 700, margin: '8px 0 4px 0' }}
          >
            {fmtMoney(baseline.net_monthly_profit, curr)} <span style={{ fontSize: 13, fontWeight: 500 }}>/ mo</span>
          </div>
          <div className="text-muted" style={{ fontSize: 12 }}>
            {marketDiffers ? (
              <>
                vs. market average: <strong>{fmtMoney(market_average.net_monthly_profit, curr)}/mo</strong>
              </>
            ) : (
              'Matches the market average for your category'
            )}
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="section-label" style={{ margin: 0 }}>
              {isNew ? 'Breakeven & Unit Margin' : 'Profit & Margin Per Order'}
            </span>
            <span className="pill pill-blue">{isNew ? 'Launch Target' : 'Per Order'}</span>
          </div>
          {isNew ? (
            <>
              <div className="tnum" style={{ fontSize: 26, fontWeight: 700, margin: '8px 0 4px 0' }}>
                {baseline.breakeven_orders > 0 ? `${baseline.breakeven_orders} orders/mo` : 'Negative Unit Margin'}
              </div>
              <div className="text-muted" style={{ fontSize: 12 }}>
                Unit Contribution: <strong>{fmtMoney(baseline.unit_contribution, curr)}</strong> · Startup Payback:{' '}
                <strong>
                  {baseline.startup_payback_months ? `${baseline.startup_payback_months} months` : 'Not profitable yet'}
                </strong>
              </div>
            </>
          ) : (
            <>
              <div
                className={`tnum ${baseline.profit_per_order >= 0 ? 'text-green' : 'text-red'}`}
                style={{ fontSize: 28, fontWeight: 700, margin: '8px 0 4px 0' }}
              >
                {fmtMoney(baseline.profit_per_order, curr)}
              </div>
              <div className="text-muted" style={{ fontSize: 12 }}>
                Net after fixed bills · Unit contribution before bills:{' '}
                <strong className={baseline.unit_contribution >= 0 ? 'text-green' : 'text-red'}>
                  {fmtMoney(baseline.unit_contribution, curr)}/order
                </strong>
              </div>
            </>
          )}
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="section-label" style={{ margin: 0 }}>
              {isNew ? 'Pre-Launch Cash Runway' : 'Cash Runway'}
            </span>
            <span className={`pill ${baseline.cash_runway_months < 6 ? 'pill-red' : 'pill-green'}`}>
              {baseline.cash_runway_months >= 999
                ? baseline.is_profitable
                  ? 'Self-Funded'
                  : 'Break-Even'
                : `${baseline.cash_runway_months} mos`}
            </span>
          </div>
          <div className="tnum" style={{ fontSize: 28, fontWeight: 700, margin: '8px 0 4px 0' }}>
            {baseline.cash_runway_months >= 999
              ? baseline.is_profitable
                ? 'Self-Sustaining'
                : 'Break-Even'
              : baseline.available_cash <= 0 && baseline.net_monthly_profit < 0
                ? '0 Days'
                : `${baseline.cash_runway_months} Months`}
          </div>
          {/* The runway used to be a bare number: cash the founder had never entered,
              minus launch costs they were never shown. Both are spelled out now, so the
              figure can be checked rather than taken on trust. */}
          {baseline.cash_runway_months < 999 ? (
            <dl className="runway-working">
              <div>
                <dt>Money you're starting with</dt>
                <dd className="tnum">{fmtMoney(baseline.starting_cash, curr)}</dd>
              </div>
              {baseline.startup_costs_total > 0 && (
                <div>
                  <dt>Less one-off setup before launch</dt>
                  <dd className="tnum">-{fmtMoney(baseline.startup_costs_total, curr)}</dd>
                </div>
              )}
              <div className="runway-working-total">
                <dt>Left to trade with</dt>
                <dd className="tnum">{fmtMoney(baseline.available_cash, curr)}</dd>
              </div>
              <div>
                <dt>Losing each month</dt>
                <dd className="tnum">{fmtMoney(Math.abs(baseline.net_monthly_profit), curr)}</dd>
              </div>
            </dl>
          ) : (
            <div className="text-muted" style={{ fontSize: 12 }}>
              You're not burning cash, so this doesn't run out.
            </div>
          )}
          {assumedCash && (
            <p className="runway-assumption">
              We assumed this opening balance because it wasn't entered. Answer the
              money question to forecast against your real figure.
            </p>
          )}
        </div>
      </div>

      {/* 3 Operational Flows */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="section-label">How Your Store Flows</div>
        <div className="grid-3">
          <div className="card-muted">
            <div className="section-label">1. Website Visitors</div>
            <div className="tnum" style={{ fontSize: 22, fontWeight: 700 }}>
              {baseline.visitors.toLocaleString()} clicks
            </div>
            <div className="text-muted" style={{ fontSize: 12 }}>
              Orders Placed: {baseline.orders_placed.toLocaleString()}
            </div>
          </div>

          <div className="card-muted">
            <div className="section-label">2. Boxes Packed (Limit: {baseline.packing_cap_monthly}/mo)</div>
            <div className={`tnum ${baseline.bottleneck_hit ? 'text-red' : ''}`} style={{ fontSize: 22, fontWeight: 700 }}>
              {baseline.orders_shipped.toLocaleString()} boxes/mo
            </div>
            <div className="text-muted" style={{ fontSize: 12 }}>
              {baseline.bottleneck_hit
                ? `${baseline.unfulfilled_orders} orders can't ship`
                : 'Within warehouse capacity'}
            </div>
          </div>

          <div className="card-muted">
            <div className="section-label">3. {isNew ? 'Projected Cash Left Over' : 'Cash Left Over'}</div>
            <div
              className={`tnum ${baseline.net_monthly_profit >= 0 ? 'text-green' : 'text-red'}`}
              style={{ fontSize: 22, fontWeight: 700 }}
            >
              {fmtMoney(baseline.net_monthly_profit, curr)} / mo
            </div>
            <div className="text-muted" style={{ fontSize: 12 }}>
              Sales Kept: {fmtMoney(baseline.actual_sales_kept, curr)}/mo
            </div>
          </div>
        </div>

        {baseline.bottleneck_hit && (
          <div
            style={{
              marginTop: 14,
              padding: '10px 14px',
              background: 'var(--crimson-soft)',
              border: '1px solid var(--crimson-soft)',
              borderRadius: 6,
              color: 'var(--crimson)',
              fontSize: 13,
              display: 'flex',
              alignItems: 'center',
              gap: 8,
            }}
          >
            <AlertTriangle size={16} />
            <span>
              <strong>Warehouse Packing Limit Reached:</strong> Your team can only pack {baseline.packing_cap_monthly}{' '}
              boxes/mo. Spending more on ads wastes <strong>{fmtMoney(baseline.wasted_ad_spend, curr)}/mo</strong> on
              orders you can&apos;t ship.
            </span>
          </div>
        )}
      </div>

      {/* 3-Scenario Comparison Table */}
      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: 20 }}>
        <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border)' }}>
          <div style={{ fontWeight: 700, fontSize: 15 }}>3-Scenario Comparison</div>
          <div className="text-muted" style={{ fontSize: 12 }}>
            Side-by-side look at your plan, real market averages, and what happens if costs rise 20%.
          </div>
        </div>
        <table className="data-table scenario-table">
          <thead>
            <tr>
              <th scope="col">Line Item / Business Metric</th>
              {scenarios.map((s) => (
                <th scope="col" key={s.scenario_name}>
                  <div>{s.scenario_name}</div>
                  <div style={{ fontWeight: 400, fontSize: 10 }}>{s.subtitle}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="tnum">
            <tr>
              <td data-label="Metric">Ad Clicks / Visitors</td>
              {scenarios.map((s) => <td data-label={s.scenario_name} key={s.scenario_name}>{s.visitors.toLocaleString()}</td>)}
            </tr>
            <tr>
              <td data-label="Metric">Orders Placed</td>
              {scenarios.map((s) => <td data-label={s.scenario_name} key={s.scenario_name}>{s.orders_placed.toLocaleString()}</td>)}
            </tr>
            <tr>
              <td data-label="Metric">Orders Shipped (Cap: {baseline.packing_cap_monthly})</td>
              {scenarios.map((s) => (
                <td data-label={s.scenario_name} key={s.scenario_name} className={s.bottleneck_hit ? 'text-red' : ''}>
                  {s.orders_shipped.toLocaleString()} {s.bottleneck_hit ? '(CAP HIT)' : ''}
                </td>
              ))}
            </tr>
            <tr>
              <td data-label="Metric">Total Sales</td>
              {scenarios.map((s) => <td data-label={s.scenario_name} key={s.scenario_name}>{fmtMoney(s.gross_sales, curr)}</td>)}
            </tr>
            <tr>
              <td data-label="Metric">Money Lost to Returns &amp; RTO</td>
              {scenarios.map((s) => <td data-label={s.scenario_name} key={s.scenario_name} className="text-red">-{fmtMoney(s.money_lost_to_returns, curr)}</td>)}
            </tr>
            <tr>
              <td data-label="Metric">Actual Sales Kept</td>
              {scenarios.map((s) => <td data-label={s.scenario_name} key={s.scenario_name}><strong>{fmtMoney(s.actual_sales_kept, curr)}</strong></td>)}
            </tr>
            <tr>
              <td data-label="Metric">Marketing Spend</td>
              {scenarios.map((s) => <td data-label={s.scenario_name} key={s.scenario_name}>{fmtMoney(s.ad_spend, curr)}</td>)}
            </tr>
            <tr>
              <td data-label="Metric">Product Costs + Shipping + Bills</td>
              {scenarios.map((s) => (
                <td data-label={s.scenario_name} key={s.scenario_name}>
                  {fmtMoney(s.total_monthly_expenses - s.ad_spend, curr)}
                </td>
              ))}
            </tr>
            <tr className="highlight-row">
              <td data-label="Metric">NET MONTHLY PROFIT</td>
              {scenarios.map((s) => (
                <td data-label={s.scenario_name} key={s.scenario_name} style={{ color: s.net_monthly_profit >= 0 ? 'var(--emerald-on-dark)' : 'var(--crimson-on-dark)' }}>
                  {fmtMoney(s.net_monthly_profit, curr)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

      <Projection12MPanel simData={simData} />

      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
        <button type="button" className="btn-secondary" onClick={onBackToIdea}>
          &lt; Edit Business Idea
        </button>
        <button type="button" className="btn-primary" onClick={onGoToLeaks}>
          See Where Cash Is Going <ArrowRight size={14} />
        </button>
      </div>
    </div>
  );
}
