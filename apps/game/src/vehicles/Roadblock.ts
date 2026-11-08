import type { GameState } from '@undertaken/shared';
import { checkFinds, worstLevel } from '../systems/Law';
import { seeded } from '../systems/NightGenerator';
import { vehicleData } from './VehicleData';

export type Spur = 'north' | 'south';

export type Checked = 'waved_through' | 'found';

/** Which of the two roads up College Hill is blocked, if either. Fixed for the phase, so a reload can't dodge it. */
export function roadblockFor(state: GameState): Spur | null {
  const { nightSeed, calendar } = state;
  const random = seeded(Math.imul(nightSeed, 17) + calendar.day * 4 + ['morning', 'afternoon', 'evening', 'night'].indexOf(calendar.phase));
  const { chance, alwaysFromLevel } = vehicleData.roadblock;
  const blocked = worstLevel(state) >= alwaysFromLevel || random() < chance;
  const spur = random() < 0.5 ? 'north' : 'south';
  return blocked ? spur : null;
}

/** Pulling up for the constable. */
export function check(state: GameState, roll: number): Checked {
  return checkFinds(state, roll) ? 'found' : 'waved_through';
}
