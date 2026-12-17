import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AssumptionsVsAverage from './AssumptionsVsAverage';
import simData from '../test/fixtures/simData.json';

const benchmark = {
  average_order_value: 1850,
  customer_acquisition_cost: 610,
  monthly_visitors: 18000,
  site_conversion_rate: 0.02,
  return_rate: 0.14,
  cogs_percentage: 0.48,
  fixed_monthly_bills: 40000,
  daily_packing_limit: 15,
  repeat_order_share: 0.3,
};

const twinWith = (over = {}) => ({ ...simData.twin, ...over });

describe('AssumptionsVsAverage', () => {
  it('names the category the way the question offered it', () => {
    // The twin carries the key "Home". A founder who picked the nearest option
    // for their candles should see which bucket that was, not a one-word version
    // that reads as a claim about what they sell.
    render(<AssumptionsVsAverage twin={twinWith({ category: 'Home' })} benchmark={benchmark} />);
    expect(screen.getByRole('heading').textContent).toMatch(/home decor & furniture/i);
  });

  it('falls back to something readable for a category it does not know', () => {
    render(<AssumptionsVsAverage twin={twinWith({ category: 'Zzz' })} benchmark={benchmark} />);
    expect(screen.getByRole('heading').textContent).not.toMatch(/undefined/i);
  });

  it('offers an explanation beside the figures', () => {
    render(<AssumptionsVsAverage twin={twinWith()} benchmark={benchmark} />);
    expect(screen.getAllByRole('button', { name: /what .* means/i }).length).toBeGreaterThan(0);
  });

  it('says where a guessed figure came from, not just that it is a guess', async () => {
    // "our guess" told a founder the number was not theirs and nothing else -
    // not whose it was, nor how to stop it being a guess.
    const user = userEvent.setup();
    render(
      <AssumptionsVsAverage
        twin={twinWith({ assumed_fields: ['customer_acquisition_cost'] })}
        benchmark={benchmark}
      />,
    );
    // More than one figure can be a guess; any of their marks will do.
    const marks = screen.getAllByRole('button', { name: /what our guess means/i });
    expect(marks.length).toBeGreaterThan(0);
    await user.hover(marks[0]);
    const tip = screen.getByRole('tooltip').textContent;
    expect(tip).toMatch(/benchmark/i);
    expect(tip).toMatch(/home decor & furniture/i);
  });

  it('explains the product-cost row in terms of what is in and out of it', async () => {
    const user = userEvent.setup();
    render(<AssumptionsVsAverage twin={twinWith()} benchmark={benchmark} />);
    const row = screen.getByRole('button', { name: /what the product itself costs/i });
    await user.hover(row);
    const tip = screen.getByRole('tooltip').textContent;
    expect(tip).toMatch(/without GST/i);
    expect(tip).toMatch(/leaves out/i);
  });

  it('renders nothing at all without a benchmark to compare against', () => {
    const { container } = render(<AssumptionsVsAverage twin={twinWith()} benchmark={{}} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('never prints a raw NaN or undefined', () => {
    const { container } = render(<AssumptionsVsAverage twin={twinWith()} benchmark={benchmark} />);
    expect(container.textContent).not.toMatch(/NaN|undefined|\[object Object\]/);
  });
});
