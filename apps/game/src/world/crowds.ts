import type { Extra } from './Locations/Location';

/** The anatomy theatre's centre and its tiers, in game space, from `build_ashcombe.py` (PIT, PIT_R, TIERS). */
export const THEATRE = { x: 10, z: -9, pit: 3.2, tier: 0.7, rise: 0.46 };

/** A place on a tier, standing at the rail and facing the table. `angle` is round the horseshoe, as in the builder. */
export function onTier(tier: number, angle: number, back = 0.35): { x: number; y: number; z: number; heading: number } {
  const r = THEATRE.pit + tier * THEATRE.tier + back;
  return {
    x: THEATRE.x - Math.cos(angle) * r,
    y: (tier + 1) * THEATRE.rise,
    z: THEATRE.z - Math.sin(angle) * r,
    heading: Math.atan2(Math.cos(angle), Math.sin(angle)),
  };
}

const CLOTH: [number, number, number][] = [[1, 1, 1], [.82, .86, .95], [.9, .82, .7], [.75, .75, .72], [1, .92, .84]];

/** Students on the tiers, leaning on the rails, as Mission 03 has them. */
export function theatreCrowd(): Extra[] {
  const places: [number, number][] = [
    [0, 1.25], [0, 2.35], [0, 3.6], [0, 4.85],
    [1, 1.7], [1, 2.95], [1, 4.15], [1, 5.3],
    [2, 1.0], [2, 2.5], [2, 3.35], [2, 4.6],
    [3, 2.0], [3, 3.9],
  ];
  return places.map(([tier, angle], i) => ({
    file: i % 3 === 2 ? 'chr_townsman.glb' : 'chr_student.glb',
    ...onTier(tier, angle),
    clip: i % 5 === 3 ? 'worried' : 'idle',
    tint: CLOTH[i % CLOTH.length],
    phase: (i * 0.37) % 1,
  }));
}

export type CrowdName = 'theatre' | 'courtyard';

/** A named crowd for a location, for cutscenes that want one. Empty if that crowd isn't there. */
export function crowdFor(name: string, location: string): Extra[] {
  if (name === 'theatre' && location === 'ashcombe') return theatreCrowd();
  if (name === 'courtyard' && location === 'college_hill') return courtyardCrowd();
  return [];
}

/**
 * Edmund Pike's bench on the college green, beside the path, in game space. From `build_college_hill.py`:
 * the bench at Blender (44, 3.85), backed to the north, so he sits facing south across the path.
 */
export const PIKE = { x: -44, y: 0.15, z: -3.8, heading: 0 };
/** Where Anselm stands to speak to him, on the path. */
export const PIKE_TALK = { x: -44, y: 0.15, z: -2.9 };

/** Students on the green by day: some on the benches, some standing in pairs on the grass, one reading under an elm. */
export function courtyardCrowd(phase = 'morning'): Extra[] {
  if (phase === 'night') return [];
  const all: Extra[] = [
    { file: 'chr_student.glb', x: -43.6, y: 0.15, z: -0.4, heading: Math.PI, clip: 'sit', tint: [.82, .86, .95] },
    { file: 'chr_townsman.glb', x: -54.6, y: 0.15, z: -0.4, heading: Math.PI, clip: 'sit_write', tint: [1, 1, 1] },
    { file: 'chr_student.glb', x: -55.4, y: 0.15, z: -0.4, heading: Math.PI, clip: 'sit', tint: [.9, .82, .7] },
    { file: 'chr_student.glb', x: -47.5, y: 0.15, z: -6, heading: Math.atan2(-0.8, -0.6), clip: 'talk', tint: [.75, .75, .72] },
    { file: 'chr_student.glb', x: -48.3, y: 0.15, z: -6.6, heading: Math.atan2(0.8, 0.6), clip: 'idle', tint: [1, .92, .84] },
    { file: 'chr_townsman.glb', x: -65.5, y: 0.15, z: 1, heading: Math.atan2(-0.7, -0.6), clip: 'proud', tint: [.82, .86, .95] },
    { file: 'chr_student.glb', x: -66.2, y: 0.15, z: 0.4, heading: Math.atan2(0.7, 0.6), clip: 'talk', tint: [1, 1, 1] },
    { file: 'chr_student.glb', x: -36.8, y: 0.15, z: 12.5, heading: Math.PI / 2, clip: 'worried', tint: [.9, .82, .7] },
    { file: 'chr_student.glb', x: -47.8, y: 0.15, z: 8, heading: -Math.PI / 2, clip: 'sit', tint: [.75, .75, .72] },
  ];
  return phase === 'evening' ? all.slice(0, 3) : all;
}
