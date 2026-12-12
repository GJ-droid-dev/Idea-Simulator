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
  ArrowUp,
  ArrowDown,
  Lock,
  Sparkles,
  ListPlus,
  X,
  HelpCircle,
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

const SELECTION_LABELS = {
  single_choice: 'Single Choice',
  multi_choice: 'Multiple Choice',
  range_pills: 'Range Pills',
};

function slugify(text, prefix = 'item') {
  const base = (text || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 36);
  return base || prefix;
}

function makeUniqueQuestionId(stage, prompt, existingQuestions) {
  const existingIds = new Set(existingQuestions.map((q) => q.question_id));
  const base = `s${stage}_${slugify(prompt, 'question')}`;
  if (!existingIds.has(base)) return base;
  let counter = 2;
  while (existingIds.has(`${base}_${counter}`)) {
    counter += 1;
  }
  return `${base}_${counter}`;
}

function makeUniqueOptionIds(options) {
  const used = new Set();
  return options
    .filter((o) => o.label.trim())
    .map((o, idx) => {
      // Preserve existing clean ID if already assigned and unique, otherwise derive automatically from label
      const candidateBase = o.is_not_sure
        ? 'not_sure'
        : o.id && !o.id.startsWith('__auto_')
          ? o.id
          : slugify(o.label, `option_${idx + 1}`);
      let finalId = candidateBase;
      let counter = 2;
      while (used.has(finalId)) {
        finalId = `${candidateBase}_${counter}`;
        counter += 1;
      }
      used.add(finalId);
      return {
        id: finalId,
        label: o.label.trim(),
        is_not_sure: Boolean(o.is_not_sure),
      };
    });
}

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
    { id: '__auto_1', label: '', is_not_sure: false },
    { id: '__auto_2', label: '', is_not_sure: false },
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

  // Slide-over drawer state
  const [editingId, setEditingId] = useState(null); // null = closed, '__new__' = creating, else question_id
  const [form, setForm] = useState(EMPTY_FORM);
  const [bulkMode, setBulkMode] = useState(false);
  const [bulkText, setBulkText] = useState('');
  const [saving, setSaving] = useState(false);

  async function loadQuestions(keyToUse) {
    setLoading(true);
    setEditorError('');
    try {
      const list = await adminGetQuestions(keyToUse);
      setQuestions(list);
      setAuthorized(true);
    } catch {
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
    const stageOrders = questions
      .filter((q) => q.stage === stage && !q.is_follow_up)
      .map((q) => q.order || 0);
    const nextOrder = (stageOrders.length ? Math.max(...stageOrders) : stage * 100) + 10;

    setForm({
      ...EMPTY_FORM,
      question_id: '',
      stage,
      stage_title: STAGE_TITLES[stage] || `Stage ${stage}`,
      is_follow_up: Boolean(parentQ),
      parent_question_id: parentQ ? parentQ.question_id : '',
      trigger_option_id: parentQ && parentQ.options[0] ? parentQ.options[0].id : '',
      order: nextOrder,
      options: [
        { id: '__auto_1', label: '', is_not_sure: false },
        { id: '__auto_2', label: '', is_not_sure: false },
      ],
    });
    setBulkMode(false);
    setBulkText('');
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
    setBulkMode(false);
    setBulkText('');
    setEditingId(q.question_id);
    setEditorError('');
  }

  function applyBulkOptions() {
    const lines = bulkText
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    if (lines.length === 0) {
      setBulkMode(false);
      return;
    }
    const parsed = lines.map((line, idx) => {
      const isNotSure = /not\s*sure|not\s*decided|unknown/i.test(line);
      return {
        id: `__auto_bulk_${idx}`,
        label: line,
        is_not_sure: isNotSure,
      };
    });
    setForm({ ...form, options: parsed });
    setBulkMode(false);
    setBulkText('');
  }

  async function handleSaveForm(e) {
    e.preventDefault();
    setEditorError('');

    if (!form.prompt.trim()) {
      setEditorError('Please enter the question prompt.');
      return;
    }

    const cleanedOptions = makeUniqueOptionIds(form.options);
    if (cleanedOptions.length === 0) {
      setEditorError('Please add at least one selectable option.');
      return;
    }

    // Automatically generate unique question_id when creating; keep existing ID on edit
    const finalQuestionId =
      editingId === '__new__'
        ? makeUniqueQuestionId(Number(form.stage), form.prompt, questions)
        : form.question_id;

    const payload = {
      question_id: finalQuestionId,
      stage: Number(form.stage),
      stage_title: STAGE_TITLES[Number(form.stage)] || form.stage_title,
      prompt: form.prompt.trim(),
      selection_type: form.selection_type,
      is_follow_up: Boolean(form.is_follow_up),
      parent_question_id: form.is_follow_up && form.parent_question_id ? form.parent_question_id : null,
      trigger_option_id: form.is_follow_up && form.trigger_option_id ? form.trigger_option_id : null,
      order: Number(form.order) || 0,
      options: cleanedOptions,
    };

    if (payload.is_follow_up && (!payload.parent_question_id || !payload.trigger_option_id)) {
      setEditorError('Please choose both the parent question and the trigger answer for this follow-up.');
      return;
    }

    setSaving(true);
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
    } finally {
      setSaving(false);
    }
  }

  async function handleMoveInStage(stageQuestions, idx, direction) {
    const targetIdx = idx + direction;
    if (targetIdx < 0 || targetIdx >= stageQuestions.length) return;
    const current = stageQuestions[idx];
    const swapWith = stageQuestions[targetIdx];

    const newOrderCurrent = swapWith.order;
    const newOrderSwap = current.order === swapWith.order ? current.order + direction : current.order;

    try {
      await adminUpdateQuestion(adminKey, current.question_id, { ...current, order: newOrderCurrent });
      await adminUpdateQuestion(adminKey, swapWith.question_id, { ...swapWith, order: newOrderSwap });
      await loadQuestions(adminKey);
    } catch (err) {
      setEditorError(err.message);
    }
  }

  async function handleDelete(q) {
    if (!window.confirm(`Delete "${q.prompt}" and any linked follow-ups?`)) return;
    try {
      await adminDeleteQuestion(adminKey, q.question_id);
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

  function moveOption(idx, dir) {
    const target = idx + dir;
    if (target < 0 || target >= form.options.length) return;
    const next = [...form.options];
    const temp = next[idx];
    next[idx] = next[target];
    next[target] = temp;
    setForm({ ...form, options: next });
  }

  // Group into Stage -> Root Questions + Nested Follow-ups
  const stages = Array.from(new Set([1, 2, 3, 4, 5, ...questions.map((q) => q.stage)])).sort((a, b) => a - b);
  const rootQuestions = questions.filter((q) => !q.is_follow_up);
  const followUpsByParent = questions.reduce((acc, q) => {
    if (q.is_follow_up && q.parent_question_id) {
      acc[q.parent_question_id] = acc[q.parent_question_id] || [];
      acc[q.parent_question_id].push(q);
    }
    return acc;
  }, {});

  const selectedParentObj = rootQuestions.find((q) => q.question_id === form.parent_question_id);
  const stageRootsForPosition = rootQuestions.filter(
    (q) => q.stage === Number(form.stage) && q.question_id !== editingId
  );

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
          <h1 className="page-title">Dynamic Question Hierarchy</h1>
          <p className="page-subtitle">
            Reorder, edit, add, or branch questions across Stages 1–5. IDs are managed automatically—changes update the Gen-AI chat right away.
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

      {editorError && editingId === null && (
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
        const stageItems = stageRoots.concat(stageOrphanFollowUps);
        const stageTitle = stageRoots[0]?.stage_title || STAGE_TITLES[stageNum] || `Stage ${stageNum}`;

        return (
          <div key={stageNum} className="card" style={{ marginBottom: 18 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
              <div>
                <span className="pill pill-blue">Stage {stageNum}</span>
                <span style={{ fontWeight: 700, fontSize: 16, marginLeft: 10 }}>{stageTitle}</span>
                <span className="text-muted" style={{ fontSize: 12, marginLeft: 10 }}>
                  ({stageItems.length} {stageItems.length === 1 ? 'question' : 'questions'})
                </span>
              </div>
              <button
                type="button"
                className="btn-secondary"
                style={{ padding: '5px 11px', fontSize: 12 }}
                onClick={() => openNewQuestion(stageNum, null)}
              >
                <Plus size={13} /> Add Question
              </button>
            </div>

            {stageItems.length === 0 && (
              <div className="text-muted" style={{ fontSize: 13, padding: '8px 4px' }}>
                No questions in this stage yet.
              </div>
            )}

            {stageItems.map((q, idx) => {
              const children = followUpsByParent[q.question_id] || [];
              return (
                <div key={q.question_id} style={{ marginBottom: 12 }}>
                  <div className="card-muted" style={{ background: '#f8fafc' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
                      <div style={{ flex: 1 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6, flexWrap: 'wrap' }}>
                          <span className="pill pill-dark" style={{ fontSize: 10 }}>Q{idx + 1}</span>
                          <span className="pill pill-blue" style={{ fontSize: 10 }}>
                            {SELECTION_LABELS[q.selection_type] || q.selection_type}
                          </span>
                          {children.length > 0 && (
                            <span className="pill pill-amber" style={{ fontSize: 10 }}>
                              <GitBranch size={10} /> {children.length} {children.length === 1 ? 'Branch' : 'Branches'}
                            </span>
                          )}
                        </div>
                        <div style={{ fontWeight: 600, fontSize: 14.5, marginBottom: 10, color: '#111827' }}>
                          {q.prompt}
                        </div>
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

                      <div style={{ display: 'flex', gap: 5, alignItems: 'center' }}>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 7px' }}
                          disabled={idx === 0}
                          onClick={() => handleMoveInStage(stageRoots, idx, -1)}
                          title="Move earlier"
                        >
                          <ArrowUp size={12} />
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 7px' }}
                          disabled={idx >= stageRoots.length - 1}
                          onClick={() => handleMoveInStage(stageRoots, idx, 1)}
                          title="Move later"
                        >
                          <ArrowDown size={12} />
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 10px', fontSize: 11.5 }}
                          onClick={() => openNewQuestion(q.stage, q)}
                          title="Add conditional follow-up"
                        >
                          <GitBranch size={12} /> + Follow-Up
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 10px', fontSize: 11.5 }}
                          onClick={() => openEditQuestion(q)}
                        >
                          <Pencil size={12} /> Edit
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '5px 8px', fontSize: 11.5, color: '#dc2626' }}
                          onClick={() => handleDelete(q)}
                          title="Delete question"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </div>
                  </div>

                  {/* Nested Follow-up Branches */}
                  {children.map((child) => {
                    const triggerLabel =
                      q.options.find((o) => o.id === child.trigger_option_id)?.label || child.trigger_option_id || 'any answer';
                    return (
                      <div
                        key={child.question_id}
                        style={{
                          marginLeft: 28,
                          marginTop: 8,
                          paddingLeft: 14,
                          borderLeft: '2px solid var(--brand-accent)',
                        }}
                      >
                        <div className="card-muted" style={{ background: 'var(--brand-accent-soft)', borderColor: '#bfdbfe' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
                            <div style={{ flex: 1 }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4, flexWrap: 'wrap' }}>
                                <span className="pill pill-amber" style={{ fontSize: 10 }}>
                                  <GitBranch size={10} /> Asked if &ldquo;{triggerLabel}&rdquo;
                                </span>
                                <span className="pill pill-blue" style={{ fontSize: 10 }}>
                                  {SELECTION_LABELS[child.selection_type] || child.selection_type}
                                </span>
                              </div>
                              <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 8 }}>{child.prompt}</div>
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
                                style={{ padding: '5px 10px', fontSize: 11.5 }}
                                onClick={() => openEditQuestion(child)}
                              >
                                <Pencil size={12} /> Edit
                              </button>
                              <button
                                type="button"
                                className="btn-secondary"
                                style={{ padding: '5px 8px', fontSize: 11.5, color: '#dc2626' }}
                                onClick={() => handleDelete(child)}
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

      {/* Slide-Over Question Builder Drawer */}
      {editingId !== null && (
        <div className="drawer-backdrop" onClick={() => setEditingId(null)}>
          <form
            className="admin-drawer"
            onClick={(e) => e.stopPropagation()}
            onSubmit={handleSaveForm}
          >
            <div className="drawer-header">
              <div>
                <div className="section-label" style={{ marginBottom: 2 }}>
                  {editingId === '__new__' ? 'Create Question' : 'Edit Question'}
                </div>
                <h2 style={{ margin: 0, fontSize: 18 }}>
                  {form.is_follow_up ? 'Conditional Follow-Up Question' : 'Stage Question Builder'}
                </h2>
              </div>
              <button type="button" className="btn-secondary" style={{ padding: 6 }} onClick={() => setEditingId(null)}>
                <X size={16} />
              </button>
            </div>

            <div className="drawer-body">
              {/* 1. Question Prompt */}
              <div className="drawer-section">
                <label className="field-label">
                  What should VentureSim AI ask the founder?
                  <textarea
                    rows={2}
                    className="chat-input"
                    style={{ width: '100%', marginTop: 6, resize: 'vertical' }}
                    placeholder="e.g., How will you handle product returns and exchanges?"
                    value={form.prompt}
                    onChange={(e) => setForm({ ...form, prompt: e.target.value })}
                    autoFocus
                  />
                </label>
              </div>

              {/* 2. Stage & Position */}
              <div className="drawer-section">
                <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                  <label className="field-label">
                    Stage
                    <select
                      className="chat-input"
                      style={{ width: '100%', marginTop: 6 }}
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
                  </label>

                  <label className="field-label">
                    Answer Format
                    <select
                      className="chat-input"
                      style={{ width: '100%', marginTop: 6 }}
                      value={form.selection_type}
                      onChange={(e) => setForm({ ...form, selection_type: e.target.value })}
                    >
                      <option value="single_choice">Single Choice (Tap 1 pill)</option>
                      <option value="multi_choice">Multiple Choice (Pick several)</option>
                      <option value="range_pills">Range Pills (Price / Size)</option>
                    </select>
                  </label>
                </div>

                {!form.is_follow_up && stageRootsForPosition.length > 0 && (
                  <label className="field-label" style={{ display: 'block', marginTop: 12 }}>
                    Position in Stage {form.stage}
                    <select
                      className="chat-input"
                      style={{ width: '100%', marginTop: 6 }}
                      value={form.order}
                      onChange={(e) => setForm({ ...form, order: Number(e.target.value) })}
                    >
                      <option value={Math.max(1, (stageRootsForPosition[0]?.order || 10) - 5)}>
                        First in Stage {form.stage}
                      </option>
                      {stageRootsForPosition.map((sq, i) => {
                        const nextOrder = stageRootsForPosition[i + 1]?.order;
                        const betweenOrder = nextOrder ? Math.round((sq.order + nextOrder) / 2) : sq.order + 10;
                        return (
                          <option key={sq.question_id} value={betweenOrder}>
                            After: &ldquo;{sq.prompt.slice(0, 52)}{sq.prompt.length > 52 ? '...' : ''}&rdquo;
                          </option>
                        );
                      })}
                    </select>
                  </label>
                )}
              </div>

              {/* 3. Sentence-Style Conditional Logic */}
              <div className="drawer-section">
                <div className="field-label" style={{ marginBottom: 8 }}>When should this question appear?</div>
                <div className="mode-segmented" style={{ width: '100%', marginBottom: 10 }}>
                  <button
                    type="button"
                    className={`mode-btn ${!form.is_follow_up ? 'active' : ''}`}
                    style={{ flex: 1, justifyContent: 'center', fontSize: 12.5 }}
                    onClick={() => setForm({ ...form, is_follow_up: false })}
                  >
                    Ask everyone in Stage {form.stage}
                  </button>
                  <button
                    type="button"
                    className={`mode-btn ${form.is_follow_up ? 'active' : ''}`}
                    style={{ flex: 1, justifyContent: 'center', fontSize: 12.5 }}
                    onClick={() =>
                      setForm({
                        ...form,
                        is_follow_up: true,
                        parent_question_id: form.parent_question_id || rootQuestions[0]?.question_id || '',
                        trigger_option_id:
                          form.trigger_option_id ||
                          rootQuestions[0]?.options?.[0]?.id ||
                          '',
                      })
                    }
                  >
                    <GitBranch size={13} /> Only as a follow-up
                  </button>
                </div>

                {form.is_follow_up && (
                  <div className="logic-sentence-box">
                    <div className="logic-row">
                      <span className="logic-word">Show this question if</span>
                      <select
                        className="chat-input"
                        style={{ flex: 1, fontSize: 12.5 }}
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
                        <option value="">Choose previous question...</option>
                        {rootQuestions
                          .filter((r) => r.question_id !== editingId)
                          .map((r) => (
                            <option key={r.question_id} value={r.question_id}>
                              Stage {r.stage}: {r.prompt.slice(0, 58)}
                            </option>
                          ))}
                      </select>
                    </div>
                    <div className="logic-row">
                      <span className="logic-word">is answered with</span>
                      <select
                        className="chat-input"
                        style={{ flex: 1, fontSize: 12.5 }}
                        value={form.trigger_option_id}
                        onChange={(e) => setForm({ ...form, trigger_option_id: e.target.value })}
                      >
                        {(selectedParentObj?.options || []).map((o) => (
                          <option key={o.id} value={o.id}>{o.label}</option>
                        ))}
                      </select>
                    </div>
                  </div>
                )}
              </div>

              {/* 4. Selectable Options Builder */}
              <div className="drawer-section">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 6 }}>
                  <span className="field-label" style={{ margin: 0 }}>Clickable Answer Chips</span>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: '4px 9px', fontSize: 11.5 }}
                      onClick={() => setBulkMode(!bulkMode)}
                    >
                      <ListPlus size={12} /> {bulkMode ? 'Back to List' : 'Bulk Paste'}
                    </button>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: '4px 9px', fontSize: 11.5 }}
                      onClick={() =>
                        setForm({
                          ...form,
                          options: [
                            ...form.options,
                            { id: `__auto_${Date.now()}`, label: 'Not sure yet', is_not_sure: true },
                          ],
                        })
                      }
                    >
                      <HelpCircle size={12} /> + Not sure
                    </button>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: '4px 9px', fontSize: 11.5 }}
                      onClick={() =>
                        setForm({
                          ...form,
                          options: [
                            ...form.options,
                            { id: `__auto_${Date.now()}`, label: '', is_not_sure: false },
                          ],
                        })
                      }
                    >
                      <Plus size={12} /> Add Chip
                    </button>
                  </div>
                </div>

                {bulkMode ? (
                  <div>
                    <textarea
                      rows={5}
                      className="chat-input"
                      style={{ width: '100%', fontSize: 13 }}
                      placeholder={'Paste one option per line:\nOwn warehouse\nThird-party 3PL\nDropshipping\nNot sure yet'}
                      value={bulkText}
                      onChange={(e) => setBulkText(e.target.value)}
                    />
                    <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 8 }}>
                      <button type="button" className="btn-primary" style={{ padding: '6px 12px', fontSize: 12 }} onClick={applyBulkOptions}>
                        Replace Chips from List
                      </button>
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'grid', gap: 8 }}>
                    {form.options.map((opt, idx) => (
                      <div key={idx} className="option-editor-row">
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                          <button
                            type="button"
                            className="icon-tiny-btn"
                            disabled={idx === 0}
                            onClick={() => moveOption(idx, -1)}
                            title="Move up"
                          >
                            <ArrowUp size={11} />
                          </button>
                          <button
                            type="button"
                            className="icon-tiny-btn"
                            disabled={idx === form.options.length - 1}
                            onClick={() => moveOption(idx, 1)}
                            title="Move down"
                          >
                            <ArrowDown size={11} />
                          </button>
                        </div>

                        <input
                          className="chat-input"
                          style={{ flex: 1, fontSize: 13 }}
                          placeholder={`Choice ${idx + 1} (e.g., Direct online selling)`}
                          value={opt.label}
                          onChange={(e) => {
                            const next = [...form.options];
                            next[idx] = { ...next[idx], label: e.target.value };
                            setForm({ ...form, options: next });
                          }}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') {
                              e.preventDefault();
                              setForm({
                                ...form,
                                options: [
                                  ...form.options,
                                  { id: `__auto_${Date.now()}`, label: '', is_not_sure: false },
                                ],
                              });
                            }
                          }}
                        />

                        <button
                          type="button"
                          className={`pill ${opt.is_not_sure ? 'pill-amber' : ''}`}
                          style={{
                            border: '1px solid #d1d5db',
                            background: opt.is_not_sure ? '#fffbeb' : '#fff',
                            cursor: 'pointer',
                            textTransform: 'none',
                          }}
                          onClick={() => {
                            const next = [...form.options];
                            next[idx] = { ...next[idx], is_not_sure: !next[idx].is_not_sure };
                            setForm({ ...form, options: next });
                          }}
                          title="Mark as uncertain ('Not sure yet' fallback)"
                        >
                          {opt.is_not_sure ? 'Uncertain ✓' : 'Normal'}
                        </button>

                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: '6px 8px', color: '#dc2626' }}
                          onClick={() => setForm({ ...form, options: form.options.filter((_, i) => i !== idx) })}
                          title="Remove option"
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* 5. Live Chat Preview */}
              <div className="drawer-section" style={{ borderBottom: 'none', paddingBottom: 0 }}>
                <div className="section-label" style={{ marginBottom: 8 }}>Live Chat Preview</div>
                <div className="chat-preview-card">
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                    <div className="genai-avatar-sm" style={{ marginTop: 0 }}>
                      <Sparkles size={12} color="var(--brand-accent)" />
                    </div>
                    <span style={{ fontWeight: 600, fontSize: 13 }}>
                      {form.prompt.trim() || 'Your question will appear here...'}
                    </span>
                  </div>
                  <div className="chip-grid" style={{ marginTop: 4 }}>
                    {form.options
                      .filter((o) => o.label.trim())
                      .map((o, i) => (
                        <span key={i} className={`genai-chip ${o.is_not_sure ? 'not-sure' : ''}`} style={{ cursor: 'default', fontSize: 12, padding: '6px 12px' }}>
                          {o.label}
                        </span>
                      ))}
                  </div>
                </div>
              </div>
            </div>

            {editorError && (
              <div style={{ padding: '0 22px 10px 22px' }}>
                <div className="text-red" style={{ fontSize: 12.5 }}>{editorError}</div>
              </div>
            )}

            <div className="drawer-footer">
              <button type="button" className="btn-secondary" onClick={() => setEditingId(null)}>
                Cancel
              </button>
              <button type="submit" className="btn-primary" disabled={saving}>
                {saving ? 'Saving...' : editingId === '__new__' ? 'Add to Question Flow' : 'Save Changes'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
