import type { GameState } from '@undertaken/shared';
import { parseCutscene } from '../core/Cutscene';
import type { Cutscene } from '../core/Cutscene';
import { lectureFor } from '../systems/Society';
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

/** One shot with at most one caption, sized to its caption. */
function shot(camera: { from: Vec; to: Vec; lookFrom: Vec; lookTo: Vec }, line: { speaker?: string; text: string } | null, extra: Record<string, unknown> = {}) {
  const lead = 0.5;
  const reading = line ? readingTime(line.text) : 0;
  const duration = Math.max(4, lead + reading + 0.6);
  return {
    location: 'ashcombe',
    duration,
    camera,
    actors: {
      wren: { from: WREN_AT, clip: 'lecture', faces: [THEATRE.x + 0.4, THEATRE.z - 4] },
      anselm: { from: ANSELM_AT, clip: 'idle', faces: [THEATRE.x, THEATRE.z] },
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

/** A day's lecture in the anatomy theatre: Dr. Wren at the table, the tiers full, and Anselm at the rail. */
export function lectureScene(lecture: Lecture): Cutscene {
  const [one, two, three] = lecture.lines as [string, string, string];
  return parseCutscene({
    id: 'lecture',
    title: lecture.title,
    crowd: 'theatre',
    shots: [
      shot(high, null, { card: { title: 'Anatomy', subtitle: lecture.title }, fadeIn: 0.8, duration: 4.5 }),
      shot(onWren, { speaker: 'DR. WREN', text: one }),
      shot(overClass, { speaker: 'DR. WREN', text: two }),
      shot(onAnselm, { text: lecture.note }),
      shot(fromDoor, { speaker: 'DR. WREN', text: three }, { fadeOut: 1.0 }),
    ],
  });
}

/** The first morning: the theatre fills, Dr. Wren comes in, and the new man finds a place at the rail. */
export function firstLectureScene(): Cutscene {
  const walkIn = shot({ from: [12.6, 2.2, -12.6], to: [12.2, 2.0, -12.2], lookFrom: [7.2, 1.3, -8.4], lookTo: [10.2, 1.3, -8.2] }, null, { duration: 6.5 });
  (walkIn.actors as Record<string, unknown>).wren = { from: [6.6, 0, -8.0], to: WREN_AT, clip: 'walk', then: 'lecture', moveEnd: 5.0, faces: [THEATRE.x + 0.4, THEATRE.z - 4] };
  return parseCutscene({
    id: 'lecture_first',
    title: 'The First Morning',
    crowd: 'theatre',
    shots: [
      shot(high, { text: 'The anatomy theatre was full before nine. Sixty men on the tiers, and the cold coming up off the table to meet them.' }, { card: { title: 'Ashcombe College of Medicine', subtitle: 'The anatomy theatre' }, fadeIn: 1.0 }),
      walkIn,
      shot(onAnselm, { text: 'I found a place at the rail on the second tier. No one moved up to make room.' }, { fadeOut: 1.0 }),
    ],
  });
}

/** Cutscenes the world can ask for by name. */
export function sceneFor(id: string, state: GameState): Cutscene {
  if (id === 'lecture') return lectureScene(lectureFor(state.calendar.day));
  if (id === 'lecture_first') return firstLectureScene();
  if (id === 'pike_meet') return parseCutscene(pikeMeet);
  if (id === 'pike_thanks') return parseCutscene(pikeThanks);
  throw new Error(`No cutscene "${id}"`);
}
