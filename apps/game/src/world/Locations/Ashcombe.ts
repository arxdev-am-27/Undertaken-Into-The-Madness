import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { wants } from '../../story/Missions';
import { canSpend, examOpen, termFor } from '../../systems/Days';
import { lectureFor } from '../../systems/Society';
import { answerInLecture, examData, sitExam } from '../../systems/Exam';
import { buyers, payTuition } from '../../systems/Economy';
import { Curios } from '../Curios';
import { theatreCrowd } from '../crowds';
import type { LocationManifest } from '../LocationManifest';
import { Station } from '../Station';
import { WindowView } from '../WindowView';
import { loadBakedLocation } from './Baked';
import type { LocationContent } from './Location';

const wrenIn = (state: GameState) => buyers.wren!.phases.includes(state.calendar.phase);

/** Ashcombe College: the corridor, the anatomy theatre, Dr. Wren's office and the bursar's window. */
export async function buildAshcombe(scene: Scene, assets: AssetManager, manifest: LocationManifest, _arrivingFrom: string | null, _input: InputManager, state: GameState): Promise<LocationContent> {
  scene.clearColor = Color3.Black().toColor4();
  const room = new HemisphericLight('light_room', new Vector3(0, 1, 0), scene);
  room.diffuse = Color3.FromHexString('#b6c2cf');
  room.groundColor = Color3.FromHexString('#55504a');
  room.intensity = 5;

  const { world, point } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_view', 'mat_glow']), 3.6);
  const wren = point('SPAWN_wren');
  return {
    spawn: { ...point('SPAWN_player'), yaw: Math.PI },
    world,
    systems: [new WindowView(scene), 
      new Station('door_college', point('INT_exit'), (now) => (now.hearse.at === 'college' ? 'Out to the hearse' : 'Out to College Hill'), (bus, now) => {
        bus.emit('sound', { id: 'door_shut' });
        bus.emit('location:travel', { to: 'college_hill', ...(now.hearse.at === 'college' ? { entry: 'college_drive' } : {}) });
      }),
      new Station('lecture', point('INT_lecture'), (now) => (wants(now, 'lecture:attended') ? 'Take your place in the theatre' : canSpend(now, 'lecture') && !now.attended ? 'Attend the lecture' : null), (bus, now) => {
        bus.emit('sound', { id: 'paper' });
        // The class is shown, then Anselm is back by the table with the morning spent.
        const first = wants(now, 'lecture:attended');
        const at = { ...point('INT_lecture'), yaw: Math.PI / 2 };
        if (first) {
          bus.emit('cutscene:play', { id: 'lecture_first', then: 'lecture', signal: 'lecture:attended', at });
          return;
        }
        // Called on at the rail: he's ready or he isn't, and the scene shows which.
        const ready = answerInLecture(now);
        const { right, wrong } = examData.lecture;
        bus.emit('cutscene:play', { id: `lecture:${ready ? 'right' : 'wrong'}`, then: 'lecture', at, banner: ready
          ? { title: `Anatomy: ${lectureFor(now.calendar.day).title}`, line: `Called on, and answered well. Grades up ${right}.` }
          : { title: `Anatomy: ${lectureFor(now.calendar.day).title}`, line: `Called on, and caught out. Grades down ${wrong}. Study at the attic desk and sleep before the next.` } });
      }),
      new Station('exam', { ...point('INT_lecture'), x: point('INT_lecture').x + 1.3 }, (now) => (examOpen(now) ? 'Sit the exam' : null), (bus, now) => {
        const ready = sitExam(now);
        bus.emit('sound', { id: 'paper' });
        bus.emit('cutscene:play', { id: `exam:${ready ? 'right' : 'wrong'}`, then: 'exam', at: { ...point('INT_lecture'), yaw: Math.PI / 2 }, banner: ready
          ? { title: 'Papers in', line: `Every answer sound. Grades up ${examData.worth}.` }
          : { title: 'Papers in', line: `Not one of them right. Grades down ${examData.failed}.` } });
      }),
      new Station('wren_door', point('INT_wren'), (now) => (wrenIn(now) ? 'Speak to Dr. Wren' : null), (bus, now) => {
        if (wants(now, 'use:wren_door')) return;
        if (!now.flags.includes('wren_offer')) {
          bus.emit('banner:show', { title: 'Dr. Wren', line: '"Is it urgent, Mr. Kovary? No? Then not now."' });
          return;
        }
        if (now.specimens.length > 0 && !(now.hearse.cargo && now.hearse.at === 'college')) {
          bus.emit('banner:show', { title: 'Dr. Wren', line: '"Not on foot, and not through my front door. The hearse, Mr. Kovary. Round the back."' });
          return;
        }
        bus.emit('screen:open', { id: 'trade' });
      }, 'Dr. Wren'),
      new Station('work_wren', point('INT_wren'), (now) => (wrenIn(now) && now.flags.includes('wren_offer') ? 'Ask for work' : null), (bus) => bus.emit('screen:open', { id: 'jobs', detail: 'wren' }), 'Dr. Wren'),
      new Station('bursar', point('INT_bursar'), (now) => (wants(now, 'use:bursar') ? 'Speak to the bursar\'s clerk' : now.tuitionPaid ? null : `Pay the bursar $${termFor(now.calendar).tuition}`), (bus, now) => {
        if (wants(now, 'use:bursar')) return;
        const paid = payTuition(now);
        bus.emit('sound', { id: 'paper' });
        bus.emit('banner:show', paid ? { title: 'Paid in full', line: 'The clerk stamps it without looking up. One more term.' } : { title: 'Not enough', line: `The clerk slides the bill back. $${termFor(now.calendar).tuition}, Mr. Kovary.` });
        if (paid) bus.emit('tuition:paid', {});
        bus.emit('campaign:changed', {});
      }),
      new Curios('ashcombe'),
    ],
    // While a lecture is on, the tiers are full.
    extras: wants(state, 'lecture:attended') || (canSpend(state, 'lecture') && !state.attended) ? theatreCrowd() : [],
    residents: wants(state, 'lecture:attended') ? [{ id: 'wren', ...point('SPAWN_theatre_wren'), heading: 0, clip: 'idle' }]
      : wrenIn(state) ? [{ id: 'wren', x: wren.x, y: wren.y, z: wren.z, heading: Math.PI / 2, clip: 'idle' }] : [],
    surface: 'wood',
    fill: true,
    ambience: 'amb_parlor',
  };
}
