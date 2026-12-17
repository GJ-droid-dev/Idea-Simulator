import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ScreenOurUnderstanding from './ScreenOurUnderstanding';
import simData from '../test/fixtures/simData.json';

/**
 * The GST slab, on the screen a founder confirms before any result opens.
 *
 * It was a bare "GST / Tax Rate %" number box filed under a heading about
 * shipping, with nothing to say we had worked the figure out ourselves - and it
 * sets the revenue every other line on every later page is taken from.
 */
const renderScreen = (twinOver = {}, props = {}) =>
  render(
    <ScreenOurUnderstanding
      simData={{ ...simData, twin: { ...simData.twin, ...twinOver } }}
      onParamChange={props.onParamChange || (() => {})}
      onGoToForecast={() => {}}
      {...props}
    />,
  );

const slab = (pct) => screen.getByRole('button', { name: new RegExp(`^${pct}%$`) });

describe('the GST slab', () => {
  it('offers the rates a seller in India would recognise', () => {
    renderScreen({ gst_rate_pct: 0.18 });
    [0, 5, 12, 18, 28].forEach((pct) => expect(slab(pct)).toBeInTheDocument());
  });

  it('shows which slab is in force', () => {
    renderScreen({ gst_rate_pct: 0.18 });
    expect(slab(18)).toHaveAttribute('aria-pressed', 'true');
    expect(slab(5)).toHaveAttribute('aria-pressed', 'false');
  });

  it('says so when the figure is ours rather than theirs', () => {
    renderScreen({ gst_rate_pct: 0.18, assumed_fields: ['gst_rate_pct'] });
    expect(screen.getByText(/we worked this out/i)).toBeInTheDocument();
  });

  it('drops that mark once the founder has set it', () => {
    renderScreen({ gst_rate_pct: 0.12, assumed_fields: [] });
    expect(screen.queryByText(/we worked this out/i)).not.toBeInTheDocument();
  });

  it('reports a chosen slab as a rate, not a percentage', async () => {
    // 18 and 0.18 are an easy swap to make, and it would be silent: the twin
    // would carry an 1800% tax and the page would still read "18%".
    const onParamChange = vi.fn();
    const user = userEvent.setup();
    renderScreen({ gst_rate_pct: 0.18 }, { onParamChange });
    await user.click(slab(5));
    expect(onParamChange).toHaveBeenCalledWith('gst_rate_pct', 0.05);
  });

  it('lets a rate outside the standard slabs still be typed', () => {
    // An unusual slab has to stay reachable, or the picker is a downgrade.
    renderScreen({ gst_rate_pct: 0.03 });
    expect(screen.getByLabelText(/gst rate/i)).toHaveValue(3);
  });

  it('hides that box when a standard slab is selected', () => {
    renderScreen({ gst_rate_pct: 0.18 });
    expect(screen.queryByLabelText(/gst rate/i)).not.toBeInTheDocument();
  });

  it('explains that the price already including GST is the usual case', async () => {
    const user = userEvent.setup();
    renderScreen({ gst_rate_pct: 0.18 });
    await user.hover(screen.getByRole('button', { name: /what price includes gst means/i }));
    expect(screen.getByRole('tooltip').textContent).toMatch(/never yours to keep/i);
  });

  it('treats zero as a real answer, not a missing one', () => {
    renderScreen({ gst_rate_pct: 0 });
    expect(slab(0)).toHaveAttribute('aria-pressed', 'true');
    expect(screen.queryByLabelText(/gst rate/i)).not.toBeInTheDocument();
  });
});
