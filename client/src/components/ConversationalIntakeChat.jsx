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

/* The examples are the first thing a founder reads, and whichever they tap decides how
   much the app knows before it asks anything. The old three gave it very little - one
   named no channel and no price, another was priced in dollars while the toggle said
   INR - so the model started from category averages and asked for everything else.
   These follow the currency and each one carries a stage, a category, a channel and a
   price, which is what the forecast is built from. */
const STARTERS_BY_CURRENCY = {
  INR: [
    'I want to start a skincare brand in India, selling on Instagram, my price is 750 rupees',
    'I run a home decor store on Amazon India, my price is 1200 rupees',
    'I am launching an activewear brand on my own website, my price is 1800 rupees',
  ],
  USD: [
    'I want to start a skincare brand in India on Instagram, my price is $12',
    'I run a home decor store on Amazon, my price is $40',
    'I am launching an activewear brand on my own website, my price is $85',
  ],
};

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
  const freshGuesses = (inferredAnswers || []).filter((a) => a.new_this_turn);
  const starters = STARTERS_BY_CURRENCY[twin?.currency === 'USD' ? 'USD' : 'INR'];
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
            <Sparkles size={15} color="var(--bg-card)" />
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
      <div className="genai-messages" ref={scrollRef} role="log" aria-live="polite" aria-relevant="additions" aria-label="Conversation">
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
                  {starters.map((s) => (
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
                  <div style={{ fontWeight: 600, fontSize: 14, marginBottom: m.card === latestBotCard ? 10 : 0, color: 'var(--text-primary)' }}>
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

                      {/* What the app just worked out for itself. Only this turn's
                          guesses, and only under the question being asked now: the whole
                          list above every question was the same few cards over and over,
                          which read as the app repeating the founder back to themselves.
                          The full list lives on Our Understanding, which they pass
                          through before any result anyway. */}
                      {idx === messages.length - 1 && freshGuesses.length > 0 && (
                        <div className="inferred-panel">
                          <p className="inferred-panel-title">
                            {freshGuesses.length === 1
                              ? 'I took this from what you just said. Tap it if it is wrong.'
                              : 'I took these from what you just said. Tap any one if it is wrong.'}
                          </p>
                          <ul className="inferred-list">
                            {freshGuesses.map((item) => (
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

              {/* Finishing the questions opens Our Understanding, not the results. The
                  four result tabs wait until the founder has confirmed the numbers there,
                  so offering them here sent people at tabs that were still locked. */}
              {m.unlockedNow && (
                <div className="unlock-banner">
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 13.5, color: 'var(--emerald)', marginBottom: 8 }}>
                    <Unlock size={15} />
                    Next: check what I understood
                  </div>
                  <p style={{ margin: '0 0 8px 0', fontSize: 12.5, color: 'var(--emerald)', opacity: 0.85 }}>
                    Some of these numbers are category averages rather than yours. Once you have
                    looked them over, the three analysis pages and the Summary open up.
                  </p>
                  <div className="chip-grid" style={{ marginTop: 0 }}>
                    <button type="button" className="genai-chip" onClick={() => onNavigateTab('understand')}>
                      <TrendingUp size={13} color="var(--brand-accent)" /> Our Understanding
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="genai-turn bot" role="status" aria-live="polite">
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
              ? 'Enough to work with. Keep going, or finish now and check what I understood.'
              : missingContextHints?.length
                ? `Still needed for auto-build: ${missingContextHints.join(', ')}`
                : 'Answer the quick questions above, then check what I understood.'}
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
