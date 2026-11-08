import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import type { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import { Atmosphere } from '../Atmosphere';
import type { LocationManifest } from '../LocationManifest';
import type { InputManager } from '../../input/InputManager';
import { ChurchyardGate } from '../../stealth/ChurchyardGate';
import { GraveRobbery } from '../../stealth/GraveRobbery';
import type { GravePlot } from '../../stealth/GraveRobbery';
import { lawData, levelOf } from '../../systems/Law';
import { nightFor } from '../../systems/NightGenerator';
import { Curios } from '../Curios';
import { Lantern } from '../Lantern';
import { useLitMaterials } from '../retroMaterials';
import { loadBakedLocation } from './Baked';
import type { LocationContent } from './Location';

/** Night's look thickens fog by this much, and a churchyard's fog is set by the night's roll. */
const NIGHT_FOG = 1.25;

const GRAVES = 8;
const PATROL_POINTS = 10;

export async function buildStAmbrose(scene: Scene, assets: AssetManager, manifest: LocationManifest, _arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  const night = nightFor(state.nightSeed, state.calendar.day, state.robbed);
  scene.metadata = { wind: 1.6 };

  const moon = new HemisphericLight('light_moon', new Vector3(0.1, 1, 0.1), scene);
  moon.diffuse = Color3.FromHexString('#93a6bf');
  moon.groundColor = Color3.FromHexString('#4d4a44');
  moon.intensity = 2.6;

  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow']), 3.6);
  const grave = await assets.loadModel('prop_grave.glb', scene);
  useLitMaterials(grave.meshes, scene);
  for (const mesh of grave.meshes) mesh.isPickable = false;
  const part = (name: string) => grave.meshes.find((mesh) => mesh.name === name || mesh.parent?.name === name)!;
  const mound = part('grave_mound');
  const open = part('grave_open');
  const piece = (source: typeof mound, name: string, x: number, z: number): TransformNode => {
    const copy = (source.name.startsWith('grave') ? source : source.parent! as typeof mound).instantiateHierarchy(null, undefined, (_original, clone) => {
      clone.name = name;
    })!;
    // Copies stay under the model's root, whose mirroring keeps their faces pointing the right way.
    copy.parent = grave.meshes[0]!;
    copy.setAbsolutePosition(new Vector3(x, 0, z));
    return copy;
  };
  const plots: GravePlot[] = [];
  for (let index = 1; index <= GRAVES; index++) {
    const position = point(`INT_grave_${index}`);
    plots.push({ index, position, mound: piece(mound, `mound_${index}`, position.x, position.z), open: piece(open, `open_${index}`, position.x, position.z) });
  }
  mound.setEnabled(false);
  open.setEnabled(false);

  const route = [];
  for (let index = 1; index <= PATROL_POINTS; index++) {
    const { x, z } = point(`SPAWN_patrol_${index}`);
    route.push({ x, z });
  }
  // Tonight's round starts somewhere else, and may run the other way.
  const first = Math.floor(night.patrolStart * route.length);
  const round = [...route.slice(first), ...route.slice(0, first)];
  if (night.patrolReversed) round.reverse();

  const spawn = point('SPAWN_player');
  const bell = point('INT_bell');
  const watch = point('SPAWN_watch_house');
  const rival = point('SPAWN_rival');
  const lantern = new Lantern(scene);
  const robbery = new GraveRobbery(scene, plots, input);
  return {
    spawn: { ...spawn, yaw: Math.PI },
    world,
    systems: [new Atmosphere(scene, state, { density: night.fog.density / NIGHT_FOG, lamps, mist: 1 }), lantern, robbery, new ChurchyardGate(point('INT_gate')), new Curios('st_ambrose')],
    followPlayer: (player) => {
      lantern.follow(player);
      robbery.follow(player);
    },
    surface: 'earth',
    ambience: 'amb_churchyard',
    armed: true,
    enemies: [
      { id: 'watchman', kind: 'watchman', ...watch, route: round },
      // Paying Moll keeps her men away. Defying her brings them every night, with Big Dunn.
      ...((night.rival && !state.flags.includes('moll_cut')) || state.flags.includes('moll_defied') || !state.flags.includes('first_night_done') ? [{ id: 'rival', kind: 'rival' as const, ...rival }] : []),
      ...(state.flags.includes('moll_defied') ? [{ id: 'bruiser', kind: 'bruiser' as const, x: rival.x + 2, y: rival.y, z: rival.z + 2 }] : []),
      // From Suspected up, the graves are watched.
      ...(levelOf(state.suspicion.st_ambrose) >= lawData.watchedFrom ? [{ id: 'constable', kind: 'constable' as const, ...watch, route: [...round].reverse() }] : []),
    ],
    fog: night.fog.sight,
    bell: { x: bell.x, z: bell.z },
  };
}
