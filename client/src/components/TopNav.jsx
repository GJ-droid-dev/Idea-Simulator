import React from 'react';

const TABS = [
  { id: 'idea', label: 'Business Idea' },
  { id: 'forecast', label: 'Profit Forecast' },
  { id: 'leaks', label: 'Cash Leaks' },
  { id: 'fix', label: 'What to Fix' },
];

export default function TopNav({ activeTab, setActiveTab, mode, currency, onToggleCurrency }) {
  return (
    <header className="top-nav">
      <div className="top-nav-inner">
        <div className="brand">
          <span className="pill pill-dark" style={{ fontSize: 10 }}>VS</span>
          <span>VENTURESIM</span>
          <span className="brand-dot" />
        </div>

        <nav className="nav-tabs" aria-label="Primary sections">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              className={`nav-tab ${activeTab === t.id ? 'active' : ''}`}
              onClick={() => setActiveTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </nav>

        <div className="nav-right">
          <span className={`pill ${mode === 'new_idea' ? 'pill-blue' : 'pill-green'}`}>
            {mode === 'new_idea' ? 'New Idea · Pre-Launch' : 'Existing Store · 30d Live'}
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
        </div>
      </div>
    </header>
  );
}
