import React from 'react';
import { Lock, Shield } from 'lucide-react';

const TABS = [
  { id: 'idea', label: 'Business Idea' },
  { id: 'forecast', label: 'Profit Forecast' },
  { id: 'leaks', label: 'Cash Leaks' },
  { id: 'fix', label: 'What to Fix' },
];

export default function TopNav({
  activeTab,
  setActiveTab,
  mode,
  currency,
  onToggleCurrency,
  isForecastUnlocked,
  onOpenAdmin,
}) {
  return (
    <header className="top-nav">
      <div className="top-nav-inner">
        <div className="brand">
          <span className="pill pill-dark" style={{ fontSize: 10 }}>VS</span>
          <span>VENTURESIM</span>
          <span className="brand-dot" />
        </div>

        <nav className="nav-tabs" aria-label="Primary sections">
          {TABS.map((t) => {
            const locked = t.id !== 'idea' && !isForecastUnlocked;
            return (
              <button
                key={t.id}
                type="button"
                disabled={locked}
                title={locked ? 'Complete the AI chat or click Add Numbers to unlock' : t.label}
                className={`nav-tab ${activeTab === t.id ? 'active' : ''}`}
                onClick={() => !locked && setActiveTab(t.id)}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                  {locked && <Lock size={11} />}
                  {t.label}
                </span>
              </button>
            );
          })}
        </nav>

        <div className="nav-right">
          <span className={`pill ${mode === 'new_idea' ? 'pill-blue' : 'pill-green'}`}>
            {mode === 'new_idea' ? 'New Idea' : 'Existing Business'}
          </span>
          <button
            type="button"
            className="btn-secondary"
            style={{ padding: '4px 10px', fontSize: 12 }}
            onClick={onToggleCurrency}
            title="Switch currency"
          >
            {currency === 'INR' ? '₹ INR' : '$ USD'}
          </button>
          <button
            type="button"
            className={`btn-secondary ${activeTab === 'admin' ? 'active' : ''}`}
            style={{ padding: '4px 9px', fontSize: 11.5 }}
            onClick={onOpenAdmin}
            title="Admin Question Flow Editor"
          >
            <Shield size={12} /> Admin
          </button>
        </div>
      </div>
    </header>
  );
}
