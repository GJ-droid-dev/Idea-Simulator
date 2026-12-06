import React, { useEffect, useState } from 'react';
import { fetchDefaultTwin, runSimulation } from './api';
import TopNav from './components/TopNav';
import Screen1BusinessIdea from './components/Screen1BusinessIdea';
import Screen2ProfitForecast from './components/Screen2ProfitForecast';
import Screen3CashLeaks from './components/Screen3CashLeaks';
import Screen4WhatToFix from './components/Screen4WhatToFix';

export default function App() {
  const [activeTab, setActiveTab] = useState('idea');
  const [simData, setSimData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [showSliders, setShowSliders] = useState(false); // Collapsed by default until chat supplies context
  const [isForecastUnlocked, setIsForecastUnlocked] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchDefaultTwin('new_idea', 'Apparel', 'USD')
      .then(setSimData)
      .catch((err) => setError(err.message));
  }, []);

  async function refreshSim(updatedTwin) {
    try {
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
    // Optimistic instant UI switch (0ms) before background API recalculation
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
    if (!simData || Number.isNaN(numericVal)) return;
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
    refreshSim(updatedTwin);
  }

  function handleStartupCostChange(costKey, numericVal) {
    if (!simData || Number.isNaN(numericVal)) return;
    const updatedTwin = {
      ...simData.twin,
      startup_costs: {
        ...simData.twin.startup_costs,
        [costKey]: numericVal,
      },
    };
    refreshSim(updatedTwin);
  }

  function handleIntakeUpdate(chatRes) {
    setAnswers(chatRes.answers);
    if (chatRes.route_taken === 'path_a_direct_metrics' || chatRes.ready_for_forecast) {
      setIsForecastUnlocked(true);
    }
    refreshSim(chatRes.twin);
  }

  if (error) {
    return (
      <div className="page-container">
        <div className="card" style={{ borderColor: '#fecaca', background: '#fef2f2' }}>
          <strong>Backend Connection Error:</strong> {error}. Make sure FastAPI is running on port 8000.
        </div>
      </div>
    );
  }

  if (!simData) {
    return (
      <div className="page-container">
        <div className="card">Loading VentureSim Digital Twin...</div>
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
      />

      <main className="page-container">
        {activeTab === 'idea' && (
          <Screen1BusinessIdea
            simData={simData}
            answers={answers}
            showSliders={showSliders}
            setShowSliders={setShowSliders}
            isForecastUnlocked={isForecastUnlocked}
            onUnlockNumbers={() => setIsForecastUnlocked(true)}
            onModeChange={handleModeChange}
            onParamChange={handleParamChange}
            onStartupCostChange={handleStartupCostChange}
            onIntakeUpdate={handleIntakeUpdate}
            onGoToForecast={() => setActiveTab('forecast')}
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
      </main>
    </div>
  );
}
