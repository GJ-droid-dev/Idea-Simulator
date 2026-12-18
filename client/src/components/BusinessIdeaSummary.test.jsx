import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import BusinessIdeaSummary from './BusinessIdeaSummary';
import simData from '../test/fixtures/simData.json';

/**
 * What the summary panel calls the business, and what it says they sell.
 *
 * Both were printing internals. The heading read "Home Launch Plan" - the
 * benchmark key plus a mode, set in bold as if the founder had named it - and
 * "What you sell" answered "Home" to somebody who had written a paragraph about
 * luxury candles. Neither is wrong in the model; both read as the app having
 * understood nothing.
 */
const renderPanel = (twinOver = {}) =>
  render(
    <BusinessIdeaSummary
      twin={{ ...simData.twin, ...twinOver }}
      onProfileChange={() => {}}
    />,
  );

describe('what the summary panel says you sell', () => {
  it('names the category the way the question offered it', () => {
    renderPanel({ category: 'Home' });
    expect(screen.getByText('Home decor & furniture')).toBeInTheDocument();
  });

  it('never prints the bare benchmark key', () => {
    renderPanel({ category: 'Home' });
    expect(screen.queryByText('Home')).not.toBeInTheDocument();
  });

  it('reads as plain retail when no category was ever established', () => {
    renderPanel({ category: 'General' });
    expect(screen.getByText('General retail')).toBeInTheDocument();
  });

  it('still shows something for a category it does not recognise', () => {
    renderPanel({ category: 'Candles' });
    expect(screen.getByText('Candles')).toBeInTheDocument();
  });
});

describe('what the summary panel calls the business', () => {
  it("shows the founder's own name when there is one", () => {
    renderPanel({ venture_name: 'Nestwell Candles' });
    expect(screen.getByText('Nestwell Candles')).toBeInTheDocument();
  });

  it('falls back to a placeholder, not to the category key', () => {
    renderPanel({ venture_name: 'Your launch plan', category: 'Home' });
    expect(screen.getByText('Your launch plan')).toBeInTheDocument();
    expect(screen.queryByText(/Home Launch Plan/)).not.toBeInTheDocument();
  });
});

describe('changing the category', () => {
  const edit = (twinOver = {}) => {
    const r = renderPanel(twinOver);
    fireEvent.click(screen.getByRole('button', { name: /edit/i }));
    return r;
  };

  it('offers the categories by name, not by key', () => {
    edit({ category: 'Home' });
    const picker = screen.getByRole('combobox');
    expect(picker.value).toBe('Home');
    expect(screen.getByRole('option', { name: 'Home decor & furniture' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Fashion & apparel' })).toBeInTheDocument();
  });

  it('hands the key back, so the benchmarks still resolve', () => {
    let saved = null;
    render(
      <BusinessIdeaSummary
        twin={{ ...simData.twin, category: 'Home' }}
        onProfileChange={(d) => { saved = d; }}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: /edit/i }));
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'Beauty' } });
    fireEvent.click(screen.getByRole('button', { name: /save changes/i }));
    expect(saved.category).toBe('Beauty');
  });

  it('keeps a category it does not know rather than silently reassigning it', () => {
    edit({ category: 'Candles' });
    expect(screen.getByRole('combobox').value).toBe('Candles');
  });
});
