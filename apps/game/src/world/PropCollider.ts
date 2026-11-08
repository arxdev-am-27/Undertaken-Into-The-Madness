import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { GameSystem } from '../core/GameSystem';
import type { CollisionWorld } from './CollisionWorld';
import { trianglesOf } from './collisionFromScene';

/** Keeps a Havok prop solid for the character controller and camera, which don't query Havok. */
export class PropCollider implements GameSystem {
  private readonly lastPosition = new Vector3(Infinity, 0, 0);

  constructor(private readonly id: string, private readonly mesh: AbstractMesh, private readonly world: CollisionWorld) {}

  init(): void {}

  update(): void {
    if (Vector3.DistanceSquared(this.mesh.position, this.lastPosition) < 1e-6) return;
    this.lastPosition.copyFrom(this.mesh.position);
    this.world.setDynamic(this.id, trianglesOf(this.mesh));
  }

  dispose(): void {
    this.world.setDynamic(this.id, null);
  }
}
