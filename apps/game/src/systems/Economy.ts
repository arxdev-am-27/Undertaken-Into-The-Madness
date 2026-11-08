import { z } from 'zod';
import buyersJson from '@undertaken/shared/data/buyers.json';
import shopJson from '@undertaken/shared/data/shop.json';
import type { GameState, Specimen } from '@undertaken/shared';
import { termFor } from './Days';

const buyerSchema = z.object({
  name: z.string(),
  base: z.record(z.string(), z.number()),
  minFreshness: z.number(),
  traits: z.record(z.string(), z.number()),
  /** Anything without these isn't wanted at any price. */
  requires: z.array(z.string()).default([]),
  phases: z.array(z.string()),
});

const itemSchema = z.object({ name: z.string(), price: z.number(), line: z.string(), once: z.boolean().default(false), madness: z.number().default(0), shots: z.number().default(0), shelf: z.string(), after: z.string().optional() });

/** What Moll takes of every sale to Wren, once Anselm has agreed to pay her. */
const MOLL_CUT = 0.15;

export const buyers = z.record(z.string(), buyerSchema).parse(buyersJson);
export const shop = z.record(z.string(), itemSchema).parse(shopJson);

export interface Request {
  trait: string | null;
  bonus: number;
}

/** What a buyer will give, in whole dollars. Nothing at all if it has spoiled too far. */
export function priceFor(specimen: Specimen, buyerId: string, request: Request | null = null): number {
  const buyer = buyers[buyerId]!;
  const base = buyer.base[specimen.type] ?? 0;
  if (specimen.freshness < buyer.minFreshness) return 0;
  if (buyer.requires.some((trait) => !specimen.traits.includes(trait))) return 0;
  let value = base * (0.4 + specimen.freshness * 0.3 + specimen.condition * 0.3);
  for (const trait of specimen.traits) {
    value *= buyer.traits[trait] ?? 1;
    if (request?.trait === trait) value *= request.bonus;
  }
  return Math.round(value);
}

export function sell(state: GameState, specimenId: string, buyerId: string, request: Request | null = null): number {
  const specimen = state.specimens.find(({ id }) => id === specimenId);
  if (!specimen) return 0;
  const price = priceFor(specimen, buyerId, request);
  if (price === 0) return 0;
  const paid = buyerId === 'wren' && state.flags.includes('moll_cut') ? Math.round(price * (1 - MOLL_CUT)) : price;
  state.money += paid;
  state.specimens = state.specimens.filter((item) => item !== specimen);
  return paid;
}

export function canBuy(state: GameState, itemId: string): boolean {
  const item = shop[itemId]!;
  if (item.after && !state.flags.includes(item.after)) return false;
  return state.money >= item.price && !(item.once && state.inventory.includes(itemId));
}

export function buy(state: GameState, itemId: string): boolean {
  if (!canBuy(state, itemId)) return false;
  const item = shop[itemId]!;
  state.money -= item.price;
  state.shots += item.shots;
  if (item.shots === 0 || item.once) state.inventory.push(itemId);
  return true;
}

/** Tonics and the like. False if there's none to use. */
export function consume(state: GameState, itemId: string): boolean {
  const index = state.inventory.indexOf(itemId);
  if (index < 0) return false;
  state.inventory.splice(index, 1);
  return true;
}

export function payTuition(state: GameState): boolean {
  const { tuition } = termFor(state.calendar);
  if (state.tuitionPaid || state.money < tuition) return false;
  state.money -= tuition;
  state.tuitionPaid = true;
  return true;
}
