import { describe, expect, it } from 'vitest';
import { Config } from '../../src/core/Config';
import { stepMotor } from '../../src/player/KinematicMotor';
import type { MotorState } from '../../src/player/KinematicMotor';
import { CollisionWorld } from '../../src/world/CollisionWorld';
import { box, floor, quad } from './helpers';

const cfg = Config.motor;
const make = (x = 0, y = 0, z = 0): MotorState => ({ x, y, z, verticalSpeed: 0, grounded: true });

function walk(state: MotorState, world: CollisionWorld, vx: number, vz: number, seconds: number, dt = 1 / 60) {
  for (let t = 0; t < seconds; t += dt) stepMotor(state, vx, vz, dt, world, cfg);
}

describe('stepMotor', () => {
  it('walks across flat ground', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    const state = make();
    walk(state, world, 0, 3, 1);
    expect(state.z).toBeCloseTo(3, 1);
    expect(state.y).toBeCloseTo(0);
    expect(state.grounded).toBe(true);
  });

  it('stops at a wall and slides along it', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-30, 0, 2, 30, 4, 3));
    const state = make();
    walk(state, world, 2, 3, 2);
    expect(state.z).toBeLessThanOrEqual(2 - cfg.radius + 0.01);
    expect(state.x).toBeCloseTo(4, 1);
  });

  it('does not tunnel through a thin wall at sprint speed on a slow frame', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-30, 0, 2, 30, 4, 2.02));
    const state = make();
    walk(state, world, 0, Config.player.sprintSpeed, 3, Config.maxDt);
    expect(state.z).toBeLessThan(2);
  });

  it('steps up a kerb', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-30, 0, 2, 30, 0.15, 30));
    const state = make();
    walk(state, world, 0, 3, 2);
    expect(state.z).toBeGreaterThan(5);
    expect(state.y).toBeCloseTo(0.15);
  });

  it('climbs a staircase', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    for (let i = 0; i < 4; i++) world.addStatic(box(-5, 0, 2 + i * 0.3, 5, 0.18 * (i + 1), 30));
    const state = make();
    walk(state, world, 0, 3, 3);
    expect(state.y).toBeCloseTo(0.72);
  });

  it('is blocked by an obstacle taller than a step', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-5, 0, 2, 5, 0.9, 4));
    const state = make();
    walk(state, world, 0, 3, 2);
    expect(state.z).toBeLessThan(2);
    expect(state.y).toBeCloseTo(0);
  });

  it('walks up a ramp and sticks to it on the way down', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    const rise = 2;
    const run = 4;
    world.addStatic(quad([-5, 0, 2], [5, 0, 2], [5, rise, 2 + run], [-5, rise, 2 + run]));
    world.addStatic(box(-5, 0, 2 + run, 5, rise, 12));
    const state = make();
    walk(state, world, 0, 3, 2.5);
    expect(state.y).toBeCloseTo(rise, 1);
    walk(state, world, 0, -3, 1);
    expect(state.grounded).toBe(true);
    expect(state.y).toBeLessThan(rise);
  });

  it('refuses a slope steeper than the limit', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(quad([-5, 0, 2], [5, 0, 2], [5, 6, 4], [-5, 6, 4]));
    const state = make();
    walk(state, world, 0, 3, 2);
    expect(state.y).toBeLessThan(cfg.stepHeight + 0.1);
  });

  it('falls off a ledge and lands', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-5, 0, -5, 5, 2, 5));
    const state = make(0, 2, 4);
    walk(state, world, 0, 3, 0.6);
    expect(state.grounded).toBe(false);
    walk(state, world, 0, 0, 2);
    expect(state.grounded).toBe(true);
    expect(state.y).toBeCloseTo(0);
  });

  it('lands without sinking below the floor at maximum fall speed', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    const state: MotorState = { ...make(0, 0.4, 0), verticalSpeed: -cfg.maxFallSpeed, grounded: false };
    stepMotor(state, 0, 0, Config.maxDt, world, cfg);
    expect(state.y).toBeCloseTo(0);
    expect(state.grounded).toBe(true);
  });

  it('gets pushed clear by a door swinging into the capsule', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    const state = make();
    world.setDynamic('door', box(-1, 0, 0.2, 1, 2.2, 0.26));
    stepMotor(state, 0, 0, 1 / 60, world, cfg);
    expect(state.z).toBeLessThanOrEqual(0.2 - cfg.radius + 0.01);
  });
});
