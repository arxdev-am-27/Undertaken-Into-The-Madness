import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import { VertexBuffer } from '@babylonjs/core/Buffers/buffer';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { PhysicsAggregate } from '@babylonjs/core/Physics/v2/physicsAggregate';
import { PhysicsShapeType } from '@babylonjs/core/Physics/v2/IPhysicsEnginePlugin';
import type { Scene } from '@babylonjs/core/scene';
import { CollisionWorld } from './CollisionWorld';

const scratch = new Vector3();

/** World-space triangles of a mesh, 9 numbers each. */
export function trianglesOf(mesh: AbstractMesh): number[] {
  const positions = mesh.getVerticesData(VertexBuffer.PositionKind);
  const indices = mesh.getIndices();
  if (!positions || !indices) return [];
  const matrix = mesh.computeWorldMatrix(true);
  const triangles: number[] = [];
  for (let i = 0; i < indices.length; i++) {
    const v = indices[i]! * 3;
    Vector3.TransformCoordinatesFromFloatsToRef(positions[v]!, positions[v + 1]!, positions[v + 2]!, matrix, scratch);
    triangles.push(scratch.x, scratch.y, scratch.z);
  }
  return triangles;
}

/**
 * Builds the collision world from every `COL_` mesh in a scene and hides those meshes. The same
 * pass will read `.glb` collision meshes once Blender assets exist. Meshes named in `moving` are
 * left for their owner to feed in through `setDynamic`. Locations with no Havok props skip the static bodies.
 */
export function buildCollision(scene: Scene, moving: ReadonlySet<string> = new Set(), physics = true): CollisionWorld {
  const world = new CollisionWorld();
  for (const mesh of scene.meshes) {
    if (!mesh.name.startsWith('COL_')) continue;
    mesh.isVisible = false;
    mesh.isPickable = false;
    if (moving.has(mesh.name)) continue;
    world.addStatic(trianglesOf(mesh));
    if (physics) new PhysicsAggregate(mesh, PhysicsShapeType.MESH, { mass: 0 }, scene);
  }
  return world;
}
