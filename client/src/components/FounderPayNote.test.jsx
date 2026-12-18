import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import ScreenOurUnderstanding from './ScreenOurUnderstanding';
import simData from '../test/fixtures/simData.json';

/**
 * Whether the founder's own wage is inside Monthly Bills.
 *
 * A business run from home reports a profit that is really profit plus the
 * founder's unpaid hours, and nothing on screen said which it was. The wage is
 * folded into fixed_monthly_bills by the mapper, so this caption is the only
 * place a reader can tell a number that includes a wage from one that does not.
 *
 * Zero is the common answer and the one that most needs saying out loud, so it
 * gets a sentence rather than silence.
 */
const renderScreen = (twinOver = {}) =>
  render(
    <ScreenOurUnderstanding
      simData={{ ...simData, twin: { ...simData.twin, ...twinOver } }}
      onParamChange={() => {}}
      onGoToForecast={() => {}}
    />,
  );

describe("the founder's own pay, on the understanding screen", () => {
  it('says so when a wage is inside the bills', () => {
    renderScreen({ founder_monthly_pay: 25000 });
    expect(screen.getByText(/includes .*25,000.* a month for you/i)).toBeInTheDocument();
  });

  it('says plainly when nothing is set aside for the founder', () => {
    renderScreen({ founder_monthly_pay: 0 });
    expect(screen.getByText(/nothing in here for your own time/i)).toBeInTheDocument();
  });

  it('treats a missing figure as nothing taken, rather than staying silent', () => {
    const twin = { ...simData.twin };
    delete twin.founder_monthly_pay;
    render(
      <ScreenOurUnderstanding
        simData={{ ...simData, twin }}
        onParamChange={() => {}}
        onGoToForecast={() => {}}
      />,
    );
    expect(screen.getByText(/nothing in here for your own time/i)).toBeInTheDocument();
  });

  it('never claims a wage and denies one at the same time', () => {
    renderScreen({ founder_monthly_pay: 25000 });
    expect(screen.queryByText(/nothing in here for your own time/i)).not.toBeInTheDocument();
  });

  it('writes the wage in the store currency', () => {
    renderScreen({ founder_monthly_pay: 25000, currency: 'INR' });
    expect(screen.getByText(/₹25,000/)).toBeInTheDocument();
  });

  it('explains what monthly bills cover, including the founder', () => {
    renderScreen({ founder_monthly_pay: 25000 });
    expect(
      screen.getByRole('button', { name: /what monthly bills means/i }),
    ).toBeInTheDocument();
  });
});
