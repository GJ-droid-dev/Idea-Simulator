import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { exportAsCsv, exportAsJson } from './exportResults';
import simData from '../test/fixtures/simData.json';

/* The fixture is a real /api/v1/simulate response, generated from the engine rather
   than written by hand, so a change to the response shape shows up here instead of
   in a founder's downloaded file. */

let captured;

beforeEach(() => {
  captured = [];
  // jsdom treats a click on a blob href as navigation and logs a "Not implemented"
  // for each one. The download itself is the browser's job, not this code's.
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
  // jsdom has no object URLs. Capture the Blob the download would have been given.
  vi.stubGlobal('URL', {
    ...URL,
    createObjectURL: (blob) => {
      captured.push(blob);
      return 'blob:stub';
    },
    revokeObjectURL: () => {},
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function captureText(fn) {
  fn();
  expect(captured).toHaveLength(1);
  return await captured[0].text();
}

describe('exportAsCsv', () => {
  it('exports the real response without throwing', async () => {
    const csv = await captureText(() => exportAsCsv({ simData }));
    expect(csv.length).toBeGreaterThan(500);
  });

  it('uses CRLF, as spreadsheets expect', async () => {
    const csv = await captureText(() => exportAsCsv({ simData }));
    expect(csv).toContain('\r\n');
  });

  it('carries the figures a founder would check', async () => {
    const csv = await captureText(() => exportAsCsv({ simData }));
    expect(csv).toContain('Net Monthly Profit');
    expect(csv).toContain(String(simData.baseline.net_monthly_profit));
    expect(csv).toContain('Orders Shipped');
    expect(csv).toContain('Cash Runway (Months)');
  });

  it('includes the twelve-month projection when there is one', async () => {
    const csv = await captureText(() => exportAsCsv({ simData }));
    expect(simData.projections_12m?.baseline?.months?.length).toBeGreaterThan(0);
    expect(csv).toContain('12-MONTH P&L & CASH FLOW (BASELINE)');
    expect(csv).toContain('Net Revenue (Ex-GST)');
  });

  it('quotes a field containing a comma so columns do not shift', async () => {
    // A single unquoted comma in a summary silently moves every later column of
    // that row, which is the kind of corruption nobody notices until the numbers
    // are already in a deck.
    const withComma = {
      ...simData,
      plain_summary: { ...simData.plain_summary, business_state_label: 'Losing money, badly' },
    };
    const csv = await captureText(() => exportAsCsv({ simData: withComma }));
    expect(csv).toContain('"Losing money, badly"');
  });

  it('doubles an embedded quote rather than ending the field', async () => {
    const withQuote = {
      ...simData,
      plain_summary: { ...simData.plain_summary, business_state_label: 'The "safe" option' },
    };
    const csv = await captureText(() => exportAsCsv({ simData: withQuote }));
    expect(csv).toContain('"The ""safe"" option"');
  });

  it('quotes a field containing a newline', async () => {
    const withNewline = {
      ...simData,
      plain_summary: { ...simData.plain_summary, business_state_label: 'Line one\nLine two' },
    };
    const csv = await captureText(() => exportAsCsv({ simData: withNewline }));
    expect(csv).toContain('"Line one\nLine two"');
  });

  it('writes an empty cell for a missing value, not "null"', async () => {
    const missing = {
      ...simData,
      baseline: { ...simData.baseline, breakeven_orders: null },
    };
    const csv = await captureText(() => exportAsCsv({ simData: missing }));
    expect(csv).not.toContain('null');
  });
});

describe('exportAsJson', () => {
  it('round-trips to valid JSON carrying the twin and scenarios', async () => {
    const text = await captureText(() =>
      exportAsJson({ simData, messages: [], answers: { s1_category: ['Home'] } })
    );
    const parsed = JSON.parse(text);
    expect(parsed.digital_twin.category).toBe(simData.twin.category);
    expect(parsed.scenarios.baseline.net_monthly_profit).toBe(simData.baseline.net_monthly_profit);
    expect(parsed.questionnaire_answers).toEqual({ s1_category: ['Home'] });
    expect(parsed.exported_at).toMatch(/^\d{4}-\d{2}-\d{2}T/);
  });

  it('flattens chat messages to role and text', async () => {
    const messages = [
      { role: 'user', text: 'I sell home decor' },
      { role: 'assistant', card: { prompt: 'Which category?' } },
    ];
    const parsed = JSON.parse(await captureText(() => exportAsJson({ simData, messages, answers: {} })));
    expect(parsed.chat_history).toEqual([
      { role: 'user', text: 'I sell home decor' },
      { role: 'assistant', text: 'Which category?' },
    ]);
  });
});
