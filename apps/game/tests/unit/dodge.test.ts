import { describe, expect, it } from 'vitest';
import { Config } from '../../src/core/Config';
import { Dodge, dodgeSpeed } from '../../src/player/Dodge';

const dt = 1 / 60;

function travel(dodge: Dodge): number {
  let distance = 0;
  while (dodge.kind) {
    distance += Math.hypot(dodge.velocityX, dodge.velocityZ) * dt;
    dodge.update(dt, false, 0, 0, 0);
  }
  return distance;
}

describe('Dodge', () => {
  it('steps the way the player is pushing', () => {
    const dodge = new Dodge();
    dodge.update(dt, true, 1, 0, 0);
    expect(dodge.kind).toBe('forward');
    expect(dodge.started).toBe(true);
    expect(dodge.velocityX).toBeGreaterThan(0);
    expect(dodge.velocityZ).toBeCloseTo(0);
  });

  it('steps back from the facing direction when no direction is pushed', () => {
    const dodge = new Dodge();
    dodge.update(dt, true, 0, 0, Math.PI / 2);
    expect(dodge.kind).toBe('back');
    expect(dodge.velocityX).toBeLessThan(0);
  });

  it.each(['forward', 'back'] as const)('covers its configured distance going %s', (kind) => {
    const dodge = new Dodge();
    dodge.update(dt, true, kind === 'forward' ? 1 : 0, 0, 0);
    expect(travel(dodge)).toBeCloseTo(Config.player.dodge[kind].distance, 0);
  });

  it.each(['forward', 'back'] as const)('clears at least one and a half of his heights going %s', (kind) => {
    expect(Config.player.dodge[kind].distance).toBeGreaterThanOrEqual(1.5 * Config.motor.height);
  });

  it('slows to a stop by the end of the step', () => {
    const { duration } = Config.player.dodge.forward;
    expect(dodgeSpeed('forward', 0)).toBeGreaterThan(dodgeSpeed('forward', duration / 2));
    expect(dodgeSpeed('forward', duration)).toBe(0);
  });

  it('keeps a late press in the buffer and starts it when the step ends', () => {
    const dodge = new Dodge();
    const { duration } = Config.player.dodge.forward;
    dodge.update(dt, true, 1, 0, 0);
    for (let time = dt; time < duration - 0.1; time += dt) dodge.update(dt, false, 1, 0, 0);
    dodge.update(dt, true, 0, 1, 0);
    let restarted = false;
    for (let i = 0; i < 12 && !restarted; i++) {
      dodge.update(dt, false, 0, 1, 0);
      restarted = dodge.started;
    }
    expect(restarted).toBe(true);
    expect(dodge.velocityZ).toBeGreaterThan(0);
  });

  it('forgets a press once the buffer runs out', () => {
    const dodge = new Dodge();
    const { duration } = Config.player.dodge.forward;
    dodge.update(dt, true, 1, 0, 0);
    for (let time = dt; time < duration - 0.3; time += dt) dodge.update(dt, false, 1, 0, 0);
    dodge.update(dt, true, 1, 0, 0);
    for (let time = 0; time < 0.4; time += dt) dodge.update(dt, false, 1, 0, 0);
    expect(dodge.kind).toBeNull();
  });
});
