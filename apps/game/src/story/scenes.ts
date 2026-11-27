import type { GameState } from '@undertaken/shared';
import { parseCutscene } from '../core/Cutscene';
import type { Cutscene } from '../core/Cutscene';
import { lectureFor } from '../systems/Society';
import { paperFor, wrongAnswer } from '../systems/Exam';
import type { Lecture } from '../systems/Society';
import { onTier, THEATRE } from '../world/crowds';
import pikeMeet from '@undertaken/shared/data/cutscenes/pike_meet.json';
import pikeThanks from '@undertaken/shared/data/cutscenes/pike_thanks.json';

type Vec = [number, number, number];

/** Long enough to read at an easy pace: under 2.6 words a second, and never less than three seconds. */
export function readingTime(text: string): number {
  return Math.max(3, text.split(' ').length / 2.6 + 0.8);
}

const WREN_AT: Vec = [THEATRE.x + 0.4, 0, THEATRE.z + 0.9];
const anselm = onTier(1, 2.2);
const ANSELM_AT: Vec = [anselm.x, anselm.y, anselm.z];

/** How each of the two is standing in a shot: Dr. Wren lecturing to the tiers, Anselm listening at the rail. */
interface Poses {
  wren?: string;
  anselm?: string;
  /** Dr. Wren turns from the class to look up at Anselm. */
  wrenToAnselm?: boolean;
}

/** One shot with at most one caption, sized to its caption. */
function shot(camera: { from: Vec; to: Vec; lookFrom: Vec; lookTo: Vec }, line: { speaker?: string; text: string } | null, extra: Record<string, unknown> = {}, poses: Poses = {}) {
  const lead = 0.5;
  const reading = line ? readingTime(line.text) : 0;
  const duration = Math.max(4, lead + reading + 0.6);
  return {
    location: 'ashcombe',
    duration,
    camera,
    actors: {
      wren: { from: WREN_AT, clip: poses.wren ?? 'lecture', faces: poses.wrenToAnselm ? [anselm.x, anselm.z] : [THEATRE.x + 0.4, THEATRE.z - 4] },
      anselm: { from: ANSELM_AT, clip: poses.anselm ?? 'idle', faces: [THEATRE.x, THEATRE.z] },
    },
    lines: line ? [{ at: lead, until: lead + reading, ...line }] : [],
    ...extra,
  };
}

const high = { from: [16.2, 3.4, -9.4] as Vec, to: [15.7, 3.2, -10.6] as Vec, lookFrom: [10, 0.9, -9] as Vec, lookTo: [10.2, 1.0, -8.6] as Vec };
const onWren = { from: [10.0, 1.75, -11.3] as Vec, to: [10.25, 1.68, -10.6] as Vec, lookFrom: [10.4, 1.55, -8.1] as Vec, lookTo: [10.4, 1.55, -8.1] as Vec };
const overClass = { from: [10.2, 2.9, -14.0] as Vec, to: [10.6, 2.8, -13.6] as Vec, lookFrom: [10.4, 1.3, -8.1] as Vec, lookTo: [10.2, 1.3, -8.4] as Vec };
const onAnselm = { from: [12.25, 2.3, -10.8] as Vec, to: [12.15, 2.3, -11.0] as Vec, lookFrom: [anselm.x, anselm.y + 1.6, anselm.z] as Vec, lookTo: [anselm.x, anselm.y + 1.6, anselm.z] as Vec };
const fromDoor = { from: [6.3, 2.6, -9.0] as Vec, to: [6.8, 2.4, -9.2] as Vec, lookFrom: [10.6, 1.0, -9.5] as Vec, lookTo: [10.4, 1.0, -9.2] as Vec };

/**
 * A day's lecture in the anatomy theatre, all of it: the subject, Dr. Wren's three points, and a question put to
 * Anselm at the rail. He answers it himself, right if he studied and slept, wrong if he didn't; nothing is asked of
 * the player on screen.
 */
export function lectureScene(lecture: Lecture, ready: boolean): Cutscene {
  const [one, two, three] = lecture.lines as [string, string, string];
  const { ask, right, wrong, praise, scorn } = lecture.question;
  const toHim: Poses = { wren: 'talk', wrenToAnselm: true };
  return parseCutscene({
    id: 'lecture',
    title: lecture.title,
    crowd: 'theatre',
    shots: [
      shot(high, null, { card: { title: 'Anatomy', subtitle: lecture.title }, fadeIn: 0.8, duration: 4.5 }),
      shot(onWren, { speaker: 'DR. WREN', text: one }),
      shot(overClass, { speaker: 'DR. WREN', text: two }),
      shot(onAnselm, { text: lecture.note }),
      shot(onWren, { speaker: 'DR. WREN', text: ask }, {}, toHim),
      shot(onAnselm, { speaker: 'ANSELM', text: ready ? right : wrong }, {}, { ...toHim, anselm: ready ? 'proud' : 'worried' }),
      shot(onWren, { speaker: 'DR. WREN', text: ready ? praise : scorn }, {}, toHim),
      shot(fromDoor, { speaker: 'DR. WREN', text: three }, { fadeOut: 1.0 }),
    ],
  });
}

