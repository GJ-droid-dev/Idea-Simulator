import React, { useState } from 'react';
import { MessageSquare, Sparkles, ChevronDown, ChevronUp, ArrowRight } from 'lucide-react';
import { postChatIntake } from '../api';

const STARTERS = [
  'Thinking of starting a pet treats brand in India',
  'I want to launch an organic activewear brand on TikTok with $85 leggings',
  'We do 20 orders/day on Shopify, $85 leggings, 25,000 visitors, $5 test ads, 22% returns',
];

export default function ConversationalIntakeChat({
  twin,
  answers,
  onIntakeUpdate,
  showSliders,
  setShowSliders,
  isForecastUnlocked,
  onUnlockNumbers,
  onGoToForecast,
}) {
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [multiSelection, setMultiSelection] = useState([]);
  const [messages, setMessages] = useState([
    {
      role: 'bot',
      text: "Tell me about your store or idea in plain words—or tap a starter below. I'll ask a few quick clickable questions before we dive into numbers.",
      card: null,
    },
  ]);

  async function sendTurn({ messageText = '', questionId = null, optionIds = [] }) {
    setLoading(true);
    try {
      const nextMessages = [...messages];
      if (messageText) {
        nextMessages.push({ role: 'user', text: messageText });
      } else if (optionIds.length > 0) {
        const lastCard = messages[messages.length - 1]?.card;
        const labels = lastCard
          ? lastCard.options.filter((o) => optionIds.includes(o.id)).map((o) => o.label).join(', ')
          : optionIds.join(', ');
        nextMessages.push({ role: 'user', text: labels });
      }

      const res = await postChatIntake({
        message: messageText,
        selected_question_id: questionId,
        selected_option_ids: optionIds,
        answers,
        current_twin: twin,
      });

      nextMessages.push({
        role: 'bot',
        text: res.assistant_message,
        card: res.next_card,
        summary: res.extracted_slots_summary,
      });

      setMessages(nextMessages);
      setMultiSelection([]);
      onIntakeUpdate(res);

      if (res.route_taken === 'path_a_direct_metrics' || res.ready_for_forecast) {
        setShowSliders(true);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'bot', text: `Could not reach intake engine: ${err.message}`, card: null },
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
    <section className="chat-card" aria-label="Interactive Idea Discovery Chat">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <MessageSquare size={16} color="#0b41c5" />
          <span className="section-label" style={{ margin: 0 }}>
            Guided Idea Discovery (Chat + Clickable Options)
          </span>
        </div>
        {isForecastUnlocked && (
          <button
            type="button"
            className="btn-primary"
            style={{ padding: '6px 12px', fontSize: 12 }}
            onClick={onGoToForecast}
          >
            See Profit Forecast <ArrowRight size={14} />
          </button>
        )}
      </div>

      {/* Starter chips on first visit */}
      {messages.length === 1 && (
        <div className="chip-grid" style={{ marginTop: 12 }}>
          {STARTERS.map((s) => (
            <button
              key={s}
              type="button"
              className="chip-btn"
              onClick={() => sendTurn({ messageText: s })}
            >
              <Sparkles size={12} style={{ marginRight: 5, verticalAlign: 'middle', color: '#0b41c5' }} />
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Conversation Thread */}
      <div className="chat-messages">
        {messages.map((m, idx) => (
          <div key={idx} className={`chat-bubble ${m.role}`}>
            <div>{m.text}</div>

            {m.summary && m.summary.length > 0 && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
                {m.summary.map((s, i) => (
                  <span key={i} className="pill pill-blue" style={{ fontSize: 10 }}>
                    {s}
                  </span>
                ))}
              </div>
            )}

            {/* Render interactive chip card only for the active latest question */}
            {m.card && m.card === latestBotCard && (
              <div
                style={{
                  marginTop: 12,
                  padding: 12,
                  background: '#ffffff',
                  border: '1px solid #dfe4ec',
                  borderRadius: 6,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <span className="pill pill-purple">
                    Stage {m.card.stage} · {m.card.stage_title}
                  </span>
                  {m.card.is_follow_up && <span className="pill pill-amber">Dynamic Follow-Up</span>}
                </div>
                <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 8 }}>{m.card.prompt}</div>

                <div className="chip-grid">
                  {m.card.options.map((opt) => {
                    const isSelected = multiSelection.includes(opt.id);
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        disabled={loading}
                        className={`chip-btn ${isSelected ? 'selected' : ''} ${opt.is_not_sure ? 'not-sure' : ''}`}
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
                      style={{ padding: '6px 12px', fontSize: 12 }}
                      onClick={() =>
                        sendTurn({ questionId: m.card.question_id, optionIds: multiSelection })
                      }
                    >
                      Confirm Selection ({multiSelection.length})
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Text input */}
      <form className="chat-input-row" onSubmit={handleSubmit}>
        <input
          className="chat-input"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Describe your idea, ask a pricing/market question, or paste your 30-day numbers..."
          disabled={loading}
        />
        <button type="submit" className="btn-primary" disabled={loading || !input.trim()}>
          {loading ? 'Thinking...' : 'Send'}
        </button>
      </form>

      {/* Add Numbers button below the chat */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12, paddingTop: 12, borderTop: '1px solid #dfe4ec' }}>
        <span className="text-muted" style={{ fontSize: 12 }}>
          {isForecastUnlocked
            ? 'Your forecast tabs are unlocked—refine your numbers or view Profit Forecast.'
            : 'Complete the quick chat above to unlock Profit Forecast, Cash Leaks & What to Fix.'}
        </span>
        <button
          type="button"
          className="btn-secondary"
          style={{ padding: '7px 14px', fontSize: 12.5, fontWeight: 600 }}
          onClick={() => {
            onUnlockNumbers();
            setShowSliders(!showSliders);
          }}
        >
          {showSliders ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          {showSliders ? 'Hide Numbers' : 'Add Numbers'}
        </button>
      </div>
    </section>
  );
}
