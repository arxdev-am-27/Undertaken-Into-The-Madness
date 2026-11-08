import type { Scene } from '@babylonjs/core/scene';
import type { AssetManager } from '../../core/AssetManager';
import type { Vec3 } from '../../core/Vec3';
import { buildCollision } from '../collisionFromScene';
import type { CollisionWorld } from '../CollisionWorld';
import { useBakedMaterials } from '../retroMaterials';

/** Loads a Blender-built location: baked materials, `COL_` collision, and access to its empties. */
export async function loadBakedLocation(scene: Scene, assets: AssetManager, file: string, unlit: ReadonlySet<string>, lightmapGain: number): Promise<{ world: CollisionWorld; point: (name: string) => Vec3; lamps: Vec3[] }> {
  const result = await assets.loadModel(file, scene);
  useBakedMaterials(result.meshes.filter((mesh) => !mesh.name.startsWith('COL_')), scene, unlit, lightmapGain);
  result.meshes[0]!.computeWorldMatrix(true);
  for (const mesh of result.meshes) {
    mesh.isPickable = false;
    mesh.computeWorldMatrix(true);
    if (!mesh.name.startsWith('COL_')) mesh.freezeWorldMatrix();
  }
  const world = buildCollision(scene, new Set(), false);
  const point = (name: string): Vec3 => {
    const node = scene.getTransformNodeByName(name);
    if (!node) throw new Error(`Location has no "${name}"`);
    node.computeWorldMatrix(true);
    const { x, y, z } = node.absolutePosition;
    return { x, y, z };
  };
  const lamps = scene.transformNodes.filter((node) => node.name.startsWith('LAMP_')).map((node) => {
    node.computeWorldMatrix(true);
    const { x, y, z } = node.absolutePosition;
    return { x, y, z };
  });
  return { world, point, lamps };
}
