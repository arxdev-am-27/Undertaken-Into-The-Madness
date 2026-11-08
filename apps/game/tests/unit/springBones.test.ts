import { describe, expect, it } from 'vitest';
import { SpringJoint, windAt } from '../../src/world/SpringBones';
import type { SpringSettings } from '../../src/world/SpringBones';

const settings: SpringSettings = { hz: 1.3, damping: 0.5, trail: 0, gravity: 0, wind: 4, reach: 1.2 };
const calm = { x: 0, y: 0, z: 0 };
const dt = 1 / 60;

function joint(tail = { x: 0, y: -1, z: 0 }) {
  const spring = new SpringJoint(1, settings);
  spring.reset(tail);
  return spring;
}

describe('SpringJoint', () => {
  it('rests where the animation puts it', () => {
    const spring = joint();
    for (let i = 0; i < 600; i++) spring.step(dt, { x: 0, y: 0, z: 0 }, { x: 0, y: -1, z: 0 }, [], calm);
    expect(spring.tail.y).toBeCloseTo(-1);
    expect(spring.tail.x).toBeCloseTo(0);
  });

  it('lags behind when the body moves off, then catches up', () => {
    const spring = joint();
    let x = 0;
    for (let i = 0; i < 20; i++) {
      x += 0.05;
      spring.step(dt, { x, y: 0, z: 0 }, { x, y: -1, z: 0 }, [], calm);
    }
    expect(spring.tail.x).toBeLessThan(x - 0.05);
    for (let i = 0; i < 600; i++) spring.step(dt, { x, y: 0, z: 0 }, { x, y: -1, z: 0 }, [], calm);
    expect(spring.tail.x).toBeCloseTo(x, 2);
  });

  it('overshoots and settles instead of stopping dead', () => {
    const spring = joint({ x: 0.6, y: -0.8, z: 0 });
    let crossed = false;
    for (let i = 0; i < 120; i++) {
      spring.step(dt, calm, { x: 0, y: -1, z: 0 }, [], calm);
      crossed ||= spring.tail.x < -0.005;
    }
    expect(crossed).toBe(true);
  });

  it('keeps its length whatever happens', () => {
    const spring = joint();
    for (let i = 0; i < 100; i++) {
      spring.step(dt, { x: Math.sin(i), y: Math.cos(i * 2), z: 0 }, { x: 0, y: -1, z: 0 }, [], { x: 50, y: 0, z: 0 });
      const { x, y, z } = spring.tail;
      expect(Math.hypot(x - Math.sin(i), y - Math.cos(i * 2), z)).toBeCloseTo(1);
    }
  });

  it('stays out of a collider that sits in its way', () => {
    const spring = joint();
    const leg = { a: { x: 0, y: -2, z: 0 }, b: { x: 0, y: -0.5, z: 0 }, radius: 0.3 };
    for (let i = 0; i < 200; i++) {
      spring.step(dt, calm, { x: 0, y: -1, z: 0 }, [leg], calm);
      expect(Math.hypot(spring.tail.x, spring.tail.z)).toBeGreaterThan(0.25);
    }
  });

  it('never strays past its limit, however hard the body whips round', () => {
    const spring = new SpringJoint(1, { ...settings, hz: 0.5, damping: 0.1, reach: 0.3 });
    spring.reset({ x: 0, y: -1, z: 0 });
    for (let i = 0; i < 200; i++) {
      const x = Math.sin(i * 0.5) * 3;
      spring.step(dt, { x, y: 0, z: 0 }, { x, y: -1, z: 0 }, [], calm);
      expect(Math.hypot(spring.tail.x - x, spring.tail.y + 1)).toBeLessThan(0.45);
    }
  });

  it('takes the same shape at 30 and 60 frames a second', () => {
    const fast = joint({ x: 0.6, y: -0.8, z: 0 });
    const slow = joint({ x: 0.6, y: -0.8, z: 0 });
    for (let i = 0; i < 120; i++) fast.step(1 / 60, calm, { x: 0, y: -1, z: 0 }, [], calm);
    for (let i = 0; i < 60; i++) slow.step(1 / 30, calm, { x: 0, y: -1, z: 0 }, [], calm);
    expect(Math.abs(fast.tail.x - slow.tail.x)).toBeLessThan(0.05);
  });

  it('wind moves it, and more on things that catch more', () => {
    const light = new SpringJoint(1, { ...settings, wind: 1 });
    const heavy = new SpringJoint(1, { ...settings, wind: 8 });
    light.reset({ x: 0, y: -1, z: 0 });
    heavy.reset({ x: 0, y: -1, z: 0 });
    for (let i = 0; i < 120; i++) {
      light.step(dt, calm, { x: 0, y: -1, z: 0 }, [], { x: 8, y: 0, z: 0 });
      heavy.step(dt, calm, { x: 0, y: -1, z: 0 }, [], { x: 8, y: 0, z: 0 });
    }
    expect(heavy.tail.x).toBeGreaterThan(light.tail.x);
  });
});

