import React, { useEffect, useState } from 'react';
import {
  Lock,
  Mail,
  CheckCircle2,
  AlertCircle,
  ArrowRight,
  Check,
  Shield,
  UserRound,
} from 'lucide-react';
import {
  adminLogin,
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
    info: { bg: 'var(--brand-accent-soft)', border: 'var(--brand-accent)', ink: 'var(--brand-accent)' },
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

export default function AuthScreen({
  verifyToken,
  unverifiedUser,
  onAuthenticated,
  onSignedOut,
  onAdminUnlocked,
}) {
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

  const [who, setWho] = useState('founder');
  const [adminKey, setAdminKey] = useState('');
  const [adminError, setAdminError] = useState(null);
  const [adminBusy, setAdminBusy] = useState(false);

  async function handleAdminUnlock(event) {
    event.preventDefault();
    setAdminError(null);
    setAdminBusy(true);
    try {
      const key = adminKey.trim();
      await adminLogin(key);
      // The editor reads the key straight back out of sessionStorage, so
      // storing it here is what signs the admin in.
      sessionStorage.setItem('vs_admin_key', key);
      setAdminKey('');
      onAdminUnlocked();
    } catch {
      setAdminError('That passkey was not accepted.');
    } finally {
      setAdminBusy(false);
    }
  }

  const isSignUp = mode === MODES.SIGN_UP;
  const showForm = mode === MODES.SIGN_IN || isSignUp;

  // The brand panel is for the first impression only; once someone is partway
  // through confirming an email it is noise, so the card stands alone.
  const showBrandPanel = showForm;

  const card = (
      <div className="auth-card">
        {/* The panel beside this already carries the wordmark; repeating it
            here just says the name twice in one eyeful. */}
        {!showBrandPanel && (
          <div className="brand" style={{ marginBottom: 20, fontSize: 14 }}>
            <span className="pill pill-dark" style={{ fontSize: 10 }}>VS</span>
            <span>VENTURESIM</span>
            <span className="brand-dot" />
          </div>
        )}

        {mode === MODES.VERIFYING && (
          <div>
            <h1 className="auth-title">Confirming your email…</h1>
            <p className="auth-sub">{busy ? 'One moment.' : 'Taking you to your dashboard.'}</p>
          </div>
        )}

        {mode === MODES.CHECK_INBOX && (
          <div>
            <div className="auth-head">
              <span className="auth-icon">
                <Mail size={16} color="#fff" />
              </span>
              <h1 className="auth-title">Check your email</h1>
            </div>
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
            <div className="auth-head">
              <span className="auth-icon">
                <Mail size={16} color="#fff" />
              </span>
              <h1 className="auth-title">Confirm your email to continue</h1>
            </div>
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
            <div className="auth-tabs" role="tablist" aria-label="Who is signing in">
              <button
                type="button"
                role="tab"
                aria-selected={who === 'founder'}
                className={`auth-tab ${who === 'founder' ? 'active' : ''}`}
                onClick={() => {
                  setWho('founder');
                  setAdminError(null);
                }}
              >
                <UserRound size={13} /> Founder
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={who === 'admin'}
                className={`auth-tab ${who === 'admin' ? 'active' : ''}`}
                onClick={() => {
                  setWho('admin');
                  resetMessages();
                }}
              >
                <Shield size={13} /> Admin
              </button>
            </div>
            {who === 'admin' ? (
              <div>
                <div className="auth-head">
                  <span className="auth-icon">
                    <Shield size={16} color="#fff" />
                  </span>
                  <h1 className="auth-title">Admin sign-in</h1>
                </div>
                <p className="auth-sub">
                  The question flow editor. This is the deployment passkey, not an
                  account -- no VentureSim account is needed.
                </p>

                {adminError && <Notice tone="bad">{adminError}</Notice>}

                <form onSubmit={handleAdminUnlock} noValidate>
                  <Field label="Admin passkey">
                    <input
                      type="password"
                      className="chat-input"
                      style={{ width: '100%' }}
                      value={adminKey}
                      autoComplete="off"
                      placeholder="Paste the passkey"
                      onChange={(e) => setAdminKey(e.target.value)}
                    />
                  </Field>
                  <button
                    type="submit"
                    className="btn-primary"
                    style={{ width: '100%', marginTop: 4 }}
                    disabled={adminBusy || !adminKey.trim()}
                  >
                    {adminBusy ? 'Checking…' : 'Open the editor'}
                    {!adminBusy && <ArrowRight size={14} />}
                  </button>
                </form>
              </div>
            ) : (
              <div>
              <div className="auth-head">
                <span className="auth-icon">
                  <Lock size={16} color="#fff" />
                </span>
                <h1 className="auth-title">
                {isSignUp ? 'Create your account' : 'Sign in to VentureSim'}
              </h1>
              </div>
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
        )}
      </div>
  );

  return (
    <div className="auth-split">
      {showBrandPanel ? (
        <aside className="auth-brand">
          <div className="auth-brand-mark">
            <span className="auth-brand-chip">VS</span>
            <span>VENTURESIM</span>
          </div>

          <h2 className="auth-brand-headline">
            Find out if the numbers work before you spend the money
          </h2>

          <p className="auth-brand-sub">
            Describe your store or your idea. VentureSim builds a model of it,
            benchmarks the unit economics against real marketplace data, and
            tells you what to change first.
          </p>

          <ul className="auth-brand-list">
            <li>
              <Check size={15} className="auth-brand-tick" strokeWidth={2.6} />
              <span>See what each order really earns, after returns and ads</span>
            </li>
            <li>
              <Check size={15} className="auth-brand-tick" strokeWidth={2.6} />
              <span>Watch your runway against the fixes that could save it</span>
            </li>
            <li>
              <Check size={15} className="auth-brand-tick" strokeWidth={2.6} />
              <span>Find the leak that costs the most, not the loudest one</span>
            </li>
            <li>
              <Check size={15} className="auth-brand-tick" strokeWidth={2.6} />
              <span>Keep every conversation, and build on it later</span>
            </li>
          </ul>

          <p className="auth-brand-foot">
            Benchmarks come from real order data, not invented averages.
          </p>
        </aside>
      ) : null}

      <div className="auth-form-side">{card}</div>
    </div>
  );
}
