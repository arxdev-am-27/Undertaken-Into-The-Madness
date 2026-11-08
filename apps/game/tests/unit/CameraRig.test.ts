import { describe, expect, it } from 'vitest';
import { Config } from '../../src/core/Config';
import { CameraRig } from '../../src/player/CameraRig';
import { CollisionWorld } from '../../src/world/CollisionWorld';
import { box, floor } from './helpers';

const cfg = Config.camera;
const feet = { x: 0, y: 0, z: 0 };

function clearance(world: CollisionWorld, rig: CameraRig): number {
  const { x, y, z } = rig.position;
  return world.sphereCast(x, y, z, 1, 0, 0, 0.001, cfg.collisionRadius - 0.03) === 0 ? 0 : 1;
}

describe('CameraRig', () => {
  it('sits at full distance behind the player in the open', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    const rig = new CameraRig(cfg);
    rig.pitch = 0;
    rig.update(1 / 60, feet, world);
    expect(rig.position.z).toBeCloseTo(-cfg.distance);
    expect(rig.position.x).toBeCloseTo(cfg.shoulderOffset);
  });

  it('snaps in front of a wall behind the player', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-10, 0, -1.2, 10, 5, -1));
    const rig = new CameraRig(cfg);
    rig.pitch = 0;
    rig.update(1 / 60, feet, world);
    expect(rig.position.z).toBeGreaterThanOrEqual(-1 + cfg.collisionRadius - 0.03);
  });

  it('never ends up inside geometry from any direction in a tight room', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.addStatic(box(-0.9, 0, -3, -0.8, 3, 3));
    world.addStatic(box(0.8, 0, -3, 0.9, 3, 3));
    world.addStatic(box(-3, 0, 0.8, 3, 3, 0.9));
    world.addStatic(box(-3, 0, -0.9, 3, 3, -0.8));
    world.addStatic(box(-3, 2.4, -3, 3, 2.5, 3));
    const rig = new CameraRig(cfg);
    for (let yaw = 0; yaw < Math.PI * 2; yaw += 0.2) {
      for (const pitch of [cfg.pitchUp, 0, cfg.pitchDown]) {
        rig.yaw = yaw;
        rig.pitch = pitch;
        rig.update(1 / 60, feet, world);
        expect(clearance(world, rig)).toBe(1);
      }
    }
  });

  it('eases back out after an obstacle is gone', () => {
    const world = new CollisionWorld();
    world.addStatic(floor());
    world.setDynamic('wall', box(-10, 0, -1.2, 10, 5, -1));
    const rig = new CameraRig(cfg);
    rig.pitch = 0;
    rig.update(1 / 60, feet, world);
    const closeBoom = rig.boom;
    world.setDynamic('wall', null);
    rig.update(1 / 60, feet, world);
    expect(rig.boom).toBeGreaterThan(closeBoom);
    expect(rig.boom).toBeLessThan(cfg.distance);
    for (let i = 0; i < 300; i++) rig.update(1 / 60, feet, world);
    expect(rig.boom).toBeCloseTo(cfg.distance, 1);
  });

  it('clamps pitch', () => {
    const rig = new CameraRig(cfg);
    rig.addLook(0, 10);
    expect(rig.pitch).toBe(cfg.pitchDown);
    rig.addLook(0, -10);
    expect(rig.pitch).toBe(cfg.pitchUp);
  });
});
