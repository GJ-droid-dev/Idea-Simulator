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
  {
    badge: 'Demo · India Beauty (11.9k Olist + 50% Margin)',
    prompt: 'New Idea: Launching a ₹890 natural skincare serum brand in India via Instagram & Shopify',
  },
  {
    badge: 'Demo · Apparel Reality Check (9k Olist + 56.9% Margin)',
    prompt: 'New Idea: Organic activewear brand on TikTok with $85 leggings, 25,000 visitors, $5 test ads, 20 orders/day',
  },
  {
    badge: 'Demo · Existing Store Turnaround (Before vs. After)',
    prompt: 'Existing Business: We do 20 orders/day on Shopify, $85 leggings, 25,000 visitors, $38 CAC, 22% returns',
  },
  {
    badge: 'Demo · India Electronics Marketplace (14.4k Olist + 36% Margin)',
    prompt: 'New Idea: Consumer electronics accessories store on Amazon & Flipkart in India at ₹2,400 AOV',
  },
  {
    badge: 'Demo · Home Décor Logistics (26.2k Olist + 42% Margin)',
    prompt: 'New Idea: Ergonomic home decor & desk accessories brand at $110 AOV with 15 orders/day packing limit',
  },
];

export default function ConversationalIntakeChat({
  twin,
  answers,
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
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  async function sendTurn({ messageText = '', questionId = null, optionIds = [] }) {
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
        current_twin: twin,
        already_unlocked: isForecastUnlocked,
      });

      const unlockedNow = res.route_taken === 'path_a_direct_metrics' || res.ready_for_forecast;
      setProgress(res.progress_pct || (unlockedNow ? 100 : 20));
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
          {!isForecastUnlocked && progress > 0 && (
            <div style={{ minWidth: 96, marginRight: 6 }}>
              <div className="mono text-muted" style={{ fontSize: 10, textAlign: 'right', marginBottom: 4 }}>
                {progress}% COMPLETE
              </div>
              <div style={{ height: 5, background: '#e5e7eb', borderRadius: 99, overflow: 'hidden' }}>
                <div style={{ width: `${progress}%`, height: '100%', background: '#0b41c5', transition: 'width 0.3s ease' }} />
              </div>
            </div>
          )}
          <button type="button" className="btn-secondary" style={{ padding: '5px 10px', fontSize: 12 }} onClick={onOpenHistory}>
            <History size={13} /> History
          </button>
          <button type="button" className="btn-secondary" style={{ padding: '5px 10px', fontSize: 12 }} onClick={onNewChat}>
            <MessageSquarePlus size={13} /> New Chat
          </button>
        </div>
      </div>

      {/* Chat Stream */}
      <div className="genai-messages" ref={scrollRef}>
        {messages.map((m, idx) => (
          <div key={idx} className={`genai-turn ${m.role}`}>
            {m.role === 'bot' && (
              <div className="genai-avatar-sm">
                <Sparkles size={13} color="#0b41c5" />
              </div>
            )}
            <div className={`genai-bubble ${m.role}`}>
              {m.text && <div style={{ whiteSpace: 'pre-wrap' }}>{m.text}</div>}

              {/* Data-backed Demo Starters inside first bot welcome */}
              {idx === 0 && messages.length === 1 && (
                <div style={{ marginTop: 14, display: 'grid', gap: 8 }}>
                  <div className="section-label" style={{ marginBottom: 2 }}>
                    Quick Start Demos (Backed by Olist, UCI &amp; Damodaran Data)
                  </div>
                  <div className="chip-grid" style={{ marginTop: 0 }}>
                    {STARTERS.map((s) => (
                      <button
                        key={s.prompt}
                        type="button"
                        className="genai-chip"
                        style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 2, borderRadius: 12, padding: '9px 13px' }}
                        onClick={() => sendTurn({ messageText: s.prompt })}
                      >
                        <span style={{ fontSize: 10.5, fontWeight: 700, color: '#0b41c5', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                          <Sparkles size={11} /> {s.badge}
                        </span>
                        <span style={{ fontSize: 12.5, color: '#111827' }}>{s.prompt}</span>
                      </button>
                    ))}
                  </div>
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
                      <TrendingUp size={13} color="#0b41c5" /> Profit Forecast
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
              <Sparkles size={13} color="#0b41c5" />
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
