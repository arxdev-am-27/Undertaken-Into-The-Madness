import { Material } from '@babylonjs/core/Materials/material';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import type { BaseTexture } from '@babylonjs/core/Materials/Textures/baseTexture';
import { Texture } from '@babylonjs/core/Materials/Textures/texture';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { Scene } from '@babylonjs/core/scene';

function convert(source: PBRMaterial, scene: Scene): StandardMaterial {
  const material = new StandardMaterial(source.name, scene);
  material.diffuseTexture = source.albedoTexture;
  // Cobbles and boards seen at a low angle otherwise smear into blocks.
  if (material.diffuseTexture) material.diffuseTexture.anisotropicFilteringLevel = 8;
  material.specularColor = Color3.Black();
  material.sideOrientation = source.sideOrientation;
  material.backFaceCulling = source.backFaceCulling;
  material.twoSidedLighting = !source.backFaceCulling;
  // glTF alphaMode MASK (hair cards, brows, lashes): cut out by the texture's alpha, still drawn opaque, so depth holds.
  if (source.transparencyMode === PBRMaterial.PBRMATERIAL_ALPHATEST && material.diffuseTexture) {
    material.diffuseTexture.hasAlpha = true;
    material.alphaCutOff = source.alphaCutOff;
    material.transparencyMode = Material.MATERIAL_ALPHATEST;
  }
  return material;
}

/**
 * glTF loads as PBR, which is costly on phones and looks wrong without an environment map.
 * This swaps meshes to cheap standard materials and frees the originals.
 */
export function useLitMaterials(meshes: AbstractMesh[], scene: Scene): void {
  const converted = new Map<PBRMaterial, StandardMaterial>();
  for (const mesh of meshes) {
    // Blender exports RGBA vertex colours. Left alone, the alpha sends every mesh down the
    // transparent path, which skips depth writes and lets far walls paint over near ones.
    mesh.hasVertexAlpha = false;
    const source = mesh.material;
    if (!(source instanceof PBRMaterial)) continue;
    if (!converted.has(source)) converted.set(source, convert(source, scene));
    mesh.material = converted.get(source)!;
  }
  for (const source of converted.keys()) source.dispose(false, false);
}

/** Baked environment: base colour times the lightmap, with no runtime lighting cost. Bakes are stored compressed so lamp pools keep their shape, and `lightmapGain` lifts them back. */
export function useBakedMaterials(meshes: AbstractMesh[], scene: Scene, unlit: ReadonlySet<string>, lightmapGain: number): void {
  // The lightmap ships as the emissive texture on the second UV set, because glTF has no lightmap slot.
  const lightmaps = new Map<string, BaseTexture | null>();
  for (const mesh of meshes) {
    if (mesh.material instanceof PBRMaterial) lightmaps.set(mesh.material.name, mesh.material.emissiveTexture);
  }
  useLitMaterials(meshes, scene);
  const done = new Set<StandardMaterial>();
  for (const mesh of meshes) {
    const material = mesh.material;
    if (!(material instanceof StandardMaterial) || done.has(material)) continue;
    done.add(material);
    material.disableLighting = true;
    material.emissiveColor = Color3.White();
    if (unlit.has(material.name)) continue;
    const lightmap = lightmaps.get(material.name) ?? null;
    if (lightmap) {
      lightmap.level = lightmapGain;
      // Smaller copies of a lightmap blend each patch with its neighbours, so a thin strip on an edge
      // takes a different colour at each distance and seems to flicker as the camera moves. The full-size
      // map is soft enough to sample directly at any distance.
      if (lightmap instanceof Texture) lightmap.updateSamplingMode(Texture.BILINEAR_SAMPLINGMODE);
    }
    material.lightmapTexture = lightmap;
    material.useLightmapAsShadowmap = true;
  }
}
