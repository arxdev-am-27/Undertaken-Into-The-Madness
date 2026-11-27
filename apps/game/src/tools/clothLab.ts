// Dev-only (not in the build: vite builds index.html alone). Loads a character in the real engine, with the real
// cloth rig, and walks, runs, turns and stops it under an orbiting camera, so coat physics can be judged and filmed.
// Open /cloth-lab.html?model=<url of a .glb>. The recorder (lab-record.mjs) drives it on a fixed clock.
import '@babylonjs/core/Animations/animatable';
import '@babylonjs/core/Bones/skeleton';
import '@babylonjs/loaders/glTF/2.0';
import { ArcRotateCamera } from '@babylonjs/core/Cameras/arcRotateCamera';
import { Engine } from '@babylonjs/core/Engines/engine';
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { ImportMeshAsync } from '@babylonjs/core/Loading/sceneLoader';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder';
import { Scene } from '@babylonjs/core/scene';
import type { AssetManager } from '../core/AssetManager';
import { CharacterModel } from '../world/CharacterModel';

const WALK = 3.0;
const RUN = 5.6;

/** [seconds, label, speed m/s, turn rad/s, clip, camera yaw from behind-left] */
const SCRIPT: [number, string, number, number, string, number][] = [
  [3, 'Walk: side', WALK, 0, 'walk', Math.PI / 2],
  [3, 'Walk: three-quarter front', WALK, 0, 'walk', Math.PI * .8],
  [2.5, 'Walk: front', WALK, 0, 'walk', Math.PI],
  [3, 'Run: side', RUN, 0, 'run', Math.PI / 2],
  [2.5, 'Run: three-quarter front', RUN, 0, 'run', Math.PI * .8],
  [3, 'Turning walk', WALK, 1.1, 'walk', Math.PI * .6],
  [2.5, 'Stop and settle', 0, 0, 'idle', Math.PI * .75],
];

async function boot(): Promise<void> {
  const canvas = document.querySelector<HTMLCanvasElement>('#lab')!;
  const label = document.querySelector<HTMLElement>('#label')!;
  const engine = new Engine(canvas, true, { stencil: false });
  const scene = new Scene(engine);
  scene.clearColor = new Color4(.14, .125, .115, 1);
  const hemi = new HemisphericLight('sky', new Vector3(0, 1, 0), scene);
  hemi.intensity = .75;
  hemi.groundColor = new Color3(.25, .22, .2);
  const sun = new DirectionalLight('sun', new Vector3(-.4, -1, .6), scene);
  sun.intensity = .9;
  const ground = CreateGround('ground', { width: 400, height: 400, subdivisions: 80 }, scene);
  const floor = new StandardMaterial('floor', scene);
  floor.diffuseColor = new Color3(.32, .3, .27);
  floor.wireframe = false;
  ground.material = floor;
  const grid = CreateGround('grid', { width: 400, height: 400, subdivisions: 200 }, scene);
  const lines = new StandardMaterial('grid', scene);
  lines.wireframe = true;
  lines.emissiveColor = new Color3(.2, .19, .17);
  lines.disableLighting = true;
  grid.material = lines;
  grid.position.y = .002;

  const url = new URLSearchParams(location.search).get('model') ?? '/assets/models/chr_anselm.glb';
  const assets = { loadModel: (_file: string, s: Scene) => ImportMeshAsync(url, s) } as unknown as AssetManager;
  const model = await CharacterModel.load(url, 'lab', scene, assets);
  const camera = new ArcRotateCamera('camera', 0, 1.35, 3.6, new Vector3(0, .85, 0), scene);
  camera.fov = .6;
  camera.minZ = .05;

  let t = 0;
  let heading = 0;
  let x = 0;
  let z = 0;
  let clip = '';
  let yaw = SCRIPT[0]![5];
  const total = SCRIPT.reduce((sum, [d]) => sum + d, 0);
  scene.onBeforeRenderObservable.add(() => {
    const dt = engine.getDeltaTime() / 1000;
    t += dt;
    let at = t % total;
    let shot = SCRIPT[0]!;
    for (const s of SCRIPT) {
      if (at < s[0]) { shot = s; break; }
      at -= s[0];
    }
    const [, text, speed, turn, wanted, camYaw] = shot;
    if (wanted !== clip) {
      clip = wanted;
      model.play(clip, true, speed > 0 ? speed / (clip === 'run' ? RUN : WALK) : 1);
    }
    heading += turn * dt;
    x += Math.sin(heading) * speed * dt;
    z += Math.cos(heading) * speed * dt;
    model.place(x, 0, z, heading);
    // The camera eases to each shot's angle, measured from behind the character.
    yaw += (camYaw - yaw) * Math.min(1, dt * 2.5);
    camera.target.set(x, .8, z);
    camera.alpha = -heading - Math.PI / 2 - yaw;
    label.textContent = `${text}   ·   coat swing ${(model.cloth?.swing ?? 0).toFixed(2)} m`;
  });
  (window as unknown as { __lab: object }).__lab = { ready: true, total, clips: scene.animationGroups.map((g) => g.name) };
  engine.runRenderLoop(() => scene.render());
  addEventListener('resize', () => engine.resize());
}

boot().catch((error: unknown) => {
  console.error(error);
  document.body.append(String(error));
});
