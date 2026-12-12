import React, { useRef } from 'react';
import { ArrowDown, Sparkles, AlertTriangle, CheckCircle2, Wand2 } from 'lucide-react';
import { fmtMoney } from '../api';
import ConversationalIntakeChat from './ConversationalIntakeChat';
import SimpleFindingsSummary from './SimpleFindingsSummary';
import BusinessIdeaSummary from './BusinessIdeaSummary';

export default function Screen1BusinessIdea({
  simData,
  answers,
  messages,
  setMessages,
  progress,
  setProgress,
  showSliders,
  setShowSliders,
  isForecastUnlocked,
  hasEnoughContext,
  missingContextHints,
  onUnlockNumbers,
  onFinishAndBuild,
  onOpenHistory,
  onNewChat,
  onParamChange,
  onStartupCostChange,
  onIntakeUpdate,
  onNavigateTab,
  onProfileChange,
}) {
  const { twin, reality_checks } = simData;
  const isNew = twin.mode === 'new_idea';
  const curr = twin.currency;
  const chatSectionRef = useRef(null);
  const chatInputRef = useRef(null);

  function handleStartClick() {
    chatSectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setTimeout(() => chatInputRef.current?.focus(), 450);
  }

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
      {/* Homepage Hero Area */}
      <section className="hero-section">
        <div className="hero-aura" aria-hidden="true" />
        <div className="hero-content">
          <div className="hero-badge">
            <span className="hero-badge-icon">
              <Sparkles size={12} color="#ffffff" />
            </span>
            <span>VENTURESIM AGENT</span>
          </div>

          <h1 className="hero-title">
            Meet your business
            <br />
            simulation agent
          </h1>

          <p className="hero-subtitle">
            Describe your new idea or existing store. We benchmark unit economics, spot cash leaks, and tell you what to test first.
          </p>

          <div className="hero-actions">
            <button type="button" className="hero-start-btn" onClick={handleStartClick}>
              Start <ArrowDown size={16} />
            </button>
          </div>
        </div>
      </section>

      {/* Chat-First Interactive Questionnaire */}
      <ConversationalIntakeChat
        twin={twin}
        answers={answers}
        messages={messages}
        setMessages={setMessages}
        progress={progress}
        setProgress={setProgress}
        onIntakeUpdate={onIntakeUpdate}
        showSliders={showSliders}
        setShowSliders={setShowSliders}
        isForecastUnlocked={isForecastUnlocked}
        hasEnoughContext={hasEnoughContext}
        missingContextHints={missingContextHints}
        onUnlockNumbers={onUnlockNumbers}
        onFinishAndBuild={onFinishAndBuild}
        onOpenHistory={onOpenHistory}
        onNewChat={onNewChat}
        onNavigateTab={onNavigateTab}
        chatSectionRef={chatSectionRef}
        chatInputRef={chatInputRef}
      />

      {/* Plain-English Summary of Findings + Export (Shown below chat once unlocked) */}
      {isForecastUnlocked && (
        <SimpleFindingsSummary
          simData={simData}
          messages={messages}
          answers={answers}
          onNavigateTab={onNavigateTab}
        />
      )}

      {/* What we understood, in plain language, before the technical sliders. */}
      {(hasEnoughContext || showSliders || isForecastUnlocked) && (
        <BusinessIdeaSummary
          twin={twin}
          onParamChange={onParamChange}
          onProfileChange={onProfileChange}
        />
      )}

      {/* Technical Sliders + Reality Check (Collapsed/Secondary until chat supplies context or user expands) */}
      {showSliders && (
        <div className="grid-2-asym">
          {/* Left Column: Assumptions */}
          <div>
            <div className="card" style={{ marginBottom: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <span className="section-label" style={{ margin: 0 }}>
                  {isNew ? 'A. Estimated Traffic & Marketing (Planned)' : 'A. Your Last 30-Day Traffic & Ads (Actual)'}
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
                      {isNew ? 'Estimated Monthly Store Visitors' : 'Last 30-Day Store Visitors'}{' '}
                      {provenanceBadge(twin.monthly_visitors)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      {isNew ? 'Projected direct & paid storefront visitors' : 'Actual store sessions in the past 30 days'}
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
                      {isNew ? 'Planned Ad Cost per New Customer' : 'Actual Ad Cost per New Customer'}{' '}
                      {provenanceBadge(twin.customer_acquisition_cost)}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      How much you pay in ads to win one customer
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
                      {isNew ? 'Estimated Average Order Size' : 'Actual Average Order Size (30d)'}{' '}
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
            </div>

            {/* Operations & Bills */}
            <div className="card" style={{ marginBottom: 16 }}>
              <span className="section-label">
                {isNew ? 'B. Planned Shipping, Returns & Monthly Bills' : 'B. Realized Returns, Packing & Monthly Bills'}
              </span>
              <div className="grid-3">
                <div className="card-muted">
                  <div className="section-label" style={{ marginBottom: 6 }}>
                    {isNew ? 'Est. Return Rate' : 'Realized Returns'}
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
                    {isNew ? 'Planned Packing Cap' : 'Actual Packing Cap'}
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
                    {isNew ? 'Est. Monthly Bills' : 'Actual Monthly Bills'}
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
                  border: `1px solid ${alert.severity === 'CRITICAL_CONTRADICTION' ? '#fecaca' : '#dfe4ec'}`,
                  background: alert.severity === 'CRITICAL_CONTRADICTION' ? '#fef2f2' : '#f8fafc',
                  borderRadius: 6,
                  padding: 14,
                  marginBottom: 12,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 14, marginBottom: 6 }}>
                  {alert.severity === 'INFO' ? (
                    <CheckCircle2 size={16} color="#0e9f6e" />
                  ) : (
                    <AlertTriangle size={16} color={alert.severity === 'CRITICAL_CONTRADICTION' ? '#dc2626' : '#d97706'} />
                  )}
                  {alert.title}
                </div>
                <p style={{ margin: '0 0 10px 0', fontSize: 13, color: '#374151', lineHeight: 1.45 }}>
                  {alert.message}
                </p>

                {alert.your_value && alert.market_average && (
                  <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 8, marginBottom: 10 }}>
                    <div className="card" style={{ padding: 10 }}>
                      <div className="section-label" style={{ marginBottom: 2 }}>Your Input</div>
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
      )}
    </div>
  );
}
