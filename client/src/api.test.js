import { describe, it, expect } from 'vitest';
import { fmtMoney } from './api';

describe('fmtMoney', () => {
  it('groups rupees the Indian way', () => {
    // 5,00,000 not 500,000 - the whole reason this helper exists rather than
    // toLocaleString at each call site.
    expect(fmtMoney(500000, 'INR')).toBe('₹5,00,000');
    expect(fmtMoney(1850, 'INR')).toBe('₹1,850');
  });

  it('groups dollars the American way', () => {
    expect(fmtMoney(500000, 'USD')).toBe('$500,000');
  });

  it('defaults to rupees', () => {
    expect(fmtMoney(500000)).toBe('₹5,00,000');
  });

  it('puts the sign before the symbol, not after', () => {
    expect(fmtMoney(-89814, 'INR')).toBe('-₹89,814');
    expect(fmtMoney(-89814, 'USD')).toBe('-$89,814');
  });

  it('rounds above a hundred and keeps paise below it', () => {
    // A loss of 277.49 per order reads as ₹277; 2.5 would read as ₹3 and lose the
    // only digits that matter at that size.
    expect(fmtMoney(277.49, 'INR')).toBe('₹277');
    expect(fmtMoney(2.5, 'INR')).toBe('₹2.50');
    expect(fmtMoney(99.994, 'INR')).toBe('₹99.99');
    expect(fmtMoney(100, 'INR')).toBe('₹100');
  });

  it('shows zero rather than blank or NaN', () => {
    expect(fmtMoney(0, 'INR')).toBe('₹0.00');
  });

  it('survives the values an API actually sends', () => {
    // null and undefined reach this from optional response fields; a page showing
    // "₹NaN" is worse than one showing nothing.
    expect(fmtMoney(null, 'INR')).toBe('₹0.00');
    expect(fmtMoney(undefined, 'INR')).toBe('₹0.00');
    expect(fmtMoney('not a number', 'INR')).toBe('₹0.00');
  });

  it('accepts a numeric string', () => {
    expect(fmtMoney('1850', 'INR')).toBe('₹1,850');
  });
});
