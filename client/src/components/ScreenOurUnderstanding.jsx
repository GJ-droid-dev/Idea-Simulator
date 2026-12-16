import React from 'react';
import { AlertTriangle, CheckCircle2, Wand2, ArrowRight } from 'lucide-react';
import { fmtMoney } from '../api';
import BusinessIdeaSummary from './BusinessIdeaSummary';
import AssumptionsVsAverage from './AssumptionsVsAverage';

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
export default function ScreenOurUnderstanding({
  simData,
  onParamChange,
  onStartupCostChange,
  onProfileChange,
  onConfirm,
  isConfirmed,
  onBackToChat,
}) {
  const { twin, reality_checks, category_benchmark } = simData;
  const isNew = twin.mode === 'new_idea';
  const curr = twin.currency;

  // The wording has to follow the figure, not the mode. These labels were picked by
  // isNew alone, so every running business was told "Actual Ad Cost per New Customer"
  // and "Actual Average Order Size (30d)" even when the number was the category
  // average and the founder had said nothing about it.
  const fromFounder = (param) =>
    ['FOUNDER_ESTIMATE', 'ACTUAL_30D', 'IMPORTED_CSV'].includes(param?.provenance);
  const rowLabel = (param, mine, typical) => (fromFounder(param) ? mine : typical);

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

              {/* What the product costs. Never asked outright - it is worked back from
                  the gross-margin band, which is a wide guess - and after the duplicate
                  numbers came off this screen there was nowhere at all to set it, while
                  the forecast called it the biggest cost and What to Fix led with
                  cutting it. Asked in money per unit here, because that is the figure a
                  seller knows; the percentage follows from it and the price. */}
              <div className="assumption-row">
                <div className="assumption-top">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>
                      What one unit costs you{' '}
                      {provenanceBadge(twin.cogs_percentage)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      What you pay for the product itself &mdash;{' '}
                      {(twin.cogs_percentage.nominal * 100).toFixed(0)}% of the{' '}
                      {fmtMoney(twin.average_order_value.nominal, curr)} you charge
                    </div>
                  </div>
                  <div className="num-input-box">
                    <span>{curr === 'INR' ? '₹' : '$'}</span>
                    <input
                      type="number"
                      step="1"
                      value={Math.round(twin.average_order_value.nominal * twin.cogs_percentage.nominal)}
                      onChange={(e) => {
                        const price = twin.average_order_value.nominal || 1;
                        const share = Number(e.target.value) / price;
                        onParamChange('cogs_percentage', Math.max(0.01, Math.min(0.95, share)));
                      }}
                    />
                  </div>
                </div>
                <input
                  type="range"
                  min={1}
                  max={95}
                  step={1}
                  value={Math.round(twin.cogs_percentage.nominal * 100)}
                  onChange={(e) => onParamChange('cogs_percentage', Number(e.target.value) / 100)}
                />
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
                </div>
              </div>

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
              <div className="card">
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
