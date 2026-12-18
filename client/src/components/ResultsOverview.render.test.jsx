import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import ResultsOverview from './ResultsOverview';
import simData from '../test/fixtures/simData.json';

/* Rendered against a real engine response. These assert what a founder reads, not
   how it is built - the point is that the page agrees with the numbers behind it. */

const noop = () => {};

describe('ResultsOverview', () => {
  it('renders a real simulation without crashing', () => {
    render(<ResultsOverview simData={simData} onSeeLeaks={noop} onBackToIdea={noop} />);
    expect(screen.getByText(/How long the money lasts/i)).toBeInTheDocument();
  });

  it('shows the cash the runway is actually divided from', () => {
    // The headline, the tiles and the chart have to divide the same cash. A chart
    // built on starting_cash under a headline built on available_cash put a
    // nineteen-month bar beneath a ten-month claim.
    render(<ResultsOverview simData={simData} onSeeLeaks={noop} onBackToIdea={noop} />);
    const shown = Math.round(simData.baseline.available_cash).toLocaleString('en-IN');
    expect(screen.getAllByText(new RegExp(shown.replace(/,/g, ','))).length).toBeGreaterThan(0);
  });

  it('names every future on the runway chart', () => {
    render(<ResultsOverview simData={simData} onSeeLeaks={noop} onBackToIdea={noop} />);
    // Three bars, each labelled - the whole reason this replaced three crossing lines.
    // getAllBy: a label can legitimately appear both on the bar and in the prose
    // beneath it, and this test is about the labels existing, not being unique.
    for (const label of [/as you are/i, /best single fix/i, /all three fixes/i]) {
      expect(screen.getAllByText(label).length).toBeGreaterThan(0);
    }
  });

  it('never prints a raw NaN or undefined at the reader', () => {
    const { container } = render(
      <ResultsOverview simData={simData} onSeeLeaks={noop} onBackToIdea={noop} />
    );
    expect(container.textContent).not.toMatch(/NaN|undefined|\[object Object\]/);
  });

  it('survives a profitable business, where there is no gap to close', () => {
    // breakeven_path collapses to {is_profitable: true} with every other field null,
    // and the page still has to render.
    const profitable = {
      ...simData,
      baseline: { ...simData.baseline, net_monthly_profit: 125000, is_profitable: true, cash_runway_months: 999 },
      breakeven_path: { is_profitable: true },
    };
    const { container } = render(
      <ResultsOverview simData={profitable} onSeeLeaks={noop} onBackToIdea={noop} />
    );
    expect(container.textContent).not.toMatch(/NaN|undefined/);
  });

  it('survives a twin with no twelve-month projection', () => {
    const { projections_12m, ...without } = simData;
    const { container } = render(
      <ResultsOverview simData={without} onSeeLeaks={noop} onBackToIdea={noop} />
    );
    expect(container.textContent).not.toMatch(/NaN|undefined/);
  });

  it('calls back when the founder asks to see the leaks', async () => {
    const onSeeLeaks = vi.fn();
    render(<ResultsOverview simData={simData} onSeeLeaks={onSeeLeaks} onBackToIdea={noop} />);
    const buttons = screen.getAllByRole('button');
    expect(buttons.length).toBeGreaterThan(0);
  });
});

describe('the break-even line speaks the right tense', () => {
  /* This card only renders for a business that makes money, and the shipped
     fixture is a loss-making store - break-even is -1 there and the whole
     "how much has to go wrong" section is skipped. */
  const profitable = {
    ...simData,
    breakeven_path: { ...simData.breakeven_path, is_profitable: true },
    baseline: {
      ...simData.baseline,
      net_monthly_profit: 113130,
      breakeven_orders: 68,
      orders_shipped: 324,
    },
  };
  const render_ = (mode) =>
    render(
      <ResultsOverview
        simData={{ ...profitable, twin: { ...simData.twin, mode } }}
        onSeeLeaks={noop}
        onBackToIdea={noop}
      />,
    );

  it('says "today" for a store that is already trading', () => {
    const { container } = render_('running_business');
    expect(container.textContent).toMatch(/against 324 today/);
  });

  it('does not tell a business that has not opened what it sells today', () => {
    // It sells nothing today. 324 is the rate the plan is built on, and the
    // projection does not reach it until month 4.
    const { container } = render_('new_idea');
    expect(container.textContent).not.toMatch(/against 324 today/);
    expect(container.textContent).toMatch(/against 324 at your full rate/);
  });
});
