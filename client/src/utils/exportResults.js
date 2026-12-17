import { fmtMoney } from '../api';

function downloadFile(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function exportAsJson({ simData, messages, answers }) {
  const payload = {
    exported_at: new Date().toISOString(),
    summary: simData.plain_summary,
    digital_twin: simData.twin,
    scenarios: {
      baseline: simData.baseline,
      market_average: simData.market_average,
      stressed: simData.stressed,
    },
    sensitivity_levers: simData.sensitivity_levers,
    recommended_experiment: simData.recommended_experiment,
    reality_checks: simData.reality_checks,
    projections_12m: simData.projections_12m || {},
    questionnaire_answers: answers,
    chat_history: messages.map((m) => ({ role: m.role, text: m.text || m.card?.prompt || '' })),
  };
  downloadFile('venturesim-results.json', JSON.stringify(payload, null, 2), 'application/json');
}

function csvEsc(val) {
  const s = String(val ?? '');
  if (s.includes(',') || s.includes('"') || s.includes('\n')) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

export function exportAsCsv({ simData }) {
  const { twin, baseline, market_average, stressed, sensitivity_levers, plain_summary, recommended_experiment } = simData;
  const rows = [];

  rows.push(['VENTURESIM REPORT', twin.venture_name, twin.mode, twin.currency]);
  rows.push([]);
  if (plain_summary) {
    rows.push(['SUMMARY OF FINDINGS']);
    rows.push(['Business State', plain_summary.business_state_label]);
    rows.push(['Profit Forecast', plain_summary.profit_forecast_summary]);
    rows.push(['Cash Leaks', plain_summary.cash_leaks_summary]);
    rows.push(['What to Fix', plain_summary.what_to_fix_summary]);
    plain_summary.improvement_suggestions.forEach((s, i) => rows.push([`Suggestion ${i + 1}`, s]));
    plain_summary.next_action_steps.forEach((s, i) => rows.push([`Next Step ${i + 1}`, s]));
    rows.push([]);
  }

  rows.push(['3-SCENARIO CALCULATIONS', baseline.scenario_name, market_average.scenario_name, stressed.scenario_name]);
  const metrics = [
    ['Visitors / Clicks', 'visitors'],
    ['Orders Placed', 'orders_placed'],
    ['Packing Cap / Mo', 'packing_cap_monthly'],
    ['Orders Shipped', 'orders_shipped'],
    ['Unfulfilled Orders', 'unfulfilled_orders'],
    ['Gross Sales', 'gross_sales'],
    ['Money Lost to Returns & RTO', 'money_lost_to_returns'],
    ['Card & Platform Fees', 'card_and_platform_fees'],
    ['Actual Sales Kept', 'actual_sales_kept'],
    ['Marketing Spend', 'ad_spend'],
    ['Product Costs (COGS)', 'product_costs'],
    ['Forward Shipping', 'forward_shipping_total'],
    ['Return Handling', 'return_handling_total'],
    ['COD RTO Losses', 'cod_rto_loss_total'],
    ['Fixed Monthly Bills', 'monthly_bills'],
    ['Total Monthly Expenses', 'total_monthly_expenses'],
    ['Net Monthly Profit', 'net_monthly_profit'],
    ['Profit Per Order', 'profit_per_order'],
    ['Breakeven Orders/Mo', 'breakeven_orders'],
    ['Cash Runway (Months)', 'cash_runway_months'],
  ];
  metrics.forEach(([label, key]) => {
    rows.push([label, baseline[key], market_average[key], stressed[key]]);
  });

  rows.push([]);
  rows.push(['PROFIT BOOSTERS (SENSITIVITY)', 'Current', 'Improved', 'Extra Monthly Cash']);
  sensitivity_levers.forEach((lv) => {
    rows.push([lv.label, lv.current_value_display, lv.improved_value_display, lv.extra_monthly_cash]);
  });

  if (Array.isArray(twin.assumptions_ledger) && twin.assumptions_ledger.length > 0) {
    rows.push([]);
    rows.push(['ASSUMPTIONS & BENCHMARKS', 'Value', 'Origin', 'Source', 'Vintage', 'Rationale']);
    twin.assumptions_ledger.forEach((a) => {
      rows.push([
        a.label,
        a.value_display,
        a.is_assumed ? 'Benchmark / Rule' : 'Your Input',
        a.source_name,
        a.data_vintage,
        a.rationale,
      ]);
    });
  }

  const base12m = simData.projections_12m?.baseline;
  if (base12m && Array.isArray(base12m.months) && base12m.months.length > 0) {
    rows.push([]);
    rows.push(['12-MONTH P&L & CASH FLOW (BASELINE)', ...base12m.months.map((m) => m.label)]);
    rows.push(['Orders Shipped', ...base12m.months.map((m) => m.orders_shipped)]);
    rows.push(['Gross MRP Sales', ...base12m.months.map((m) => m.gross_mrp_sales)]);
    rows.push(['Discounts', ...base12m.months.map((m) => m.discounts_total)]);
    rows.push(['GST Collected', ...base12m.months.map((m) => m.gst_output_collected)]);
    rows.push(['Net Revenue (Ex-GST)', ...base12m.months.map((m) => m.net_revenue_ex_gst)]);
    rows.push(['Landed COGS', ...base12m.months.map((m) => m.landed_cogs_sold)]);
    rows.push(['Net Operating Profit', ...base12m.months.map((m) => m.ebitda_net_profit)]);
    rows.push(['Cash Collections', ...base12m.months.map((m) => m.cash_collections_inflow)]);
    rows.push(['Inventory Cash Paid', ...base12m.months.map((m) => m.inventory_cash_outflow)]);
    rows.push(['Ending Cash Balance', ...base12m.months.map((m) => m.ending_cash)]);
    rows.push(['Working Capital Balance', ...base12m.months.map((m) => m.working_capital_balance)]);
  }

  rows.push([]);
  rows.push(['RECOMMENDED VALIDATION TEST', recommended_experiment.title, `Cost: ${recommended_experiment.test_cost}`, `Expected Savings: ${recommended_experiment.expected_monthly_savings}/mo`]);
  rows.push(['Method', recommended_experiment.method]);
  rows.push(['It worked if', recommended_experiment.pass_fail_threshold]);

  const csvContent = rows.map((r) => r.map(csvEsc).join(',')).join('\r\n');
  downloadFile('venturesim-calculations.csv', csvContent, 'text/csv;charset=utf-8;');
}

export function exportPrintableReport({ simData, messages }) {
  const { twin, baseline, market_average, stressed, sensitivity_levers, plain_summary, recommended_experiment } = simData;
  const curr = twin.currency;

  const esc = (s) =>
    String(s ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');

  const html = `<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>VentureSim Report — ${esc(twin.venture_name)}</title>
  <style>
    body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color: #1f1b14; background: #fcfaf5; max-width: 920px; margin: 32px auto; padding: 0 20px; line-height: 1.5; }
    h1 { margin: 0 0 4px 0; font-size: 24px; }
    h2 { margin: 24px 0 10px 0; font-size: 16px; border-bottom: 1px solid #e3daca; padding-bottom: 6px; }
    .muted { color: #665d4d; font-size: 13px; }
    .pill { display: inline-block; padding: 3px 10px; border-radius: 99px; background: #f6ebdb; color: #7a3e0c; font-size: 12px; font-weight: 600; }
    .box { background: #f2ebdf; border: 1px solid #e3daca; border-radius: 8px; padding: 14px 16px; margin-bottom: 12px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }
    th, td { border: 1px solid #e3daca; padding: 8px 10px; text-align: left; }
    th { background: #efe7d9; }
    ul, ol { margin: 6px 0; padding-left: 20px; }
    @media print { body { margin: 12px; } }
  </style>
</head>
<body>
  <div class="pill">${esc(plain_summary?.business_state_label || twin.mode)}</div>
  <h1>VentureSim Feasibility Report: ${esc(twin.venture_name)}</h1>
  <div class="muted">Category: ${esc(twin.category)} · Geography: ${esc(twin.geography)} · Currency: ${esc(curr)} · Generated ${new Date().toLocaleString()}</div>

  <h2>1. Summary of Findings</h2>
  <div class="box">
    <p><strong>Profit Forecast:</strong> ${esc(plain_summary?.profit_forecast_summary)}</p>
    <p><strong>Cash Leaks:</strong> ${esc(plain_summary?.cash_leaks_summary)}</p>
    <p><strong>What to Fix:</strong> ${esc(plain_summary?.what_to_fix_summary)}</p>
  </div>

  <h2>2. Improvement Suggestions & Next Action Steps</h2>
  <div class="box">
    <strong>Improvement Suggestions:</strong>
    <ul>${(plain_summary?.improvement_suggestions || []).map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
    <strong>Next Action Steps:</strong>
    <ol>${(plain_summary?.next_action_steps || []).map((s) => `<li>${esc(s)}</li>`).join('')}</ol>
  </div>

  <h2>3. 3-Scenario Financial & Operational Calculations</h2>
  <table>
    <thead>
      <tr><th>Metric</th><th>${esc(baseline.scenario_name)}</th><th>${esc(market_average.scenario_name)}</th><th>${esc(stressed.scenario_name)}</th></tr>
    </thead>
    <tbody>
      <tr><td>Visitors</td><td>${baseline.visitors}</td><td>${market_average.visitors}</td><td>${stressed.visitors}</td></tr>
      <tr><td>Orders Shipped</td><td>${baseline.orders_shipped}</td><td>${market_average.orders_shipped}</td><td>${stressed.orders_shipped}</td></tr>
      <tr><td>Gross Sales</td><td>${esc(fmtMoney(baseline.gross_sales, curr))}</td><td>${esc(fmtMoney(market_average.gross_sales, curr))}</td><td>${esc(fmtMoney(stressed.gross_sales, curr))}</td></tr>
      <tr><td>Returns & RTO Loss</td><td>-${esc(fmtMoney(baseline.money_lost_to_returns, curr))}</td><td>-${esc(fmtMoney(market_average.money_lost_to_returns, curr))}</td><td>-${esc(fmtMoney(stressed.money_lost_to_returns, curr))}</td></tr>
      <tr><td>Marketing Spend</td><td>${esc(fmtMoney(baseline.ad_spend, curr))}</td><td>${esc(fmtMoney(market_average.ad_spend, curr))}</td><td>${esc(fmtMoney(stressed.ad_spend, curr))}</td></tr>
      <tr><td>Total Expenses</td><td>${esc(fmtMoney(baseline.total_monthly_expenses, curr))}</td><td>${esc(fmtMoney(market_average.total_monthly_expenses, curr))}</td><td>${esc(fmtMoney(stressed.total_monthly_expenses, curr))}</td></tr>
      <tr><td><strong>Net Monthly Profit</strong></td><td><strong>${esc(fmtMoney(baseline.net_monthly_profit, curr))}</strong></td><td><strong>${esc(fmtMoney(market_average.net_monthly_profit, curr))}</strong></td><td><strong>${esc(fmtMoney(stressed.net_monthly_profit, curr))}</strong></td></tr>
      <tr><td>Cash Runway</td><td>${baseline.cash_runway_months >= 999 ? 'Infinite' : baseline.cash_runway_months + ' mos'}</td><td>${market_average.cash_runway_months >= 999 ? 'Infinite' : market_average.cash_runway_months + ' mos'}</td><td>${stressed.cash_runway_months >= 999 ? 'Infinite' : stressed.cash_runway_months + ' mos'}</td></tr>
    </tbody>
  </table>

  <h2>4. Ranked Profit Boosters & Recommended Test</h2>
  <table>
    <thead><tr><th>Lever</th><th>Current</th><th>Target</th><th>Extra Monthly Cash</th></tr></thead>
    <tbody>
      ${sensitivity_levers.map((l) => `<tr><td>${esc(l.label)}</td><td>${esc(l.current_value_display)}</td><td>${esc(l.improved_value_display)}</td><td>+${esc(fmtMoney(l.extra_monthly_cash, curr))}/mo</td></tr>`).join('')}
    </tbody>
  </table>
  <div class="box" style="margin-top:12px;">
    <strong>Priority Test: ${esc(recommended_experiment.title)}</strong><br/>
    ${esc(recommended_experiment.method)}<br/>
    <em>It worked if:</em> ${esc(recommended_experiment.pass_fail_threshold)} (Cost: ${esc(fmtMoney(recommended_experiment.test_cost, curr))})
  </div>

  <h2>5. Chat Transcript</h2>
  <div class="box">
    ${messages.map((m) => `<p><strong>${m.role === 'user' ? 'Founder' : 'VentureSim AI'}:</strong> ${esc(m.text || m.card?.prompt || '')}</p>`).join('')}
  </div>
</body>
</html>`;

  const w = window.open('', '_blank', 'width=960,height=800');
  if (w) {
    w.document.open();
    w.document.write(html);
    w.document.close();
    w.focus();
    setTimeout(() => w.print(), 350);
  }
}
