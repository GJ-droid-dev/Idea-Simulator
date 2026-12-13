import React, { useEffect, useState } from 'react';
import { ShieldCheck, ShieldOff, RefreshCw } from 'lucide-react';
import { adminListUsers, adminSetUserAdmin } from '../api';

function when(iso) {
  if (!iso) return '--';
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? '--'
    : d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
}

/**
 * Who holds admin, and nothing else.
 *
 * This view deliberately cannot create an account, change an address or reset
 * a password. The only thing an admin can change here is whether another
 * account is an admin; everything else about a person's account stays theirs.
 */
export default function AdminPeople({ currentUser }) {
  const [people, setPeople] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);

  async function load() {
    setLoading(true);
    setError('');
    try {
      setPeople(await adminListUsers());
    } catch (err) {
      setError(err?.message || 'The account list could not be loaded.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function toggleAdmin(person) {
    setBusyId(person.id);
    setError('');
    try {
      const updated = await adminSetUserAdmin(person.id, !person.is_admin);
      setPeople((list) => list.map((p) => (p.id === updated.id ? updated : p)));
    } catch (err) {
      setError(
        err?.message ||
          'That change was refused. If this is the only admin account, appoint another one first.'
      );
    } finally {
      setBusyId(null);
    }
  }

  const adminCount = people.filter((p) => p.is_admin).length;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">People</h1>
          <p className="page-subtitle">
            Everyone with a VentureSim account. Granting admin lets someone edit the question
            hierarchy — it does not let them grant admin to anyone else. Accounts themselves are
            not created or edited from this screen.
          </p>
        </div>
        <button type="button" className="btn-secondary" onClick={load} disabled={loading}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {error && (
        <div className="card" style={{ marginBottom: 14, borderColor: 'var(--crimson)' }}>
          <span style={{ fontSize: 13, color: 'var(--crimson)' }}>{error}</span>
        </div>
      )}

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Account</th>
              <th>Email confirmed</th>
              <th>Joined</th>
              <th style={{ textAlign: 'right' }}>Admin</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={4} className="text-muted">Loading accounts…</td>
              </tr>
            )}

            {!loading && people.length === 0 && (
              <tr>
                <td colSpan={4} className="text-muted">No accounts yet.</td>
              </tr>
            )}

            {!loading &&
              people.map((p) => {
                const isMe = p.id === currentUser?.id;
                // The admin account's own admin cannot be withdrawn: it is the
                // only account that can grant admin at all.
                const lastAdmin = p.is_admin && adminCount <= 1;
                const locked = p.is_owner;
                return (
                  <tr key={p.id}>
                    <td>
                      <span style={{ fontWeight: 600 }}>{p.email}</span>
                      {p.is_owner && (
                        <span className="pill pill-purple" style={{ marginLeft: 8 }}>
                          Admin account
                        </span>
                      )}
                      {isMe && (
                        <span className="pill pill-dark" style={{ marginLeft: 8 }}>
                          You
                        </span>
                      )}
                    </td>
                    <td>
                      {p.email_verified ? (
                        <span className="pill pill-green">Confirmed</span>
                      ) : (
                        <span className="pill pill-amber">Pending</span>
                      )}
                    </td>
                    <td className="text-muted">{when(p.created_at)}</td>
                    <td style={{ textAlign: 'right' }}>
                      <button
                        type="button"
                        className={p.is_admin ? 'btn-secondary' : 'btn-primary'}
                        disabled={busyId === p.id || locked || lastAdmin}
                        title={
                          locked
                            ? 'This is the admin account. Only it can grant admin, so its own admin cannot be withdrawn.'
                            : lastAdmin
                              ? 'This is the only admin. Appoint another before withdrawing this one.'
                              : undefined
                        }
                        onClick={() => toggleAdmin(p)}
                      >
                        {p.is_admin ? <ShieldOff size={14} /> : <ShieldCheck size={14} />}
                        {busyId === p.id ? 'Saving…' : p.is_admin ? 'Withdraw admin' : 'Make admin'}
                      </button>
                    </td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
