import React, { useRef } from 'react';
import { ArrowDown } from 'lucide-react';
import ConversationalIntakeChat from './ConversationalIntakeChat';

export default function Screen1BusinessIdea({
  simData,
  answers,
  answerSources,
  inferredAnswers,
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
  onIntakeUpdate,
  onNavigateTab,
}) {
  const { twin } = simData;
  const isNew = twin.mode === 'new_idea';
  const curr = twin.currency;
  const chatSectionRef = useRef(null);
  const chatInputRef = useRef(null);

  function handleStartClick() {
    chatSectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setTimeout(() => chatInputRef.current?.focus(), 450);
  }

  return (
    <div>
      {/* Homepage Hero Area */}
      <section className="hero-section">
        <div className="hero-aura" aria-hidden="true" />
        <div className="hero-content">
          <h1 className="hero-title">
            Meet your business
            <br />
            simulation agent
          </h1>

          <p className="hero-subtitle">
            Describe your new idea or existing store. We check your numbers against real sellers, find where the money goes, and tell you what to test first.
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
        answerSources={answerSources}
        inferredAnswers={inferredAnswers}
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

    </div>
  );
}
