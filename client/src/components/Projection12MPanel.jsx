import React, { useState } from 'react';
import { fmtMoney } from '../api';
import FieldHelp from './FieldHelp';

export default function Projection12MPanel({ simData }) {
  const projections = simData?.projections_12m;
  const curr = simData?.twin?.currency || 'INR';
  const [selectedKey, setSelectedKey] = useState('baseline');
  const [viewMode, setViewMode] = useState('pnl'); // 'pnl' | 'cash'
  // A launch plan ramps; a trading store starts where it already is. The
  // difference is the single most confusing thing on this table, because month 1
  // comes out below the figure the founder typed in and nothing said why.
  const isLaunch = simData?.twin?.mode === 'new_idea';

  if (!projections || !projections.baseline) return null;

  const active = projections[selectedKey] || projections.baseline;
  const months = active.months || [];
  const money = (v) => fmtMoney(v, curr);

  const scenarioOptions = [
    { key: 'baseline', label: projections.baseline?.scenario_name || 'Your Plan' },
    { key: 'market_average', label: projections.market_average?.scenario_name || 'Market Average' },
    { key: 'stressed', label: projections.stressed?.scenario_name || 'Stress Test' },
  ].filter((o) => projections[o.key]);

  // SVG chart bounds for M1..M12 Ending Cash
  const cashValues = months.map((m) => m.ending_cash);
  const maxCash = Math.max(0, ...cashValues, 1);
  const minCash = Math.min(0, ...cashValues);
  const span = Math.max(maxCash - minCash, 1);
  const W = 760;
  const H = 190;
  const PAD_L = 74;
  const PAD_R = 18;
  const PAD_T = 18;
  const PAD_B = 28;
  const plotW = W - PAD_L - PAD_R;
  const plotH = H - PAD_T - PAD_B;
  const yOf = (val) => PAD_T + ((maxCash - val) / span) * plotH;
  const zeroY = yOf(0);
  const colW = plotW / Math.max(1, months.length);

  return (
    <section className="ro-card" aria-label="12-Month P&L and Cash Flow Projection">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap', marginBottom: 14 }}>
        <div>
          <h2 className="ro-h2" style={{ marginBottom: 4 }}>12-Month P&amp;L &amp; Cash Flow Schedule</h2>
          <p className="ro-hint" style={{ margin: 0 }}>
            {isLaunch
              ? 'Twelve months from launch. A new store is not assumed to hit its full rate in month one - see Orders Shipped below.'
              : 'Twelve months from today, carrying your current run-rate forward.'}
          </p>
        </div>

        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {scenarioOptions.map((opt) => (
            <button
              key={opt.key}
              type="button"
              className={selectedKey === opt.key ? 'btn-primary' : 'btn-secondary'}
              style={{ padding: '5px 11px', fontSize: 12 }}
              onClick={() => setSelectedKey(opt.key)}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* 12-Month Summary Tiles */}
      <div className="grid-4" style={{ marginBottom: 16 }}>
        <div className="card-muted">
          <div className="section-label" style={{ marginBottom: 4 }}>12-Mo Net Revenue (Ex-GST)</div>
          <div className="tnum" style={{ fontSize: 19, fontWeight: 700 }}>{money(active.total_12m_net_revenue)}</div>
          <div className="text-muted" style={{ fontSize: 11.5 }}>
            12-Mo Net Profit:{' '}
            <strong className={active.total_12m_net_profit >= 0 ? 'text-green' : 'text-red'}>
              {money(active.total_12m_net_profit)}
            </strong>
          </div>
        </div>

        <div className="card-muted">
          <div className="section-label" style={{ marginBottom: 4 }}>Peak Funding Shortfall</div>
          <div className={`tnum ${active.peak_funding_need > 0 ? 'text-red' : 'text-green'}`} style={{ fontSize: 19, fontWeight: 700 }}>
            {active.peak_funding_need > 0 ? money(active.peak_funding_need) : 'Covered'}
          </div>
          <div className="text-muted" style={{ fontSize: 11.5 }}>
            Lowest cash: {money(active.lowest_cash_balance)} (M{active.lowest_cash_month})
          </div>
        </div>

        <div className="card-muted">
          <div className="section-label" style={{ marginBottom: 4 }}>Ending Cash (Month 12)</div>
          <div className={`tnum ${active.ending_cash_month_12 >= 0 ? 'text-green' : 'text-red'}`} style={{ fontSize: 19, fontWeight: 700 }}>
            {money(active.ending_cash_month_12)}
          </div>
          <div className="text-muted" style={{ fontSize: 11.5 }}>
            {active.cash_runway_months >= 999
              ? 'Self-sustaining across 12 months'
              : `Cash runs out at ~${active.cash_runway_months} mos`}
          </div>
        </div>

        <div className="card-muted">
          <div className="section-label" style={{ marginBottom: 4 }}>Break-Even &amp; Working Cap</div>
          <div className="tnum" style={{ fontSize: 19, fontWeight: 700 }}>
            {active.breakeven_month ? `Month ${active.breakeven_month}` : 'Not in 12 mos'}
          </div>
          <div className="text-muted" style={{ fontSize: 11.5 }}>
            M12 working capital tied up: {money(active.ending_working_capital)}
          </div>
        </div>
      </div>

      {/* 12-Month Ending Cash Trajectory SVG */}
      <div style={{ marginBottom: 16 }}>
        <div className="section-label" style={{ marginBottom: 6 }}>Monthly Ending Cash Balance (M1–M12)</div>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label={`12-month ending cash balance chart for ${active.scenario_name}. Month 12 ending cash is ${money(active.ending_cash_month_12)}.`}
          style={{ width: '100%', height: 'auto', display: 'block' }}
        >
          <line x1={PAD_L} y1={zeroY} x2={W - PAD_R} y2={zeroY} stroke="var(--border-strong)" strokeWidth="1.5" />
          <text x={PAD_L - 8} y={zeroY + 4} textAnchor="end" fontSize="11" fill="var(--text-muted)">
            {money(0)}
          </text>
          <text x={PAD_L - 8} y={PAD_T + 8} textAnchor="end" fontSize="11" fill="var(--text-muted)">
            {money(maxCash)}
          </text>
          {minCash < 0 && (
            <text x={PAD_L - 8} y={H - PAD_B} textAnchor="end" fontSize="11" fill="var(--crimson)">
              {money(minCash)}
            </text>
          )}
          {months.map((r, i) => {
            const x = PAD_L + i * colW + colW * 0.18;
            const bw = colW * 0.64;
            const yVal = yOf(r.ending_cash);
            const barY = Math.min(zeroY, yVal);
            const barH = Math.max(2, Math.abs(zeroY - yVal));
            const pos = r.ending_cash >= 0;
            return (
              <g key={r.month}>
                <title>
                  {r.label}: Ending cash {money(r.ending_cash)} | Profit {money(r.ebitda_net_profit)}
                </title>
                <rect
                  x={x}
                  y={barY}
                  width={bw}
                  height={barH}
                  rx="3"
                  fill={pos ? 'var(--emerald)' : 'var(--crimson)'}
                  opacity="0.85"
                />
                <text
                  x={x + bw / 2}
                  y={H - 8}
                  textAnchor="middle"
                  fontSize="11"
                  fill="var(--text-muted)"
                >
                  {r.label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* View Switch: Accrual P&L vs Cash Flow & Working Capital */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, gap: 10, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', gap: 6 }}>
          <button
            type="button"
            className={viewMode === 'pnl' ? 'btn-primary' : 'btn-secondary'}
            style={{ padding: '5px 12px', fontSize: 12 }}
            onClick={() => setViewMode('pnl')}
          >
            Monthly P&amp;L
          </button>
          <button
            type="button"
            className={viewMode === 'cash' ? 'btn-primary' : 'btn-secondary'}
            style={{ padding: '5px 12px', fontSize: 12 }}
            onClick={() => setViewMode('cash')}
          >
            Cash Flow &amp; Working Capital
          </button>
        </div>
        <span className="text-muted" style={{ fontSize: 11.5 }}>
          {active.mode === 'new_idea'
            ? 'Launch plan: builds up to your full rate over four months, repeat buyers appear from month 2, setup costs land in month 1'
            : 'Trading store: starts at your current rate, with the repeat customers you already have'}
        </span>
      </div>

      <div style={{ overflowX: 'auto', border: '1px solid var(--border)', borderRadius: 6 }}>
        <table className="data-table" style={{ minWidth: 780 }}>
          <thead>
            <tr>
              <th scope="col">{viewMode === 'pnl' ? 'P&L Line Item' : 'Cash & Working Capital'}</th>
              {months.map((r) => (
                <th scope="col" key={r.month}>{r.label}</th>
              ))}
            </tr>
          </thead>
          <tbody className="tnum">
            {viewMode === 'pnl' ? (
              <>
                <tr>
                  <td>
                    Orders Shipped
                    <FieldHelp
                      label="Orders Shipped"
                      text={
                        isLaunch
                          ? 'A shop that opens on the first of the month does not sell at its full rate on the first day. We build up to the figure you gave us - 35% of it in month 1, then 60%, 85%, and the full rate from month 4, growing after that. So month 1 is meant to be below your number.'
                          : 'Orders that actually left the door, after your packing limit is applied. It can be lower than orders placed.'
                      }
                    />
                  </td>
                  {months.map((r) => <td key={r.month}>{r.orders_shipped.toLocaleString()}</td>)}
                </tr>
                <tr>
                  <td>Gross MRP Sales</td>
                  {months.map((r) => <td key={r.month}>{money(r.gross_mrp_sales)}</td>)}
                </tr>
                <tr>
                  <td>Discounts &amp; Returns</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.discounts_total + r.returns_and_rto_revenue_loss)}</td>)}
                </tr>
                <tr>
                  <td>GST Collected</td>
                  {months.map((r) => <td key={r.month}>{money(r.gst_output_collected)}</td>)}
                </tr>
                <tr>
                  <td><strong>Net Revenue (Ex-GST)</strong></td>
                  {months.map((r) => <td key={r.month}><strong>{money(r.net_revenue_ex_gst)}</strong></td>)}
                </tr>
                <tr>
                  <td>Landed COGS (Net of Restock)</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.landed_cogs_sold)}</td>)}
                </tr>
                <tr>
                  <td>Gross Profit</td>
                  {months.map((r) => <td key={r.month}>{money(r.gross_profit)}</td>)}
                </tr>
                <tr>
                  <td>Ads, Logistics, Fees &amp; Bills</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.total_operating_expenses)}</td>)}
                </tr>
                <tr className="highlight-row">
                  <td>Net Operating Profit</td>
                  {months.map((r) => (
                    <td key={r.month} style={{ color: r.ebitda_net_profit >= 0 ? 'var(--emerald-on-dark)' : 'var(--crimson-on-dark)' }}>
                      {money(r.ebitda_net_profit)}
                    </td>
                  ))}
                </tr>
              </>
            ) : (
              <>
                <tr>
                  <td>Opening Cash</td>
                  {months.map((r) => <td key={r.month}>{money(r.opening_cash)}</td>)}
                </tr>
                <tr>
                  <td>Cash Collections (AR Lag)</td>
                  {months.map((r) => <td key={r.month} className="text-green">+{money(r.cash_collections_inflow)}</td>)}
                </tr>
                <tr>
                  <td>Inventory Purchases Paid</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.inventory_cash_outflow)}</td>)}
                </tr>
                <tr>
                  <td>Launch Setup Capex</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.capex_setup_outflow)}</td>)}
                </tr>
                <tr>
                  <td>Operating Cash Outflows</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.operating_cash_outflow)}</td>)}
                </tr>
                <tr>
                  <td>GST Remitted</td>
                  {months.map((r) => <td key={r.month} className="text-red">-{money(r.gst_cash_outflow)}</td>)}
                </tr>
                <tr>
                  <td>Net Cash Flow</td>
                  {months.map((r) => (
                    <td key={r.month} className={r.net_cash_flow >= 0 ? 'text-green' : 'text-red'}>
                      {money(r.net_cash_flow)}
                    </td>
                  ))}
                </tr>
                <tr className="highlight-row">
                  <td>Ending Cash Balance</td>
                  {months.map((r) => (
                    <td key={r.month} style={{ color: r.ending_cash >= 0 ? 'var(--emerald-on-dark)' : 'var(--crimson-on-dark)' }}>
                      {money(r.ending_cash)}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td>Working Capital Tied Up</td>
                  {months.map((r) => <td key={r.month}>{money(r.working_capital_balance)}</td>)}
                </tr>
              </>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
