import { z } from 'zod';
import garageJson from '@undertaken/shared/data/garage.json';
import type { GameState } from '@undertaken/shared';
import { vehicleData } from './VehicleData';
import type { Handling } from './VehicleData';

const factor = z.number().optional();

export const garage = z.record(z.string(), z.object({
  name: z.string(),
  price: z.number(),
  line: z.string(),
  chargeFactor: factor,
  searchFactor: factor,
  sightFactor: factor,
  gripFactor: factor,
  breakFactor: factor,
})).parse(garageJson);

type Factor = 'chargeFactor' | 'searchFactor' | 'sightFactor' | 'gripFactor' | 'breakFactor';

/** The combined effect of whatever's fitted. 1 means nothing changes. */
export function upgrade(state: GameState, which: Factor): number {
  return state.garage.reduce((total, id) => total * (garage[id]?.[which] ?? 1), 1);
}

export function canFit(state: GameState, id: string): boolean {
  return !state.garage.includes(id) && state.money >= garage[id]!.price;
}

export function fit(state: GameState, id: string): boolean {
  if (!canFit(state, id)) return false;
  state.money -= garage[id]!.price;
  state.garage.push(id);
  return true;
}

/** What's going out of the yard, with its upgrades. */
export function handlingFor(state: GameState): Handling {
  const base = vehicleData[state.vehicle];
  return { ...base, chargePerMetre: base.chargePerMetre * upgrade(state, 'chargeFactor'), grip: base.grip * upgrade(state, 'gripFactor') };
}
