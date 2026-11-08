import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { Vec3 } from '../../core/Vec3';
import { useLitMaterials } from '../retroMaterials';

/** The vehicle standing still in the garage. Not the one that drives: that belongs to the roads. */
export async function parkVehicle(scene: Scene, assets: AssetManager, state: GameState, at: Vec3, heading: number): Promise<void> {
  const model = await assets.loadModel(state.vehicle === 'runabout' ? 'prop_runabout.glb' : 'prop_hearse.glb', scene);
  useLitMaterials(model.meshes, scene);
  const holder = new TransformNode('parked_vehicle', scene);
  model.meshes[0]!.parent = holder;
  holder.position.set(at.x, at.y, at.z);
  holder.rotation.y = heading;
  for (const mesh of model.meshes) {
    mesh.isPickable = false;
    if (mesh.material instanceof StandardMaterial) {
      mesh.material.emissiveColor = new Color3(.1, .1, .11);
      if (mesh.material.diffuseTexture) mesh.material.diffuseTexture.level = 1.6;
    }
  }
}