/** The first morning: the theatre fills, Dr. Wren comes in, finds a face he doesn't know at the rail, and asks its name. */
export function firstLectureScene(): Cutscene {
  const walkIn = shot({ from: [12.6, 2.2, -12.6], to: [12.2, 2.0, -12.2], lookFrom: [7.2, 1.3, -8.4], lookTo: [10.2, 1.3, -8.2] }, null, { duration: 6.5 });
  (walkIn.actors as Record<string, unknown>).wren = { from: [6.6, 0, -8.0], to: WREN_AT, clip: 'walk', then: 'lecture', moveEnd: 5.0, faces: [THEATRE.x + 0.4, THEATRE.z - 4] };
  const toHim: Poses = { wren: 'talk', wrenToAnselm: true };
  return parseCutscene({
    id: 'lecture_first',
    title: 'The First Morning',
    crowd: 'theatre',
    shots: [
      shot(high, { text: 'The anatomy theatre was full before nine. Sixty men on the tiers, and the cold coming up off the table to meet them.' }, { card: { title: 'Ashcombe College of Medicine', subtitle: 'The anatomy theatre' }, fadeIn: 1.0 }),
      walkIn,
      shot(onAnselm, { text: 'I found a place at the rail on the second tier. No one moved up to make room.' }),
      shot(onWren, { speaker: 'DR. WREN', text: 'You. At the rail, second tier. I don\'t know your face. Your name.' }, {}, toHim),
      shot(onAnselm, { speaker: 'ANSELM', text: 'Kovary, sir. Anselm Kovary, from Vesz. I am enrolled for Michaelmas.' }, {}, { ...toHim, anselm: 'talk' }),
      shot(onWren, { speaker: 'DR. WREN', text: 'Kovary. Then we shall see what your hands are worth, Mr. Kovary.' }, { fadeOut: 1.0 }, toHim),
    ],
  });
}

/** The term's examination, put to him by Dr. Wren in the theatre: three questions, three answers in his own words. */
export function examScene(seed: number, term: number, ready: boolean): Cutscene {
  const { identify, dissect, diagnose } = paperFor(seed, term);
  const toHim: Poses = { wren: 'talk', wrenToAnselm: true };
  const asked = [
    { ask: `Identify. ${identify.prompt}`, right: `${identify.options[identify.answer]}, sir.`, wrong: `${wrongAnswer(identify)}, sir.` },
    { ask: `Dissect. ${dissect.prompt}`, right: `${dissect.steps.join(', then ')}.`, wrong: `${[...dissect.steps].reverse().join(', then ')}.` },
    { ask: `Diagnose. ${diagnose.prompt}`, right: `${diagnose.options[diagnose.answer]}, sir.`, wrong: `${wrongAnswer(diagnose)}, sir.` },
  ];
  return parseCutscene({
    id: 'exam',
    title: 'Examination',
    crowd: 'theatre',
    shots: [
      shot(high, null, { card: { title: 'Michaelmas Examination', subtitle: 'Viva voce, before Dr. Wren' }, fadeIn: 0.8, duration: 4.5 }),
      ...asked.flatMap(({ ask, right, wrong }) => [
        shot(onWren, { speaker: 'DR. WREN', text: ask }, {}, toHim),
        shot(onAnselm, { speaker: 'ANSELM', text: ready ? right : wrong }, {}, { ...toHim, anselm: ready ? 'talk' : 'worried' }),
      ]),
      shot(onWren, { speaker: 'DR. WREN', text: ready ? 'Sound, all three. Go and get some sleep, Mr. Kovary. You look as if you have earned it.' : 'Not one of them. You were told to study, Mr. Kovary, and to sleep. You did neither.' }, { fadeOut: 1.0 }, toHim),
    ],
  });
}

/** Cutscenes the world can ask for by name. */
export function sceneFor(id: string, state: GameState): Cutscene {
  // `lecture:right` or `lecture:wrong`: whether he was ready was settled when he took his place.
  const [kind, result] = id.split(':');
  if (kind === 'lecture' && result) return lectureScene(lectureFor(state.calendar.day), result === 'right');
  if (kind === 'exam' && result) return examScene(state.nightSeed, state.calendar.term, result === 'right');
  if (id === 'lecture') return lectureScene(lectureFor(state.calendar.day), false);
  if (id === 'lecture_first') return firstLectureScene();
  if (id === 'pike_meet') return parseCutscene(pikeMeet);
  if (id === 'pike_thanks') return parseCutscene(pikeThanks);
  throw new Error(`No cutscene "${id}"`);
}