describe('SpringJoint on uneven frames', () => {
  /** Walks a body along on a repeating pattern of frame times and returns how far the tip lags at each frame. */
  function lagOnFrames(pattern: number[]) {
    const spring = joint();
    const lag: number[] = [];
    let time = 0;
    for (let i = 0; i < 600; i++) {
      const step = pattern[i % pattern.length]!;
      time += step;
      const x = time * 1.6 + 0.02 * Math.sin(time * 11);
      spring.step(step, { x, y: 0, z: 0 }, { x, y: -1, z: 0 }, [], calm);
      lag.push(spring.tail.x - x);
    }
    return lag;
  }
  /** Changes of direction a second, and the size of the largest. The body itself sways under 4 times a second. */
  function shake(lag: number[], seconds: number) {
    let turns = 0;
    let worst = 0;
    for (let i = 60; i < lag.length; i++) {
      const before = lag[i - 1]! - lag[i - 2]!;
      const after = lag[i]! - lag[i - 1]!;
      if (before * after >= 0) continue;
      turns++;
      worst = Math.max(worst, Math.abs(after - before));
    }
    return { perSecond: turns / seconds, worst };
  }

  it('does not shake when a phone alternates between 60 and 30 frames a second', () => {
    const { perSecond, worst } = shake(lagOnFrames([1 / 60, 1 / 30]), 13.5);
    expect(perSecond).toBeLessThan(5);
    expect(worst).toBeLessThan(0.005);
  });

  it('does not shake through a dropped frame', () => {
    const { perSecond, worst } = shake(lagOnFrames([1 / 45, 1 / 45, 1 / 45, 1 / 45, 1 / 15]), 16.2);
    expect(perSecond).toBeLessThan(5);
    expect(worst).toBeLessThan(0.01);
  });

  it('swings at the speed it was told to, whatever the frame rate', () => {
    const period = (step: number) => {
      const spring = new SpringJoint(1, { ...settings, damping: 0.1 });
      spring.reset({ x: 0.4, y: -0.9, z: 0 });
      const crossings: number[] = [];
      let before = spring.tail.x;
      for (let i = 0; i * step < 3; i++) {
        spring.step(step, calm, { x: 0, y: -1, z: 0 }, [], calm);
        if (before * spring.tail.x < 0) crossings.push(i * step);
        before = spring.tail.x;
      }
      return (crossings[2]! - crossings[0]!);
    };
    expect(Math.abs(period(1 / 60) - period(1 / 24))).toBeLessThan(0.06);
    expect(Math.abs(period(1 / 60) - 1 / 1.3)).toBeLessThan(0.08);
  });
});

describe('windAt', () => {
  it('is calm with no wind, and never quite still with some', () => {
    expect(windAt(3, 0).x).toBe(0);
    const samples = Array.from({ length: 40 }, (_, i) => windAt(i * 0.3, 1).x);
    expect(Math.max(...samples) - Math.min(...samples)).toBeGreaterThan(0.2);
  });
});
