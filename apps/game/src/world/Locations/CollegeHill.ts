import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { received } from '../../systems/Society';
import { Atmosphere } from '../Atmosphere';
import type { LocationManifest } from '../LocationManifest';
import { StreetLife, streetPlan } from '../StreetLife';
import { Portal } from '../Portal';
import { Station } from '../Station';
import { courtyardCrowd, PIKE, PIKE_TALK } from '../crowds';
import { complete, errandStage, meet } from '../../systems/Errands';
import { loadBakedLocation } from './Baked';
import { StreetEdges } from '../StreetEdges';
import { streetHearse, walkSpawn } from './StreetHearse';
import type { LocationContent } from './Location';

const HOURS = {
  morning: { fog: '#8b949c', sky: 3.1, gain: 3.2 },
  afternoon: { fog: '#7c858e', sky: 2.9, gain: 3.0 },
  evening: { fog: '#525a65', sky: 2.5, gain: 2.5 },
  night: { fog: '#3b434e', sky: 2.3, gain: 2.3 },
};

/** Above the worst of the fog: the college front, the Ashcombe house, and electric lamps that make no sound. */
export async function buildCollegeHill(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  const hour = HOURS[state.calendar.phase];
  scene.metadata = { wind: 0.8 };
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#b4c0ce');
  sky.groundColor = Color3.FromHexString('#6a6660');
  sky.intensity = hour.sky;

  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow', 'mat_sign_clock']), HOURS.morning.gain);
  const hearse = await streetHearse(scene, assets, state, 'college_hill', arrivingFrom, point, input, world);
  const spawn = hearse?.spawn ?? walkSpawn('college_hill', arrivingFrom, point) ?? (arrivingFrom === 'garden' ? { ...point('SPAWN_green'), yaw: -Math.PI / 2 }
    : arrivingFrom === 'ashcombe' ? { ...point('SPAWN_college'), yaw: Math.PI / 2 }
    : arrivingFrom === 'ashcombe_mansion' ? { ...point('SPAWN_mansion'), yaw: -Math.PI / 2 }
    : { ...point('SPAWN_player'), yaw: Math.PI });
  const plan = streetPlan(2.2, -22, 34, [[4.7, -23, 30], [-4.7, 30, -24]]);
  // Students cross the green by its paths, clear of the sundial in the middle.
  plan.walks.push([{ x: -31.5, z: -3.15 }, { x: -67.5, z: -3.15 }], [{ x: -50.6, z: 19 }, { x: -50.6, z: -23 }]);
  const life = await StreetLife.load(scene, assets, state, plan);
  const day = state.calendar.phase !== 'night';
  const pikeHere = day;
  return {
    spawn,
    world,
    systems: [life, new Atmosphere(scene, state, { density: 0.015, lamps, mist: 0.35 }), 
      new Portal('door_college_front', point('INT_college'), 'Go in at the college doors', 'ashcombe'),
      new Portal('door_mansion', point('INT_mansion'), 'Call at the Ashcombe house', 'ashcombe_mansion', () => {
        if (state.calendar.phase === 'night') return { title: 'Dark windows', line: 'No one calls on the Ashcombes at this hour, and a man on the drive would be remarked on.' };
        if (state.missions.fresh_material !== 'done') return { title: 'Not yet', line: 'A foreign student with unpaid fees does not leave his card at this house.' };
        return received(state) ? null : { title: 'Not at home', line: 'The maid takes your card and doesn\'t quite meet your eye. Your name needs mending on the Hill first.' };
      }),
      new Portal('omnibus_down', point('INT_omnibus'), 'Ride the streetcar down to the Old Quarter', 'old_quarter'),
      new Portal('door_garden', point('INT_garden_door'), 'Go in by the garden door', 'ashcombe'),
      new StreetEdges('college_hill', undefined, scene),
      ...(hearse ? [hearse.drive] : []),
      new Station('talk_pike', PIKE_TALK, (now) => {
        if (!pikeHere) return null;
        const stage = errandStage(now, 'bone_saw');
        return stage === 'unmet' ? 'Speak to the student on the bench' : stage === 'fetched' ? 'Give Edmund Pike his father\'s case' : 'Speak to Edmund Pike';
      }, (bus, now) => {
        const stage = errandStage(now, 'bone_saw');
        const at = { ...PIKE_TALK, yaw: Math.atan2(PIKE.x - PIKE_TALK.x, PIKE.z - PIKE_TALK.z) };
        if (stage === 'unmet') {
          meet(now, 'bone_saw');
          bus.emit('cutscene:play', { id: 'pike_meet', dialogue: 'pike_ask', at });
        } else if (stage === 'met') {
          bus.emit('dialogue:play', { id: 'pike_ask' });
        } else if (stage === 'asked') {
          bus.emit('banner:show', { title: 'Edmund Pike', line: '"Marsh\'s Auction Rooms, on Merchants Row. Pike\'s ticket. Two dollars."' });
        } else if (stage === 'fetched') {
          complete(now, 'bone_saw');
          bus.emit('campaign:changed', {});
          bus.emit('cutscene:play', { id: 'pike_thanks', at, banner: { title: 'Amputation saw', line: 'High damage, slow, and it won\'t block. It goes with you at night, with the shovel.' } });
        } else {
          bus.emit('banner:show', { title: 'Edmund Pike', line: '"Father wrote. He says my hands are steadier. I didn\'t tell him whose they were."' });
        }
      }),
    ],
    ...(hearse ? { drive: hearse.drive } : {}),
    // Edmund Pike on his bench by day, and students about the green.
    residents: pikeHere ? [{ id: 'student', ...PIKE, clip: 'sit' }] : [],
    extras: courtyardCrowd(state.calendar.phase),
    surface: 'stone',
    ambience: 'amb_street',
  };
}
