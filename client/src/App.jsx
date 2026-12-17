import React, { useCallback, useEffect, useRef, useState } from 'react';
import { X, History, MessageSquarePlus, Clock, Trash2 } from 'lucide-react';
import {
  deleteChatSession,
  fetchChatHistory,
  fetchChatSession,
  fetchCurrentUser,
  fetchDefaultTwin,
  logout,
  runSimulation,
  saveChatHistory,
  switchTwinCurrency,
} from './api';
import AuthScreen from './components/AuthScreen';
import TopNav from './components/TopNav';
import Screen1BusinessIdea from './components/Screen1BusinessIdea';
import ScreenOurUnderstanding from './components/ScreenOurUnderstanding';
import SimpleFindingsSummary from './components/SimpleFindingsSummary';
import ResultsOverview from './components/ResultsOverview';
import ChangePasswordDialog from './components/ChangePasswordDialog';
import Screen3CashLeaks from './components/Screen3CashLeaks';
import Screen4WhatToFix from './components/Screen4WhatToFix';
import AdminConsole from './components/AdminConsole';

// Long enough that a founder typing a five-digit figure sends one request rather
// than five, short enough that the numbers still feel live.
const SIM_DEBOUNCE_MS = 350;

// Keys are namespaced by account id, so two people using the same browser never
// see each other's in-progress work. The list of saved conversations is no longer
// mirrored into localStorage at all -- the server is the only place it lives, and
// it answers with the caller's own records only.
const ACTIVE_STORAGE_PREFIX = 'venturesim_active_session_v2';

function activeStorageKey(userId) {
  return `${ACTIVE_STORAGE_PREFIX}:${userId}`;
}

const INITIAL_WELCOME = [
  {
    role: 'bot',
    text: "Hey! Tell me about the business you're exploring or already running. I'll ask a few quick questions, then show you what I understood — check those numbers and the Profit Forecast, Cash Leaks, What to Fix and Summary pages open up.",
    card: null,
    unlockedNow: false,
  },
];

