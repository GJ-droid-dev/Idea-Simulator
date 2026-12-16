import React, { useState } from 'react';
import { Zap, Store, ArrowRight, RefreshCw, CheckCircle2 } from 'lucide-react';
import { fmtMoney, submitObservation } from '../api';

export default function Screen4WhatToFix({
  simData,
  onSwitchToRunningMode,
  onObservationApplied,
  onGoToSummary,
}) {
  const { twin, baseline, sensitivity_levers, recommended_experiment, headline_takeaway, impact_multiplier } = simData;

  // A lever worth nothing is not a lever. These were listed anyway, at "+0.00/mo" with
  // a bar drawn to a minimum width, which made a suggestion out of a no-op.
  const levers = sensitivity_levers.filter((lv) => lv.extra_monthly_cash > 0);

  // Whether these add up to a business. They were headed "Biggest Profit Boosters" and
  // coloured green whatever the arithmetic, so a store losing 99,714 a month was shown
  // four fixes worth 7,238 between them as though that settled it. If they do not close
  // the gap, the screen has to say so before it lists them.
  const everyLever = levers.reduce((a, lv) => a + lv.extra_monthly_cash, 0);
  const shortfall = baseline.net_monthly_profit < 0 ? Math.abs(baseline.net_monthly_profit) : 0;
  const stillShort = shortfall > 0 ? Math.max(0, shortfall - everyLever) : 0;
  const isNew = twin.mode === 'new_idea';
  const curr = twin.currency;

  // Running Business live turnaround state
  const [obsResult, setObsResult] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [obsForm, setObsForm] = useState({
    actual_cac: Number((twin.customer_acquisition_cost.nominal * 0.94).toFixed(2)),
    actual_return_rate: Number((Math.max(0.05, twin.return_rate.nominal - 0.05) * 100).toFixed(1)),
    actual_aov: twin.average_order_value.nominal,
    note: 'After Sizing Quiz & Checkout Pilot (Last 14 Days)',
  });

  async function handleObservationSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await submitObservation(twin, {
        actual_cac: Number(obsForm.actual_cac),
        actual_return_rate: Number(obsForm.actual_return_rate) / 100,
        actual_aov: Number(obsForm.actual_aov),
        note: obsForm.note,
      });
      setObsResult(res);
      onObservationApplied(res.updated_simulation);
      setModalOpen(false);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">
            {isNew ? 'What to Test First' : 'What to Fix First'}
          </h1>
          <p className="page-subtitle">
            {isNew
              ? 'What each change is worth, and the one cheap test to run before you spend anything.'
              : 'What each change is worth, ranked, and the one to start with.'}
          </p>
        </div>
        {!isNew && (
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            {/* Entering real numbers is something a founder does weeks later, after
                trying a change - not the first thing to reach for on arriving. It stays
                available, quietly, instead of as the loudest control on the page. */}
            <button type="button" className="btn-secondary" onClick={() => setModalOpen(true)}>
              <RefreshCw size={14} /> I have real numbers to enter
            </button>
          </div>
        )}
      </div>

      {/* TOP HALF (Shown in BOTH Modes) */}
      <div className="card" style={{ marginBottom: 18 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, flexWrap: 'wrap' }}>
          <div style={{ maxWidth: 820 }}>
            <span className="section-label">Top Takeaway</span>
            <div style={{ fontSize: 21, fontWeight: 700, lineHeight: 1.3 }}>{headline_takeaway}</div>
            <p className="text-muted" style={{ fontSize: 13, margin: '6px 0 0 0' }}>
              {stillShort > 0
                ? 'Work down the list by all means, but no amount of tuning closes a gap this size. The price, the product cost or the channel is what has to change.'
                : 'Start at the top. The first change is worth more than the rest put together, and costs least to try.'}
            </p>
          </div>
          <div className="card-muted" style={{ textAlign: 'right', minWidth: 150 }}>
            <div className="section-label" style={{ marginBottom: 2 }}>
              {stillShort > 0 ? 'Still Short By' : 'Impact Multiplier'}
            </div>
            <div className="tnum" style={{ fontSize: 28, fontWeight: 700, color: stillShort > 0 ? 'var(--amber)' : 'var(--brand-accent)' }}>
              {stillShort > 0 ? fmtMoney(stillShort, curr) : `${impact_multiplier}x`}
            </div>
            <div className="text-muted" style={{ fontSize: 11 }}>
              {stillShort > 0 ? 'A month, after every fix' : 'Top Lever vs. #2'}
            </div>
          </div>
        </div>
      </div>

      <div className="grid-2-asym" style={{ marginBottom: 24 }}>
        {/* Left: Biggest Profit Boosters */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 14 }}>
            <span className="section-label" style={{ margin: 0 }}>
              {shortfall > 0 ? 'What these fixes are worth' : 'Biggest Profit Boosters'}
            </span>
            <span className="mono text-muted" style={{ fontSize: 11 }}>EXTRA MONTHLY CASH</span>
          </div>

          {/* The takeaway above already states the gap, so this is the arithmetic only. */}
          {shortfall > 0 && (
            <div className={stillShort > 0 ? 'wtf-verdict short' : 'wtf-verdict enough'}>
              {stillShort > 0 ? (
                <>
                  {fmtMoney(everyLever, curr)} between them, against a{' '}
                  {fmtMoney(shortfall, curr)} monthly loss.
                </>
              ) : (
                <>
                  <b>Together these cover the {fmtMoney(shortfall, curr)} you lose each month.</b>{' '}
                  Worth {fmtMoney(everyLever, curr)} if you land all of them, so the order you
                  do them in matters.
                </>
              )}
            </div>
          )}

          {levers.map((lv, idx) => (
            <div key={lv.id} style={{ marginBottom: 14 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5, fontWeight: 600, marginBottom: 4 }}>
                <span>
                  {idx + 1}. {lv.label}{' '}
                  {idx === 0 && !stillShort && <span className="pill pill-green" style={{ fontSize: 10 }}>Top Pick</span>}
                  {idx === 0 && stillShort > 0 && <span className="pill pill-amber" style={{ fontSize: 10 }}>Biggest of these</span>}
                </span>
                <span className="tnum" style={{ color: idx === 0 && !stillShort ? 'var(--emerald)' : 'var(--brand-accent)' }}>
                  +{fmtMoney(lv.extra_monthly_cash, curr)}/mo
                </span>
              </div>
              <div style={{ height: 22, background: 'var(--bg-muted)', borderRadius: 4, overflow: 'hidden' }}>
                <div
                  style={{
                    width: `${Math.max(8, lv.profit_boost_pct)}%`,
                    height: '100%',
                    background: idx === 0 && !stillShort ? 'var(--emerald)' : idx === 1 || idx === 0 ? 'var(--brand-accent)' : 'var(--border-strong)',
                  }}
                />
              </div>
              <div className="text-muted" style={{ fontSize: 11.5, marginTop: 3 }}>
                {lv.description} ({lv.current_value_display} → {lv.improved_value_display})
              </div>
            </div>
          ))}
        </div>

        {/* Right: Quick Win / Prioritized Validation Test */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span className="pill pill-green">
              <Zap size={12} /> {recommended_experiment.badge}
            </span>
            <span className="mono text-muted" style={{ fontSize: 11 }}>CHEAPEST WAY TO FIND OUT</span>
          </div>
          <h2 style={{ margin: '6px 0', fontSize: 20 }}>{recommended_experiment.title}</h2>
          <p className="text-muted" style={{ fontSize: 13, margin: '0 0 14px 0', lineHeight: 1.45 }}>
            {recommended_experiment.method}
          </p>

          <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 14 }}>
            <div className="card-muted">
              <div className="section-label">Test Cost</div>
              <div className="tnum" style={{ fontSize: 20, fontWeight: 700 }}>
                {fmtMoney(recommended_experiment.test_cost, curr)}
              </div>
            </div>
            <div style={{ background: 'var(--emerald-soft)', border: '1px solid var(--emerald-soft)', borderRadius: 6, padding: 14 }}>
              <div className="section-label" style={{ color: 'var(--emerald)' }}>Expected Savings</div>
              <div className="tnum text-green" style={{ fontSize: 20 }}>
                +{fmtMoney(recommended_experiment.expected_monthly_savings, curr)}/mo
              </div>
            </div>
          </div>

          <div style={{ fontSize: 12.5, lineHeight: 1.7 }}>
            <div><strong>What you are testing:</strong> {recommended_experiment.assumption_tested}</div>
            <div><strong>It worked if:</strong> {recommended_experiment.pass_fail_threshold}</div>
            <div><strong>Pays for itself in:</strong> {recommended_experiment.time_to_payback}</div>
          </div>
        </div>
      </div>

      {/* BOTTOM HALF — CONDITIONAL ON SCREEN 1 MODE TOGGLE */}
      {isNew ? (
        /* Prospect Owner (New Idea / Pre-Launch): Hide live store table & show placeholder */
        <div
          className="card"
          style={{
            borderStyle: 'dashed',
            borderColor: 'var(--text-muted)',
            background: 'var(--bg-muted)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 16,
            flexWrap: 'wrap',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <div
              style={{
                width: 42,
                height: 42,
                borderRadius: 8,
                background: 'var(--brand-accent-soft)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Store size={20} color="var(--brand-accent)" />
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: 15 }}>
                Come back after launch to track live before-vs-after improvements.
              </div>
              <div className="text-muted" style={{ fontSize: 12.5, marginTop: 2 }}>
                Once your store is live, VentureSim compares your initial forecast against real 14-day and 30-day actuals.
              </div>
            </div>
          </div>
          <button type="button" className="btn-secondary" onClick={onSwitchToRunningMode}>
            Already selling? Switch to Existing Store mode <ArrowRight size={14} />
          </button>
        </div>
      ) : (
        /* Existing Business Owner: Show BOTH Halves for Real-World Turnaround */
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
            <div>
              <span className="pill pill-blue">Later</span>
              <h2 style={{ margin: '6px 0 0 0', fontSize: 20 }}>What actually happened</h2>
            </div>
            <span className="pill pill-green">
              <CheckCircle2 size={12} /> Nothing logged yet
            </span>
          </div>

          {!obsResult ? (
            <div className="card" style={{ textAlign: 'center', padding: 28 }}>
              <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 6 }}>
                Been trying a change? Put your real numbers in.
              </div>
              <p className="text-muted" style={{ fontSize: 13, maxWidth: 520, margin: '0 auto 16px auto' }}>
                Enter what your store and your ads actually did over the last few weeks,
                and the forecast is rebuilt on your own numbers instead of ours.
              </p>
              <button type="button" className="btn-primary" onClick={() => setModalOpen(true)}>
                <RefreshCw size={14} /> Enter my real numbers
              </button>
            </div>
          ) : (
            <>
              <div className="grid-3" style={{ marginBottom: 16 }}>
                <div className="card">
                  <div className="section-label">Marketing Cost Per Customer</div>
                  <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
                    <span className="text-muted tnum">{fmtMoney(obsResult.summary_cards.cac_before, curr)} →</span>
                    <span className="tnum" style={{ fontSize: 22, fontWeight: 700 }}>
                      {fmtMoney(obsResult.summary_cards.cac_after, curr)}
                    </span>
                  </div>
                </div>
                <div className="card">
                  <div className="section-label">Return Rate</div>
                  <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
                    <span className="text-red tnum">{obsResult.summary_cards.return_before_pct}% →</span>
                    <span className="text-green tnum" style={{ fontSize: 22 }}>
                      {obsResult.summary_cards.return_after_pct}%
                    </span>
                  </div>
                </div>
                <div className="card" style={{ background: 'var(--emerald-soft)', borderColor: 'var(--emerald-soft)' }}>
                  <div className="section-label" style={{ color: 'var(--emerald)' }}>Monthly Cash Left Over</div>
                  <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
                    <span className="text-red tnum">{fmtMoney(obsResult.summary_cards.profit_before, curr)} →</span>
                    <span className="text-green tnum" style={{ fontSize: 22 }}>
                      {fmtMoney(obsResult.summary_cards.profit_after, curr)}
                    </span>
                  </div>
                  <div className="text-green tnum" style={{ fontSize: 12, marginTop: 4 }}>
                    Monthly Gain: +{fmtMoney(obsResult.summary_cards.monthly_gain, curr)}/mo
                  </div>
                </div>
              </div>

              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <div style={{ padding: '14px 18px', borderBottom: '1px solid var(--border)', fontWeight: 700 }}>
                  What we forecast, against what you actually did
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>What Changed</th>
                      <th>Original Forecast</th>
                      <th>Actual Results</th>
                      <th>Difference</th>
                      <th>Monthly Savings</th>
                      <th>Why It Happened</th>
                    </tr>
                  </thead>
                  <tbody className="tnum">
                    {obsResult.delta_rows.map((r) => (
                      <tr key={r.metric}>
                        <td><strong>{r.metric}</strong></td>
                        <td>{r.original_forecast}</td>
                        <td><strong>{r.actual_results}</strong></td>
                        <td className={r.status === 'better' ? 'text-green' : r.status === 'worse' ? 'text-red' : ''}>
                          {r.difference}
                        </td>
                        <td className={r.status === 'better' ? 'text-green' : ''}>{r.monthly_savings}</td>
                        <td className="text-muted">{r.why_it_happened}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}

      {onGoToSummary && (
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginBottom: 22 }}>
          <button
            type="button"
            className="btn-secondary"
            style={{ fontWeight: 700, color: 'var(--brand-accent)' }}
            onClick={onGoToSummary}
          >
            See the summary <ArrowRight size={14} />
          </button>
        </div>
      )}

      {/* Observation Modal for Running Business */}
      {modalOpen && (
        <div className="modal-backdrop">
          <form className="modal-card" onSubmit={handleObservationSubmit}>
            <h2 style={{ margin: '0 0 6px 0', fontSize: 18 }}>Update Forecast with Live Store Data</h2>
            <p className="text-muted" style={{ fontSize: 13, margin: '0 0 16px 0' }}>
              Put in what really happened, and the forecast is rebuilt on your own numbers.
            </p>

            <div style={{ display: 'grid', gap: 12, marginBottom: 18 }}>
              <label style={{ fontSize: 13, fontWeight: 600 }}>
                Realized Marketing Cost per Customer ({curr === 'INR' ? '₹' : '$'})
                <input
                  type="number"
                  step="0.5"
                  className="chat-input"
                  style={{ width: '100%', marginTop: 4 }}
                  value={obsForm.actual_cac}
                  onChange={(e) => setObsForm({ ...obsForm, actual_cac: e.target.value })}
                />
              </label>

              <label style={{ fontSize: 13, fontWeight: 600 }}>
                Realized Return Rate (%)
                <input
                  type="number"
                  step="0.5"
                  className="chat-input"
                  style={{ width: '100%', marginTop: 4 }}
                  value={obsForm.actual_return_rate}
                  onChange={(e) => setObsForm({ ...obsForm, actual_return_rate: e.target.value })}
                />
              </label>

              <label style={{ fontSize: 13, fontWeight: 600 }}>
                Realized Average Order Value ({curr === 'INR' ? '₹' : '$'})
                <input
                  type="number"
                  step="1"
                  className="chat-input"
                  style={{ width: '100%', marginTop: 4 }}
                  value={obsForm.actual_aov}
                  onChange={(e) => setObsForm({ ...obsForm, actual_aov: e.target.value })}
                />
              </label>

              <label style={{ fontSize: 13, fontWeight: 600 }}>
                What Changed? (Note)
                <input
                  type="text"
                  className="chat-input"
                  style={{ width: '100%', marginTop: 4 }}
                  value={obsForm.note}
                  onChange={(e) => setObsForm({ ...obsForm, note: e.target.value })}
                />
              </label>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
              <button type="button" className="btn-secondary" onClick={() => setModalOpen(false)}>
                Cancel
              </button>
              <button type="submit" className="btn-primary" disabled={submitting}>
                {submitting ? 'Working it out…' : 'See what changed'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
