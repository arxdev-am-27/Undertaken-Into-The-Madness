import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { wants } from '../../story/Missions';
import { buyers } from '../../systems/Economy';
import type { LocationManifest } from '../LocationManifest';
import { Portal } from '../Portal';
import { Station } from '../Station';
import { WindowView } from '../WindowView';
import { loadBakedLocation } from './Baked';
import type { LocationContent } from './Location';

/** Moll Garrity's warehouse: her table, her ledger, and Big Dunn. She fences what Dr. Wren won't take. */
export async function buildMollWarehouse(scene: Scene, assets: AssetManager, manifest: LocationManifest, _arrivingFrom: string | null, _input: InputManager, _state: GameState): Promise<LocationContent> {
  scene.clearColor = Color3.Black().toColor4();
  const room = new HemisphericLight('light_room', new Vector3(0, 1, 0), scene);
  room.diffuse = Color3.FromHexString('#a8967f');
  room.groundColor = Color3.FromHexString('#4a3e33');
  room.intensity = 5;
  const { world, point } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_view', 'mat_glow']), 6.1);
  const moll = point('SPAWN_moll');
  const dunn = point('SPAWN_dunn');
  return {
    spawn: { ...point('SPAWN_player'), yaw: 0 },
    world,
    systems: [new WindowView(scene), 
      new Portal('moll_out', point('INT_exit'), 'Out onto the quay', 'docks'),
      new Station('work_moll', { ...point('INT_moll'), x: point('INT_moll').x + 1.2 }, () => 'Ask Moll for work', (bus) => bus.emit('screen:open', { id: 'jobs', detail: 'moll' })),
      new Station('talk_moll', point('INT_moll'), (now: GameState) => (wants(now, 'use:talk_moll') ? 'Speak to the woman at the table' : buyers.moll!.phases.includes(now.calendar.phase) ? 'Speak to Moll Garrity' : null), (bus, now) => {
        if (wants(now, 'use:talk_moll')) return;
        if (now.specimens.length > 0 && !(now.hearse.cargo && now.hearse.at === 'docks')) {
          bus.emit('banner:show', { title: 'Moll Garrity', line: '"I don\'t buy promises. Bring it by road, and round to the quay."' });
          return;
        }
        bus.emit('talk', { who: 'moll' });
        bus.emit('screen:open', { id: 'trade', detail: 'moll' });
      }),
    ],
    residents: [
      { id: 'moll', x: moll.x, y: moll.y, z: moll.z, heading: Math.PI, clip: 'idle' },
      { id: 'bruiser', x: dunn.x, y: dunn.y, z: dunn.z, heading: Math.PI + 0.5, clip: 'idle' },
    ],
    surface: 'wood',
    fill: true,
    ambience: 'amb_parlor',
  };
}
