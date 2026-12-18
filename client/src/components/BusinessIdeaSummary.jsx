import React, { useState } from 'react';
import { Pencil, Check, X } from 'lucide-react';
import FieldHelp from './FieldHelp';
import { CATEGORY_OPTIONS, categoryName } from '../utils/categoryLabel';

/* Values arrive from the mapper as slugs like "own_website". Nothing on this
   screen should read like a database field. */
function humanise(v) {
  if (typeof v !== 'string' || !v) return v;
  if (!v.includes('_')) return v;
  const words = v.replace(/_/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export default function BusinessIdeaSummary({ twin, onProfileChange }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(null);

  const curr = twin.currency;
  const sym = curr === 'INR' ? '₹' : '$';
  const isNew = twin.mode === 'new_idea';
  // What the app filled in for itself, as the mapper recorded it.
  const assumed = new Set(twin.assumed_fields || []);

  const start = () => {
    setDraft({
      venture_name: twin.venture_name || '',
      idea_summary: twin.idea_summary || '',
      category: twin.category || '',
      geography: twin.geography || '',
      business_type: twin.business_type || '',
      primary_channel: twin.primary_channel || '',
    });
    setEditing(true);
  };
  const cancel = () => { setDraft(null); setEditing(false); };
  const save = () => { onProfileChange(draft); setDraft(null); setEditing(false); };
  const set = (k) => (e) => setDraft((d) => ({ ...d, [k]: e.target.value }));


  return (
    <div className="bis">
      <div className="bis-head">
        <div>
          <h2 className="bis-title">Here is what we understood</h2>
          <p className="bis-sub">
            Everything below drives your forecast. If any of it is wrong, change it &mdash; the
            numbers update straight away.
          </p>
        </div>
        {!editing ? (
          <button type="button" className="bis-btn" onClick={start}>
            <Pencil size={13} /> Edit
          </button>
        ) : (
          <div className="bis-head-actions">
            <button type="button" className="bis-btn" onClick={cancel}><X size={13} /> Cancel</button>
            <button type="button" className="bis-btn bis-btn-go" onClick={save}><Check size={13} /> Save changes</button>
          </div>
        )}
      </div>

      {/* ---- the story ---- */}
      <div className="bis-block">
        {editing ? (
          <>
            <label className="bis-field">
              <span>What the business is called</span>
              <input type="text" value={draft.venture_name} onChange={set('venture_name')} />
            </label>
            <label className="bis-field">
              <span>What you are building, in your own words</span>
              <textarea rows={3} value={draft.idea_summary} onChange={set('idea_summary')}
                        placeholder="A one-line description of the business." />
            </label>
          </>
        ) : (
          <>
            <h3 className="bis-name">{twin.venture_name || 'Untitled store'}</h3>
            <p className="bis-idea">
              {twin.idea_summary
                ? twin.idea_summary
                : <span className="bis-empty">No description yet &mdash; add one so the summary reads like your business.</span>}
            </p>
          </>
        )}
      </div>

      {/* ---- the shape of it ---- */}
      {/* These carried no provenance at all, so the guessed ones were the only
          figures on the screen with nothing to mark them. "Money on hand" was the
          worst of it: a 5,00,000 nobody had entered, sat here plainly, and the
          runway headline was drawn straight from it. */}
      <div className="bis-grid">
        {[
          {
            k: 'category',
            label: 'What you sell',
            // "Home" is the benchmark key, not an answer to "what do you sell".
            value: categoryName(twin.category),
            help: 'The closest bucket to your product. It picks which set of industry averages fills in any figure you have not given us, so it is worth being right even when nothing fits exactly.',
          },
          {
            k: 'geography',
            label: 'Where you sell it',
            help: 'How far your orders travel. It sets delivery cost, how much of it is cash on delivery, and whether GST applies at all.',
          },
          {
            k: 'business_type',
            label: 'How you sell it',
            help: 'Your own store, a marketplace, a subscription, or direct to the buyer. It decides which fees come off each order.',
          },
          {
            k: 'primary_channel',
            label: 'Where customers find you',
            help: 'The route most buyers arrive by. It sets what winning a new customer is assumed to cost.',
          },
        ].map(({ k, label, help, value }) => (
          <div key={k} className="bis-cell">
            <p className="bis-k">
              {label}
              <FieldHelp text={help} label={label} />
              {assumed.has(k) && (
                <span className="bis-chip bis-chip-guess">
                  we assumed this
                  <FieldHelp
                    label="we assumed this"
                    text="You did not tell us this one, so we picked the most common answer for a business like yours. Change it if it is wrong - the forecast moves straight away."
                  />
                </span>
              )}
            </p>
            {editing ? (
              /* The category is a fixed list the benchmarks are keyed on, so it
                 is picked rather than typed - a typed "Candles" matches nothing
                 and silently falls back to general retail's economics. */
              k === 'category' ? (
                <select value={draft.category} onChange={set('category')}>
                  {CATEGORY_OPTIONS.map(({ id, label: name }) => (
                    <option key={id} value={id}>{name}</option>
                  ))}
                  {!CATEGORY_OPTIONS.some((c) => c.id === draft.category) && (
                    <option value={draft.category}>{categoryName(draft.category)}</option>
                  )}
                </select>
              ) : (
                <input type="text" value={draft[k]} onChange={set(k)} />
              )
            ) : (
              <p className="bis-val">{value || humanise(twin[k]) || <span className="bis-empty">not set</span>}</p>
            )}
          </div>
        ))}
        <div className="bis-cell">
          <p className="bis-k">Stage</p>
          <p className="bis-val">{isNew ? 'A new idea, not launched' : 'A store already trading'}</p>
        </div>
        <div className="bis-cell">
          <p className="bis-k">
            Money on hand
            {assumed.has('starting_cash') && (
              <span className="bis-chip bis-chip-guess">we assumed this</span>
            )}
          </p>
          <p className="bis-val">{sym}{Math.round(twin.starting_cash).toLocaleString(curr === 'INR' ? 'en-IN' : 'en-US')}</p>
        </div>
      </div>

      {/* The numbers were listed here AND again below as sliders, both editable, on the
          same screen. The slider block says more - a range, the benchmark behind it, and
          wording that follows each figure's provenance rather than the mode, so an
          assumed visitor count is no longer headed "Visitors last month" on a business
          that never measured one. That block stays; this one keeps the shape of the
          business, which the sliders do not cover. */}
    </div>
  );
}
