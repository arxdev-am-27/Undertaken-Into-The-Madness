import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';
import type { AssetManager } from '../core/AssetManager';
import type { CharacterModel } from './CharacterModel';
import { useLitMaterials } from './retroMaterials';

/** Everything `prop_weapons.glb` holds, one mesh each, grip at the origin and head along +Y. */
export class Armoury {
  private constructor(private readonly parts: Map<string, TransformNode>) {}

  static async load(scene: Scene, assets: AssetManager): Promise<Armoury> {
    const { meshes } = await assets.loadModel('prop_weapons.glb', scene);
    useLitMaterials(meshes, scene);
    const parts = new Map<string, TransformNode>();
    for (const mesh of meshes) {
      mesh.isPickable = false;
      // A weapon with two materials loads as a node with one mesh for each.
      const node: TransformNode = mesh.parent?.name.startsWith('weapon_') ? (mesh.parent as TransformNode) : mesh;
      if (node.name.startsWith('weapon_')) parts.set(node.name.replace('weapon_', ''), node);
    }
    for (const node of parts.values()) node.setEnabled(false);
    return new Armoury(parts);
  }

  /** A copy for one pair of hands. */
  private copy(id: string, name: string): TransformNode {
    const copy = this.parts.get(id)!.instantiateHierarchy(null, { doNotInstantiate: true }, (_original, clone) => {
      clone.name = `${name}_${clone.name}`;
    })!;
    copy.position = Vector3.Zero();
    copy.rotationQuaternion = null;
    copy.rotation = Vector3.Zero();
    copy.setEnabled(true);
    return copy;
  }

  /** The shovel is built into Anselm's model. The rest ride the same bone, so they swing the same way. */
  arm(model: CharacterModel): void {
    const saw = this.copy('saw', 'held_saw');
    saw.rotation.x = Math.PI;
    saw.position.y = 0.3;
    model.holdProp('saw', saw, 'weapon');
    const pistol = this.copy('pepperbox', 'held_pepperbox');
    pistol.position.y = 0.05;
    model.holdProp('pepperbox', pistol, 'weapon');
    model.showProp('shovel');
  }

  equip(model: CharacterModel, kind: 'watchman' | 'rival' | 'constable' | 'bruiser', name: string): void {
    const id = kind === 'bruiser' ? 'hammer' : kind === 'rival' ? 'pick' : 'club';
    model.holdProp(id, this.copy(id, `held_${name}`));
  }
}
