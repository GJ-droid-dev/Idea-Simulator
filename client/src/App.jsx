import React, { useEffect, useState } from 'react';
import { fetchDefaultTwin, runSimulation } from './api';
import TopNav from './components/TopNav';
import Screen1BusinessIdea from './components/Screen1BusinessIdea';
import Screen2ProfitForecast from './components/Screen2ProfitForecast';
import Screen3CashLeaks from './components/Screen3CashLeaks';
import Screen4WhatToFix from './components/Screen4WhatToFix';
import AdminQuestionEditor from './components/AdminQuestionEditor';

export default function App() {
  const [activeTab, setActiveTab] = useState('idea');
  const [simData, setSimData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [showSliders, setShowSliders] = useState(false);
  const [isForecastUnlocked, setIsForecastUnlocked] = useState(false);
  const [hasEnoughContext, setHasEnoughContext] = useState(false);
  const [missingContextHints, setMissingContextHints] = useState([]);
  const [error, setError] = useState(null);

  function loadInitial() {
    setError(null);
    fetchDefaultTwin('new_idea', 'Apparel', 'USD')
      .then(setSimData)
      .catch((err) => setError(err.message));
  }

  useEffect(() => {
    loadInitial();
  }, []);

  async function refreshSim(updatedTwin) {
    try {
      setError(null);
      const nextSim = await runSimulation(updatedTwin);
      setSimData(nextSim);
    } catch (err) {
      setError(err.message);
    }
  }

  function handleModeChange(newMode) {
    if (!simData || simData.twin.mode === newMode) return;
    const updatedTwin = {
      ...simData.twin,
      mode: newMode,
    };
    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    refreshSim(updatedTwin);
  }

  function handleToggleCurrency() {
    if (!simData) return;
    const nextCurr = simData.twin.currency === 'USD' ? 'INR' : 'USD';
    fetchDefaultTwin(simData.twin.mode, simData.twin.category, nextCurr)
      .then(setSimData)
      .catch((err) => setError(err.message));
  }

  function handleParamChange(field, numericVal) {
    if (!simData || !Number.isFinite(numericVal) || numericVal < 0) return;
    const prov = simData.twin.mode === 'running_business' ? 'ACTUAL_30D' : 'FOUNDER_ESTIMATE';
    const updatedTwin = {
      ...simData.twin,
      [field]: {
        ...simData.twin[field],
        nominal: numericVal,
        provenance: prov,
        is_unknown: false,
      },
    };
    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    refreshSim(updatedTwin);
  }

  function handleStartupCostChange(costKey, numericVal) {
    if (!simData || !Number.isFinite(numericVal) || numericVal < 0) return;
    const updatedTwin = {
      ...simData.twin,
      startup_costs: {
        ...simData.twin.startup_costs,
        [costKey]: numericVal,
      },
    };
    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    refreshSim(updatedTwin);
  }

  function handleIntakeUpdate(chatRes) {
    setAnswers(chatRes.answers);
    setHasEnoughContext(Boolean(chatRes.has_enough_context));
    setMissingContextHints(chatRes.missing_context_hints || []);
    if (chatRes.route_taken === 'path_a_direct_metrics' || chatRes.ready_for_forecast) {
      setIsForecastUnlocked(true);
    }
    refreshSim(chatRes.twin);
  }

  if (!simData) {
    return (
      <div className="page-container">
        {error ? (
          <div className="card" style={{ borderColor: '#fecaca', background: '#fef2f2', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
            <div>
              <strong>Connection Issue:</strong> {error}
            </div>
            <button type="button" className="btn-primary" onClick={loadInitial}>
              Retry
            </button>
          </div>
        ) : (
          <div className="card">Waking up VentureSim AI...</div>
        )}
      </div>
    );
  }

  return (
    <div className="app-shell">
      <TopNav
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        mode={simData.twin.mode}
        currency={simData.twin.currency}
        onToggleCurrency={handleToggleCurrency}
        isForecastUnlocked={isForecastUnlocked}
        onOpenAdmin={() => setActiveTab('admin')}
      />

      <main className="page-container">
        {error && (
          <div className="card" style={{ marginBottom: 14, borderColor: '#fecaca', background: '#fef2f2', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: 13 }}><strong>Sync Warning:</strong> {error}</span>
            <button type="button" className="btn-secondary" style={{ padding: '4px 10px', fontSize: 12 }} onClick={() => setError(null)}>
              Dismiss
            </button>
          </div>
        )}

        {activeTab === 'idea' && (
          <Screen1BusinessIdea
            simData={simData}
            answers={answers}
            showSliders={showSliders}
            setShowSliders={setShowSliders}
            isForecastUnlocked={isForecastUnlocked}
            hasEnoughContext={hasEnoughContext}
            missingContextHints={missingContextHints}
            onUnlockNumbers={() => setIsForecastUnlocked(true)}
            onFinishAndBuild={() => {
              setIsForecastUnlocked(true);
              setShowSliders(true);
              setActiveTab('forecast');
            }}
            onModeChange={handleModeChange}
            onParamChange={handleParamChange}
            onStartupCostChange={handleStartupCostChange}
            onIntakeUpdate={handleIntakeUpdate}
            onNavigateTab={(tab) => {
              setIsForecastUnlocked(true);
              setActiveTab(tab);
            }}
          />
        )}

        {activeTab === 'forecast' && (
          <Screen2ProfitForecast
            simData={simData}
            onBackToIdea={() => setActiveTab('idea')}
            onGoToLeaks={() => setActiveTab('leaks')}
          />
        )}

        {activeTab === 'leaks' && (
          <Screen3CashLeaks
            simData={simData}
            onGoToForecast={() => setActiveTab('forecast')}
            onGoToFix={() => setActiveTab('fix')}
          />
        )}

        {activeTab === 'fix' && (
          <Screen4WhatToFix
            simData={simData}
            onSwitchToRunningMode={() => handleModeChange('running_business')}
            onObservationApplied={(updatedSim) => setSimData(updatedSim)}
          />
        )}

        {activeTab === 'admin' && (
          <AdminQuestionEditor onExit={() => setActiveTab('idea')} />
        )}
      </main>
    </div>
  );
}
