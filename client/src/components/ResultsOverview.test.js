import { describe, it, expect } from 'vitest';
import { runwayWords, gainWords } from './ResultsOverview';

describe('runwayWords', () => {
  it('speaks weeks under four months and months above', () => {
    expect(runwayWords(0.5)).toBe('2 weeks');
    expect(runwayWords(3)).toBe('13 weeks');
    expect(runwayWords(5.6)).toBe('6 months');
    expect(runwayWords(14)).toBe('14 months');
  });

  it('gets the grammar right at one', () => {
    expect(runwayWords(0.23)).toBe('1 week');
    expect(runwayWords(1)).toBe('4 weeks');
    expect(runwayWords(4.4)).toBe('4 months');
  });

  it('never rounds a real runway down to nothing', () => {
    // Two days of cash left is still two days. Flooring it to "0 weeks" would read
    // as though the money were already gone.
    expect(runwayWords(0.05)).toBe('1 week');
    expect(runwayWords(0.001)).toBe('1 week');
  });

  it('says a profitable business does not run out', () => {
    expect(runwayWords(999, { isProfitable: true, netProfit: 50000 })).toBe('not running out');
    expect(runwayWords(1000, { isProfitable: true, netProfit: 1 })).toBe('not running out');
  });

  it('distinguishes breaking even from being safe', () => {
    // Exactly zero profit never depletes cash, so the arithmetic says "infinite".
    // Telling a founder on the knife edge that they are fine is the wrong message.
    expect(runwayWords(999, { isProfitable: false, netProfit: 0 })).toBe('breaking even');
  });

  it('says zero when the money is already gone', () => {
    expect(runwayWords(0, { cash: 0, netProfit: -1000 })).toBe('0 days');
    expect(runwayWords(2, { cash: -500, netProfit: -1000 })).toBe('0 days');
  });
});

describe('gainWords', () => {
  it('reports what a fix actually buys', () => {
    expect(gainWords(1)).toBe('4 weeks');
    expect(gainWords(6)).toBe('6 months');
  });

  it('stays silent below half a week', () => {
    // The bug this exists for: runwayWords floors anything under a week up to
    // "1 week", which is right for a runway and wrong for a difference. Between two
    // futures a day apart it promised an extra week that was not there.
    expect(gainWords(0.05)).toBeNull();
    expect(gainWords(0.114)).toBeNull();
    expect(gainWords(0)).toBeNull();
  });

  it('speaks once the gain is real', () => {
    expect(gainWords(0.25)).toBe('1 week');
  });

  it('gets the grammar right at one', () => {
    expect(gainWords(0.25)).toBe('1 week');
    expect(gainWords(4.4)).toBe('4 months');
  });

  it('returns nothing for an infinite or missing gain', () => {
    // A fix that makes the business profitable has no finite "extra weeks" to quote.
    expect(gainWords(Infinity)).toBeNull();
    expect(gainWords(NaN)).toBeNull();
    expect(gainWords(undefined)).toBeNull();
  });
});
