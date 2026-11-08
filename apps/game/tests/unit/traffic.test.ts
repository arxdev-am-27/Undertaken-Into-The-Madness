import { describe, expect, it } from 'vitest';
import { HORSE, Route, STOP_GAP, TROT_FROM, gait, nextSpeed, strideStep } from '../../src/world/traffic';
import { angleDelta } from '../../src/core/Vec3';

const loop = new Route([{ x: 2, z: -20 }, { x: 2, z: 20 }, { x: -2, z: 20 }, { x: -2, z: -20 }, { x: 2, z: -20 }], 2.6);

describe('traffic routes', () => {
  it('closes a loop and wraps round it', () => {
    expect(loop.closed).toBe(true);
    const a = loop.at(5);
    const b = loop.at(5 + loop.length);
    expect(b.x).toBeCloseTo(a.x);
    expect(b.z).toBeCloseTo(a.z);
  });

  it('rounds its corners, so the heading never jumps by more than a few degrees a metre', () => {
    let worst = 0;
    for (let d = 0; d < loop.length; d += 0.5) worst = Math.max(worst, Math.abs(angleDelta(loop.at(d).heading, loop.at(d + 0.5).heading)));
    expect(worst).toBeLessThan(0.5);
  });

  it('drives up one side and back down the other, keeping to the right both ways', () => {
    const up = loop.at(10);
    expect(up.x).toBeCloseTo(2);
    expect(Math.cos(up.heading)).toBeGreaterThan(0.99);
    const down = loop.at(40 + 10);
    expect(down.x).toBeCloseTo(-2);
    expect(Math.cos(down.heading)).toBeLessThan(-0.99);
  });

  it('marks bends, and looks ahead to them', () => {
    expect(loop.at(10).bend).toBe(0);
    expect(loop.bendAhead(30, 12)).toBeGreaterThan(0);
  });
});

describe('driving', () => {
  it('eases up to its pace instead of starting at it', () => {
    let speed = 0;
    speed = nextSpeed(speed, HORSE, 0, Infinity, 0.1);
    expect(speed).toBeCloseTo(HORSE.accelerate * 0.1);
    for (let i = 0; i < 200; i++) speed = nextSpeed(speed, HORSE, 0, Infinity, 0.1);
    expect(speed).toBeCloseTo(HORSE.cruise);
  });

  it('slows for a tight bend before it gets there', () => {
    let speed = HORSE.cruise;
    for (let i = 0; i < 50; i++) speed = nextSpeed(speed, HORSE, 1 / 2, Infinity, 0.1);
    expect(speed).toBeLessThan(HORSE.cruise);
    expect(speed).toBeCloseTo(Math.sqrt(HORSE.grip * 2), 1);
  });

  it('stops short of whatever is in its lane, and never overshoots it', () => {
    let speed = HORSE.cruise;
    let gap = 14;
    for (let i = 0; i < 400; i++) {
      speed = nextSpeed(speed, HORSE, 0, gap, 1 / 30);
      gap -= speed / 30;
    }
    expect(speed).toBeLessThan(0.05);
    expect(gap).toBeGreaterThan(STOP_GAP - 0.2);
  });
});

describe('the horse', () => {
  it('walks in four beats, three feet down at a time, and trots in diagonal pairs', () => {
    const lifted = (phase: number, speed: number) => gait(phase, speed).lower.filter((bend) => Math.abs(bend) > 0.05).length;
    for (let p = 0; p < 1; p += 0.05) expect(lifted(p, 1.4)).toBeLessThanOrEqual(2);
    const walk = [0, 0.25, 0.5, 0.75].map((p) => gait(p + 0.1, 1.4).lower.map((b) => Math.abs(b) > 0.05));
    // Each quarter of the walk lifts a different foot.
    const order = walk.map((feet) => feet.indexOf(true));
    expect(new Set(order).size).toBe(4);
    const trot = gait(0.15, TROT_FROM + 0.5);
    const up = trot.lower.map((b) => Math.abs(b) > 0.05);
    // Front left with hind right, or front right with hind left.
    expect(up[0]).toBe(up[3]);
    expect(up[1]).toBe(up[2]);
  });

  it('stands square when stopped', () => {
    const still = gait(0.3, 0);
    expect(still.upper.every((a) => a === 0 || Math.abs(a) < 1e-9)).toBe(true);
    expect(still.bob).toBe(0);
    expect(strideStep(0, 1)).toBe(0);
  });
});
