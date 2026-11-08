import { describe, expect, it } from 'vitest';
import { advance, hourText, phaseStart, PHASE_HOURS } from '../../src/systems/DayClock';
import { skyAt } from '../../src/render/skyAt';

describe('the clock face', () => {
  it('moves through a phase in real time', () => {
    const start = phaseStart('morning');
    expect(advance(start, 'morning', 210, 420)).toBeCloseTo(9);
  });

  it('stops short of the end of a phase, because only an action ends one', () => {
    const [, end] = PHASE_HOURS.afternoon;
    expect(advance(13, 'afternoon', 100000, 420)).toBeLessThan(end);
  });

  it('reads as a clock', () => {
    expect(hourText(6)).toBe('6:00 am');
    expect(hourText(13.5)).toBe('1:30 pm');
    expect(hourText(24.25)).toBe('12:15 am');
    expect(hourText(28)).toBe('4:00 am');
  });
});

describe('the sky', () => {
  it('has the moon up and the lamps lit at night, and neither at noon', () => {
    expect(skyAt(23).moon).toBeGreaterThan(0.9);
    expect(skyAt(23).lamps).toBe(1);
    expect(skyAt(12).moon).toBe(0);
    expect(skyAt(12).lamps).toBe(0);
  });

  it('carries on past midnight into the small hours', () => {
    expect(skyAt(26).lamps).toBe(1);
  });

  it('thickens the fog after dark', () => {
    expect(skyAt(23).fog).toBeGreaterThan(skyAt(12).fog);
  });
});
