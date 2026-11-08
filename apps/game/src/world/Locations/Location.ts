import type { GameSystem } from '../../core/GameSystem';
import type { PlayerController } from '../../player/PlayerController';
import type { DrivingSystem } from '../../vehicles/DrivingSystem';
import type { CollisionWorld } from '../CollisionWorld';

export interface Spawn {
  x: number;
  y: number;
  z: number;
  yaw: number;
}

export interface Resident {
  id: string;
  x: number;
  y: number;
  z: number;
  heading: number;
  clip: string;
}

/** Someone in the background: a copy of a model, standing or sitting where it's put, doing one thing. */
export interface Extra {
  file: string;
  x: number;
  y: number;
  z: number;
  heading: number;
  clip: string;
  tint?: [number, number, number];
  /** Where in its clip it starts, 0 to 1, so a crowd doesn't move as one. */
  phase?: number;
}

export type Surface = 'stone' | 'wood' | 'earth';

export interface EnemyPlacement {
  id: string;
  kind: 'watchman' | 'rival' | 'constable' | 'bruiser';
  x: number;
  y: number;
  z: number;
  route?: readonly { x: number; z: number }[];
}

export interface LocationContent {
  spawn: Spawn;
  world: CollisionWorld;
  /** Systems that live and die with this location. */
  systems: GameSystem[];
  /** Characters standing here during play, other than the player. */
  residents?: Resident[];
  /** Background people, any number of copies of a model. */
  extras?: Extra[];
  /** What footsteps sound like here. */
  surface: Surface;
  ambience: string;
  /** Anselm carries a weapon and enemies may be here. */
  armed?: boolean;
  enemies?: EnemyPlacement[];
  bell?: { x: number; z: number };
  /** How much tonight's fog shortens sight. */
  fog?: number;
  /** There's no one on foot here: this drives the camera and the hearse instead. */
  drive?: DrivingSystem;
  /** Indoors, a soft light travels with Anselm so people's faces read against baked rooms. */
  fill?: boolean;
  /** For systems that need the player, who arrives after the location is built. */
  followPlayer?: (player: () => PlayerController | null) => void;
}
