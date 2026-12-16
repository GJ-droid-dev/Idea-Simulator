import React from 'react';
import {
  TrendingUp,
  Droplets,
  Wrench,
  Lightbulb,
  CheckCircle2,
  Download,
  Printer,
  FileSpreadsheet,
  ArrowRight,
} from 'lucide-react';
import { exportAsCsv, exportAsJson, exportPrintableReport } from '../utils/exportResults';

export default function SimpleFindingsSummary({ simData, messages, answers, onNavigateTab }) {
  const summary = simData?.plain_summary;
  if (!summary) return null;

  return (
    <section className="card" style={{ marginBottom: 22 }} aria-label="Summary of Findings">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap', marginBottom: 16 }}>
        <div>
          <span className="pill pill-blue" style={{ marginBottom: 6 }}>
            {summary.business_state_label}
          </span>
          <h2 style={{ margin: 0, fontSize: 19 }}>Simple Summary of Findings</h2>
          <p className="text-muted" style={{ margin: '3px 0 0 0', fontSize: 12.5 }}>
            What the three analysis pages add up to, and what to do about it.
          </p>
        </div>

        {/* Export Results Controls */}
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button
            type="button"
            className="btn-primary"
            style={{ padding: '7px 12px', fontSize: 12 }}
            onClick={() => exportPrintableReport({ simData, messages })}
          >
            <Printer size={13} /> Export Report (PDF)
          </button>
          <button
            type="button"
            className="btn-secondary"
            style={{ padding: '7px 12px', fontSize: 12 }}
            onClick={() => exportAsCsv({ simData })}
          >
            <FileSpreadsheet size={13} /> Export CSV
          </button>
          <button
            type="button"
            className="btn-secondary"
            style={{ padding: '7px 12px', fontSize: 12 }}
            onClick={() => exportAsJson({ simData, messages, answers })}
          >
            <Download size={13} /> JSON
          </button>
        </div>
      </div>

      {/* 3-Page Simple Summary Grid */}
      <div className="grid-3" style={{ marginBottom: 16 }}>
        <div className="card-muted" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 10 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13.5, marginBottom: 6 }}>
              <TrendingUp size={15} color="var(--brand-accent)" /> Profit Forecast
            </div>
            <p style={{ margin: 0, fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              {summary.profit_forecast_summary}
            </p>
          </div>
          <button
            type="button"
            className="btn-secondary"
            style={{ alignSelf: 'flex-start', padding: '5px 10px', fontSize: 12 }}
            onClick={() => onNavigateTab('forecast')}
          >
            Open Profit Forecast <ArrowRight size={12} />
          </button>
        </div>

        <div className="card-muted" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 10 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13.5, marginBottom: 6 }}>
              <Droplets size={15} color="var(--crimson)" /> Cash Leaks
            </div>
            <p style={{ margin: 0, fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              {summary.cash_leaks_summary}
            </p>
          </div>
          <button
            type="button"
            className="btn-secondary"
            style={{ alignSelf: 'flex-start', padding: '5px 10px', fontSize: 12 }}
            onClick={() => onNavigateTab('leaks')}
          >
            Open Cash Leaks <ArrowRight size={12} />
          </button>
        </div>

        <div className="card-muted" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 10 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13.5, marginBottom: 6 }}>
              <Wrench size={15} color="var(--emerald)" /> What to Fix
            </div>
            <p style={{ margin: 0, fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              {summary.what_to_fix_summary}
            </p>
          </div>
          <button
            type="button"
            className="btn-secondary"
            style={{ alignSelf: 'flex-start', padding: '5px 10px', fontSize: 12 }}
            onClick={() => onNavigateTab('fix')}
          >
            Open What to Fix <ArrowRight size={12} />
          </button>
        </div>
      </div>

      {/* Tailored Improvements & Next Action Steps */}
      <div className="grid-2-asym" style={{ gridTemplateColumns: '1fr 1fr', gap: 14 }}>
        <div style={{ background: 'var(--amber-soft)', border: '1px solid var(--amber-soft)', borderRadius: 8, padding: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13.5, color: 'var(--brand-accent)', marginBottom: 8 }}>
            <Lightbulb size={15} /> Improvement Suggestions
          </div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.55 }}>
            {summary.improvement_suggestions.map((item, idx) => (
              <li key={idx} style={{ marginBottom: 4 }}>{item}</li>
            ))}
          </ul>
        </div>

        <div style={{ background: 'var(--emerald-soft)', border: '1px solid var(--emerald-soft)', borderRadius: 8, padding: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13.5, color: 'var(--emerald)', marginBottom: 8 }}>
            <CheckCircle2 size={15} /> Recommended Next Action Steps
          </div>
          <ol style={{ margin: 0, paddingLeft: 18, fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.55 }}>
            {summary.next_action_steps.map((step, idx) => (
              <li key={idx} style={{ marginBottom: 4 }}>{step}</li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}
