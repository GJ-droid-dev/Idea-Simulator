import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Projection12MPanel from './Projection12MPanel';
import simData from '../test/fixtures/simData.json';

const asLaunch = { ...simData, twin: { ...simData.twin, mode: 'new_idea' } };
const asTrading = { ...simData, twin: { ...simData.twin, mode: 'running_business' } };

describe('Projection12MPanel', () => {
  it('renders a real projection', () => {
    const { container } = render(<Projection12MPanel simData={simData} />);
    expect(container.textContent).toMatch(/12-Month/i);
  });

  it('explains why month 1 is below the figure the founder gave', async () => {
    // A founder who entered their order count read month 1 as 12 and assumed the
    // app had ignored them. It had not - a launch plan is ramped on purpose, and
    // nothing on the screen said so in words anyone would recognise.
    const user = userEvent.setup();
    render(<Projection12MPanel simData={asLaunch} />);
    await user.hover(screen.getByRole('button', { name: /what orders shipped means/i }));
    const tip = screen.getByRole('tooltip').textContent;
    expect(tip).toMatch(/35%/);
    expect(tip).toMatch(/month 4/i);
  });

  it('does not claim a trading store ramps, because it does not', async () => {
    const user = userEvent.setup();
    render(<Projection12MPanel simData={asTrading} />);
    await user.hover(screen.getByRole('button', { name: /what orders shipped means/i }));
    expect(screen.getByRole('tooltip').textContent).not.toMatch(/35%/);
  });

  it('describes the model without terms of art', () => {
    // "factoring ramp, cohort repeat buildup, steady-state AR/AP" is accurate and
    // tells a non-technical founder nothing.
    const { container } = render(<Projection12MPanel simData={asLaunch} />);
    expect(container.textContent).not.toMatch(/AR\/AP|cohort|capex|run-rate ramp/i);
  });

  it('never prints a raw NaN or undefined', () => {
    const { container } = render(<Projection12MPanel simData={asLaunch} />);
    expect(container.textContent).not.toMatch(/NaN|undefined|\[object Object\]/);
  });

  it('survives a simulation with no projection at all', () => {
    const { container } = render(
      <Projection12MPanel simData={{ ...simData, projections_12m: null }} />,
    );
    expect(container.textContent).not.toMatch(/NaN|undefined/);
  });
});
