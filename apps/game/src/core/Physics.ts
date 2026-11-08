import '@babylonjs/core/Physics/joinedPhysicsEngineComponent';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HavokPlugin } from '@babylonjs/core/Physics/v2/Plugins/havokPlugin';
import type { Scene } from '@babylonjs/core/scene';
import HavokPhysics from '@babylonjs/havok';
import wasmUrl from '@babylonjs/havok/lib/esm/HavokPhysics.wasm?url';

let havok: ReturnType<typeof HavokPhysics> | null = null;

/** Enables Havok on a scene. The WASM module loads once and is shared by every location. */
export async function enablePhysics(scene: Scene): Promise<void> {
  havok ??= HavokPhysics({ locateFile: () => wasmUrl });
  scene.enablePhysics(new Vector3(0, -9.81, 0), new HavokPlugin(true, await havok));
}
