import React, { useEffect, useState } from 'react';
import { X, History, MessageSquarePlus, Clock } from 'lucide-react';
import { fetchChatHistory, fetchDefaultTwin, runSimulation, saveChatHistory } from './api';
import TopNav from './components/TopNav';
import Screen1BusinessIdea from './components/Screen1BusinessIdea';
import ResultsOverview from './components/ResultsOverview';
import BusinessIdeaSummary from './components/BusinessIdeaSummary';
import Screen3CashLeaks from './components/Screen3CashLeaks';
import Screen4WhatToFix from './components/Screen4WhatToFix';
import AdminQuestionEditor from './components/AdminQuestionEditor';

const ACTIVE_STORAGE_KEY = 'venturesim_active_session_v1';
const ARCHIVE_STORAGE_KEY = 'venturesim_chat_archive_v1';

const INITIAL_WELCOME = [
  {
    role: 'bot',
    text: "Hey! Tell me about the business you're exploring or already running. I'll ask a few quick questions—and once we wrap up, I'll unlock your Profit Forecast, Cash Leaks, and What to Fix pages.",
    card: null,
    unlockedNow: false,
  },
];

function loadSavedActive() {
  try {
    const raw = localStorage.getItem(ACTIVE_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function loadLocalArchive() {
  try {
    const raw = localStorage.getItem(ARCHIVE_STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export default function App() {
  const saved = loadSavedActive();

  const [sessionId, setSessionId] = useState(() => saved?.sessionId || `sess_${Date.now()}`);
  const [activeTab, setActiveTab] = useState(() => saved?.activeTab || 'idea');
  const [simData, setSimData] = useState(() => saved?.simData || null);
  const [answers, setAnswers] = useState(() => saved?.answers || {});
  const [messages, setMessages] = useState(() => (saved?.messages?.length ? saved.messages : INITIAL_WELCOME));
  const [progress, setProgress] = useState(() => saved?.progress || 0);
  const [showSliders, setShowSliders] = useState(() => Boolean(saved?.showSliders));
  const [isForecastUnlocked, setIsForecastUnlocked] = useState(() => Boolean(saved?.isForecastUnlocked));
  const [hasEnoughContext, setHasEnoughContext] = useState(() => Boolean(saved?.hasEnoughContext));
  const [missingContextHints, setMissingContextHints] = useState(() => saved?.missingContextHints || []);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [chatArchive, setChatArchive] = useState(() => loadLocalArchive());
  const [error, setError] = useState(null);

  function loadInitial() {
    setError(null);
    fetchDefaultTwin('new_idea', 'Apparel', 'USD')
      .then((res) => setSimData(res))
      .catch((err) => setError(err.message));
  }

  useEffect(() => {
    if (!simData) {
      loadInitial();
    } else {
      // Refresh simulation calculations on reload so plain_summary & latest engine stay fresh
      runSimulation(simData.twin)
        .then(setSimData)
        .catch(() => {});
    }
  }, []);

  // Automatically persist active session to localStorage so refresh reloads last active chat
  useEffect(() => {
    if (!simData) return;
    try {
      const stateToSave = {
        sessionId,
        activeTab,
        simData,
        answers,
        messages,
        progress,
        showSliders,
        isForecastUnlocked,
        hasEnoughContext,
        missingContextHints,
      };
      localStorage.setItem(ACTIVE_STORAGE_KEY, JSON.stringify(stateToSave));

      // Also keep archive updated once user has interacted (> 1 message)
      if (messages.length > 1) {
        const firstUserMsg = messages.find((m) => m.role === 'user')?.text || simData.twin.venture_name;
        const record = {
          session_id: sessionId,
          title: firstUserMsg.slice(0, 60),
          updated_at: new Date().toISOString(),
          messages,
          answers,
          twin: simData.twin,
          is_forecast_unlocked: isForecastUnlocked,
          has_enough_context: hasEnoughContext,
          progress,
        };
        setChatArchive((prev) => {
          const next = [record, ...prev.filter((x) => x.session_id !== sessionId)].slice(0, 20);
          localStorage.setItem(ARCHIVE_STORAGE_KEY, JSON.stringify(next));
          return next;
        });
        saveChatHistory(record).catch(() => {});
      }
    } catch {
      // ignore quota issues
    }
  }, [sessionId, activeTab, simData, answers, messages, progress, showSliders, isForecastUnlocked, hasEnoughContext, missingContextHints]);

  function openHistoryDrawer() {
    setHistoryOpen(true);
    fetchChatHistory()
      .then((remote) => {
        if (Array.isArray(remote) && remote.length > 0) {
          setChatArchive((prev) => {
            const byId = new Map(prev.map((p) => [p.session_id, p]));
            remote.forEach((r) => byId.set(r.session_id, r));
            return Array.from(byId.values()).sort((a, b) => (b.updated_at || '').localeCompare(a.updated_at || ''));
          });
        }
      })
      .catch(() => {});
  }

  function handleNewChat() {
    setSessionId(`sess_${Date.now()}`);
    setMessages(INITIAL_WELCOME);
    setAnswers({});
    setProgress(0);
    setShowSliders(false);
    setIsForecastUnlocked(false);
    setHasEnoughContext(false);
    setMissingContextHints([]);
    setActiveTab('idea');
    fetchDefaultTwin('new_idea', 'Apparel', 'USD')
      .then(setSimData)
      .catch((err) => setError(err.message));
  }

  function handleRestoreSession(sess) {
    setSessionId(sess.session_id);
    setMessages(sess.messages?.length ? sess.messages : INITIAL_WELCOME);
    setAnswers(sess.answers || {});
    setProgress(sess.progress || 0);
    setIsForecastUnlocked(Boolean(sess.is_forecast_unlocked));
    setHasEnoughContext(Boolean(sess.has_enough_context));
    setShowSliders(Boolean(sess.is_forecast_unlocked));
    setActiveTab('idea');
    setHistoryOpen(false);
    if (sess.twin) {
      runSimulation(sess.twin).then(setSimData).catch(() => {});
    }
  }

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
    const updatedTwin = { ...simData.twin, mode: newMode };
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

  function handleProfileChange(fields) {
    if (!simData) return;
    const updatedTwin = { ...simData.twin, ...fields };
    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    // Category and geography pick different benchmarks, so this has to re-run.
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
            <div><strong>Connection Issue:</strong> {error}</div>
            <button type="button" className="btn-primary" onClick={loadInitial}>Retry</button>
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
            messages={messages}
            setMessages={setMessages}
            progress={progress}
            setProgress={setProgress}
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
            onOpenHistory={openHistoryDrawer}
            onNewChat={handleNewChat}
            onModeChange={handleModeChange}
            onParamChange={handleParamChange}
            onStartupCostChange={handleStartupCostChange}
            onIntakeUpdate={handleIntakeUpdate}
            onProfileChange={handleProfileChange}
            onNavigateTab={(tab) => {
              setIsForecastUnlocked(true);
              setActiveTab(tab);
            }}
          />
        )}

        {activeTab === 'forecast' && (
          <ResultsOverview
            simData={simData}
            onBackToIdea={() => setActiveTab('idea')}
            onSeeLeaks={() => setActiveTab('leaks')}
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

      {/* Saved Chat History Slide-Over Drawer */}
      {historyOpen && (
        <div className="drawer-backdrop" onClick={() => setHistoryOpen(false)}>
          <div className="admin-drawer" style={{ width: 'min(420px, 100vw)' }} onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <History size={17} color="#0b41c5" />
                <h2 style={{ margin: 0, fontSize: 17 }}>Chat History</h2>
              </div>
              <button type="button" className="btn-secondary" style={{ padding: 6 }} onClick={() => setHistoryOpen(false)}>
                <X size={16} />
              </button>
            </div>
            <div className="drawer-body">
              <button
                type="button"
                className="btn-primary"
                style={{ width: '100%', marginBottom: 14 }}
                onClick={() => {
                  handleNewChat();
                  setHistoryOpen(false);
                }}
              >
                <MessageSquarePlus size={15} /> Start New Chat Session
              </button>

              {chatArchive.length === 0 ? (
                <div className="text-muted" style={{ fontSize: 13, textAlign: 'center', padding: 24 }}>
                  No saved chat sessions yet. Start chatting to save your progress automatically.
                </div>
              ) : (
                <div style={{ display: 'grid', gap: 10 }}>
                  {chatArchive.map((sess) => (
                    <button
                      key={sess.session_id}
                      type="button"
                      onClick={() => handleRestoreSession(sess)}
                      className="card-muted"
                      style={{
                        textAlign: 'left',
                        cursor: 'pointer',
                        borderColor: sess.session_id === sessionId ? '#0b41c5' : '#dfe4ec',
                        background: sess.session_id === sessionId ? '#eef4ff' : '#f8fafc',
                      }}
                    >
                      <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 4, color: '#111827' }}>
                        {sess.title || 'Business Simulation Chat'}
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11.5, color: '#6b7280' }}>
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                          <Clock size={11} /> {sess.updated_at ? new Date(sess.updated_at).toLocaleString() : 'Saved'}
                        </span>
                        <span>{sess.is_forecast_unlocked ? 'Unlocked ✓' : `${sess.progress || 0}%`}</span>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
