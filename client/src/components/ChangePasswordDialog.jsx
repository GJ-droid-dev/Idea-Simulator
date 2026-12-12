import React, { useEffect, useRef, useState } from 'react';
import { KeyRound, X } from 'lucide-react';
import { changePassword } from '../api';

/**
 * Change your own password. Deliberately plain: three fields, one outcome
 * line, no strength meter -- the server owns the policy and says what is
 * wrong, so a second opinion in the browser could only disagree with it.
 */
export default function ChangePasswordDialog({ onClose }) {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [done, setDone] = useState(null);
  const firstField = useRef(null);

  useEffect(() => {
    firstField.current?.focus();
    function onKey(e) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);

    // Caught here rather than at the server: the two boxes are a typo guard,
    // not a rule about the password itself.
    if (next !== confirm) {
      setError('The two new passwords do not match.');
      return;
    }

    setBusy(true);
    try {
      const result = await changePassword(current, next);
      const others = result?.other_sessions_signed_out ?? 0;
      setDone(
        others > 0
          ? `Password changed. ${others} other ${
              others === 1 ? 'device was' : 'devices were'
            } signed out.`
          : 'Password changed.'
      );
      setCurrent('');
      setNext('');
      setConfirm('');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="cpw-backdrop" onMouseDown={onClose}>
      <div
        className="cpw-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="cpw-title"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="cpw-head">
          <span className="cpw-icon">
            <KeyRound size={15} />
          </span>
          <h2 id="cpw-title" className="cpw-title">
            Change password
          </h2>
          <button
            type="button"
            className="cpw-close"
            onClick={onClose}
            aria-label="Close"
          >
            <X size={15} />
          </button>
        </div>

        {done ? (
          <>
            <p className="cpw-done">{done}</p>
            <div className="cpw-actions">
              <button type="button" className="btn-primary" onClick={onClose}>
                Done
              </button>
            </div>
          </>
        ) : (
          <form onSubmit={handleSubmit}>
            <p className="cpw-sub">
              Changing your password signs out every other device. This one
              stays signed in.
            </p>

            <label className="cpw-label" htmlFor="cpw-current">
              Current password
            </label>
            <input
              id="cpw-current"
              ref={firstField}
              className="cpw-input"
              type="password"
              autoComplete="current-password"
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
              required
            />

            <label className="cpw-label" htmlFor="cpw-new">
              New password
            </label>
            <input
              id="cpw-new"
              className="cpw-input"
              type="password"
              autoComplete="new-password"
              value={next}
              onChange={(e) => setNext(e.target.value)}
              required
            />

            <label className="cpw-label" htmlFor="cpw-confirm">
              New password again
            </label>
            <input
              id="cpw-confirm"
              className="cpw-input"
              type="password"
              autoComplete="new-password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              required
            />

            {error && (
              <p className="cpw-error" role="alert">
                {error}
              </p>
            )}

            <div className="cpw-actions">
              <button
                type="button"
                className="btn-secondary"
                onClick={onClose}
                disabled={busy}
              >
                Cancel
              </button>
              <button type="submit" className="btn-primary" disabled={busy}>
                {busy ? 'Changing…' : 'Change password'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
