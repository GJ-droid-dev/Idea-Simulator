import React, { useState } from 'react';
import { ArrowLeft, ListTree, Users } from 'lucide-react';
import AdminQuestionEditor from './AdminQuestionEditor';
import AdminPeople from './AdminPeople';

/**
 * The admin area, reached from an admin's own account menu.
 *
 * Two tiers meet here. Anyone holding admin edits the questionnaire. Only the
 * admin account -- the one the deployment owner controls -- decides who holds
 * admin, so People is hidden from a granted admin and refused to them by the
 * server besides. This component chooses what to show, never what is allowed.
 */
export default function AdminConsole({ currentUser, onExit }) {
  const [view, setView] = useState('questions');

  const views = [
    { id: 'questions', label: 'Question hierarchy', icon: ListTree },
    ...(currentUser?.is_owner ? [{ id: 'people', label: 'People', icon: Users }] : []),
  ];

  return (
    <div>
      <div className="admin-console-bar">
        <button type="button" className="btn-secondary" onClick={onExit}>
          <ArrowLeft size={14} /> Back to VentureSim
        </button>

        <nav className="nav-tabs" aria-label="Admin sections">
          {views.map((v) => {
            const Icon = v.icon;
            return (
              <button
                key={v.id}
                type="button"
                className={`nav-tab ${view === v.id ? 'active' : ''}`}
                aria-current={view === v.id ? 'page' : undefined}
                onClick={() => setView(v.id)}
              >
                <Icon size={13} aria-hidden="true" /> {v.label}
              </button>
            );
          })}
        </nav>
      </div>

      {view === 'people' && currentUser?.is_owner ? (
        <AdminPeople currentUser={currentUser} />
      ) : (
        <AdminQuestionEditor onExit={onExit} />
      )}
    </div>
  );
}
