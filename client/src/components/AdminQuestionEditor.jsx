import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  Plus,
  Pencil,
  Trash2,
  GitBranch,
  RotateCcw,
  LogOut,
  ArrowLeft,
  Lock,
} from 'lucide-react';
import {
  adminLogin,
  adminGetQuestions,
  adminCreateQuestion,
  adminUpdateQuestion,
  adminDeleteQuestion,
  adminResetQuestions,
} from '../api';

const STAGE_TITLES = {
  1: 'Understanding the Idea',
  2: 'Market Opportunity',
  3: 'Customer Validation',
  4: 'Value Proposition & Competition',
  5: 'Business & Revenue Model',
};

const EMPTY_FORM = {
  question_id: '',
  stage: 1,
  stage_title: STAGE_TITLES[1],
  prompt: '',
  selection_type: 'single_choice',
  is_follow_up: false,
  parent_question_id: '',
  trigger_option_id: '',
  order: 50,
  options: [
    { id: 'opt_1', label: 'Option 1', is_not_sure: false },
    { id: 'not_sure', label: 'Not sure yet', is_not_sure: true },
  ],
};

export default function AdminQuestionEditor({ onExit }) {
  const [adminKey, setAdminKey] = useState(() => sessionStorage.getItem('vs_admin_key') || '');
  const [passInput, setPassInput] = useState('');
  const [authorized, setAuthorized] = useState(false);
  const [authError, setAuthError] = useState('');
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [editorError, setEditorError] = useState('');

  // Modal state for Add / Edit
  const [editingId, setEditingId] = useState(null); // null = closed, '__new__' = creating, else question_id
  const [form, setForm] = useState(EMPTY_FORM);

  async function loadQuestions(keyToUse) {
    setLoading(true);
    setEditorError('');
    try {
      const list = await adminGetQuestions(keyToUse);
      setQuestions(list);
      setAuthorized(true);
    } catch (err) {
      setAuthorized(false);
      sessionStorage.removeItem('vs_admin_key');
      setAuthError('Invalid or expired admin key.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (adminKey) {
      loadQuestions(adminKey);
    }
  }, [adminKey]);

  async function handleLogin(e) {
    e.preventDefault();
    setAuthError('');
    try {
      await adminLogin(passInput.trim());
      const k = passInput.trim();
      sessionStorage.setItem('vs_admin_key', k);
      setAdminKey(k);
    } catch {
      setAuthError('Incorrect admin passkey.');
    }
  }

  function handleLogout() {
    sessionStorage.removeItem('vs_admin_key');
    setAdminKey('');
    setAuthorized(false);
    setPassInput('');
  }

  function openNewQuestion(stage = 1, parentQ = null) {
    const nextOrder =
      questions.filter((q) => q.stage === stage && !q.is_follow_up).reduce((m, q) => Math.max(m, q.order || 0), 0) + 10;
    setForm({
      ...EMPTY_FORM,
      question_id: `custom_s${stage}_${Date.now().toString().slice(-4)}`,
      stage,
      stage_title: STAGE_TITLES[stage] || `Stage ${stage}`,
      is_follow_up: Boolean(parentQ),
      parent_question_id: parentQ ? parentQ.question_id : '',
      trigger_option_id: parentQ && parentQ.options[0] ? parentQ.options[0].id : '',
      order: nextOrder,
      options: [
        { id: 'option_a', label: 'Option A', is_not_sure: false },
        { id: 'not_sure', label: 'Not sure yet', is_not_sure: true },
      ],
    });
    setEditingId('__new__');
    setEditorError('');
  }

  function openEditQuestion(q) {
    setForm({
      ...q,
      parent_question_id: q.parent_question_id || '',
      trigger_option_id: q.trigger_option_id || '',
      options: q.options.map((o) => ({ ...o })),
    });
    setEditingId(q.question_id);
    setEditorError('');
  }

  async function handleSaveForm(e) {
    e.preventDefault();
    setEditorError('');
    const payload = {
      ...form,
      stage: Number(form.stage),
      order: Number(form.order) || 0,
      parent_question_id: form.is_follow_up && form.parent_question_id ? form.parent_question_id : null,
      trigger_option_id: form.is_follow_up && form.trigger_option_id ? form.trigger_option_id : null,
      options: form.options.filter((o) => o.label.trim()),
    };
    if (!payload.question_id.trim() || !payload.prompt.trim() || payload.options.length === 0) {
      setEditorError('Question ID, prompt, and at least one option are required.');
      return;
    }

    try {
      if (editingId === '__new__') {
        await adminCreateQuestion(adminKey, payload);
      } else {
        await adminUpdateQuestion(adminKey, editingId, payload);
      }
      setEditingId(null);
      await loadQuestions(adminKey);
    } catch (err) {
      setEditorError(err.message);
    }
  }

  async function handleDelete(questionId) {
    if (!window.confirm(`Delete question "${questionId}" and any linked follow-ups?`)) return;
    try {
      await adminDeleteQuestion(adminKey, questionId);
      await loadQuestions(adminKey);
    } catch (err) {
      setEditorError(err.message);
    }
  }

  async function handleResetDefaults() {
    if (!window.confirm('Restore all dynamic questions back to factory defaults? Custom edits will be lost.')) return;
    try {
      const resetList = await adminResetQuestions(adminKey);
      setQuestions(resetList);
    } catch (err) {
      setEditorError(err.message);
    }
  }

  // Group into Stage -> Root Questions + Nested Follow-ups
  const stages = Array.from(new Set(questions.map((q) => q.stage))).sort((a, b) => a - b);
  const rootQuestions = questions.filter((q) => !q.is_follow_up);
  const followUpsByParent = questions.reduce((acc, q) => {
    if (q.is_follow_up && q.parent_question_id) {
      acc[q.parent_question_id] = acc[q.parent_question_id] || [];
      acc[q.parent_question_id].push(q);
    }
    return acc;
  }, {});

  const selectedParentObj = rootQuestions.find((q) => q.question_id === form.parent_question_id);

  if (!authorized) {
    return (
      <div style={{ maxWidth: 420, margin: '48px auto' }}>
        <div className="card" style={{ padding: 28 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10 }}>
            <div className="genai-avatar">
              <Lock size={16} color="#fff" />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: 18 }}>Admin Question Flow Editor</h2>
              <div className="text-muted" style={{ fontSize: 12 }}>Restricted access · Admin passkey required</div>
            </div>
          </div>

          <form onSubmit={handleLogin} style={{ marginTop: 18 }}>
            <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
              Admin Passkey
              <input
                type="password"
                className="chat-input"
                style={{ width: '100%', marginTop: 6 }}
                placeholder="Enter admin passkey..."
                value={passInput}
                onChange={(e) => setPassInput(e.target.value)}
                autoFocus
              />
            </label>
            {authError && (
              <div className="text-red" style={{ fontSize: 12.5, marginBottom: 10 }}>
                {authError}
              </div>
            )}
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, marginTop: 14 }}>
              <button type="button" className="btn-secondary" onClick={onExit}>
                <ArrowLeft size={14} /> Back to App
              </button>
              <button type="submit" className="btn-primary">
                Unlock Editor
              </button>
            </div>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <span className="pill pill-purple" style={{ marginBottom: 6 }}>
            <ShieldCheck size={12} /> Admin Mode · Live Gen-AI Question Flow
          </span>
          <h1 className="page-title">Dynamic Question Hierarchy Editor</h1>
          <p className="page-subtitle">
            View the current Stage 1–5 tree, edit prompts/options, add conditional follow-up branches, or delete questions. Changes take effect in chat immediately.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn-secondary" onClick={onExit}>
            <ArrowLeft size={14} /> Back to Chat
          </button>
          <button type="button" className="btn-secondary" onClick={handleResetDefaults}>
            <RotateCcw size={14} /> Reset Defaults
          </button>
          <button type="button" className="btn-primary" onClick={() => openNewQuestion(1, null)}>
            <Plus size={14} /> Add Question
          </button>
          <button type="button" className="btn-secondary" onClick={handleLogout} title="Lock Admin">
            <LogOut size={14} />
          </button>
        </div>
      </div>

      {editorError && (
        <div className="card" style={{ marginBottom: 16, borderColor: '#fecaca', background: '#fef2f2', color: '#991b1b' }}>
          {editorError}
        </div>
      )}

      {loading && <div className="card">Loading question hierarchy...</div>}

      {/* Stage-by-Stage Hierarchy Tree */}
      {stages.map((stageNum) => {
        const stageRoots = questions.filter((q) => q.stage === stageNum && !q.is_follow_up);
        const stageOrphanFollowUps = questions.filter(
          (q) => q.stage === stageNum && q.is_follow_up && !rootQuestions.some((r) => r.question_id === q.parent_question_id)
        );
        const stageTitle = stageRoots[0]?.stage_title || STAGE_TITLES[stageNum] || `Stage ${stageNum}`;

        return (
          <div key={stageNum} className="card" style={{ marginBottom: 18 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
              <div>
                <span className="pill pill-blue">Stage {stageNum}</span>
                <span style={{ fontWeight: 700, fontSize: 16, marginLeft: 10 }}>{stageTitle}</span>
              </div>
              <button
                type="button"
                className="btn-secondary"
                style={{ padding: '5px 10px', fontSize: 12 }}
                onClick={() => openNewQuestion(stageNum, null)}
              >
                <Plus size={13} /> Add to Stage {stageNum}
              </button>
            </div>

            {stageRoots.concat(stageOrphanFollowUps).map((q) => {
              const children = followUpsByParent[q.question_id] || [];
              return (
                <div key={q.question_id} style={{ marginBottom: 12 }}>
                  {/* Root Question Card */}
                  <div className="card-muted" style={{ background: '#f8fafc' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
                      <div style={{ flex: 1 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4, flexWrap: 'wrap' }}>
                          <span className="mono pill pill-dark" style={{ fontSize: 10 }}>{q.question_id}</span>
                          <span className="pill pill-blue" style={{ fontSize: 10 }}>{q.selection_type}</span>
                          <span className="mono text-muted" style={{ fontSize: 11 }}>Order: {q.order}</span>
                        </div>
                        <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 8 }}>{q.prompt}</div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                          {q.options.map((opt) => (
                            <span
                              key={opt.id}
                              className={`pill ${opt.is_not_sure ? 'pill-amber' : 'pill-purple'}`}
                              style={{ textTransform: 'none', fontWeight: 500 }}
                            >
                              {opt.label}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div style={{ display: 'flex', gap: 6 }}>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 9px', fontSize: 11.5 }}
                          onClick={() => openNewQuestion(q.stage, q)}
                          title="Add conditional follow-up"
                        >
                          <GitBranch size={12} /> + Follow-Up
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 9px', fontSize: 11.5 }}
                          onClick={() => openEditQuestion(q)}
                        >
                          <Pencil size={12} /> Edit
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 9px', fontSize: 11.5, color: '#dc2626' }}
                          onClick={() => handleDelete(q.question_id)}
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </div>
                  </div>

                  {/* Nested Follow-up Branches */}
                  {children.map((child) => {
                    const triggerLabel =
                      q.options.find((o) => o.id === child.trigger_option_id)?.label || child.trigger_option_id || 'any';
                    return (
                      <div
                        key={child.question_id}
                        style={{
                          marginLeft: 28,
                          marginTop: 8,
                          paddingLeft: 14,
                          borderLeft: '2px solid #0b41c5',
                        }}
                      >
                        <div className="card-muted" style={{ background: '#eef4ff', borderColor: '#bfdbfe' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
                            <div style={{ flex: 1 }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4, flexWrap: 'wrap' }}>
                                <span className="pill pill-amber" style={{ fontSize: 10 }}>
                                  <GitBranch size={10} /> If &ldquo;{triggerLabel}&rdquo;
                                </span>
                                <span className="mono pill pill-dark" style={{ fontSize: 10 }}>{child.question_id}</span>
                              </div>
                              <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 6 }}>{child.prompt}</div>
                              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                                {child.options.map((opt) => (
                                  <span key={opt.id} className="pill pill-blue" style={{ textTransform: 'none', fontWeight: 500 }}>
                                    {opt.label}
                                  </span>
                                ))}
                              </div>
                            </div>
                            <div style={{ display: 'flex', gap: 6 }}>
                              <button
                                type="button"
                                className="btn-secondary"
                                style={{ padding: '5px 9px', fontSize: 11.5 }}
                                onClick={() => openEditQuestion(child)}
                              >
                                <Pencil size={12} /> Edit
                              </button>
                              <button
                                type="button"
                                className="btn-secondary"
                                style={{ padding: '5px 9px', fontSize: 11.5, color: '#dc2626' }}
                                onClick={() => handleDelete(child.question_id)}
                              >
                                <Trash2 size={12} />
                              </button>
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              );
            })}
          </div>
        );
      })}

      {/* Add / Edit Question Modal */}
      {editingId !== null && (
        <div className="modal-backdrop">
          <form className="modal-card" style={{ maxWidth: 640, maxHeight: '90vh', overflowY: 'auto' }} onSubmit={handleSaveForm}>
            <h2 style={{ margin: '0 0 14px 0', fontSize: 18 }}>
              {editingId === '__new__' ? 'Add Dynamic Question' : `Edit Question (${editingId})`}
            </h2>

            <div style={{ display: 'grid', gap: 12 }}>
              <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <label style={{ fontSize: 12.5, fontWeight: 600 }}>
                  Question ID
                  <input
                    className="chat-input"
                    style={{ width: '100%', marginTop: 4 }}
                    value={form.question_id}
                    onChange={(e) => setForm({ ...form, question_id: e.target.value.replace(/\s+/g, '_') })}
                  />
                </label>

                <label style={{ fontSize: 12.5, fontWeight: 600 }}>
                  Stage (1–5) &amp; Order
                  <div style={{ display: 'flex', gap: 8, marginTop: 4 }}>
                    <select
                      className="chat-input"
                      value={form.stage}
                      onChange={(e) => {
                        const st = Number(e.target.value);
                        setForm({ ...form, stage: st, stage_title: STAGE_TITLES[st] || form.stage_title });
                      }}
                    >
                      {[1, 2, 3, 4, 5].map((n) => (
                        <option key={n} value={n}>Stage {n}: {STAGE_TITLES[n]}</option>
                      ))}
                    </select>
                    <input
                      type="number"
                      className="chat-input"
                      style={{ width: 80 }}
                      value={form.order}
                      onChange={(e) => setForm({ ...form, order: e.target.value })}
                      title="Display order"
                    />
                  </div>
                </label>
              </div>

              <label style={{ fontSize: 12.5, fontWeight: 600 }}>
                Question Prompt (shown in Gen-AI Chat)
                <input
                  className="chat-input"
                  style={{ width: '100%', marginTop: 4 }}
                  value={form.prompt}
                  onChange={(e) => setForm({ ...form, prompt: e.target.value })}
                />
              </label>

              <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <label style={{ fontSize: 12.5, fontWeight: 600 }}>
                  Selection Type
                  <select
                    className="chat-input"
                    style={{ width: '100%', marginTop: 4 }}
                    value={form.selection_type}
                    onChange={(e) => setForm({ ...form, selection_type: e.target.value })}
                  >
                    <option value="single_choice">Single Choice</option>
                    <option value="multi_choice">Multiple Choice</option>
                    <option value="range_pills">Range Pills</option>
                  </select>
                </label>

                <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, fontWeight: 600, marginTop: 18 }}>
                  <input
                    type="checkbox"
                    checked={form.is_follow_up}
                    onChange={(e) => setForm({ ...form, is_follow_up: e.target.checked })}
                  />
                  Conditional Follow-Up Branch
                </label>
              </div>

              {form.is_follow_up && (
                <div className="card-muted" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                  <label style={{ fontSize: 12, fontWeight: 600 }}>
                    Parent Question
                    <select
                      className="chat-input"
                      style={{ width: '100%', marginTop: 4 }}
                      value={form.parent_question_id}
                      onChange={(e) => {
                        const pid = e.target.value;
                        const p = rootQuestions.find((r) => r.question_id === pid);
                        setForm({
                          ...form,
                          parent_question_id: pid,
                          trigger_option_id: p?.options?.[0]?.id || '',
                        });
                      }}
                    >
                      <option value="">-- Select parent --</option>
                      {rootQuestions.map((r) => (
                        <option key={r.question_id} value={r.question_id}>{r.question_id}</option>
                      ))}
                    </select>
                  </label>

                  <label style={{ fontSize: 12, fontWeight: 600 }}>
                    Trigger When Option Selected
                    <select
                      className="chat-input"
                      style={{ width: '100%', marginTop: 4 }}
                      value={form.trigger_option_id}
                      onChange={(e) => setForm({ ...form, trigger_option_id: e.target.value })}
                    >
                      {(selectedParentObj?.options || []).map((o) => (
                        <option key={o.id} value={o.id}>{o.label} ({o.id})</option>
                      ))}
                    </select>
                  </label>
                </div>
              )}

              {/* Clickable Options List */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                  <span style={{ fontSize: 12.5, fontWeight: 600 }}>Selectable Options</span>
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ padding: '4px 10px', fontSize: 11.5 }}
                    onClick={() =>
                      setForm({
                        ...form,
                        options: [
                          ...form.options,
                          { id: `opt_${form.options.length + 1}`, label: '', is_not_sure: false },
                        ],
                      })
                    }
                  >
                    <Plus size={12} /> Add Option
                  </button>
                </div>

                {form.options.map((opt, idx) => (
                  <div key={idx} style={{ display: 'flex', gap: 8, marginBottom: 6, alignItems: 'center' }}>
                    <input
                      className="chat-input"
                      style={{ width: 120, fontSize: 12 }}
                      placeholder="option_id"
                      value={opt.id}
                      onChange={(e) => {
                        const next = [...form.options];
                        next[idx].id = e.target.value.replace(/\s+/g, '_');
                        setForm({ ...form, options: next });
                      }}
                    />
                    <input
                      className="chat-input"
                      style={{ flex: 1, fontSize: 12.5 }}
                      placeholder="Option label shown to user"
                      value={opt.label}
                      onChange={(e) => {
                        const next = [...form.options];
                        next[idx].label = e.target.value;
                        setForm({ ...form, options: next });
                      }}
                    />
                    <label style={{ fontSize: 11, display: 'flex', alignItems: 'center', gap: 4, whiteSpace: 'nowrap' }}>
                      <input
                        type="checkbox"
                        checked={opt.is_not_sure}
                        onChange={(e) => {
                          const next = [...form.options];
                          next[idx].is_not_sure = e.target.checked;
                          setForm({ ...form, options: next });
                        }}
                      />
                      Not sure
                    </label>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: '5px 8px', color: '#dc2626' }}
                      onClick={() => setForm({ ...form, options: form.options.filter((_, i) => i !== idx) })}
                    >
                      <Trash2 size={12} />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {editorError && <div className="text-red" style={{ fontSize: 12.5, marginTop: 10 }}>{editorError}</div>}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 18 }}>
              <button type="button" className="btn-secondary" onClick={() => setEditingId(null)}>
                Cancel
              </button>
              <button type="submit" className="btn-primary">
                Save Question
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
