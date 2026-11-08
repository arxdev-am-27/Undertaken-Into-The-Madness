import { clamp, damp } from '../core/Vec3';
import type { Vec3 } from '../core/Vec3';
import type { CollisionWorld } from '../world/CollisionWorld';

export interface CameraRigConfig {
  pivotHeight: number;
  shoulderOffset: number;
  distance: number;
  collisionRadius: number;
  pitchUp: number;
  pitchDown: number;
  defaultPitch: number;
  pivotRiseRate: number;
  easeOutRate: number;
}

/**
 * Over-the-shoulder rig. Orientation comes only from yaw and pitch. Collision only shortens the
 * boom, snapping in at once and easing back out. There's no minimum length: backed into a corner
 * the boom collapses to the shoulder and the player fades, so the camera can't enter geometry.
 * Pitch follows Babylon's convention: positive looks down.
 */
export class CameraRig {
  yaw = 0;
  pitch: number;
  readonly position: Vec3 = { x: 0, y: 0, z: 0 };
  boom: number;
  private pivotY: number | null = null;

  constructor(private readonly cfg: CameraRigConfig) {
    this.pitch = cfg.defaultPitch;
    this.boom = cfg.distance;
  }

  addLook(deltaYaw: number, deltaPitch: number): void {
    this.yaw += deltaYaw;
    this.pitch = clamp(this.pitch + deltaPitch, this.cfg.pitchUp, this.cfg.pitchDown);
  }

  update(dt: number, feet: Vec3, world: CollisionWorld): void {
    const { cfg } = this;
    const targetY = feet.y + cfg.pivotHeight;
    this.pivotY = this.pivotY === null ? targetY : this.pivotY + (targetY - this.pivotY) * damp(cfg.pivotRiseRate, dt);

    const px = feet.x, py = this.pivotY, pz = feet.z;
    const rightX = Math.cos(this.yaw), rightZ = -Math.sin(this.yaw);
    const shoulder = world.sphereCast(px, py, pz, rightX, 0, rightZ, cfg.shoulderOffset, cfg.collisionRadius);
    const sx = px + rightX * shoulder, sz = pz + rightZ * shoulder;

    const cosPitch = Math.cos(this.pitch);
    const forwardX = Math.sin(this.yaw) * cosPitch;
    const forwardY = -Math.sin(this.pitch);
    const forwardZ = Math.cos(this.yaw) * cosPitch;
    const allowed = world.sphereCast(sx, py, sz, -forwardX, -forwardY, -forwardZ, cfg.distance, cfg.collisionRadius);

    if (allowed < this.boom) this.boom = allowed;
    else this.boom = Math.min(allowed, this.boom + (cfg.distance - this.boom) * damp(cfg.easeOutRate, dt));

    this.position.x = sx - forwardX * this.boom;
    this.position.y = py - forwardY * this.boom;
    this.position.z = sz - forwardZ * this.boom;
  }
}
