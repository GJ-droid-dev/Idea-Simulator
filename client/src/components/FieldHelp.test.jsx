import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FieldHelp from './FieldHelp';

describe('FieldHelp', () => {
  it('renders nothing when there is nothing to explain', () => {
    const { container } = render(<FieldHelp label="Orders" />);
    expect(container).toBeEmptyDOMElement();
  });

  it('keeps the explanation out of the way until it is asked for', () => {
    render(<FieldHelp text="What a customer pays." label="Order value" />);
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });

  it('shows it on hover', async () => {
    const user = userEvent.setup();
    render(<FieldHelp text="What a customer pays." label="Order value" />);
    await user.hover(screen.getByRole('button'));
    expect(screen.getByRole('tooltip')).toHaveTextContent('What a customer pays.');
  });

  it('shows it on keyboard focus too, not hover alone', async () => {
    // A founder on a keyboard, or a screen reader, never triggers mouseenter.
    const user = userEvent.setup();
    render(<FieldHelp text="What a customer pays." label="Order value" />);
    await user.tab();
    expect(screen.getByRole('tooltip')).toBeInTheDocument();
  });

  it('opens on a tap, since a touch screen has no hover at all', async () => {
    const user = userEvent.setup();
    render(<FieldHelp text="What a customer pays." label="Order value" />);
    await user.click(screen.getByRole('button'));
    expect(screen.getByRole('tooltip')).toBeInTheDocument();
  });

  it('names the field it explains, so the mark is not just "button"', () => {
    render(<FieldHelp text="What a customer pays." label="Order value" />);
    expect(screen.getByRole('button', { name: /order value/i })).toBeInTheDocument();
  });

  it('ties the text to the control for a screen reader', async () => {
    const user = userEvent.setup();
    render(<FieldHelp text="What a customer pays." label="Order value" />);
    const mark = screen.getByRole('button');
    await user.hover(mark);
    expect(mark).toHaveAttribute('aria-describedby', screen.getByRole('tooltip').id);
  });
});
