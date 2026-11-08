import '@babylonjs/core/Animations/animatable';
import '@babylonjs/core/Bones/skeleton';
import '@babylonjs/loaders/glTF/2.0';
import { ImportMeshAsync } from '@babylonjs/core/Loading/sceneLoader';
import type { ISceneLoaderAsyncResult } from '@babylonjs/core/Loading/sceneLoader';
import type { Scene } from '@babylonjs/core/scene';
import { parseManifest } from '../world/LocationManifest';
import type { LocationManifest } from '../world/LocationManifest';

const ASSETS = `${import.meta.env.BASE_URL}assets`;

export class AssetManager {
  async loadManifest(locationId: string): Promise<LocationManifest> {
    const response = await fetch(`${ASSETS}/locations/${locationId}/manifest.json`);
    if (!response.ok) throw new Error(`Manifest for "${locationId}" failed to load: ${response.status}`);
    return parseManifest(await response.json(), locationId);
  }

  loadModel(file: string, scene: Scene): Promise<ISceneLoaderAsyncResult> {
    return ImportMeshAsync(`${ASSETS}/models/${file}`, scene);
  }
}
