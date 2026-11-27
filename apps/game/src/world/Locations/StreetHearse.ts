import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { Vec3 } from '../../core/Vec3';
import type { InputManager } from '../../input/InputManager';
import { jobData } from '../../systems/Jobs';
import { DrivingSystem } from '../../vehicles/DrivingSystem';
import type { Stop } from '../../vehicles/DrivingSystem';
import { ROADS, arrivalSpawn } from '../../vehicles/Roads';
import type { District } from '../../vehicles/Roads';
import { CharacterModel } from '../CharacterModel';
import type { CollisionWorld } from '../CollisionWorld';
import { useLitMaterials } from '../retroMaterials';
import { part as exact, turnable } from '../StreetLife';
import type { Spawn } from './Location';

/** Entries that bring Anselm out at the reins somewhere other than a street end. */
const DRIVE_OUT: Record<string, { district: District; stop?: string; point?: string; heading?: number }> = {
  garage_drive: { district: 'old_quarter', point: 'SPAWN_garage_out', heading: Math.PI },
  ambrose_drive: { district: 'old_quarter', stop: 'st_ambrose' },
  college_drive: { district: 'college_hill', stop: 'college' },
};

export interface StreetHearse {
  drive: DrivingSystem;
  /** Where Anselm stands: beside the hearse if he arrives at the reins, so he's there when he climbs down. */
  spawn?: Spawn;
}

/**
 * The hearse on a district's street, the same street Anselm walks: at the reins if he arrived that way, standing where
 * it was left if it's here, or not here at all.
 */
export async function streetHearse(scene: Scene, assets: AssetManager, state: GameState, district: District, arrivingFrom: string | null, point: (name: string) => Vec3, input: InputManager, world: CollisionWorld): Promise<StreetHearse | null> {
  const road = ROADS[district];
  const entry = arrivingFrom ?? '';
  let start: { x: number; z: number; heading: number } | null = null;
  let mounted = false;
  const from = /^drive:(\w+)$/.exec(entry)?.[1] as District | undefined;
  const out = DRIVE_OUT[entry];
  if (from && road.arrivals[from]) {
    const at = point(arrivalSpawn(from, true));
    start = { x: at.x, z: at.z, heading: road.arrivals[from]!.heading };
    mounted = true;
  } else if (out && out.district === district) {
    const stop = road.stops.find(({ id }) => id === out.stop);
    const at = out.point ? point(out.point) : stop!;
    start = { x: at.x, z: at.z, heading: out.heading ?? stop!.heading };
    mounted = true;
  } else if (state.hearse.at !== 'home' && state.hearse.spot?.location === district) {
    start = state.hearse.spot;
  }
  if (!start) return null;
  if (mounted) {
    state.hearse.at = 'street';
    state.hearse.spot = { location: district, ...start };
  }

  const model = await assets.loadModel(state.vehicle === 'runabout' ? 'prop_runabout.glb' : 'prop_hearse.glb', scene);
  const mountedModel = await assets.loadModel('prop_mounted.glb', scene);
  useLitMaterials([...model.meshes, ...mountedModel.meshes], scene);
  for (const mesh of [...model.meshes, ...mountedModel.meshes]) {
    mesh.isPickable = false;
    // Black lacquer has to read at night, and from behind, against dark road. As with characters.
    if (mesh.material instanceof StandardMaterial) {
      mesh.material.emissiveColor = new Color3(.12, .12, .13);
      if (mesh.material.diffuseTexture) mesh.material.diffuseTexture.level = 1.8;
    }
  }
  const holder = (name: string, root: (typeof model.meshes)[number]) => {
    const node = new TransformNode(name, scene);
    root.parent = node;
    return node;
  };
  const wheel = (name: string) => {
    const mesh = model.meshes.find((item) => item.name === name || item.parent?.name === name);
    if (!mesh) throw new Error(`Model has no "${name}"`);
    return turnable(mesh);
  };
  const riderRoot = holder('mounted', mountedModel.meshes[0]!);
  // The constable sits his horse: his own model, riding, where the saddle is.
  const saddle = exact(mountedModel, 'seat_rider');
  if (saddle) {
    riderRoot.computeWorldMatrix(true);
    saddle.computeWorldMatrix(true);
    const constable = await CharacterModel.load('chr_constable.glb', 'mounted_constable', scene, assets, false);
    constable.root.parent = riderRoot;
    constable.root.position = saddle.getAbsolutePosition().clone();
    constable.root.rotation.y = Math.PI;
    constable.play('ride');
  }

  const stops: Stop[] = road.stops.map((stop) => ({ id: stop.id, name: stop.name, position: { x: stop.x, y: 0, z: stop.z }, heading: stop.heading, prompt: stop.prompt }));
  const job = state.job && !state.job.loaded ? jobData.jobs[state.job.id] : undefined;
  if (job?.stop && job.stop.location === district) stops.push({ id: 'job', name: job.title, position: { x: job.stop.x, y: 0, z: job.stop.z }, heading: 0, prompt: job.prompt });
  const startStop: Stop = { id: 'start', name: '', position: { x: start.x, y: 0, z: start.z }, heading: start.heading, prompt: '' };
  const drive = new DrivingSystem(
    scene,
    input,
    world,
    { root: holder('hearse', model.meshes[0]!), wheels: { fl: wheel('wheel_fl'), fr: wheel('wheel_fr'), rl: wheel('wheel_rl'), rr: wheel('wheel_rr') } },
    { root: riderRoot, legs: ['fl', 'fr', 'rl', 'rr'].map((c) => exact(mountedModel, `leg_${c}`)).filter((leg): leg is TransformNode => leg !== null), shins: ['fl', 'fr', 'rl', 'rr'].map((c) => exact(mountedModel, `shin_${c}`)) },
    null,
    stops,
    startStop,
    () => 1 + scene.fogDensity * 40,
    Math.random,
    district,
    mounted,
  );
  return { drive, ...(mounted ? { spawn: { x: start.x, y: 0.15, z: start.z, yaw: start.heading } } : {}) };
}

/** Arriving on foot from a neighbouring district: on the pavement at the street end, facing in. */
export function walkSpawn(district: District, arrivingFrom: string | null, point: (name: string) => Vec3): Spawn | null {
  const from = (/^walk:(\w+)$/.exec(arrivingFrom ?? '')?.[1] ?? arrivingFrom) as District;
  const arrival = ROADS[district].arrivals[from];
  if (!arrival) return null;
  try {
    return { ...point(arrivalSpawn(from, false)), yaw: arrival.heading };
  } catch {
    return null;
  }
}
