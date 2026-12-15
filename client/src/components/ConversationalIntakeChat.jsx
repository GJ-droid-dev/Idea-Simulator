import React, { useEffect, useRef, useState } from 'react';
import {
  Sparkles,
  ArrowUp,
  ChevronDown,
  ChevronUp,
  Unlock,
  TrendingUp,
  Droplets,
  Wrench,
  History,
  MessageSquarePlus,
} from 'lucide-react';
import { postChatIntake } from '../api';

const STARTERS = [
  'I want to start a natural skincare brand in India',
  "I'm launching an organic activewear brand on TikTok with $85 leggings",
  'I run a home decor online store and want to grow my profits',
];

export default function ConversationalIntakeChat({
  twin,
  answers,
  answerSources,
  inferredAnswers,
  messages,
  setMessages,
  progress,
  setProgress,
  onIntakeUpdate,
  showSliders,
  setShowSliders,
  isForecastUnlocked,
  hasEnoughContext,
  missingContextHints,
  onUnlockNumbers,
  onFinishAndBuild,
  onOpenHistory,
  onNewChat,
  onNavigateTab,
  chatSectionRef,
  chatInputRef,
}) {
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [multiSelection, setMultiSelection] = useState([]);
  // Typed answers for numeric questions, cleared once the turn is sent.
  const [numericDraft, setNumericDraft] = useState('');
  const currencySymbol = twin?.currency === 'USD' ? '$' : '\u20b9';
  // The server knows how many questions apply to this founder (it varies with
  // currency) and how many stages exist, so neither is hardcoded here.
  const [questionTotal, setQuestionTotal] = useState(0);
  const [stageTotal, setStageTotal] = useState(0);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  async function sendTurn({ messageText = '', questionId = null, optionIds = [], revisitQuestionId = null }) {
    setLoading(true);
    try {
      const nextMessages = [...messages];
      if (messageText) {
        nextMessages.push({ role: 'user', text: messageText });
      } else if (optionIds.length > 0) {
        const lastCard = [...messages].reverse().find((m) => m.card)?.card;
        const labels = lastCard
          ? lastCard.options.filter((o) => optionIds.includes(o.id)).map((o) => o.label).join(', ')
          : optionIds.join(', ');
        nextMessages.push({ role: 'user', text: labels });
      }
      setMessages(nextMessages);

      const res = await postChatIntake({
        message: messageText,
        selected_question_id: questionId,
        selected_option_ids: optionIds,
        answers,
        answer_sources: answerSources || {},
        revisit_question_id: revisitQuestionId,
        current_twin: twin,
        already_unlocked: isForecastUnlocked,
      });

      const unlockedNow = res.route_taken === 'path_a_direct_metrics' || res.ready_for_forecast;
      setProgress(res.progress_pct || (unlockedNow ? 100 : 20));
      if (res.total_questions) setQuestionTotal(res.total_questions);
      if (res.total_stages) setStageTotal(res.total_stages);
      setMessages([
        ...nextMessages,
        {
          role: 'bot',
          text: res.assistant_message,
          card: res.next_card,
          unlockedNow: unlockedNow && !isForecastUnlocked,
        },
      ]);
      setMultiSelection([]);
      setNumericDraft('');
      onIntakeUpdate(res);

      if (unlockedNow && !isForecastUnlocked) {
        setShowSliders(true);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'bot',
          text: `I hit a brief connection snag (${err.message}). Try sending that again or tap Add Numbers below.`,
          card: null,
          unlockedNow: false,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput('');
    sendTurn({ messageText: text });
  }

  function handleOptionClick(card, opt) {
    if (loading) return;
    if (card.selection_type === 'multi_choice') {
      setMultiSelection((prev) =>
        prev.includes(opt.id) ? prev.filter((x) => x !== opt.id) : [...prev, opt.id]
      );
    } else {
      sendTurn({ questionId: card.question_id, optionIds: [opt.id] });
    }
  }

  const latestBotCard = [...messages].reverse().find((m) => m.role === 'bot')?.card;
  const answeredCount = Object.keys(answers || {}).length;

  return (
    <section ref={chatSectionRef} className="genai-shell" aria-label="VentureSim AI Strategist Chat">
      {/* Subtle Gen-AI Top Bar */}
      <div className="genai-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div className="genai-avatar">
            <Sparkles size={15} color="#ffffff" />
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 14 }}>VentureSim AI</div>
            <div className="text-muted" style={{ fontSize: 11.5 }}>
              {isForecastUnlocked
                ? 'Model ready · Ask follow-up questions or adjust numbers anytime'
                : 'Quick guided discovery to calibrate your business model'}
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn-secondary" style={{ padding: '5px 10px', fontSize: 12 }} onClick={onOpenHistory}>
            <History size={13} /> History
          </button>
          <button type="button" className="btn-secondary" style={{ padding: '5px 10px', fontSize: 12 }} onClick={onNewChat}>
            <MessageSquarePlus size={13} /> New Chat
          </button>
        </div>
      </div>

      {!isForecastUnlocked && (
        <div className="intake-progress">
          <div className="intake-progress-meta">
            <span className="intake-progress-stage">
              {latestBotCard
                ? `${latestBotCard.stage_title}${stageTotal ? ` · stage ${latestBotCard.stage} of ${stageTotal}` : ''}`
                : 'Tell us about your idea to begin'}
            </span>
            <span className="intake-progress-count">
              {/* The total arrives with a reply, so a reloaded conversation
                  has none until the next answer -- show the percentage then,
                  rather than a count with nothing to measure it against. */}
              {questionTotal
                ? `${answeredCount} of ${questionTotal} answered`
                : `${progress}% complete`}
            </span>
          </div>
          <div
            className="intake-progress-track"
            role="progressbar"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Questionnaire progress"
          >
            <div className="intake-progress-fill" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}

      {/* Chat Stream */}
      <div className="genai-messages" ref={scrollRef}>
        {messages.map((m, idx) => (
          <div key={idx} className={`genai-turn ${m.role}`}>
            {m.role === 'bot' && (
              <div className="genai-avatar-sm">
                <Sparkles size={13} color="var(--brand-accent)" />
              </div>
            )}
            <div className={`genai-bubble ${m.role}`}>
              {m.text && <div style={{ whiteSpace: 'pre-wrap' }}>{m.text}</div>}

              {/* Starter prompts inside first bot welcome */}
              {idx === 0 && messages.length === 1 && (
                <div className="chip-grid" style={{ marginTop: 14 }}>
                  {STARTERS.map((s) => (
                    <button
                      key={s}
                      type="button"
                      className="genai-chip"
                      onClick={() => sendTurn({ messageText: s })}
                    >
                      <Sparkles size={12} color="var(--brand-accent)" style={{ flexShrink: 0 }} />
                      <span>{s}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Always keep the asked question text visible so past turns don't leave empty avatar rows */}
              {m.card && (
                <div className={m.text ? 'genai-options-wrap' : ''}>
                  <div style={{ fontWeight: 600, fontSize: 14, marginBottom: m.card === latestBotCard ? 10 : 0, color: '#111827' }}>
                    {m.card.prompt}
                  </div>
                  {m.card === latestBotCard && (
                    <>
                      {/* A typed figure, so a stated 600 stays 600 instead of becoming
                          the midpoint of whichever band it happens to fall in. */}
                      {m.card.selection_type === 'numeric' && (
                        <form
                          className="numeric-answer"
                          onSubmit={(e) => {
                            e.preventDefault();
                            const value = numericDraft.trim();
                            if (!value || loading) return;
                            setNumericDraft('');
                            sendTurn({ questionId: m.card.question_id, optionIds: [value] });
                          }}
                        >
                          {m.card.numeric_unit === 'currency' && (
                            <span className="numeric-answer-affix" aria-hidden="true">
                              {currencySymbol}
                            </span>
                          )}
                          <input
                            type="number"
                            inputMode="decimal"
                            className="numeric-answer-input"
                            value={numericDraft}
                            min={m.card.numeric_min ?? undefined}
                            max={m.card.numeric_max ?? undefined}
                            step={m.card.numeric_step ?? 'any'}
                            placeholder={m.card.numeric_placeholder || 'Enter a number'}
                            aria-label={m.card.prompt}
                            disabled={loading}
                            onChange={(e) => setNumericDraft(e.target.value)}
                          />
                          {m.card.numeric_unit === 'percent' && (
                            <span className="numeric-answer-affix" aria-hidden="true">
                              %
                            </span>
                          )}
                          <button
                            type="submit"
                            className="btn-primary numeric-answer-submit"
                            disabled={loading || !numericDraft.trim()}
                          >
                            Use this figure
                          </button>
                        </form>
                      )}

                      {/* What the app worked out by itself. Shown because an inferred
                          answer used to be invisible and permanent: seven questions could
                          be answered from one sentence and a wrong guess could not be
                          corrected, because an answered question is never asked again. */}
                      {inferredAnswers && inferredAnswers.length > 0 && (
                        <div className="inferred-panel">
                          <p className="inferred-panel-title">
                            From what you've told me, I've taken these as read. Tap any one to
                            change it.
                          </p>
                          <ul className="inferred-list">
                            {inferredAnswers.map((item) => (
                              <li key={item.question_id}>
                                <button
                                  type="button"
                                  className="inferred-item"
                                  disabled={loading}
                                  title={item.prompt}
                                  onClick={() =>
                                    sendTurn({ revisitQuestionId: item.question_id })
                                  }
                                >
                                  <span className="inferred-item-value">{item.label}</span>
                                  <span className="inferred-item-prompt">{item.prompt}</span>
                                </button>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      <div className="chip-grid" style={{ marginTop: 0 }}>
                        {m.card.options.map((opt) => {
                          const isSelected = multiSelection.includes(opt.id);
                          return (
                            <button
                              key={opt.id}
                              type="button"
                              disabled={loading}
                              className={`genai-chip ${isSelected ? 'selected' : ''} ${opt.is_not_sure ? 'not-sure' : ''}`}
                              onClick={() => handleOptionClick(m.card, opt)}
                            >
                              {opt.label}
                            </button>
                          );
                        })}
                      </div>

                      {m.card.selection_type === 'multi_choice' && multiSelection.length > 0 && (
                        <div style={{ marginTop: 10 }}>
                          <button
                            type="button"
                            className="btn-primary"
                            style={{ padding: '7px 14px', fontSize: 12.5, borderRadius: 99 }}
                            onClick={() =>
                              sendTurn({ questionId: m.card.question_id, optionIds: multiSelection })
                            }
                          >
                            Continue ({multiSelection.length} selected)
                          </button>
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}

              {/* End-of-chat unlock card opening the other 3 pages */}
              {m.unlockedNow && (
                <div className="unlock-banner">
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 13.5, color: '#065f46', marginBottom: 8 }}>
                    <Unlock size={15} />
                    All 3 analysis pages are now unlocked:
                  </div>
                  <div className="chip-grid" style={{ marginTop: 0 }}>
                    <button type="button" className="genai-chip" onClick={() => onNavigateTab('forecast')}>
                      <TrendingUp size={13} color="var(--brand-accent)" /> Profit Forecast
                    </button>
                    <button type="button" className="genai-chip" onClick={() => onNavigateTab('leaks')}>
                      <Droplets size={13} color="#dc2626" /> Cash Leaks
                    </button>
                    <button type="button" className="genai-chip" onClick={() => onNavigateTab('fix')}>
                      <Wrench size={13} color="#0e9f6e" /> What to Fix
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="genai-turn bot">
            <div className="genai-avatar-sm">
              <Sparkles size={13} color="var(--brand-accent)" />
            </div>
            <div className="genai-bubble bot">
              <div className="typing-dots" aria-label="Thinking">
                <span /><span /><span />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Rounded Gen-AI Prompt Composer (remains open continuously until refresh) */}
      <form className="genai-composer" onSubmit={handleSubmit}>
        <input
          ref={chatInputRef}
          className="genai-input"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            isForecastUnlocked
              ? 'Ask a follow-up question or tweak numbers (e.g., "What if price is $95?")...'
              : 'Ask anything or describe your business idea / 30-day store metrics...'
          }
          disabled={loading}
        />
        <button
          type="submit"
          className="genai-send-btn"
          disabled={loading || !input.trim()}
          aria-label="Send message"
        >
          <ArrowUp size={17} />
        </button>
      </form>

      {/* Footer actions below chat: Finish & Build early + Add Numbers */}
      <div className="genai-footer">
        <span className="text-muted" style={{ fontSize: 12 }}>
          {isForecastUnlocked
            ? 'Chat stays open—keep testing what-if changes or review your summary below.'
            : hasEnoughContext
              ? 'Enough context gathered! Continue refining or finish now to build your 3 forecast pages.'
              : missingContextHints?.length
                ? `Still needed for auto-build: ${missingContextHints.join(', ')}`
                : 'Answer the quick questions above to unlock the 3 forecast pages.'}
        </span>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {hasEnoughContext && !isForecastUnlocked && (
            <button
              type="button"
              className="btn-primary"
              style={{ padding: '7px 16px', fontSize: 12.5, borderRadius: 99 }}
              onClick={onFinishAndBuild}
            >
              Finish Chat &amp; Build Forecast →
            </button>
          )}
          <button
            type="button"
            className="btn-secondary"
            style={{ padding: '7px 14px', fontSize: 12.5, fontWeight: 600, borderRadius: 99 }}
            onClick={() => {
              onUnlockNumbers();
              setShowSliders(!showSliders);
            }}
          >
            {showSliders ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            {showSliders ? 'Hide Numbers' : 'Add Numbers'}
          </button>
        </div>
      </div>
    </section>
  );
}
