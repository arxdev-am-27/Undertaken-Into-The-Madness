import type { CollisionWorld } from '../world/CollisionWorld';

export interface MotorConfig {
  radius: number;
  height: number;
  stepHeight: number;
  maxSlopeDegrees: number;
  gravity: number;
  maxFallSpeed: number;
  snapDown: number;
}

/** `y` is the feet. */
export interface MotorState {
  x: number;
  y: number;
  z: number;
  verticalSpeed: number;
  grounded: boolean;
}

const pushed = { x: 0, z: 0 };

/** Highest walkable surface under the capsule, or null when there's none within reach. */
function probeGround(state: MotorState, world: CollisionWorld, cfg: MotorConfig, fromY: number, toY: number): number | null {
  const startY = fromY + cfg.stepHeight + 0.05;
  const maxDistance = startY - toY;
  const minNormalY = Math.cos((cfg.maxSlopeDegrees * Math.PI) / 180);
  const spread = cfg.radius * 0.6;
  let best: number | null = null;
  for (let i = 0; i < 5; i++) {
    const px = state.x + (i === 1 ? spread : i === 2 ? -spread : 0);
    const pz = state.z + (i === 3 ? spread : i === 4 ? -spread : 0);
    const hit = world.raycast(px, startY, pz, 0, -1, 0, maxDistance);
    if (!hit || hit.ny < minNormalY) continue;
    const y = startY - hit.distance;
    if (best === null || y > best) best = y;
  }
  return best;
}

/**
 * One simulation step of the custom kinematic controller. The capsule floats `stepHeight` above
 * the feet so kerbs and stairs pass under it, then the ground probe sets the height.
 */
export function stepMotor(state: MotorState, velocityX: number, velocityZ: number, dt: number, world: CollisionWorld, cfg: MotorConfig): void {
  const moveX = velocityX * dt;
  const moveZ = velocityZ * dt;
  const steps = Math.max(1, Math.ceil(Math.hypot(moveX, moveZ) / (cfg.radius * 0.5)));
  const bottomY = state.y + cfg.stepHeight + cfg.radius;
  const topY = state.y + cfg.height - cfg.radius;

  for (let i = 0; i < steps; i++) {
    state.x += moveX / steps;
    state.z += moveZ / steps;
    for (let pass = 0; pass < 3; pass++) {
      if (world.pushOutCapsule(state.x, state.z, bottomY, topY, cfg.radius, pushed) === 0) break;
      state.x = pushed.x;
      state.z = pushed.z;
    }
  }

  // Probing from before the fall means a fast landing can't start below the floor.
  const previousY = state.y;
  if (!state.grounded) {
    state.verticalSpeed = Math.max(state.verticalSpeed - cfg.gravity * dt, -cfg.maxFallSpeed);
    state.y += state.verticalSpeed * dt;
  }

  const reachY = state.grounded ? state.y - cfg.snapDown : state.y - 0.02;
  const groundY = probeGround(state, world, cfg, previousY, reachY);
  if (groundY !== null) {
    state.y = groundY;
    state.verticalSpeed = 0;
    state.grounded = true;
  } else {
    state.grounded = false;
  }
}
