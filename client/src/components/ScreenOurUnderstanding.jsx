import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2, Wand2, ArrowRight, ChevronDown, ChevronUp } from 'lucide-react';
import { fmtMoney } from '../api';
import BusinessIdeaSummary from './BusinessIdeaSummary';
import AssumptionsVsAverage from './AssumptionsVsAverage';
import FieldHelp from './FieldHelp';

/**
 * Our Understanding - what the app believes about this business, shown before any
 * forecast is drawn from it.
 *
 * This used to sit in the lower half of Business Idea, below the chat, where a
 * founder could go straight from the questions to a profit figure without once
 * seeing the numbers it came from. Several of those numbers were never theirs: a
 * category average for returns, a guessed starting cash, a price band standing in
 * for a stated price. The forecast rested on them invisibly.
 *
 * So it is its own tab, it comes first, and the four result tabs stay shut until
 * the founder has said these numbers look right.
 */
// The rates a seller in India will recognise. Anything else is typed in, so an
// unusual slab is still reachable without making the common case a free-text box.
const GST_SLABS = [0, 5, 12, 18, 28];

export default function ScreenOurUnderstanding({
  simData,
  onParamChange,
  onStartupCostChange,
  onLandedBreakdownChange,
  onWorkingCapitalChange,
  onProfileChange,
  onConfirm,
  isConfirmed,
  onBackToChat,
}) {
  const { twin, reality_checks, category_benchmark } = simData;
  const isNew = twin.mode === 'new_idea';
  const curr = twin.currency;
  // Folded into fixed_monthly_bills by the mapper, and kept here only so this
  // screen can say whether a wage is inside that number. A business run from
  // home otherwise shows a profit that is really profit plus unpaid hours.
  const founderPay = Number(twin.founder_monthly_pay) || 0;
  const [showBreakdown, setShowBreakdown] = useState(false);

  // The wording has to follow the figure, not the mode. These labels were picked by
  // isNew alone, so every running business was told "Actual Ad Cost per New Customer"
  // and "Actual Average Order Size (30d)" even when the number was the category
  // average and the founder had said nothing about it.
  const fromFounder = (param) =>
    ['FOUNDER_ESTIMATE', 'ACTUAL_30D', 'IMPORTED_CSV'].includes(param?.provenance);
  const rowLabel = (param, mine, typical) => (fromFounder(param) ? mine : typical);

  const gstPct = Math.round((twin.gst_rate_pct || 0) * 100);
  const gstIsOurs = (twin.assumed_fields || []).includes('gst_rate_pct');

  const provenanceBadge = (param) => {
    if (param.is_unknown || param.provenance === 'UNKNOWN') {
      return <span className="pill pill-amber">Not Sure · Industry Avg</span>;
    }
    if (param.provenance === 'ACTUAL_30D' || param.provenance === 'IMPORTED_CSV') {
      return <span className="pill pill-green">Actual · Last 30d</span>;
    }
    if (param.provenance === 'FOUNDER_ESTIMATE') {
      return <span className="pill pill-purple">{isNew ? 'Estimated' : 'Your Input'}</span>;
    }
    return <span className="pill pill-blue">2024–25 Industry Avg</span>;
  };

  return (
    <div>
      {/* What we understood, in plain language, before the technical sliders. */}
      <BusinessIdeaSummary twin={twin} onProfileChange={onProfileChange} />
      <AssumptionsVsAverage twin={twin} benchmark={category_benchmark} />

      {/* Technical Sliders + Reality Check (Collapsed/Secondary until chat supplies context or user expands) */}
      <>
        <div className="grid-2-asym">
          {/* Left Column: Assumptions */}
          <div>
            <div className="card" style={{ marginBottom: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <span className="section-label" style={{ margin: 0 }}>
                  A. Price, Product Cost &amp; Traffic
                </span>
                <span className="mono text-muted" style={{ fontSize: 11 }}>
                  {twin.category} · {twin.geography}
                </span>
              </div>

              {/* Visitors */}
              <div className="assumption-row">
                <div className="assumption-top">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>
                      {rowLabel(twin.monthly_visitors, isNew ? 'Estimated Monthly Store Visitors' : 'Last 30-Day Store Visitors', 'Monthly Store Visitors')}{' '}
                      {provenanceBadge(twin.monthly_visitors)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      {rowLabel(twin.monthly_visitors, isNew ? 'Projected direct & paid storefront visitors' : 'Actual store sessions in the past 30 days', `Typical for a ${twin.category} seller - tell us yours`)}
                    </div>
                  </div>
                  <div className="num-input-box">
                    <input
                      type="number"
                      value={Math.round(twin.monthly_visitors.nominal)}
                      onChange={(e) => onParamChange('monthly_visitors', Number(e.target.value))}
                    />
                  </div>
                </div>
                <input
                  type="range"
                  min={1000}
                  max={100000}
                  step={500}
                  value={twin.monthly_visitors.nominal}
                  onChange={(e) => onParamChange('monthly_visitors', Number(e.target.value))}
                />
              </div>

              {/* CAC */}
              <div className="assumption-row">
                <div className="assumption-top">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>
                      {rowLabel(twin.customer_acquisition_cost, isNew ? 'Planned Marketing Cost per New Customer' : 'Actual Marketing Cost per New Customer', 'Marketing Cost per New Customer')}{' '}
                      {provenanceBadge(twin.customer_acquisition_cost)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      What it costs you in marketing to win one customer
                    </div>
                  </div>
                  <div className="num-input-box">
                    <span>{curr === 'INR' ? '₹' : '$'}</span>
                    <input
                      type="number"
                      step="1"
                      value={twin.customer_acquisition_cost.nominal}
                      onChange={(e) => onParamChange('customer_acquisition_cost', Number(e.target.value))}
                    />
                  </div>
                </div>
                <input
                  type="range"
                  min={curr === 'INR' ? 50 : 2}
                  max={curr === 'INR' ? 2000 : 120}
                  step={curr === 'INR' ? 10 : 1}
                  value={twin.customer_acquisition_cost.nominal}
                  onChange={(e) => onParamChange('customer_acquisition_cost', Number(e.target.value))}
                />
              </div>

              {/* AOV */}
              <div className="assumption-row" style={{ marginBottom: 0 }}>
                <div className="assumption-top">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>
                      {rowLabel(twin.average_order_value, isNew ? 'Estimated Average Order Size' : 'Actual Average Order Size (30d)', 'Average Order Size')}{' '}
                      {provenanceBadge(twin.average_order_value)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      Average amount a customer spends per order
                    </div>
                  </div>
                  <div className="num-input-box">
                    <span>{curr === 'INR' ? '₹' : '$'}</span>
                    <input
                      type="number"
                      step="1"
                      value={twin.average_order_value.nominal}
                      onChange={(e) => onParamChange('average_order_value', Number(e.target.value))}
                    />
                  </div>
                </div>
                <input
                  type="range"
                  min={curr === 'INR' ? 250 : 15}
                  max={curr === 'INR' ? 8000 : 300}
                  step={curr === 'INR' ? 50 : 5}
                  value={twin.average_order_value.nominal}
                  onChange={(e) => onParamChange('average_order_value', Number(e.target.value))}
                />
              </div>

              {/* Landed cost per unit: fixed in currency regardless of selling price changes. */}
              <div className="assumption-row">
                <div className="assumption-top">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>
                      Landed Cost per Unit{' '}
                      {provenanceBadge(twin.landed_unit_cost || twin.cogs_percentage)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      Product + inbound freight + packaging &mdash;{' '}
                      {(twin.cogs_percentage.nominal * 100).toFixed(0)}% of ex-GST net price (stays fixed when you change price)
                    </div>
                  </div>
                  <div className="num-input-box">
                    <span>{curr === 'INR' ? '₹' : '$'}</span>
                    <input
                      type="number"
                      step="1"
                      value={Math.round(
                        twin.landed_unit_cost?.nominal ??
                          twin.average_order_value.nominal * twin.cogs_percentage.nominal
                      )}
                      onChange={(e) => onParamChange('landed_unit_cost', Number(e.target.value))}
                    />
                  </div>
                </div>
                <input
                  type="range"
                  min={1}
                  max={Math.max(100, Math.round(twin.average_order_value.nominal * 1.2))}
                  step={curr === 'INR' ? 10 : 1}
                  value={Math.round(
                    twin.landed_unit_cost?.nominal ??
                      twin.average_order_value.nominal * twin.cogs_percentage.nominal
                  )}
                  onChange={(e) => onParamChange('landed_unit_cost', Number(e.target.value))}
                />
                {onLandedBreakdownChange && (
                  <div style={{ marginTop: 8 }}>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: '3px 8px', fontSize: 11.5 }}
                      onClick={() => setShowBreakdown((v) => !v)}
                    >
                      {showBreakdown ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                      {showBreakdown ? 'Hide landed cost breakdown' : 'Edit landed cost breakdown'}
                    </button>
                    {showBreakdown && (
                      <div className="grid-4" style={{ marginTop: 8 }}>
                        {[
                          ['base_product_cost', 'Base Product'],
                          ['inbound_freight_per_unit', 'Inbound Freight'],
                          ['customs_duty_per_unit', 'Customs / Duty'],
                          ['packaging_kitting_per_unit', 'Packaging / Kit'],
                        ].map(([k, lbl]) => (
                          <div key={k} className="card-muted">
                            <div className="section-label" style={{ marginBottom: 4 }}>{lbl}</div>
                            <div className="num-input-box" style={{ width: '100%' }}>
                              <span>{curr === 'INR' ? '₹' : '$'}</span>
                              <input
                                type="number"
                                step="1"
                                min="0"
                                value={Number(twin.landed_cost_breakdown?.[k] || 0)}
                                onChange={(e) => onLandedBreakdownChange(k, Number(e.target.value))}
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Conversion rate lost its only control with the same removal. */}
              <div className="assumption-row" style={{ marginBottom: 0 }}>
                <div className="assumption-top">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>
                      {rowLabel(twin.site_conversion_rate, 'Visitors Who Actually Buy', 'Visitors Who Buy')}{' '}
                      {provenanceBadge(twin.site_conversion_rate)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      Out of every 100 people who land on the store
                    </div>
                  </div>
                  <div className="num-input-box">
                    <input
                      type="number"
                      step="0.1"
                      value={(twin.site_conversion_rate.nominal * 100).toFixed(2)}
                      onChange={(e) => onParamChange('site_conversion_rate', Number(e.target.value) / 100)}
                    />
                    <span>%</span>
                  </div>
                </div>
                <input
                  type="range"
                  min={0.1}
                  max={10}
                  step={0.1}
                  value={twin.site_conversion_rate.nominal * 100}
                  onChange={(e) => onParamChange('site_conversion_rate', Number(e.target.value) / 100)}
                />
              </div>
            </div>

            {/* Operations & Bills */}
            <div className="card" style={{ marginBottom: 16 }}>
              <span className="section-label">
                B. Shipping, Returns &amp; Monthly Bills
              </span>
              <div className="grid-3">
                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    {rowLabel(twin.return_rate, isNew ? 'Est. Return Rate' : 'Realized Returns', 'Return Rate')}
                  </div>
                  <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                    <input
                      type="number"
                      step="0.5"
                      value={(twin.return_rate.nominal * 100).toFixed(1)}
                      onChange={(e) => onParamChange('return_rate', Number(e.target.value) / 100)}
                    />
                    <span>%</span>
                  </div>
                </div>

                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    {rowLabel(twin.daily_packing_limit, isNew ? 'Planned Packing Cap' : 'Actual Packing Cap', 'Packing Cap')}
                  </div>
                  <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                    <input
                      type="number"
                      value={Math.round(twin.daily_packing_limit.nominal)}
                      onChange={(e) => onParamChange('daily_packing_limit', Number(e.target.value))}
                    />
                    <span style={{ fontSize: 11 }}>/day</span>
                  </div>
                </div>

                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    {rowLabel(twin.fixed_monthly_bills, isNew ? 'Est. Monthly Bills' : 'Actual Monthly Bills', 'Monthly Bills')}
                    <FieldHelp
                      label="monthly bills"
                      text="Everything you pay whether you sell anything or not - rent, other people's salaries, electricity, software, accounting. What you pay yourself is inside this figure too."
                    />
                  </div>
                  <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                    <span>{curr === 'INR' ? '₹' : '$'}</span>
                    <input
                      type="number"
                      step={curr === 'INR' ? 1000 : 100}
                      value={Math.round(twin.fixed_monthly_bills.nominal)}
                      onChange={(e) => onParamChange('fixed_monthly_bills', Number(e.target.value))}
                    />
                  </div>
                  <div className="own-pay-note">
                    {founderPay > 0
                      ? `Includes ${fmtMoney(founderPay, curr)} a month for you.`
                      : 'Nothing in here for your own time, so the profit below is before paying yourself.'}
                  </div>
                </div>
              </div>

              {/* Operations & Bills */}
              {twin.is_physical !== false && (
                <div className="grid-3" style={{ marginTop: 12 }}>
                  <div className="card-muted">
                    <div className="section-label" style={{ marginBottom: 6 }}>
                      Forward Shipping / Order
                    </div>
                    <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                      <span>{curr === 'INR' ? '₹' : '$'}</span>
                      <input
                        type="number"
                        step="1"
                        value={Number(twin.forward_shipping_cost || 0)}
                        onChange={(e) => onParamChange('forward_shipping_cost', Number(e.target.value))}
                      />
                    </div>
                  </div>

                  <div className="card-muted">
                    <div className="section-label" style={{ marginBottom: 6 }}>
                      COD Order Share
                    </div>
                    <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                      <input
                        type="number"
                        step="5"
                        min="0"
                        max="100"
                        value={Math.round((twin.cod_ratio || 0) * 100)}
                        onChange={(e) =>
                          onParamChange('cod_ratio', Math.max(0, Math.min(1, Number(e.target.value) / 100)))
                        }
                      />
                      <span>%</span>
                    </div>
                  </div>

                  <div className="card-muted">
                    <div className="section-label" style={{ marginBottom: 6 }}>
                      COD RTO Refusal Rate
                    </div>
                    <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                      <input
                        type="number"
                        step="1"
                        min="0"
                        max="100"
                        value={Math.round((twin.cod_rto_rate || 0) * 100)}
                        onChange={(e) =>
                          onParamChange('cod_rto_rate', Math.max(0, Math.min(1, Number(e.target.value) / 100)))
                        }
                      />
                      <span>%</span>
                    </div>
                  </div>
                </div>
              )}

              <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 10 }}>
                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    Payment Gateway Fee (MDR)
                  </div>
                  <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      max="25"
                      value={((twin.payment_gateway_fee_pct || 0) * 100).toFixed(1)}
                      onChange={(e) =>
                        onParamChange(
                          'payment_gateway_fee_pct',
                          Math.max(0, Math.min(0.5, Number(e.target.value) / 100)),
                        )
                      }
                    />
                    <span>%</span>
                  </div>
                </div>

                {twin.is_physical !== false && (
                  <div className="card-muted">
                    <div className="section-label" style={{ marginBottom: 6 }}>
                      Reverse Courier / Return
                    </div>
                    <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                      <span>{curr === 'INR' ? '₹' : '$'}</span>
                      <input
                        type="number"
                        step="1"
                        value={Number(twin.reverse_shipping_cost || 0)}
                        onChange={(e) => onParamChange('reverse_shipping_cost', Number(e.target.value))}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Discounts & GST */}
              <div className="grid-3" style={{ marginTop: 10 }}>
                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    Avg Discount %
                  </div>
                  <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                    <input
                      type="number"
                      step="1"
                      min="0"
                      max="70"
                      value={Math.round((twin.discount_rate_pct || 0) * 100)}
                      onChange={(e) =>
                        onParamChange('discount_rate_pct', Math.max(0, Math.min(0.75, Number(e.target.value) / 100)))
                      }
                    />
                    <span>%</span>
                  </div>
                </div>

                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    Prepaid / UPI Disc %
                  </div>
                  <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                    <input
                      type="number"
                      step="1"
                      min="0"
                      max="40"
                      value={Math.round((twin.prepaid_discount_pct || 0) * 100)}
                      onChange={(e) =>
                        onParamChange('prepaid_discount_pct', Math.max(0, Math.min(0.5, Number(e.target.value) / 100)))
                      }
                    />
                    <span>%</span>
                  </div>
                </div>

                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    GST slab
                    <FieldHelp
                      label="GST slab"
                      text="We work this out from what you sell and what it costs, so you are not asked to classify your own product against a tax schedule. If your product sits in a different slab, set it here - it changes the revenue every other figure is taken from."
                    />
                    {gstIsOurs && <span className="pill pill-amber" style={{ marginLeft: 6 }}>We worked this out</span>}
                  </div>

                  <div className="gst-slabs" role="group" aria-label="GST slab">
                    {GST_SLABS.map((slab) => (
                      <button
                        key={slab}
                        type="button"
                        className={`gst-slab${gstPct === slab ? ' gst-slab-on' : ''}`}
                        aria-pressed={gstPct === slab}
                        onClick={() => onParamChange('gst_rate_pct', slab / 100)}
                      >
                        {slab}%
                      </button>
                    ))}
                  </div>

                  {/* A slab the standard rates do not cover still has to be settable. */}
                  {!GST_SLABS.includes(gstPct) && (
                    <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between', marginTop: 6 }}>
                      <input
                        type="number"
                        step="1"
                        min="0"
                        max="40"
                        aria-label="GST rate"
                        value={gstPct}
                        onChange={(e) =>
                          onParamChange('gst_rate_pct', Math.max(0, Math.min(0.5, Number(e.target.value) / 100)))
                        }
                      />
                      <span>%</span>
                    </div>
                  )}

                  <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, marginTop: 8, color: 'var(--text-secondary)', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={twin.price_includes_gst !== false}
                      onChange={(e) => onParamChange('price_includes_gst', e.target.checked)}
                    />
                    My price already includes GST
                    <FieldHelp
                      label="price includes GST"
                      text="Shelf prices in India usually do include it. If yours does, the tax is taken out of the price you gave us rather than added on top - so your revenue is lower than the price suggests, and the tax is never yours to keep."
                    />
                  </label>
                </div>
              </div>

              {/* Working Capital, Payment Terms & Monthly Growth */}
              {onWorkingCapitalChange && twin.working_capital && (
                <div className="grid-4" style={{ marginTop: 10 }}>
                  {twin.is_physical !== false && (
                    <div className="card-muted">
                      <div className="section-label" style={{ marginBottom: 6 }}>Inventory Cover</div>
                      <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                        <input
                          type="number"
                          step="5"
                          min="0"
                          max="180"
                          value={Number(twin.working_capital.target_inventory_days ?? 30)}
                          onChange={(e) => onWorkingCapitalChange('target_inventory_days', Math.max(0, Number(e.target.value)))}
                        />
                        <span style={{ fontSize: 11 }}>days</span>
                      </div>
                    </div>
                  )}

                  {twin.is_physical !== false && (
                    <div className="card-muted">
                      <div className="section-label" style={{ marginBottom: 6 }}>
                        {twin.primary_channel === 'existing_platforms' ? 'Marketplace Payout' : 'COD Payout Lag'}
                      </div>
                      <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                        <input
                          type="number"
                          step="1"
                          min="0"
                          max="90"
                          value={Number(
                            twin.primary_channel === 'existing_platforms'
                              ? (twin.working_capital.marketplace_payout_days ?? 14)
                              : (twin.working_capital.cod_remittance_days ?? 10)
                          )}
                          onChange={(e) =>
                            onWorkingCapitalChange(
                              twin.primary_channel === 'existing_platforms' ? 'marketplace_payout_days' : 'cod_remittance_days',
                              Math.max(0, Number(e.target.value)),
                            )
                          }
                        />
                        <span style={{ fontSize: 11 }}>days</span>
                      </div>
                    </div>
                  )}

                  {twin.is_physical !== false && (
                    <div className="card-muted">
                      <div className="section-label" style={{ marginBottom: 6 }}>Supplier Credit</div>
                      <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                        <input
                          type="number"
                          step="5"
                          min="0"
                          max="120"
                          value={Number(twin.working_capital.supplier_credit_days ?? 0)}
                          onChange={(e) => onWorkingCapitalChange('supplier_credit_days', Math.max(0, Number(e.target.value)))}
                        />
                        <span style={{ fontSize: 11 }}>days</span>
                      </div>
                    </div>
                  )}

                  <div className="card-muted">
                    <div className="section-label" style={{ marginBottom: 6 }}>Monthly Growth</div>
                    <div className="num-input-box" style={{ width: '100%', justifyContent: 'space-between' }}>
                      <input
                        type="number"
                        step="1"
                        min="-20"
                        max="50"
                        value={Math.round((twin.working_capital.monthly_growth_rate_pct ?? 0.05) * 100)}
                        onChange={(e) =>
                          onWorkingCapitalChange(
                            'monthly_growth_rate_pct',
                            Math.max(-0.5, Math.min(1.0, Number(e.target.value) / 100)),
                          )
                        }
                      />
                      <span>%</span>
                    </div>
                  </div>
                </div>
              )}

              {/* A single category average was subtracted every month under a name that
                  said nothing about what was in it, so a founder could neither check it
                  nor correct it. What it covers, and what it deliberately does not,
                  both matter: the excluded costs are counted per order elsewhere, and
                  adding them here would charge the business for them twice. */}
              <div className="bills-note">
                <b>Monthly bills</b> is everything you pay whether you sell nothing or a
                thousand orders &mdash; rent and warehousing, salaries, electricity and
                internet, your store and software subscriptions, and accounting or
                compliance fees.
                <br />
                It deliberately leaves out product cost, shipping, returns handling,
                payment and marketplace fees, and marketing. Those rise with every order,
                so the forecast counts them per order instead &mdash; putting them here
                too would charge you twice.
              </div>
            </div>

            {/* Startup Costs Card — ONLY in New Idea / Pre-Launch Mode */}
            {isNew && (
              <div className="card" style={{ marginBottom: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                  <span className="section-label" style={{ margin: 0 }}>
                    C. Planned One-Time Startup Costs
                  </span>
                  <span className="pill pill-purple">
                    Total Launch Capital Needed: {fmtMoney(
                      twin.startup_costs.initial_inventory +
                        twin.startup_costs.store_and_tech_setup +
                        twin.startup_costs.creative_and_samples +
                        twin.startup_costs.launch_marketing_test,
                      curr
                    )}
                  </span>
                </div>
                <div className="grid-4">
                  {[
                    ['initial_inventory', 'Initial Inventory'],
                    ['store_and_tech_setup', 'Store & Tech'],
                    ['creative_and_samples', 'Samples & Shoot'],
                    ['launch_marketing_test', 'Launch Ad Test'],
                  ].map(([key, label]) => (
                    <div key={key} className="card-muted">
                      <div className="section-label" style={{ marginBottom: 6 }}>{label}</div>
                      <div className="num-input-box" style={{ width: '100%' }}>
                        <span>{curr === 'INR' ? '₹' : '$'}</span>
                        <input
                          type="number"
                          value={twin.startup_costs[key]}
                          onChange={(e) => onStartupCostChange(key, Number(e.target.value))}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Complete Assumptions & Benchmarks Ledger */}
            {Array.isArray(twin.assumptions_ledger) && twin.assumptions_ledger.length > 0 && (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <div style={{ padding: '14px 18px', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                  <div>
                    <span className="section-label" style={{ margin: 0 }}>
                      D. All Assumptions &amp; Benchmarks Behind This Model
                    </span>
                    <div className="text-muted" style={{ fontSize: 12, marginTop: 2 }}>
                      Every input, benchmark source, and category rule is listed transparently below.
                    </div>
                  </div>
                  <span className="pill pill-blue">{twin.assumptions_ledger.length} parameters</span>
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Parameter</th>
                      <th scope="col">Value</th>
                      <th scope="col">Source &amp; Rationale</th>
                    </tr>
                  </thead>
                  <tbody>
                    {twin.assumptions_ledger.map((item) => (
                      <tr key={item.key}>
                        <td style={{ fontWeight: 600 }}>{item.label}</td>
                        <td className="tnum" style={{ whiteSpace: 'nowrap' }}>{item.value_display}</td>
                        <td className="text-muted" style={{ fontSize: 12 }}>
                          <span className={`pill ${item.is_assumed ? 'pill-amber' : 'pill-green'}`} style={{ marginRight: 6 }}>
                            {item.is_assumed ? 'Benchmark / Rule' : 'Your Input'}
                          </span>
                          <strong>{item.source_name}</strong> ({item.data_vintage})
                          {item.rationale ? ` — ${item.rationale}` : ''}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Right Column: Reality Check */}
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <span className="section-label" style={{ margin: 0 }}>Reality Check</span>
              {reality_checks.some((a) => a.severity === 'CRITICAL_CONTRADICTION') ? (
                <span className="pill pill-red">Needs Review</span>
              ) : (
                <span className="pill pill-green">Aligned</span>
              )}
            </div>

            {reality_checks.map((alert) => (
              <div
                key={alert.alert_id}
                style={{
                  border: `1px solid ${alert.severity === 'CRITICAL_CONTRADICTION' ? 'var(--crimson-soft)' : 'var(--border)'}`,
                  background: alert.severity === 'CRITICAL_CONTRADICTION' ? 'var(--crimson-soft)' : 'var(--bg-muted)',
                  borderRadius: 6,
                  padding: 14,
                  marginBottom: 12,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 14, marginBottom: 6 }}>
                  {alert.severity === 'INFO' ? (
                    <CheckCircle2 size={16} color="var(--emerald)" />
                  ) : (
                    <AlertTriangle size={16} color={alert.severity === 'CRITICAL_CONTRADICTION' ? 'var(--crimson)' : 'var(--amber)'} />
                  )}
                  {alert.title}
                </div>
                <p style={{ margin: '0 0 10px 0', fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.45 }}>
                  {alert.message}
                </p>

                {alert.your_value && alert.market_average && (
                  <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 8, marginBottom: 10 }}>
                    <div className="card" style={{ padding: 10 }}>
                      {/* Not necessarily theirs. This said "Your Input" over whatever
                          the model happened to hold, so a founder saw a 14% return rate
                          they had never given called their own, right beside the average
                          it had been copied from. */}
                      <div className="section-label" style={{ marginBottom: 2 }}>
                        {fromFounder(twin[alert.suggested_field]) ? 'Your Input' : 'In the model now'}
                      </div>
                      <div className="text-red tnum" style={{ fontSize: 16 }}>{alert.your_value}</div>
                    </div>
                    <div className="card" style={{ padding: 10 }}>
                      <div className="section-label" style={{ marginBottom: 2 }}>Market Average</div>
                      <div className="text-green tnum" style={{ fontSize: 16 }}>{alert.market_average}</div>
                    </div>
                  </div>
                )}

                {alert.suggested_field && alert.suggested_value != null && (
                  <button
                    type="button"
                    className="btn-primary"
                    style={{ width: '100%' }}
                    onClick={() => onParamChange(alert.suggested_field, alert.suggested_value)}
                  >
                    <Wand2 size={14} />
                    {alert.recommended_action_label}
                  </button>
                )}

                {alert.citation && (
                  <div className="mono text-muted" style={{ fontSize: 10.5, marginTop: 8 }}>
                    Source: {alert.citation}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </>
      <ConfirmBar
        twin={twin}
        isConfirmed={isConfirmed}
        onConfirm={onConfirm}
        onBackToChat={onBackToChat}
      />
    </div>
  );
}

/**
 * The gate. One button, not a confirmation per row - a founder who has read the
 * figures above should not have to click eight times to say so. The count of
 * guesses is stated plainly next to it so the button is an informed one.
 */
function ConfirmBar({ twin, isConfirmed, onConfirm, onBackToChat }) {
  const guessed = (twin.assumed_fields || []).length;

  return (
    <section className="confirm-bar" aria-label="Confirm our understanding">
      <div>
        <h2 className="confirm-bar-title">
          {isConfirmed ? 'You confirmed these numbers' : 'Do these numbers look right?'}
        </h2>
        <p className="confirm-bar-note">
          {guessed > 0
            ? `Everything above marked "we assumed this" is a category average, not your
               figure. Change any that are wrong - the forecast is only as good as these.`
            : 'Every figure above came from you. Nothing here is a guess.'}
        </p>
      </div>
      <div className="confirm-bar-actions">
        <button type="button" className="btn-secondary" onClick={onBackToChat}>
          Back to the questions
        </button>
        <button type="button" className="btn-primary" onClick={onConfirm}>
          {isConfirmed ? 'Show me the numbers' : 'These look right — show me the numbers'}
          <ArrowRight size={15} />
        </button>
      </div>
    </section>
  );
}
