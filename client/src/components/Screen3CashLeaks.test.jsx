import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import Screen3CashLeaks from './Screen3CashLeaks';
import simData from '../test/fixtures/simData.json';

const noop = () => {};
const renderLeaks = (data = simData) =>
  render(<Screen3CashLeaks simData={data} onGoToFix={noop} onGoToForecast={noop} />);

const withOrders = (newOrders, repeatOrders) => ({
  ...simData,
  baseline: {
    ...simData.baseline,
    new_customer_orders: newOrders,
    repeat_orders: repeatOrders,
    orders_placed: newOrders + repeatOrders,
  },
});

describe('Screen3CashLeaks', () => {
  it('renders a real simulation without crashing', () => {
    const { container } = renderLeaks();
    expect(container.textContent.length).toBeGreaterThan(200);
  });

  it('never prints a raw NaN or undefined at the reader', () => {
    const { container } = renderLeaks();
    expect(container.textContent).not.toMatch(/NaN|undefined|\[object Object\]/);
  });

  it('says plainly when every order is a first order', () => {
    // A store with no repeat business pays to acquire every single order, which is
    // the whole point of the panel. "0 are repeats" would bury it.
    // The sentence is split across <strong> tags, so match the rendered text.
    const { container } = renderLeaks(withOrders(324, 0));
    expect(container.textContent).toMatch(/All\s*324\s*orders are first orders/i);
    expect(container.textContent).toMatch(/nobody comes back/i);
  });

  it('splits first orders from repeats when there are both', () => {
    const { container } = renderLeaks(withOrders(178, 146));
    expect(container.textContent).toMatch(/178\s*of 324 orders are first\s*orders/i);
    expect(container.textContent).toMatch(/The other\s*146\s*are repeats/i);
  });

  it('handles a single repeat order without breaking the sentence', () => {
    // The branch pivots on repeatOrders < 1, so one is the edge.
    const { container } = renderLeaks(withOrders(323, 1));
    expect(container.textContent).not.toMatch(/NaN|undefined/);
  });

  it('survives a business with no orders at all', () => {
    // A pre-revenue idea divides by an order count of zero in several places.
    const { container } = renderLeaks(withOrders(0, 0));
    expect(container.textContent).not.toMatch(/NaN|undefined|Infinity/);
  });

  it('shows the cost lines a founder is being asked to act on', () => {
    const { container } = renderLeaks();
    expect(container.textContent).toMatch(/Product/i);
    expect(container.textContent).toMatch(/Marketing|acquisition/i);
    expect(container.textContent).toMatch(/Return/i);
  });

  it('tells the founder to plug the biggest leak before spending more', () => {
    renderLeaks();
    expect(screen.getByText(/Plug the biggest one/i)).toBeInTheDocument();
  });
});
