import React, { useEffect, useState } from 'react';
import { Lock, Mail, CheckCircle2, AlertCircle, ArrowRight } from 'lucide-react';
import {
  fetchPasswordPolicy,
  login,
  logout,
  resendVerification,
  signup,
  verifyEmail,
} from '../api';

/**
 * Sign in, create an account, and confirm an email address.
 *
 * Whatever the server says is shown verbatim. The signup and resend replies are
 * worded so that they do not reveal whether an address is already registered,
 * and paraphrasing them here would undo that.
 */

/**
 * Confirmation tokens are single-use, so a token must be sent at most once.
 * A ref guard is not enough: StrictMode remounts the screen in development and
 * the fresh ref sent the token a second time, which the server rightly refused
 * -- the account was verified, but the user was shown "already used".
 * Keyed by token at module scope, so it survives any remount.
 */
const attemptedTokens = new Set();

const MODES = {
  SIGN_IN: 'sign_in',
  SIGN_UP: 'sign_up',
  CHECK_INBOX: 'check_inbox',
  CONFIRM_PENDING: 'confirm_pending',
  VERIFYING: 'verifying',
};

function Notice({ tone = 'info', children }) {
  const palette = {
    info: { bg: 'var(--brand-blue-soft)', border: 'var(--brand-blue)', ink: 'var(--brand-blue)' },
    good: { bg: 'var(--emerald-soft)', border: 'var(--emerald)', ink: 'var(--emerald)' },
    bad: { bg: 'var(--crimson-soft)', border: 'var(--critical-ink)', ink: 'var(--critical-ink)' },
  }[tone];

  return (
    <div
      role={tone === 'bad' ? 'alert' : 'status'}
      style={{
        display: 'flex',
        gap: 9,
        alignItems: 'flex-start',
        background: palette.bg,
        border: '1px solid ' + palette.border,
        borderRadius: 6,
        padding: '10px 12px',
        fontSize: 13,
        lineHeight: 1.45,
        color: palette.ink,
        marginBottom: 14,
      }}
    >
      {tone === 'bad' ? (
        <AlertCircle size={15} style={{ flexShrink: 0, marginTop: 1 }} />
      ) : (
        <CheckCircle2 size={15} style={{ flexShrink: 0, marginTop: 1 }} />
      )}
      <span>{children}</span>
    </div>
  );
}

function Field({ label, hint, children }) {
  return (
    <label style={{ display: 'block', marginBottom: 14 }}>
      <span className="field-label" style={{ display: 'block', marginBottom: 6 }}>
        {label}
      </span>
      {children}
      {hint && (
        <span style={{ display: 'block', fontSize: 11.5, color: 'var(--text-muted)', marginTop: 5 }}>
          {hint}
        </span>
      )}
    </label>
  );
}

