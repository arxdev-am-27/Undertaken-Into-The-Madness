import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import { Config } from '../core/Config';
import { settings } from '../core/Settings';
import { angleDelta, damp } from '../core/Vec3';
import type { Vec3 } from '../core/Vec3';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { InputManager } from '../input/InputManager';
import type { CollisionWorld } from '../world/CollisionWorld';
import { CameraRig } from './CameraRig';

/** Drives a Babylon camera from the pure rig. */
export class PlayerCamera implements GameSystem {
  readonly rig = new CameraRig(Config.camera);
  private readonly camera: FreeCamera;
  private bus!: EventBus;
  private unsubscribe: (() => void) | null = null;
  private feet: Vec3 | null = null;
  private idleLook = 0;
  private lock: { x: number; z: number } | null = null;
  private shake = 0;

  constructor(scene: Scene, private readonly input: InputManager, readonly world: CollisionWorld, yaw: number) {
    this.camera = new FreeCamera('player_camera', Vector3.Zero(), scene);
    this.camera.fov = Config.camera.fovRadians;
    this.camera.minZ = Config.camera.nearPlane;
    this.camera.maxZ = 500;
    this.rig.yaw = yaw;
  }

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    const offs = [
      bus.on('player:moved', ({ position }) => {
        this.feet = position;
      }),
      bus.on('combat:lock', ({ target }) => {
        this.lock = target;
      }),
      bus.on('combat:impact', ({ seconds }) => {
        if (!settings.reduceMotion) this.shake = Math.max(this.shake, seconds * 1.6);
      }),
    ];
    this.unsubscribe = () => offs.forEach((off) => off());
  }

  update(dt: number): void {
    if (!this.feet) return;
    const { frame } = this.input;
    const { autoFollowDelay, autoFollowRate } = Config.camera;
    this.rig.addLook(frame.lookX, frame.lookY);

    // One-handed play: with nothing steering the camera, it swings to follow sideways movement.
    this.idleLook = frame.lookX !== 0 || frame.lookY !== 0 ? 0 : this.idleLook + dt;
    if (frame.source === 'touch' && this.idleLook > autoFollowDelay) {
      this.rig.addLook(frame.moveX * autoFollowRate * dt, 0);
    }

    if (this.lock) {
      const wanted = Math.atan2(this.lock.x - this.feet.x, this.lock.z - this.feet.z);
      this.rig.yaw += angleDelta(this.rig.yaw, wanted) * damp(Config.camera.lockRate, dt);
    }

    this.rig.update(dt, this.feet, this.world);
    const { position, pitch, yaw, boom } = this.rig;
    this.shake = Math.max(0, this.shake - dt);
    const jolt = this.shake * 0.05;
    this.camera.position.set(position.x, position.y, position.z);
    this.camera.rotation.set(pitch + (Math.random() - .5) * jolt, yaw + (Math.random() - .5) * jolt, 0);
    this.bus.emit('camera:moved', { yaw, boom });
  }

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
  }
}
