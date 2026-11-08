import { describe, expect, it } from 'vitest';
import { CollisionWorld } from '../../src/world/CollisionWorld';
import { box, floor } from './helpers';

describe('CollisionWorld', () => {
  it('finds the nearest ray hit with the normal facing the ray', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-1, 0, -1, 1, 2, 1));
    const hit = world.raycast(0, 5, 0, 0, -1, 0, 10);
    expect(hit?.distance).toBeCloseTo(3);
    expect(hit?.ny).toBeCloseTo(1);
  });

  it('misses when the ray ends short', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    expect(world.raycast(0, 5, 0, 0, -1, 0, 4)).toBeNull();
  });

  it('stops a sphere cast at the surface', () => {
    const world = new CollisionWorld();
    world.addStatic(box(4, 0, -4, 5, 4, 4));
    expect(world.sphereCast(0, 2, 0, 1, 0, 0, 10, 0.25)).toBeCloseTo(3.75, 1);
  });

  it('never lets a sphere cast skip a thin wall', () => {
    const world = new CollisionWorld();
    world.addStatic(box(2, -5, -5, 2.01, 5, 5));
    expect(world.sphereCast(0, 0, 0, 1, 0, 0, 20, 0.25)).toBeLessThan(1.8);
  });

  it('sees dynamic colliders until they are removed', () => {
    const world = new CollisionWorld();
    world.setDynamic('door', box(-1, 0, -1, 1, 2, 1));
    expect(world.raycast(0, 5, 0, 0, -1, 0, 10)).not.toBeNull();
    world.setDynamic('door', null);
    expect(world.raycast(0, 5, 0, 0, -1, 0, 10)).toBeNull();
  });

  it('pushes a capsule out of a wall horizontally', () => {
    const world = new CollisionWorld();
    world.addStatic(box(1, 0, -5, 2, 3, 5));
    const out = { x: 0, z: 0 };
    expect(world.pushOutCapsule(0.8, 0, 0.5, 1.5, 0.35, out)).toBeGreaterThan(0);
    expect(out.x).toBeCloseTo(0.65);
    expect(out.z).toBeCloseTo(0);
  });

  it('does not count triangles shared by several grid cells twice', () => {
    const world = new CollisionWorld();
    world.addStatic(box(-9, 0, -9, 9, 3, -8));
    const out = { x: 0, z: 0 };
    expect(world.pushOutCapsule(0, -7.8, 0.5, 1.5, 0.35, out)).toBeGreaterThan(0);
    expect(out.z).toBeCloseTo(-7.65);
  });
});
