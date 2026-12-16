import React from 'react';
import { ArrowRight, Lightbulb } from 'lucide-react';
import { fmtMoney } from '../api';

export default function Screen3CashLeaks({ simData, onGoToFix, onGoToForecast }) {
  const { twin, baseline } = simData;
  const curr = twin.currency;
  const isNew = twin.mode === 'new_idea';

  const totalLeaks =
    baseline.money_lost_to_returns +
    baseline.return_handling_total +
    baseline.cod_rto_loss_total +
    baseline.wasted_ad_spend;

  const dailyLoss = baseline.net_monthly_profit < 0 ? baseline.net_monthly_profit / 30 : 0;

  return (
    <div>
      <div className="page-header">
        <div>
          <span className="pill pill-red" style={{ marginBottom: 6 }}>
            {isNew ? 'Pre-Launch Cost Drain Audit' : 'Where Your Cash Is Going'}
          </span>
          <h1 className="page-title">
            {isNew ? 'Where Launch Capital Could Leak' : 'Where Your Cash Is Going'}
          </h1>
        </div>
        {dailyLoss < 0 && (
          <div style={{ textAlign: 'right' }}>
            <div className="section-label" style={{ marginBottom: 2 }}>
              {isNew ? 'Projected Daily Burn' : 'Daily Cash Loss'}
            </div>
            <div className="text-red tnum" style={{ fontSize: 18 }}>
              {fmtMoney(dailyLoss, curr)} / day
            </div>
          </div>
        )}
      </div>

      {/* Top-Line Sales Card */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="grid-2-asym" style={{ alignItems: 'center' }}>
          <div>
            <div className="section-label">Top-Line Sales</div>
            <div className="tnum" style={{ fontSize: 32, fontWeight: 700, color: 'var(--brand-accent)' }}>
              {fmtMoney(baseline.gross_sales, curr)}{' '}
              <span style={{ fontSize: 18, fontWeight: 500, color: '#111827' }}>Monthly Sales</span>
            </div>
            <div
              style={{
                marginTop: 10,
                padding: '10px 12px',
                background: '#f8fafc',
                border: '1px solid #dfe4ec',
                borderRadius: 6,
                fontSize: 13,
              }}
            >
              <strong>The Core Issue:</strong>{' '}
              {baseline.net_monthly_profit < 0
                ? `"Top-line sales look healthy, yet the model loses ${fmtMoney(Math.abs(baseline.net_monthly_profit), curr)} every month beneath the surface."`
                : `"You keep ${fmtMoney(baseline.net_monthly_profit, curr)}/mo, but ${fmtMoney(totalLeaks, curr)}/mo is leaking to returns and bottlenecks."`}
            </div>
          </div>

          <div className="grid-3">
            <div className="card-muted">
              <div className="section-label">Store Visitors</div>
              <div className="tnum" style={{ fontSize: 18, fontWeight: 700 }}>{baseline.visitors.toLocaleString()}</div>
            </div>
            <div className="card-muted">
              <div className="section-label">Buy Rate</div>
              <div className="tnum text-green" style={{ fontSize: 18 }}>
                {(twin.site_conversion_rate.nominal * 100).toFixed(2)}%
              </div>
            </div>
            <div className="card-muted">
              <div className="section-label">Orders Shipped</div>
              <div className="tnum" style={{ fontSize: 18, fontWeight: 700 }}>{baseline.orders_shipped}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Beneath the Surface: 3 Cash Leaks */}
      <div style={{ textAlign: 'center', margin: '18px 0 12px 0' }}>
        <span className="pill pill-dark">--- Beneath the Surface: Hidden Cash Leaks ---</span>
      </div>

      <div className="grid-3" style={{ marginBottom: 20 }}>
        <div className="card" style={{ borderTop: '3px solid #dc2626' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span className="section-label">Cash Leak 01</span>
            <span className="pill pill-red">{(twin.return_rate.nominal * 100).toFixed(1)}% Return Rate</span>
          </div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>Returns &amp; RTO Losses</div>
          <div className="text-red tnum" style={{ fontSize: 24, margin: '6px 0' }}>
            -{fmtMoney(baseline.money_lost_to_returns + baseline.return_handling_total + baseline.cod_rto_loss_total, curr)}/mo
          </div>
          <div className="text-muted" style={{ fontSize: 12.5 }}>
            Refunds, reverse shipping, and COD RTO penalties eat directly into gross margin.
          </div>
        </div>

        <div className="card" style={{ borderTop: '3px solid #dc2626' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span className="section-label">Cash Leak 02</span>
            <span className="pill pill-red">Ad Efficiency</span>
          </div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>Real Marketing Costs</div>
          <div className="text-red tnum" style={{ fontSize: 24, margin: '6px 0' }}>
            -{fmtMoney(baseline.ad_spend, curr)}/mo
          </div>
          <div className="text-muted" style={{ fontSize: 12.5 }}>
            Acquiring a customer costs {fmtMoney(twin.customer_acquisition_cost.nominal, curr)} before product &amp; shipping costs.
          </div>
        </div>

        <div className="card" style={{ borderTop: '3px solid var(--brand-accent)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span className="section-label">Cash Leak 03</span>
            <span className="pill pill-blue">Max Capacity</span>
          </div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>Packing Limit</div>
          <div className="tnum" style={{ fontSize: 24, fontWeight: 700, margin: '6px 0' }}>
            {baseline.packing_cap_monthly} Orders/mo
          </div>
          <div className="text-muted" style={{ fontSize: 12.5 }}>
            {baseline.bottleneck_hit
              ? `Wasting ${fmtMoney(baseline.wasted_ad_spend, curr)}/mo on ads for ${baseline.unfulfilled_orders} unshippable orders.`
              : `Packing ${baseline.orders_shipped} of ${baseline.packing_cap_monthly} monthly box capacity.`}
          </div>
        </div>
      </div>

      {/* Monthly Money Breakdown */}
      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: 20 }}>
        <div style={{ padding: '14px 18px', borderBottom: '1px solid #dfe4ec', fontWeight: 700 }}>
          Monthly Money Breakdown
        </div>
        <table className="data-table">
          <thead>
            <tr>
              <th>Item</th>
              <th>Monthly Total</th>
              <th>What This Means</th>
            </tr>
          </thead>
          <tbody className="tnum">
            <tr>
              <td><strong>Total Sales</strong></td>
              <td><strong>{fmtMoney(baseline.gross_sales, curr)}</strong></td>
              <td className="text-muted">Total money coming in from {baseline.orders_shipped} shipped orders</td>
            </tr>
            <tr>
              <td>Product &amp; Shipping Costs</td>
              <td className="text-red">-{fmtMoney(baseline.product_costs + baseline.forward_shipping_total, curr)}</td>
              <td className="text-muted">Manufacturing, packaging, and outbound courier</td>
            </tr>
            <tr>
              <td>Marketing Spend</td>
              <td className="text-red">-{fmtMoney(baseline.ad_spend, curr)}</td>
              <td className="text-muted">Paid acquisition across {baseline.visitors.toLocaleString()} visitors</td>
            </tr>
            <tr>
              <td>Returns, Restocking &amp; COD RTO</td>
              <td className="text-red">
                -{fmtMoney(baseline.money_lost_to_returns + baseline.return_handling_total + baseline.cod_rto_loss_total, curr)}
              </td>
              <td className="text-muted">Lost sales + reverse courier fees</td>
            </tr>
            <tr>
              <td>Card, Platform &amp; Monthly Bills</td>
              <td className="text-red">-{fmtMoney(baseline.card_and_platform_fees + baseline.monthly_bills, curr)}</td>
              <td className="text-muted">Gateway/marketplace fees + fixed overhead</td>
            </tr>
            <tr className="highlight-row">
              <td>{isNew ? 'Projected Cash Left Over' : 'Actual Cash Left Over'}</td>
              <td style={{ color: baseline.net_monthly_profit >= 0 ? '#34d399' : '#fca5a5' }}>
                {fmtMoney(baseline.net_monthly_profit, curr)}/mo
              </td>
              <td>Net monthly bank balance change</td>
            </tr>
          </tbody>
        </table>
      </div>

      {/* Bottom Action Banner */}
      <div
        style={{
          background: 'var(--brand-accent)',
          color: '#fff',
          borderRadius: 8,
          padding: '18px 22px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 16,
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12, maxWidth: 740 }}>
          <Lightbulb size={22} style={{ marginTop: 2, flexShrink: 0 }} />
          <div>
            <div style={{ fontWeight: 700, fontSize: 15 }}>
              Bottom Line: {simData.headline_takeaway}
            </div>
            <div style={{ fontSize: 13, opacity: 0.9, marginTop: 4 }}>
              Fix your highest-leverage unit economic leak before scaling marketing spend.
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button type="button" className="btn-secondary" onClick={onGoToForecast}>
            Check the Math
          </button>
          <button
            type="button"
            className="btn-secondary"
            style={{ fontWeight: 700, color: 'var(--brand-accent)' }}
            onClick={onGoToFix}
          >
            See What to Fix First <ArrowRight size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}
