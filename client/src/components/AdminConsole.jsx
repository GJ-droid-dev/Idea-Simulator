import React, { useState } from 'react';
import { ArrowLeft, ListTree, Users } from 'lucide-react';
import AdminQuestionEditor from './AdminQuestionEditor';
import AdminPeople from './AdminPeople';

const VIEWS = [
  { id: 'questions', label: 'Question hierarchy', icon: ListTree },
  { id: 'people', label: 'People', icon: Users },
];

/**
 * The admin area, reached from an admin's own account menu.
 *
 * Two jobs live here: the questionnaire founders answer, and who else holds
 * admin. Both are checked server-side against the session on every call, so
 * this component decides what to show, never what is allowed.
 */
export default function AdminConsole({ currentUser, onExit }) {
  const [view, setView] = useState('questions');

  return (
    <div>
      <div className="admin-console-bar">
        <button type="button" className="btn-secondary" onClick={onExit}>
          <ArrowLeft size={14} /> Back to VentureSim
        </button>

        <nav className="nav-tabs" aria-label="Admin sections">
          {VIEWS.map((v) => {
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

      {view === 'questions' ? (
        <AdminQuestionEditor onExit={onExit} />
      ) : (
        <AdminPeople currentUser={currentUser} />
      )}
    </div>
  );
}
