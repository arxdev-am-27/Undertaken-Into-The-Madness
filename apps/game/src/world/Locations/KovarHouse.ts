import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import type { PlayerController } from '../../player/PlayerController';
import { actionData } from '../../systems/Days';
import { Curios } from '../Curios';
import type { LocationManifest } from '../LocationManifest';
import { Portal } from '../Portal';
import { Threshold } from '../Threshold';
import { trianglesOf } from '../collisionFromScene';
import { Station } from '../Station';
import { WindowView } from '../WindowView';
import { loadBakedLocation } from './Baked';
import { parkVehicle } from './Parked';
import type { LocationContent } from './Location';

const unpreserved = (state: GameState) => state.specimens.find((specimen) => !specimen.preserved);
const canWork = (state: GameState) => state.calendar.phase !== 'night';

/** Behind the front parlor: study, embalming room, garage, attic and cellar, all one model. Rooms open into each other; stairs and the parlor are crossed on foot. */
export async function buildKovarHouse(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, _input: InputManager, state: GameState): Promise<LocationContent> {
  scene.clearColor = Color3.Black().toColor4();
  const room = new HemisphericLight('light_room', new Vector3(0, 1, 0), scene);
  room.diffuse = Color3.FromHexString('#c4b096');
  room.groundColor = Color3.FromHexString('#6a5848');
  room.intensity = 6;

  const { world, point } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_view', 'mat_glow']), 4.2);
  let player: (() => PlayerController | null) = () => null;
  const stairs = (from: string, to: string) => new Threshold(point(from), 0.8, (bus) => {
    const walker = player();
    if (!walker) return;
    const target = point(to);
    Object.assign(walker.motor, { x: target.x, y: target.y, z: target.z, verticalSpeed: 0, grounded: false });
    bus.emit('screen:fade', {});
    flight.forEach((step) => step.rearm());
  });
  const flight = [stairs('INT_stairs_up', 'SPAWN_attic'), stairs('INT_attic_stairs', 'SPAWN_from_attic')];
  const from = arrivingFrom === 'carriage' ? point('SPAWN_carriage') : arrivingFrom === 'cellar' ? point('SPAWN_cellar') : arrivingFrom === 'garage' || arrivingFrom === 'old_quarter' ? point('SPAWN_from_street') : point('SPAWN_player');
  const home = state.hearse.at === 'home';
  const parked = point('SPAWN_vehicle');
  if (home) {
    await parkVehicle(scene, assets, state, parked, 0);
    const block = CreateBox('COL_parked', { width: 2.1, height: 2.4, depth: 5 }, scene);
    block.position.set(parked.x, 1.2, parked.z);
    block.isVisible = false;
    block.isPickable = false;
    block.computeWorldMatrix(true);
    world.setDynamic('parked', trianglesOf(block));
  }
  const vehicleName = state.vehicle === 'runabout' ? 'runabout' : 'hearse';
  const HEARSE = vehicleName === 'hearse' ? 'The hearse' : 'The runabout';
  // Everything done to the hearse is offered from its side door.
  const beside = { ...point('INT_vehicle'), z: point('INT_vehicle').z + 1.4 };
  return {
    spawn: { ...from, yaw: arrivingFrom === 'carriage' ? Math.PI / 2 : Math.PI },
    world,
    systems: [new WindowView(scene), 
      new Threshold(point('INT_to_parlor'), 0.8, (bus) => bus.emit('location:travel', { to: 'kovar_parlor', quiet: true })),
      ...flight,
      new Threshold(point('INT_cellar_stairs'), 0.7, (bus) => bus.emit('location:travel', { to: 'kovar_parlor', entry: 'cellar', quiet: true })),
      new Portal('garage_out', point('INT_garage_out'), 'Step out to the street', 'old_quarter'),
      new Station('attic_study', point('INT_attic_study'), (now) => (canWork(now) ? actionData.study!.label : null), (bus) => bus.emit('time:spend', { action: 'study' })),
      new Station('embalm', point('INT_embalm'), (now) => (canWork(now) && unpreserved(now) ? `Embalm ${unpreserved(now)!.name}` : null), (bus, now) => {
        const specimen = unpreserved(now);
        if (!specimen) return;
        specimen.preserved = true;
        bus.emit('sound', { id: 'paper' });
        bus.emit('time:spend', { action: 'preserve' });
      }),
      new Station('bed', point('INT_bed'), (now) => (now.tired && now.calendar.phase === 'morning' ? actionData.sleep_in!.label : actionData.sleep!.label), (bus, now) => bus.emit('time:spend', { action: now.tired && now.calendar.phase === 'morning' ? 'sleep_in' : 'sleep' })),
      new Station('attic_desk', point('INT_attic_desk'), () => 'Sit at the desk', (bus) => bus.emit('screen:open', { id: 'desk' })),
      new Station('study_ledger', point('INT_study_desk'), () => 'Open the ledger', (bus) => bus.emit('screen:open', { id: 'ledger' })),
      new Station('wardrobe', point('INT_wardrobe'), (now) => (now.soiled > 0 ? 'Change into clean clothes' : null), (bus, now) => {
        now.soiled = 0;
        bus.emit('sound', { id: 'paper', volume: 0.4 });
        bus.emit('banner:show', { title: 'A clean collar', line: 'What he wore last night goes to the bottom of the case from Vesz.' });
        bus.emit('campaign:changed', {});
      }),
      new Station('garage_bench', point('INT_garage'), () => 'Work at the bench', (bus) => bus.emit('screen:open', { id: 'garage' })),
      new Station('vehicle_swap', point('INT_swap'), (now) => (now.inventory.includes('runabout') && now.hearse.at === 'home' ? `Take the ${now.vehicle === 'hearse' ? 'runabout' : 'hearse'} out instead` : null), (bus, now) => {
        now.vehicle = now.vehicle === 'hearse' ? 'runabout' : 'hearse';
        bus.emit('location:travel', { to: 'kovar_house', entry: 'carriage', quiet: true });
      }),
      new Station('hearse_plug', beside, (now) => (now.vehicle !== 'hearse' || now.hearse.at !== 'home' ? null : now.hearse.plugged ? `Unhook the leads, ${Math.round(now.hearse.charge * 100)}% charged` : `Hook it to the dynamo, ${Math.round(now.hearse.charge * 100)}% charged`), (bus, now) => {
        now.hearse.plugged = !now.hearse.plugged;
        bus.emit('sound', { id: 'door_shut', volume: 0.35, rate: 1.6 });
        if (now.hearse.plugged) bus.emit('banner:show', { title: 'On the leads', line: now.hearse.charge >= 1 ? 'The dynamo ticks over. The cells are already full.' : 'The dynamo hums. The cells fill while you see to the house, and overnight.' });
        bus.emit('campaign:changed', {});
      }, HEARSE),
      new Station('hearse_load', beside, (now) => (now.vehicle === 'hearse' && now.hearse.at === 'home' && now.specimens.length > 0 && !now.hearse.cargo ? `Load the coffin bay: ${now.specimens.length} aboard` : null), (bus, now) => {
        now.hearse.cargo = true;
        bus.emit('sound', { id: 'body_fall', volume: 0.5 });
        bus.emit('campaign:changed', {});
      }, HEARSE),
      new Station('hearse_out', beside, (now) => (now.hearse.at !== 'home' ? 'Send for the hearse' : now.vehicle === 'runabout' ? 'Crank the runabout and drive out' : `Get in the ${vehicleName}, ${Math.round(now.hearse.charge * 100)}% charged`), (bus, now) => {
        if (now.hearse.at !== 'home') {
          // Left at the college or the churchyard: a boy walks it round.
          now.hearse.at = 'home';
          delete now.hearse.spot;
          bus.emit('banner:show', { title: 'Sent for', line: 'A boy from the livery brings it round, and takes a nickel for his trouble.' });
          bus.emit('location:travel', { to: 'kovar_house', entry: 'carriage', quiet: true });
          return;
        }
        // The leads come off as it rolls out.
        now.hearse.plugged = false;
        bus.emit('location:travel', { to: 'old_quarter', entry: 'garage_drive' });
      }, HEARSE),
      new Curios('kovar_house'),
    ],
    followPlayer: (getter) => {
      player = getter;
    },
    surface: 'wood',
    fill: true,
    ambience: 'amb_parlor',
  };
}
