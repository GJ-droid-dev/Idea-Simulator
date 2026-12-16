import React, { useEffect, useRef, useState } from 'react';
import { Lock, LogOut, KeyRound, ChevronDown, Shield } from 'lucide-react';

// Two gates, not one. Our Understanding opens as soon as the questions are done;
// the four result tabs wait until the founder has confirmed the numbers there. A
// forecast should never be the first thing a founder sees of its own inputs.
// Summary sits at the end: it is what the three analysis pages add up to, so it
// reads as a conclusion rather than a preview of pages the founder has not seen.
const TABS = [
  { id: 'idea', label: 'Business Idea' },
  { id: 'understand', label: 'Our Understanding', needs: 'context' },
  { id: 'forecast', label: 'Profit Forecast', needs: 'confirmed' },
  { id: 'leaks', label: 'Cash Leaks', needs: 'confirmed' },
  { id: 'fix', label: 'What to Fix', needs: 'confirmed' },
  { id: 'summary', label: 'Summary', needs: 'confirmed' },
];

/**
 * The account menu. Four controls -- the address, the password, the admin
 * editor and signing out -- used to sit in the bar as four identical pills,
 * which is most of the reason the bar needed two rows. Only one of them is
 * reached often enough to deserve a place in the chrome, and it is none of
 * these.
 */
function AccountMenu({ user, onChangePassword, onOpenAdmin, onSignOut }) {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef(null);
  const buttonRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    function onPointerDown(e) {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false);
    }
    function onKeyDown(e) {
      if (e.key !== 'Escape') return;
      setOpen(false);
      // Send focus back where it came from, or the menu closes into nowhere
      // and a keyboard user restarts from the top of the page.
      buttonRef.current?.focus();
    }
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  function run(fn) {
    setOpen(false);
    fn?.();
  }

  const initial = (user.email || '?').trim().charAt(0).toUpperCase();

  return (
    <div className="account" ref={wrapRef}>
      <button
        ref={buttonRef}
        type="button"
        className={`account-trigger ${open ? 'open' : ''}`}
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Account menu for ${user.email}`}
      >
        <span className="account-avatar" aria-hidden="true">{initial}</span>
        <ChevronDown size={13} className="account-caret" aria-hidden="true" />
      </button>

      {open && (
        <div className="account-menu" role="menu">
          <div className="account-menu-head">
            <span className="account-menu-label">Signed in as</span>
            <span className="account-menu-email" title={user.email}>{user.email}</span>
          </div>

          <button type="button" role="menuitem" className="account-menu-item" onClick={() => run(onChangePassword)}>
            <KeyRound size={14} aria-hidden="true" /> Change password
          </button>

          {/* Only an admin's own menu offers this, and the server checks the
              same flag on every call the editor makes. */}
          {user.is_admin && (
            <button type="button" role="menuitem" className="account-menu-item" onClick={() => run(onOpenAdmin)}>
              <Shield size={14} aria-hidden="true" /> Admin console
            </button>
          )}

          <div className="account-menu-rule" role="none" />

          <button type="button" role="menuitem" className="account-menu-item danger" onClick={() => run(onSignOut)}>
            <LogOut size={14} aria-hidden="true" /> Sign out
          </button>
        </div>
      )}
    </div>
  );
}

export default function TopNav({
  activeTab,
  setActiveTab,
  mode,
  currency,
  onToggleCurrency,
  isForecastUnlocked,
  isUnderstandingConfirmed,
  hasEnoughContext,
  user,
  onSignOut,
  onChangePassword,
  onOpenAdmin,
}) {
  return (
    <header className="top-nav">
      <div className="top-nav-inner">
        <div className="brand">
          <span className="brand-chip" aria-hidden="true">VS</span>
          <span className="brand-word">VentureSim</span>
        </div>

        <nav className="nav-tabs" aria-label="Primary sections">
          {TABS.map((t) => {
            const locked =
              t.needs === 'confirmed'
                ? !isUnderstandingConfirmed
                : t.needs === 'context'
                  ? !(hasEnoughContext || isForecastUnlocked)
                  : false;
            return (
              <button
                key={t.id}
                type="button"
                disabled={locked}
                title={
                  !locked
                    ? undefined
                    : t.needs === 'confirmed'
                      ? 'Check the numbers on Our Understanding first'
                      : 'Answer the questions, or add your numbers, to unlock this'
                }
                className={`nav-tab ${activeTab === t.id ? 'active' : ''}`}
                aria-current={activeTab === t.id ? 'page' : undefined}
                onClick={() => !locked && setActiveTab(t.id)}
              >
                {locked && <Lock size={11} aria-hidden="true" />}
                {t.label}
              </button>
            );
          })}
        </nav>

        <div className="nav-right">
          <button
            type="button"
            className="currency-toggle"
            onClick={onToggleCurrency}
            aria-label={`Currency: ${currency === 'INR' ? 'rupees' : 'dollars'}. Switch to ${currency === 'INR' ? 'dollars' : 'rupees'}.`}
          >
            {currency === 'INR' ? '₹' : '$'}
            <span className="currency-code">{currency === 'INR' ? 'INR' : 'USD'}</span>
          </button>

          {user && (
            <AccountMenu
              user={user}
              onChangePassword={onChangePassword}
              onOpenAdmin={onOpenAdmin}
              onSignOut={onSignOut}
            />
          )}
        </div>
      </div>
    </header>
  );
}
