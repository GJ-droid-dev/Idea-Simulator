import React from 'react';
import { ArrowRight, Lightbulb } from 'lucide-react';
import { fmtMoney } from '../api';

export default function Screen3CashLeaks({ simData, onGoToFix, onGoToForecast }) {
  const { twin, baseline } = simData;
  const curr = twin.currency;
  const isNew = twin.mode === 'new_idea';

  const recoveredStock = baseline.returned_stock_recovered || 0;
  const grossReturnsRto =
    baseline.money_lost_to_returns + baseline.return_handling_total + baseline.cod_rto_loss_total;
  const netReturnsRto = Math.max(0, grossReturnsRto - recoveredStock);
  const grossProductCost = baseline.product_costs + recoveredStock;
  const discountsAndGst =
    (baseline.discounts_total || 0) +
    (twin.price_includes_gst !== false ? (baseline.gst_collected || 0) : 0);
  const totalLeaks = netReturnsRto + baseline.wasted_ad_spend;

  const dailyLoss = baseline.net_monthly_profit < 0 ? baseline.net_monthly_profit / 30 : 0;

  const newOrders = baseline.new_customer_orders;
  const repeatOrders = baseline.repeat_orders;
  const orderCount = Math.round(baseline.orders_placed);

  // The cost buckets, exactly as the table below lists them, so a swatch on
  // each row ties it to its segment. Ranked largest first and shaded darkest first:
  // Net returns/RTO matches SimpleFindingsSummary while grossProductCost preserves
  // totalCosts === gross_sales - net_monthly_profit.
  const costParts = [
    { key: 'product', label: 'Product & shipping', v: grossProductCost + baseline.forward_shipping_total },
    { key: 'marketing', label: 'Marketing', v: baseline.ad_spend },
    {
      key: 'returns',
      label: 'Returns & RTO',
      v: netReturnsRto,
    },
    { key: 'fees', label: 'Fees & bills', v: baseline.card_and_platform_fees + baseline.monthly_bills },
    ...(discountsAndGst > 0
      ? [{ key: 'taxdisc', label: 'Discounts & GST', v: discountsAndGst }]
      : []),
  ];
  const ranked = [...costParts].sort((a, b) => b.v - a.v);
  const COST_RAMP = ['var(--c6)', 'var(--c5)', 'var(--c4)', 'var(--c3)', 'var(--c2)'];
  const shade = {};
  ranked.forEach((p, i) => {
    shade[p.key] = COST_RAMP[i];
  });

  // Money in and money out as two rows on one scale, rather than one bar split into
  // shares. When a business loses money the costs exceed the sales, so the parts do
  // not fit inside the whole and a part-to-whole bar would have to lie about it.
  // Two rows on a shared scale show the overshoot as what it is: the gap.
  const totalCosts = costParts.reduce((s, p) => s + p.v, 0);
  const sales = baseline.gross_sales;
  const scaleMax = Math.max(totalCosts, sales, 1);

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
              <span style={{ fontSize: 18, fontWeight: 500, color: 'var(--text-primary)' }}>Monthly Sales</span>
            </div>
            <div
              style={{
                marginTop: 10,
                padding: '10px 12px',
                background: 'var(--bg-muted)',
                border: '1px solid var(--border)',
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
        <div className="card" style={{ borderTop: '3px solid var(--crimson)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span className="section-label">Cash Leak 01</span>
            <span className="pill pill-red">{(twin.return_rate.nominal * 100).toFixed(1)}% Return Rate</span>
          </div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>Returns &amp; RTO Losses</div>
          <div className="text-red tnum" style={{ fontSize: 24, margin: '6px 0' }}>
            -{fmtMoney(netReturnsRto, curr)}/mo
          </div>
          <div className="text-muted" style={{ fontSize: 12.5 }}>
            {recoveredStock > 0
              ? `Gross loss ${fmtMoney(grossReturnsRto, curr)}, less ${fmtMoney(recoveredStock, curr)} stock recovered back to shelf.`
              : 'Refunds, reverse shipping, and COD RTO penalties eat directly into gross margin.'}
          </div>
        </div>

        <div className="card" style={{ borderTop: '3px solid var(--crimson)' }}>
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

          {/* Marketing buys a customer, not an order: a repeat order from someone you
              already won costs nothing to win again. The engine has always worked this
              way, but the page only ever showed the total, so a founder reading
              "a customer costs X" had no way to see how many of their orders actually
              carry that cost. */}
          <div className="leak-split">
            <div className="leak-split-bar" aria-hidden="true">
              <span style={{ flexGrow: Math.max(newOrders, 0.001) }} />
              <i style={{ flexGrow: Math.max(repeatOrders, 0.001) }} />
            </div>
            <div className="leak-split-note">
              {repeatOrders < 1 ? (
                <>
                  All <strong>{orderCount}</strong> orders are first orders. You pay to win
                  every one of them, because nobody comes back.
                </>
              ) : (
                <>
                  <strong>{Math.round(newOrders)}</strong> of {orderCount} orders are first
                  orders and carry this cost. The other{' '}
                  <strong>{Math.round(repeatOrders)}</strong> are repeats &mdash; already
                  paid for, free to win again.
                </>
              )}
            </div>
          </div>
        </div>

        <div className="card" style={{ borderTop: '3px solid var(--brand-accent)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span className="section-label">{twin.is_physical === false ? 'Delivery' : baseline.bottleneck_hit ? 'Cash Leak 03' : 'Fulfillment Capacity'}</span>
            <span className={`pill ${baseline.bottleneck_hit ? 'pill-red' : 'pill-blue'}`}>
              {twin.is_physical === false ? 'Digital / Service' : baseline.bottleneck_hit ? 'Bottleneck Hit' : 'Headroom'}
            </span>
          </div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>
            {twin.is_physical === false ? 'Digital / Service Delivery' : 'Packing Limit'}
          </div>
          <div className="tnum" style={{ fontSize: 24, fontWeight: 700, margin: '6px 0' }}>
            {twin.is_physical === false ? 'No Box Cap' : `${baseline.packing_cap_monthly} Orders/mo`}
          </div>
          <div className="text-muted" style={{ fontSize: 12.5 }}>
            {twin.is_physical === false
              ? 'Digital products and services incur no physical box packing cap.'
              : baseline.bottleneck_hit
                ? `Wasting ${fmtMoney(baseline.wasted_ad_spend, curr)}/mo on ads for ${baseline.unfulfilled_orders} unshippable orders.`
                : `Packing ${baseline.orders_shipped} of ${baseline.packing_cap_monthly} monthly box capacity — no capacity leak.`}
          </div>
        </div>
      </div>

      {/* Monthly Money Breakdown */}
      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: 20 }}>
        <div style={{ padding: '14px 18px', borderBottom: '1px solid var(--border)', fontWeight: 700 }}>
          Monthly Money Breakdown
        </div>

        <div className="mmb">
          <div className="mmb-row">
            <div className="mmb-lab">Money in</div>
            <div className="mmb-track">
              <span className="mmb-in" style={{ width: `${(sales / scaleMax) * 100}%` }} />
            </div>
            <div className="mmb-fig tnum">{fmtMoney(sales, curr)}</div>
          </div>
          <div className="mmb-row">
            <div className="mmb-lab">Money out</div>
            <div className="mmb-track">
              {ranked.map((p) => (
                <span
                  key={p.key}
                  className="mmb-seg"
                  style={{ width: `${(p.v / scaleMax) * 100}%`, background: shade[p.key] }}
                  title={`${p.label}: ${fmtMoney(p.v, curr)}`}
                />
              ))}
            </div>
            <div className="mmb-fig tnum">{fmtMoney(totalCosts, curr)}</div>
          </div>
          <div className="mmb-note">
            {ranked[0].label} is your biggest cost at {fmtMoney(ranked[0].v, curr)} a month.{' '}
            {baseline.net_monthly_profit < 0
              ? `Costs run ${fmtMoney(Math.abs(baseline.net_monthly_profit), curr)} past what you sell.`
              : `Sales run ${fmtMoney(baseline.net_monthly_profit, curr)} past what they cost.`}
          </div>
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
              <td><span className="row-swatch" style={{ background: shade.product }} />Product &amp; Shipping Costs</td>
              <td className="text-red">-{fmtMoney(grossProductCost + baseline.forward_shipping_total, curr)}</td>
              <td className="text-muted">Cost of shipped goods + outbound courier</td>
            </tr>
            <tr>
              <td><span className="row-swatch" style={{ background: shade.marketing }} />Marketing Spend</td>
              <td className="text-red">-{fmtMoney(baseline.ad_spend, curr)}</td>
              <td className="text-muted">Paid acquisition across {baseline.visitors.toLocaleString()} visitors</td>
            </tr>
            <tr>
              <td><span className="row-swatch" style={{ background: shade.returns }} />Returns, Restocking &amp; COD RTO</td>
              <td className="text-red">
                -{fmtMoney(netReturnsRto, curr)}
              </td>
              <td className="text-muted">
                {recoveredStock > 0
                  ? `Lost sales + reverse courier, net of ${fmtMoney(recoveredStock, curr)} stock recovered`
                  : 'Lost sales + reverse courier fees'}
              </td>
            </tr>
            <tr>
              <td><span className="row-swatch" style={{ background: shade.fees }} />Card, Platform &amp; Monthly Bills</td>
              <td className="text-red">-{fmtMoney(baseline.card_and_platform_fees + baseline.monthly_bills, curr)}</td>
              <td className="text-muted">Gateway/marketplace fees + fixed overhead</td>
            </tr>
            {discountsAndGst > 0 && (
              <tr>
                <td><span className="row-swatch" style={{ background: shade.taxdisc }} />Discounts &amp; GST Carved Out</td>
                <td className="text-red">-{fmtMoney(discountsAndGst, curr)}</td>
                <td className="text-muted">
                  Discounts ({fmtMoney(baseline.discounts_total || 0, curr)}) + GST collected ({fmtMoney(baseline.gst_collected || 0, curr)})
                </td>
              </tr>
            )}
            <tr className="highlight-row">
              <td>{isNew ? 'Projected Cash Left Over' : 'Actual Cash Left Over'}</td>
              <td style={{ color: baseline.net_monthly_profit >= 0 ? 'var(--emerald-on-dark)' : 'var(--crimson-on-dark)' }}>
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
              Plug the biggest one of these before you spend anything more on getting people in.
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
