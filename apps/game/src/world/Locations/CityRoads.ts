import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { jobData } from '../../systems/Jobs';
import { DrivingSystem } from '../../vehicles/DrivingSystem';
import type { Stop } from '../../vehicles/DrivingSystem';
import { Atmosphere } from '../Atmosphere';
import { useLitMaterials } from '../retroMaterials';
import type { LocationManifest } from '../LocationManifest';
import { StreetLife, part as exact, ringPlan } from '../StreetLife';
import { CharacterModel } from '../CharacterModel';
import { loadBakedLocation } from './Baked';
import type { LocationContent } from './Location';

const BAKED_GAIN = 3.2;

/** Fog thins on the climb to College Hill, and the driving roads stay clear enough to steer at speed. */
const QUARTER_FOG = 0.0135;
const HILL_FOG = 0.0075;
const HILL_FROM_X = -74;
const HILL_TO_X = -100;

export async function buildCityRoads(scene: Scene, assets: AssetManager, manifest: LocationManifest, _arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  scene.metadata = { wind: 1 };
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#9fb0c4');
  sky.groundColor = Color3.FromHexString('#6a5f55');
  sky.intensity = 3.2;

  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow', 'mat_sign_kovar', 'mat_sign_doors']), BAKED_GAIN);
  const hearseModel = await assets.loadModel(state.vehicle === 'runabout' ? 'prop_runabout.glb' : 'prop_hearse.glb', scene);
  const mounted = await assets.loadModel('prop_mounted.glb', scene);
  useLitMaterials([...hearseModel.meshes, ...mounted.meshes], scene);
  for (const mesh of [...hearseModel.meshes, ...mounted.meshes]) {
    mesh.isPickable = false;
    // Black lacquer has to read at night, and from behind, against dark road. As with characters.
    if (mesh.material instanceof StandardMaterial) {
      mesh.material.emissiveColor = new Color3(.12, .12, .13);
      if (mesh.material.diffuseTexture) mesh.material.diffuseTexture.level = 1.8;
    }
  }
  const part = (result: typeof hearseModel, name: string) => {
    const mesh = result.meshes.find((item) => item.name === name || item.parent?.name === name);
    if (!mesh) throw new Error(`Model has no "${name}"`);
    return mesh;
  };
  const barrier = (name: string) => {
    const mesh = scene.meshes.find((item) => item.name === name || item.parent?.name === name);
    if (!mesh) throw new Error(`Location has no "${name}"`);
    return mesh;
  };
  const holder = (name: string, root: (typeof hearseModel.meshes)[number]) => {
    const node = new TransformNode(name, scene);
    root.parent = node;
    return node;
  };

  const mountedRoot = holder('mounted', mounted.meshes[0]!);
  // The constable sits his horse: his own model, riding, where the saddle is.
  const saddle = exact(mounted, 'seat_rider');
  if (saddle) {
    mountedRoot.computeWorldMatrix(true);
    saddle.computeWorldMatrix(true);
    const constable = await CharacterModel.load('chr_constable.glb', 'mounted_constable', scene, assets, false);
    constable.root.parent = mountedRoot;
    constable.root.position = saddle.getAbsolutePosition().clone();
    constable.root.rotation.y = Math.PI;
    constable.play('ride');
  }

  let density = QUARTER_FOG;
  const stops: Stop[] = [
    { id: 'home', name: 'Kovar & Sons', position: point('SPAWN_home'), heading: Math.PI, prompt: 'Park in the garage' },
    { id: 'st_ambrose', name: 'St. Ambrose', position: point('SPAWN_ambrose'), heading: -Math.PI / 2, prompt: 'Stop by the side gate of St. Ambrose' },
    { id: 'college', name: 'Ashcombe', position: point('SPAWN_college'), heading: 0, prompt: 'Pull round to the college\'s back door' },
    { id: 'docks', name: 'The Docks', position: point('SPAWN_docks'), heading: Math.PI / 2, prompt: 'Turn down to the quay' },
  ];
  const start = stops.find((stop) => stop.id === state.hearse.at) ?? stops[0]!;
  const job = state.job && !state.job.loaded ? jobData.jobs[state.job.id] : undefined;
  if (job?.stop) stops.push({ id: 'job', name: job.title, position: { x: job.stop.x, y: 0, z: job.stop.z }, heading: 0, prompt: job.prompt });
  const roads = new DrivingSystem(
    scene,
    input,
    world,
    { root: holder('hearse', hearseModel.meshes[0]!), wheels: { fl: part(hearseModel, 'wheel_fl'), fr: part(hearseModel, 'wheel_fr'), rl: part(hearseModel, 'wheel_rl'), rr: part(hearseModel, 'wheel_rr') } },
    { root: mountedRoot, legs: ['fl', 'fr', 'rl', 'rr'].map((c) => exact(mounted, `leg_${c}`)).filter((leg): leg is TransformNode => leg !== null), shins: ['fl', 'fr', 'rl', 'rr'].map((c) => exact(mounted, `shin_${c}`)) },
    { north: { mesh: barrier('barrier_n'), at: point('INT_barrier_n') }, south: { mesh: barrier('barrier_s'), at: point('INT_barrier_s') } },
    stops,
    start,
    (x) => {
      const climb = Math.min(1, Math.max(0, (HILL_FROM_X - x) / (HILL_FROM_X - HILL_TO_X)));
      density = QUARTER_FOG + (HILL_FOG - QUARTER_FOG) * climb;
      return 1 + scene.fogDensity * 40;
    },
  );
  const life = await StreetLife.load(scene, assets, state, ringPlan(), () => ({ x: roads.hearse.x, z: roads.hearse.z }), () => roads.hearse.bump());
  return {
    spawn: { x: start.position.x, y: 0, z: start.position.z, yaw: start.heading },
    world,
    systems: [new Atmosphere(scene, state, { density: () => density, lamps, centre: { x: 30, z: 0 } }), roads, life],
    drive: roads,
    surface: 'stone',
    ambience: 'amb_street',
  };
}