export default function AuthScreen({ verifyToken, unverifiedUser, onAuthenticated, onSignedOut }) {
  const [mode, setMode] = useState(() => {
    if (verifyToken) return MODES.VERIFYING;
    if (unverifiedUser) return MODES.CONFIRM_PENDING;
    return MODES.SIGN_IN;
  });
  const [email, setEmail] = useState(unverifiedUser?.email || '');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [hints, setHints] = useState([]);

  useEffect(() => {
    fetchPasswordPolicy()
      .then((res) => setHints(res?.hints || []))
      .catch(() => {});
  }, []);

  // A confirmation link lands back here as ?verify=<token>.
  useEffect(() => {
    if (!verifyToken || attemptedTokens.has(verifyToken)) return;
    attemptedTokens.add(verifyToken);
    setBusy(true);
    verifyEmail(verifyToken)
      .then((user) => onAuthenticated(user))
      .catch((err) => {
        setError(err.message);
        setMode(MODES.SIGN_IN);
      })
      .finally(() => setBusy(false));
  }, [verifyToken, onAuthenticated]);

  function resetMessages() {
    setError(null);
    setNotice(null);
  }

  async function handleSignIn(event) {
    event.preventDefault();
    resetMessages();
    setBusy(true);
    try {
      const user = await login(email.trim(), password);
      setPassword('');
      onAuthenticated(user);
    } catch (err) {
      if (err.status === 403) {
        // The password was right, but the address is still unconfirmed.
        setMode(MODES.CONFIRM_PENDING);
        setNotice(err.message);
      } else {
        setError(err.message);
      }
      setPassword('');
    } finally {
      setBusy(false);
    }
  }

  async function handleSignUp(event) {
    event.preventDefault();
    resetMessages();
    setBusy(true);
    try {
      const res = await signup(email.trim(), password);
      setPassword('');
      setNotice(res?.message);
      // With confirmation turned off the account is already usable, so
      // sending them to "check your inbox" would be a lie they cannot act on.
      setMode(res?.auto_verified ? MODES.SIGN_IN : MODES.CHECK_INBOX);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleResend() {
    resetMessages();
    setBusy(true);
    try {
      const res = await resendVerification((unverifiedUser?.email || email).trim());
      setNotice(res?.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleSignOut() {
    setBusy(true);
    try {
      await logout();
    } catch {
      /* clearing local state is what matters */
    } finally {
      setBusy(false);
      onSignedOut();
      setMode(MODES.SIGN_IN);
      setPassword('');
    }
  }

  const isSignUp = mode === MODES.SIGN_UP;
  const showForm = mode === MODES.SIGN_IN || isSignUp;

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="brand" style={{ marginBottom: 20, fontSize: 14 }}>
          <span className="pill pill-dark" style={{ fontSize: 10 }}>VS</span>
          <span>VENTURESIM</span>
          <span className="brand-dot" />
        </div>

        {mode === MODES.VERIFYING && (
          <div>
            <h1 className="auth-title">Confirming your email…</h1>
            <p className="auth-sub">{busy ? 'One moment.' : 'Taking you to your dashboard.'}</p>
          </div>
        )}

        {mode === MODES.CHECK_INBOX && (
          <div>
            <div className="auth-icon">
              <Mail size={17} color="#fff" />
            </div>
            <h1 className="auth-title">Check your email</h1>
            {notice && <Notice tone="good">{notice}</Notice>}
            <p className="auth-sub">
              The link works once and expires in 24 hours. Open it in this browser and you will be
              signed in.
            </p>
            {error && <Notice tone="bad">{error}</Notice>}
            <div style={{ display: 'flex', gap: 10, marginTop: 18, flexWrap: 'wrap' }}>
              <button type="button" className="btn-secondary" disabled={busy} onClick={handleResend}>
                Send it again
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => {
                  resetMessages();
                  setMode(MODES.SIGN_IN);
                }}
              >
                Back to sign in
              </button>
            </div>
          </div>
        )}

        {mode === MODES.CONFIRM_PENDING && (
          <div>
            <div className="auth-icon">
              <Mail size={17} color="#fff" />
            </div>
            <h1 className="auth-title">Confirm your email to continue</h1>
            <p className="auth-sub">
              We sent a link to <strong>{unverifiedUser?.email || email}</strong>. Your saved ideas
              stay private to your account, so we confirm the address first.
            </p>
            {notice && <Notice tone="info">{notice}</Notice>}
            {error && <Notice tone="bad">{error}</Notice>}
            <div style={{ display: 'flex', gap: 10, marginTop: 18, flexWrap: 'wrap' }}>
              <button type="button" className="btn-primary" disabled={busy} onClick={handleResend}>
                Send a new link
              </button>
              <button type="button" className="btn-secondary" disabled={busy} onClick={handleSignOut}>
                Use a different account
              </button>
            </div>
          </div>
        )}

        {showForm && (
          <div>
            <div className="auth-icon">
              <Lock size={17} color="#fff" />
            </div>
            <h1 className="auth-title">
              {isSignUp ? 'Create your account' : 'Sign in to VentureSim'}
            </h1>
            <p className="auth-sub">
              {isSignUp
                ? 'Your business ideas, forecasts and saved conversations stay private to your account.'
                : 'Pick up any of your saved business conversations where you left off.'}
            </p>

            {error && <Notice tone="bad">{error}</Notice>}
            {notice && <Notice tone="info">{notice}</Notice>}

            <form onSubmit={isSignUp ? handleSignUp : handleSignIn} noValidate>
              <Field label="Email">
                <input
                  type="email"
                  className="chat-input"
                  style={{ width: '100%' }}
                  value={email}
                  autoComplete="email"
                  autoFocus
                  placeholder="you@company.com"
                  onChange={(e) => setEmail(e.target.value)}
                />
              </Field>

              <Field
                label="Password"
                hint={isSignUp && hints.length > 0 ? hints.join(' · ') : undefined}
              >
                <input
                  type="password"
                  className="chat-input"
                  style={{ width: '100%' }}
                  value={password}
                  autoComplete={isSignUp ? 'new-password' : 'current-password'}
                  placeholder={isSignUp ? 'A phrase of a few words' : 'Your password'}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </Field>

              <button
                type="submit"
                className="btn-primary"
                style={{ width: '100%', marginTop: 4 }}
                disabled={busy || !email.trim() || !password}
              >
                {busy ? 'Working…' : isSignUp ? 'Create account' : 'Sign in'}
                {!busy && <ArrowRight size={14} />}
              </button>
            </form>

            <div className="auth-switch">
              {isSignUp ? (
                <>
                  Already have an account?{' '}
                  <button
                    type="button"
                    className="auth-link"
                    onClick={() => {
                      resetMessages();
                      setMode(MODES.SIGN_IN);
                    }}
                  >
                    Sign in
                  </button>
                </>
              ) : (
                <>
                  New here?{' '}
                  <button
                    type="button"
                    className="auth-link"
                    onClick={() => {
                      resetMessages();
                      setMode(MODES.SIGN_UP);
                    }}
                  >
                    Create an account
                  </button>
                  {' · '}
                  <button
                    type="button"
                    className="auth-link"
                    disabled={!email.trim() || busy}
                    onClick={handleResend}
                  >
                    Resend confirmation link
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
