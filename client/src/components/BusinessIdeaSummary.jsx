import React, { useState } from 'react';
import { Pencil, Check, X } from 'lucide-react';

/* Where each number came from, said the way a founder would say it. */
const PROVENANCE = {
  FOUNDER_ESTIMATE: { label: 'you told us', tone: 'yours' },
  ACTUAL_30D: { label: 'your last 30 days', tone: 'yours' },
  IMPORTED_CSV: { label: 'from your upload', tone: 'yours' },
  BENCHMARK_AVG: { label: 'we assumed this', tone: 'guess' },
  UNKNOWN: { label: 'still unknown', tone: 'guess' },
};

/* Values arrive from the mapper as slugs like "own_website". Nothing on this
   screen should read like a database field. */
function humanise(v) {
  if (typeof v !== 'string' || !v) return v;
  if (!v.includes('_')) return v;
  const words = v.replace(/_/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function Chip({ param }) {
  const p = PROVENANCE[param?.provenance] || PROVENANCE.UNKNOWN;
  return <span className={`bis-chip bis-chip-${p.tone}`}>{p.label}</span>;
}

export default function BusinessIdeaSummary({ twin, onParamChange, onProfileChange }) {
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

  // The numbers the forecast actually rests on. Percentages are stored as
  // decimals, so they are scaled on the way in and out of the input.
  const numbers = [
    { key: 'average_order_value', label: 'A typical order is worth', prefix: sym, step: 1 },
    { key: 'monthly_visitors', label: isNew ? 'Visitors you expect a month' : 'Visitors last month', step: 100 },
    { key: 'customer_acquisition_cost', label: 'Ads cost, to win one customer', prefix: sym, step: 1 },
    { key: 'site_conversion_rate', label: 'Visitors who actually buy', suffix: '%', pct: true, step: 0.1 },
    { key: 'return_rate', label: 'Orders that come back', suffix: '%', pct: true, step: 0.5 },
    { key: 'cogs_percentage', label: 'Of the price, the product costs', suffix: '%', pct: true, step: 1 },
    { key: 'fixed_monthly_bills', label: 'Fixed bills a month', prefix: sym, step: 500 },
    { key: 'daily_packing_limit', label: 'Orders you can pack a day', step: 1 },
  ].filter((n) => twin[n.key]);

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
          { k: 'category', label: 'What you sell' },
          { k: 'geography', label: 'Where you sell it' },
          { k: 'business_type', label: 'How you sell it' },
          { k: 'primary_channel', label: 'Where customers find you' },
        ].map(({ k, label }) => (
          <div key={k} className="bis-cell">
            <p className="bis-k">
              {label}
              {assumed.has(k) && <span className="bis-chip bis-chip-guess">we assumed this</span>}
            </p>
            {editing ? (
              <input type="text" value={draft[k]} onChange={set(k)} />
            ) : (
              <p className="bis-val">{humanise(twin[k]) || <span className="bis-empty">not set</span>}</p>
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

      {/* ---- the numbers, and whose they are ---- */}
      <div className="bis-nums">
        <p className="bis-numhead">
          The numbers behind the forecast
          <span>Anything marked <b>we assumed this</b> is a category average, not yours. Those are the ones worth correcting first.</span>
        </p>
        {numbers.map((n) => {
          const param = twin[n.key];
          const shown = n.pct ? +(param.nominal * 100).toFixed(2) : Math.round(param.nominal * 100) / 100;
          return (
            <div key={n.key} className="bis-num">
              <span className="bis-numlabel">{n.label}</span>
              <Chip param={param} />
              <span className="bis-numinput">
                {n.prefix && <i>{n.prefix}</i>}
                <input
                  type="number"
                  step={n.step}
                  value={shown}
                  onChange={(e) => {
                    const raw = Number(e.target.value);
                    if (!Number.isFinite(raw)) return;
                    onParamChange(n.key, n.pct ? raw / 100 : raw);
                  }}
                />
                {n.suffix && <i>{n.suffix}</i>}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
