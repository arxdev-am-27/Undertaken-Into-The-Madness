import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { PointLight } from '@babylonjs/core/Lights/pointLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { InputManager } from '../../input/InputManager';
import { wants } from '../../story/Missions';
import { buyers } from '../../systems/Economy';
import type { AssetManager } from '../../core/AssetManager';
import type { LocationManifest } from '../LocationManifest';
import { Curios } from '../Curios';
import { Noticeboard } from '../Noticeboard';
import { Portal } from '../Portal';
import { Station } from '../Station';
import { Threshold } from '../Threshold';
import { TellTaleBoards } from '../TellTaleBoards';
import { WindowView } from '../WindowView';
import { loadBakedLocation } from './Baked';
import type { LocationContent } from './Location';

/** Once he has made his offer, he calls of an evening. */
const prosperIn = (state: GameState) => state.flags.includes('masque_buyer') && buyers.masque!.phases.includes(state.calendar.phase);

export async function buildKovarParlor(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, _input: InputManager, state: GameState): Promise<LocationContent> {
  scene.clearColor = Color3.Black().toColor4();

  const room = new HemisphericLight('light_room', new Vector3(0, 1, 0), scene);
  room.diffuse = Color3.FromHexString('#b39a7c');
  room.groundColor = Color3.FromHexString('#5a4636');
  room.intensity = 6;
  const lamp = new PointLight('light_desk', Vector3.Zero(), scene);
  lamp.diffuse = Color3.FromHexString('#D9A441');
  lamp.intensity = 3.4;
  lamp.range = 11;

  const { world, point } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_view', 'mat_glow']), 4.2);
  const { x: lampX, y: lampY, z: lampZ } = point('INT_desk_lamp');
  lamp.position.set(lampX, lampY, lampZ);
  const tobias = point('INT_tobias');
  const visitor = point('INT_visitor');
  return {
    spawn: arrivingFrom === 'kovar_house' ? { ...point('SPAWN_from_hall'), yaw: 0 } : arrivingFrom === 'cellar' ? { ...point('SPAWN_from_cellar'), yaw: 0 } : { ...point('SPAWN_player'), yaw: Math.PI },
    world,
    systems: [new WindowView(scene), new Portal('door_street', point('INT_street_door'), 'Step outside', 'old_quarter'), new Noticeboard(point('INT_notices')), new TellTaleBoards(point('INT_cellar_door')),
      new Threshold(point('INT_hall'), 0.9, (bus) => bus.emit('location:travel', { to: 'kovar_house', quiet: true })),
      new Threshold(point('INT_cellar_door'), 0.75, (bus) => bus.emit('location:travel', { to: 'kovar_house', entry: 'cellar', quiet: true }), () => (state.flags.includes('cellar_key') ? null : { title: 'Bolted', line: 'Tobias keeps the key on his watch chain. He has stopped mentioning the stairs.' })),
      new Curios('kovar_parlor'),
      // One box for Tobias: talk first, then work.
      new Station('talk_tobias', tobias, () => 'Talk', (bus) => bus.emit('talk', { who: 'tobias' }), 'Tobias'),
      new Station('work_tobias', tobias, () => 'Ask for work', (bus) => bus.emit('screen:open', { id: 'jobs', detail: 'tobias' }), 'Tobias'),
      new Station('talk_prosper', visitor, (now) => (wants(now, 'use:talk_prosper') ? 'Speak to the visitor' : prosperIn(now) ? 'Speak to Mr. Prosper' : null), (bus, now) => {
        if (wants(now, 'use:talk_prosper')) return;
        bus.emit('talk', { who: 'prosper' });
        bus.emit('screen:open', { id: 'trade', detail: 'masque' });
      }),
      new Station('talk_hale', visitor, (now) => (wants(now, 'use:talk_hale') ? 'Speak to the Inspector' : null), (bus) => bus.emit('talk', { who: 'hale' })),
    ],
    residents: [
      { id: 'tobias', ...tobias, heading: 0.9, clip: 'idle' },
      ...(wants(state, 'use:talk_hale') ? [{ id: 'hale', ...visitor, heading: Math.PI, clip: 'idle' }] : []),
      ...(wants(state, 'use:talk_prosper') || prosperIn(state) ? [{ id: 'prosper', ...visitor, heading: Math.PI, clip: 'idle' }] : []),
    ],
    surface: 'wood',
    fill: true,
    ambience: 'amb_parlor',
  };
}
