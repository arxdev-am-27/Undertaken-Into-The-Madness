import type { AnimationGroup } from '@babylonjs/core/Animations/animationGroup';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import { Constants } from '@babylonjs/core/Engines/constants';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { RawTexture } from '@babylonjs/core/Materials/Textures/rawTexture';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder';
import { CreateSphere } from '@babylonjs/core/Meshes/Builders/sphereBuilder';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';
import type { AssetManager } from '../core/AssetManager';
import { ClothRig } from './ClothRig';
import { useLitMaterials } from './retroMaterials';

const SHADOW_SIZE = 32;
const SHADOW_STRENGTH = 150;
const SHADOW_WIDTH = 1.3;
/** How quickly one clip replaces another, per frame. */
const CLIP_BLEND = 0.14;

/** The dark pool under a character's feet. The sets are baked, so nothing else grounds them. */
function createBlobShadow(parent: TransformNode, scene: Scene): void {
  const alpha = new Uint8Array(SHADOW_SIZE * SHADOW_SIZE * 4);
  for (let y = 0; y < SHADOW_SIZE; y++) {
    for (let x = 0; x < SHADOW_SIZE; x++) {
      const distance = Math.hypot(x + .5 - SHADOW_SIZE / 2, y + .5 - SHADOW_SIZE / 2) / (SHADOW_SIZE / 2);
      alpha[(y * SHADOW_SIZE + x) * 4 + 3] = SHADOW_STRENGTH * (1 - Math.min(1, distance)) ** 1.5;
    }
  }
  const material = new StandardMaterial('mat_blob_shadow', scene);
  material.diffuseColor = Color3.Black();
  material.specularColor = Color3.Black();
  material.disableLighting = true;
  material.opacityTexture = new RawTexture(alpha, SHADOW_SIZE, SHADOW_SIZE, Constants.TEXTUREFORMAT_RGBA, scene, false);
  material.opacityTexture.getAlphaFromRGB = false;
  material.disableDepthWrite = true;
  material.zOffset = -2;
  const blob = CreateGround('blob_shadow', { width: SHADOW_WIDTH, height: SHADOW_WIDTH }, scene);
  blob.material = material;
  blob.parent = parent;
  blob.position.y = 0.02;
  blob.isPickable = false;
}

/** A skinned character. Clips are addressed without the character prefix: `walk`, not `anselm_walk`. */
export class CharacterModel {
  readonly root: TransformNode;
  private readonly clips = new Map<string, AnimationGroup>();
  private current: AnimationGroup | null = null;
  private readonly props = new Map<string, TransformNode>();
  /** Part of the character's own mesh, skinned to the `weapon` bone. */
  private shovel: AbstractMesh[] = [];
  private cloak: AbstractMesh[] = [];
  cloth: ClothRig | null = null;

  private constructor(root: TransformNode, groups: AnimationGroup[]) {
    this.root = root;
    for (const group of groups) {
      group.stop();
      // The spring bones answer to the cloth rig, not the clips.
      for (const { animation, target } of [...group.targetedAnimations]) {
        if ((target as { name?: string }).name?.startsWith('sp_')) group.removeTargetedAnimation(animation);
      }
      group.enableBlending = true;
      group.blendingSpeed = CLIP_BLEND;
      this.clips.set(group.name.replace(/^[a-z]+_/, ''), group);
    }
  }

  /** `shadow` is the dark pool at the feet; someone sitting up on a vehicle doesn't need one. */
  static async load(file: string, name: string, scene: Scene, assets: AssetManager, shadow = true): Promise<CharacterModel> {
    const result = await assets.loadModel(file, scene);
    useLitMaterials(result.meshes, scene);
    for (const mesh of result.meshes) {
      if (!(mesh.material instanceof StandardMaterial)) continue;
      // Standard materials clamp lighting at the texture's own colour, so dark cloth can't be lit brighter.
      // A raised texture level and low base light keep it readable in the shadows.
      mesh.material.emissiveColor = new Color3(.2, .19, .18);
      if (mesh.material.diffuseTexture) mesh.material.diffuseTexture.level = 1.7;
    }
    const root = new TransformNode(name, scene);
    for (const mesh of result.meshes) {
      // Skinned bounds are from the bind pose, so frustum culling would pop limbs out of view.
      mesh.alwaysSelectAsActiveMesh = true;
      mesh.isPickable = false;
    }
    result.meshes[0]!.parent = root;
    if (shadow) createBlobShadow(root, scene);
    const model = new CharacterModel(root, result.animationGroups);
    const cloth = new ClothRig(scene, root, result.meshes[0]!);
    if (cloth.active) {
      model.cloth = cloth;
      scene.onAfterAnimationsObservable.add(() => cloth.update(scene.getEngine().getDeltaTime() / 1000));
    }
    const shovel = result.meshes.filter((mesh) => mesh.name.includes('shovel'));
    if (shovel.length > 0) {
      model.shovel = shovel;
      model.showProp(null);
    }
    model.cloak = result.meshes.filter((mesh) => mesh.name.includes('cloak'));
    model.wearCloak(false);
    return model;
  }

  play(clip: string, loop = true, speed = 1, restart = false): void {
    const group = this.clips.get(clip);
    if (!group) throw new Error(`No clip "${clip}"`);
    if (group === this.current && !restart) {
      group.speedRatio = speed;
      return;
    }
    this.current?.stop();
    this.current = group;
    group.start(loop, speed, group.from, group.to, false);
  }

  /** Jumps the playing clip to `fraction` of the way through, so copies of one model don't move in step. */
  desync(fraction: number): void {
    const group = this.current;
    if (group) group.goToFrame(group.from + (group.to - group.from) * fraction);
  }

  wearCloak(on: boolean): void {
    for (const mesh of this.cloak) mesh.setEnabled(on);
  }

  /** Adds a held item. `id` lets `showProp` switch between them. */
  holdProp(id: string, prop: TransformNode, bone = 'hand_R'): void {
    prop.parent = this.bone(bone);
    this.props.set(id, prop);
    this.showProp(id);
  }

  showProp(id: string | null): void {
    for (const [name, prop] of this.props) prop.setEnabled(name === id);
    for (const mesh of this.shovel) mesh.setEnabled(id === 'shovel');
  }

  /** A warm point of light in the left hand, so a patrol shows through the fog before its owner does. */
  addLantern(): void {
    const scene = this.root.getScene();
    const lamp = CreateSphere('patrol_lantern', { diameter: 0.14, segments: 4 }, scene);
    const material = new StandardMaterial('mat_patrol_lantern', scene);
    material.emissiveColor = Color3.FromHexString('#D9A441');
    material.disableLighting = true;
    lamp.material = material;
    lamp.parent = this.bone('hand_L');
    lamp.position.y = 0.16;
    lamp.isPickable = false;
  }

  /** The skeleton's node for a bone, for attaching props. */
  bone(name: string): TransformNode | null {
    return this.root.getDescendants(false, (node) => node.name === name)[0] as TransformNode | undefined ?? null;
  }

  place(x: number, y: number, z: number, heading: number): void {
    this.root.position.set(x, y, z);
    this.root.rotation.y = heading;
  }

  /** Tints this copy of the character, for telling stand-in models apart. */
  tint(hex: string): void {
    const colour = Color3.FromHexString(hex);
    for (const mesh of this.root.getChildMeshes()) {
      if (mesh.name !== 'blob_shadow' && mesh.material instanceof StandardMaterial) mesh.material.diffuseColor = colour;
    }
  }

  set visibility(value: number) {
    for (const mesh of this.root.getChildMeshes()) mesh.visibility = value;
  }
}