function loadSavedActive(userId) {
  try {
    const raw = localStorage.getItem(activeStorageKey(userId));
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

/** Drop every cached workspace, whoever it belonged to. Called on sign-out. */
function clearAllCachedWorkspaces() {
  try {
    const doomed = [];
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (key && (key.startsWith(ACTIVE_STORAGE_PREFIX) || key.startsWith('venturesim_chat_archive'))) {
        doomed.push(key);
      }
    }
    doomed.forEach((key) => localStorage.removeItem(key));
  } catch {
    /* nothing we can do, and nothing that should break sign-out */
  }
}

/**
 * The signed-in workspace. Mounted with `key={user.id}` so switching accounts
 * rebuilds it from scratch rather than inheriting the previous user's state.
 */
function Workspace({ user, onSignedOut }) {
  const saved = loadSavedActive(user.id);

  const [sessionId, setSessionId] = useState(() => saved?.sessionId || `sess_${Date.now()}`);
  const [activeTab, setActiveTab] = useState(() => saved?.activeTab || 'idea');
  const [simData, setSimData] = useState(() => saved?.simData || null);
  const [answers, setAnswers] = useState(() => saved?.answers || {});
  // Which answers the founder gave and which the app guessed, so a guess can be
  // shown back and corrected instead of quietly shaping the forecast.
  const [answerSources, setAnswerSources] = useState(() => saved?.answerSources || {});
  const [inferredAnswers, setInferredAnswers] = useState(() => saved?.inferredAnswers || []);
  // The founder has seen the numbers on Our Understanding and said they look right.
  // Until then the four result tabs stay shut, so no forecast is read before its inputs.
  const [isUnderstandingConfirmed, setIsUnderstandingConfirmed] = useState(
    () => saved?.isUnderstandingConfirmed || false,
  );
  const [messages, setMessages] = useState(() => (saved?.messages?.length ? saved.messages : INITIAL_WELCOME));
  const [progress, setProgress] = useState(() => saved?.progress || 0);
  const [showSliders, setShowSliders] = useState(() => Boolean(saved?.showSliders));
  const [isForecastUnlocked, setIsForecastUnlocked] = useState(() => Boolean(saved?.isForecastUnlocked));
  const [hasEnoughContext, setHasEnoughContext] = useState(() => Boolean(saved?.hasEnoughContext));
  const [missingContextHints, setMissingContextHints] = useState(() => saved?.missingContextHints || []);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [passwordOpen, setPasswordOpen] = useState(false);
  const [adminOpen, setAdminOpen] = useState(false);
  const [historySessions, setHistorySessions] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState(null);
  const [error, setError] = useState(null);

  // A session can expire mid-visit. When the server says 401, drop back to the
  // sign-in screen instead of silently failing every later request.
  const handleApiError = useCallback(
    (err) => {
      if (err?.status === 401) {
        onSignedOut();
        return true;
      }
      return false;
    },
    [onSignedOut]
  );

  function loadInitial() {
    setError(null);
    fetchDefaultTwin('new_idea', 'Apparel', 'INR')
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
        answerSources,
        inferredAnswers,
        isUnderstandingConfirmed,
        messages,
        progress,
        showSliders,
        isForecastUnlocked,
        hasEnoughContext,
        missingContextHints,
      };
      localStorage.setItem(activeStorageKey(user.id), JSON.stringify(stateToSave));

      // Persist to the account once the founder has actually said something.
      // The server stamps the owner from the session cookie, so the record is
      // only ever readable by this account.
      if (messages.length > 1) {
        const firstUserMsg = messages.find((m) => m.role === 'user')?.text || simData.twin.venture_name;
        const record = {
          session_id: sessionId,
          title: firstUserMsg.slice(0, 60),
          updated_at: new Date().toISOString(),
          messages,
          answers,
          answer_sources: answerSources,
          twin: simData.twin,
          is_forecast_unlocked: isForecastUnlocked,
          has_enough_context: hasEnoughContext,
          progress,
        };
        saveChatHistory(record).catch(handleApiError);
      }
    } catch {
      // ignore quota issues
    }
  }, [sessionId, activeTab, simData, answers, answerSources, inferredAnswers, isUnderstandingConfirmed, messages, progress, showSliders, isForecastUnlocked, hasEnoughContext, missingContextHints]);

  function openHistoryDrawer() {
    setHistoryOpen(true);
    setHistoryLoading(true);
    setHistoryError(null);
    fetchChatHistory()
      .then((mine) => setHistorySessions(Array.isArray(mine) ? mine : []))
      .catch((err) => {
        if (!handleApiError(err)) {
          setHistoryError("We couldn't load your saved conversations just now.");
        }
      })
      .finally(() => setHistoryLoading(false));
  }

  async function handleDeleteSession(sessionIdToDelete, event) {
    event.stopPropagation();
    try {
      await deleteChatSession(sessionIdToDelete);
      setHistorySessions((prev) => prev.filter((s) => s.session_id !== sessionIdToDelete));
      if (sessionIdToDelete === sessionId) handleNewChat();
    } catch (err) {
      if (!handleApiError(err)) {
        setHistoryError("We couldn't delete that conversation just now.");
      }
    }
  }

  function handleNewChat() {
    setSessionId(`sess_${Date.now()}`);
    setMessages(INITIAL_WELCOME);
    setAnswers({});
    setAnswerSources({});
    setInferredAnswers([]);
    setIsUnderstandingConfirmed(false);
    setProgress(0);
    setShowSliders(false);
    setIsForecastUnlocked(false);
    setHasEnoughContext(false);
    setMissingContextHints([]);
    setActiveTab('idea');
    fetchDefaultTwin('new_idea', 'Apparel', 'INR')
      .then(setSimData)
      .catch((err) => setError(err.message));
  }

  /**
   * Reopen one of this account's saved conversations and keep building on it.
   * The list only carries summaries, so the full transcript is fetched here --
   * and the server will only hand it over to its owner.
   */
  async function handleRestoreSession(summary) {
    setHistoryError(null);
    let sess;
    try {
      sess = await fetchChatSession(summary.session_id);
    } catch (err) {
      if (!handleApiError(err)) {
        setHistoryError("We couldn't reopen that conversation. Please try again.");
      }
      return;
    }

    setSessionId(sess.session_id);
    setMessages(sess.messages?.length ? sess.messages : INITIAL_WELCOME);
    setAnswers(sess.answers || {});
    setAnswerSources(sess.answer_sources || {});
    setInferredAnswers([]);
    setProgress(sess.progress || 0);
    setIsForecastUnlocked(Boolean(sess.is_forecast_unlocked));
    setHasEnoughContext(Boolean(sess.has_enough_context));
    setShowSliders(Boolean(sess.is_forecast_unlocked));
    setActiveTab('idea');
    setHistoryOpen(false);
    if (sess.twin) {
      runSimulation(sess.twin).then(setSimData).catch(handleApiError);
    }
  }

  async function handleSignOut() {
    try {
      await logout();
    } catch {
      /* the cookie is cleared server-side on any successful call; carry on */
    }
    onSignedOut();
  }

  // Re-simulating is a round trip, and it used to be fired on every keystroke.
  // Typing "50115" sent five of them, each replacing the whole result set, and
  // the replies did not have to come back in the order they went out: a late
  // answer for "5" would land on top of the answer for "50115" and the figures
  // would visibly jump about. Two things fix it - wait for a pause in the
  // typing, and ignore any reply that is not the newest one asked for.
  const simSeq = useRef(0);
  const simTimer = useRef(null);

  const runSimNow = useCallback(async (updatedTwin) => {
    const seq = ++simSeq.current;
    try {
      const nextSim = await runSimulation(updatedTwin);
      if (seq !== simSeq.current) return; // a newer edit has already been sent
      setError(null);
      setSimData(nextSim);
    } catch (err) {
      if (seq !== simSeq.current) return;
      setError(err.message);
    }
  }, []);

  function refreshSim(updatedTwin) {
    // Bump the sequence at once, so a reply already in flight for an older
    // value cannot land while we are waiting out the pause.
    simSeq.current += 1;
    if (simTimer.current) clearTimeout(simTimer.current);
    simTimer.current = setTimeout(() => runSimNow(updatedTwin), SIM_DEBOUNCE_MS);
  }

  useEffect(() => () => { if (simTimer.current) clearTimeout(simTimer.current); }, []);

  function handleModeChange(newMode) {
    if (!simData || simData.twin.mode === newMode) return;
    const updatedTwin = { ...simData.twin, mode: newMode };
    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    refreshSim(updatedTwin);
  }

  function handleToggleCurrency() {
    if (!simData) return;
    const nextCurr = simData.twin.currency === 'USD' ? 'INR' : 'USD';
    switchTwinCurrency(simData.twin, nextCurr, answers)
      .then(setSimData)
      .catch((err) => setError(err.message));
  }

  function handleParamChange(field, value) {
    if (!simData) return;
    if (typeof value === 'number' && (!Number.isFinite(value) || value < 0)) return;
    const twin = simData.twin;
    const current = twin[field];
    const isBool = typeof current === 'boolean';
    const isScalar = typeof current === 'number' || isBool;
    const nextAssumed = (twin.assumed_fields || []).filter((f) => f !== field);

    let updatedTwin = {
      ...twin,
      assumed_fields: nextAssumed,
      [field]: isScalar
        ? value
        : {
            ...(current || {}),
            nominal: value,
            provenance: 'FOUNDER_ESTIMATE',
            is_unknown: false,
          },
    };

    const computeExGst = (t) => {
      const aov = t.average_order_value?.nominal || 1;
      const codRatio = t.is_physical === false ? 0 : (t.cod_ratio || 0);
      const disc = Math.min(0.8, (t.discount_rate_pct || 0) + (1 - codRatio) * (t.prepaid_discount_pct || 0));
      const netPrice = aov * (1 - disc);
      const gst = t.gst_rate_pct || 0;
      return Math.max(1, gst > 0 && t.price_includes_gst !== false ? netPrice / (1 + gst) : netPrice);
    };

    if (field === 'landed_unit_cost') {
      const exGst = computeExGst(updatedTwin);
      const share = Math.max(0.01, Math.min(0.95, value / exGst));
      updatedTwin.landed_unit_cost = {
        ...(twin.landed_unit_cost || { min_val: value * 0.85, max_val: value * 1.15 }),
        nominal: value,
        min_val: Number((value * 0.85).toFixed(2)),
        max_val: Number((value * 1.15).toFixed(2)),
        provenance: 'FOUNDER_ESTIMATE',
        source_note: 'Landed unit cost you entered',
        is_unknown: false,
      };
      updatedTwin.landed_cost_breakdown = {
        base_product_cost: Number(value.toFixed(2)),
        inbound_freight_per_unit: 0,
        customs_duty_per_unit: 0,
        packaging_kitting_per_unit: 0,
      };
      updatedTwin.cogs_percentage = {
        ...twin.cogs_percentage,
        nominal: Number(share.toFixed(4)),
        provenance: 'FOUNDER_ESTIMATE',
        is_unknown: false,
      };
    } else if (field === 'cogs_percentage') {
      const exGst = computeExGst(updatedTwin);
      const lcVal = Number((exGst * value).toFixed(2));
      updatedTwin.landed_unit_cost = {
        ...(twin.landed_unit_cost || {}),
        nominal: lcVal,
        min_val: Number((lcVal * 0.85).toFixed(2)),
        max_val: Number((lcVal * 1.15).toFixed(2)),
        provenance: 'FOUNDER_ESTIMATE',
        source_note: 'Derived from COGS %',
        is_unknown: false,
      };
    } else if (
      ['average_order_value', 'gst_rate_pct', 'discount_rate_pct', 'prepaid_discount_pct', 'price_includes_gst'].includes(field) &&
      updatedTwin.landed_unit_cost
    ) {
      const exGst = computeExGst(updatedTwin);
      const share = Math.max(0.01, Math.min(0.95, updatedTwin.landed_unit_cost.nominal / exGst));
      updatedTwin.cogs_percentage = {
        ...updatedTwin.cogs_percentage,
        nominal: Number(share.toFixed(4)),
      };
    }

    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    refreshSim(updatedTwin);
  }

  function handleLandedBreakdownChange(partKey, numericVal) {
    if (!simData || !Number.isFinite(numericVal) || numericVal < 0) return;
    const twin = simData.twin;
    const curBreakdown = twin.landed_cost_breakdown || {
      base_product_cost: twin.landed_unit_cost?.nominal || 0,
      inbound_freight_per_unit: 0,
      customs_duty_per_unit: 0,
      packaging_kitting_per_unit: 0,
    };
    const nextBreakdown = { ...curBreakdown, [partKey]: numericVal };
    const totalLanded =
      (nextBreakdown.base_product_cost || 0) +
      (nextBreakdown.inbound_freight_per_unit || 0) +
      (nextBreakdown.customs_duty_per_unit || 0) +
      (nextBreakdown.packaging_kitting_per_unit || 0);
    const aov = twin.average_order_value?.nominal || 1;
    const codRatio = twin.is_physical === false ? 0 : (twin.cod_ratio || 0);
    const disc = Math.min(0.8, (twin.discount_rate_pct || 0) + (1 - codRatio) * (twin.prepaid_discount_pct || 0));
    const netPrice = aov * (1 - disc);
    const gst = twin.gst_rate_pct || 0;
    const exGst = Math.max(1, gst > 0 && twin.price_includes_gst !== false ? netPrice / (1 + gst) : netPrice);
    const share = Math.max(0.01, Math.min(0.95, totalLanded / exGst));

    const updatedTwin = {
      ...twin,
      landed_cost_breakdown: nextBreakdown,
      landed_unit_cost: {
        ...(twin.landed_unit_cost || {}),
        nominal: Number(totalLanded.toFixed(2)),
        min_val: Number((totalLanded * 0.85).toFixed(2)),
        max_val: Number((totalLanded * 1.15).toFixed(2)),
        provenance: 'FOUNDER_ESTIMATE',
        source_note: 'Sum of landed unit cost breakdown',
        is_unknown: false,
      },
      cogs_percentage: {
        ...twin.cogs_percentage,
        nominal: Number(share.toFixed(4)),
        provenance: 'FOUNDER_ESTIMATE',
        is_unknown: false,
      },
    };
    setSimData((prev) => (prev ? { ...prev, twin: updatedTwin } : prev));
    refreshSim(updatedTwin);
  }

  function handleWorkingCapitalChange(wcKey, numericVal) {
    if (!simData || !Number.isFinite(numericVal)) return;
    const twin = simData.twin;
    const updatedTwin = {
      ...twin,
      working_capital: {
        ...(twin.working_capital || {}),
        [wcKey]: numericVal,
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
    setAnswerSources(chatRes.answer_sources || {});
    setInferredAnswers(chatRes.inferred_answers || []);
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

  // Guarded on the flag as well as the state, so a stray setAdminOpen can
  // never put a founder in front of the console. The server checks it again.
  if (adminOpen && user?.is_admin) {
    return (
      <div className="app-shell">
        <main className="page-container">
          <AdminConsole currentUser={user} onExit={() => setAdminOpen(false)} />
        </main>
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
        isUnderstandingConfirmed={isUnderstandingConfirmed}
        hasEnoughContext={hasEnoughContext}
        user={user}
        onSignOut={handleSignOut}
        onChangePassword={() => setPasswordOpen(true)}
        onOpenAdmin={() => setAdminOpen(true)}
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
            answerSources={answerSources}
            inferredAnswers={inferredAnswers}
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
              // Finishing the questions now lands on Our Understanding. It used to go
              // straight to Profit Forecast, which is how a founder could read a profit
              // figure without ever seeing the guesses behind it.
              setIsForecastUnlocked(true);
              setShowSliders(true);
              setActiveTab('understand');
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
              setActiveTab(tab === 'forecast' && !isUnderstandingConfirmed ? 'understand' : tab);
            }}
          />
        )}

        {activeTab === 'understand' && (
          <ScreenOurUnderstanding
            simData={simData}
            onParamChange={handleParamChange}
            onStartupCostChange={handleStartupCostChange}
            onLandedBreakdownChange={handleLandedBreakdownChange}
            onWorkingCapitalChange={handleWorkingCapitalChange}
            onProfileChange={handleProfileChange}
            isConfirmed={isUnderstandingConfirmed}
            onBackToChat={() => setActiveTab('idea')}
            onConfirm={() => {
              setIsUnderstandingConfirmed(true);
              setIsForecastUnlocked(true);
              setActiveTab('forecast');
            }}
          />
        )}

        {activeTab === 'summary' && (
          <SimpleFindingsSummary
            simData={simData}
            messages={messages}
            answers={answers}
            onNavigateTab={setActiveTab}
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
            onGoToSummary={() => setActiveTab('summary')}
          />
        )}
      </main>

      {passwordOpen && (
        <ChangePasswordDialog onClose={() => setPasswordOpen(false)} />
      )}

      {/* Saved Chat History Slide-Over Drawer */}
      {historyOpen && (
        <div className="drawer-backdrop" onClick={() => setHistoryOpen(false)}>
          <div className="admin-drawer" style={{ width: 'min(420px, 100vw)' }} onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <History size={17} color="var(--brand-accent)" />
                <h2 style={{ margin: 0, fontSize: 17 }}>Your conversations</h2>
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

              {historyError && (
                <div
                  role="alert"
                  style={{
                    fontSize: 12.5,
                    color: 'var(--critical-ink)',
                    background: 'var(--crimson-soft)',
                    border: '1px solid var(--critical-ink)',
                    borderRadius: 6,
                    padding: '9px 11px',
                    marginBottom: 12,
                  }}
                >
                  {historyError}
                </div>
              )}

              {historyLoading ? (
                <div className="text-muted" style={{ fontSize: 13, textAlign: 'center', padding: 24 }}>
                  Loading your conversations…
                </div>
              ) : historySessions.length === 0 ? (
                <div className="text-muted" style={{ fontSize: 13, textAlign: 'center', padding: 24 }}>
                  Nothing saved yet. Start chatting and your progress is kept to your account
                  automatically.
                </div>
              ) : (
                <div style={{ display: 'grid', gap: 10 }}>
                  {historySessions.map((sess) => {
                    const isCurrent = sess.session_id === sessionId;
                    return (
                      <div
                        key={sess.session_id}
                        className="card-muted"
                        style={{
                          display: 'flex',
                          alignItems: 'flex-start',
                          gap: 8,
                          borderColor: isCurrent ? 'var(--brand-accent)' : 'var(--border)',
                          background: isCurrent ? 'var(--brand-accent-soft)' : 'var(--bg-muted)',
                        }}
                      >
                        <button
                          type="button"
                          onClick={() => handleRestoreSession(sess)}
                          style={{
                            flex: 1,
                            textAlign: 'left',
                            cursor: 'pointer',
                            background: 'none',
                            border: 'none',
                            padding: 0,
                            font: 'inherit',
                          }}
                        >
                          <div
                            style={{
                              fontWeight: 600,
                              fontSize: 13.5,
                              marginBottom: 4,
                              color: 'var(--text-primary)',
                            }}
                          >
                            {sess.title || 'Business Simulation Chat'}
                          </div>
                          <div
                            style={{
                              display: 'flex',
                              justifyContent: 'space-between',
                              gap: 10,
                              fontSize: 11.5,
                              color: 'var(--text-muted)',
                            }}
                          >
                            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                              <Clock size={11} />{' '}
                              {sess.updated_at ? new Date(sess.updated_at).toLocaleString() : 'Saved'}
                            </span>
                            <span>
                              {sess.is_forecast_unlocked ? 'Unlocked ✓' : `${sess.progress || 0}%`}
                            </span>
                          </div>
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: 5 }}
                          title="Delete this conversation"
                          aria-label={`Delete ${sess.title || 'this conversation'}`}
                          onClick={(event) => handleDeleteSession(sess.session_id, event)}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Reads the verification token out of the URL. Pure on purpose: StrictMode
 * double-invokes a useState initializer, so anything that consumed the token
 * here would hand back null the second time and verification would never run.
 * Clearing the address bar is the effect's job, below.
 */
function readVerifyTokenFromUrl() {
  try {
    return new URLSearchParams(window.location.search).get('verify') || null;
  } catch {
    return null;
  }
}

/**
 * Takes the token back out of the address bar, so a single-use link is not
 * left sitting in history or in a copy-pasted URL. Safe to run twice.
 */
function stripVerifyTokenFromUrl() {
  try {
    const params = new URLSearchParams(window.location.search);
    if (!params.has('verify')) return;
    params.delete('verify');
    const query = params.toString();
    window.history.replaceState(
      {},
      '',
      `${window.location.pathname}${query ? `?${query}` : ''}${window.location.hash}`
    );
  } catch {
    /* a URL we cannot rewrite is not worth failing the sign-in over */
  }
}

/**
 * The auth gate. Nothing in the app renders until we know who the caller is:
 * saved business ideas are private, so there is no anonymous mode to fall back
 * to. An account that has not confirmed its email gets the confirm screen.
 */
export default function App() {
  const [verifyToken] = useState(readVerifyTokenFromUrl);
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);

  // The token is held in state above; the address bar is cleaned up here so
  // the read stays pure.
  useEffect(() => {
    if (verifyToken) stripVerifyTokenFromUrl();
  }, [verifyToken]);

  useEffect(() => {
    let active = true;
    fetchCurrentUser()
      .then((me) => {
        if (active) setUser(me);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setChecking(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSignedOut = useCallback(() => {
    clearAllCachedWorkspaces();
    setUser(null);
  }, []);

  const handleAuthenticated = useCallback((me) => {
    setUser(me);
  }, []);

  if (checking && !verifyToken) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <div className="auth-sub" style={{ margin: 0 }}>Waking up VentureSim…</div>
        </div>
      </div>
    );
  }

  if (!user || !user.email_verified) {
    return (
      <AuthScreen
        verifyToken={verifyToken}
        unverifiedUser={user && !user.email_verified ? user : null}
        onAuthenticated={handleAuthenticated}
        onSignedOut={handleSignedOut}
      />
    );
  }

  return <Workspace key={user.id} user={user} onSignedOut={handleSignedOut} />;
}
