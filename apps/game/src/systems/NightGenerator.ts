import { z } from 'zod';
import nightJson from '@undertaken/shared/data/night.json';
import { notices } from '../stealth/StealthData';
import type { Notice } from '../stealth/StealthData';
import type { Request } from './Economy';

const nightData = z.object({
  offered: z.number(),
  fog: z.array(z.object({ id: z.string(), line: z.string(), density: z.number(), sight: z.number(), weight: z.number() })),
  rivalChance: z.number(),
  requests: z.array(z.object({ trait: z.string().nullable(), line: z.string(), bonus: z.number() })),
}).parse(nightJson);

export interface Night {
  notices: Notice[];
  fog: (typeof nightData.fog)[number];
  /** Where on his round the watchman starts, as a share of it, and which way he walks. */
  patrolStart: number;
  patrolReversed: boolean;
  rival: boolean;
  request: Request & { line: string };
}

/** A small seeded generator (mulberry32). The same seed always gives the same night. */
export function seeded(seed: number): () => number {
  let value = seed | 0;
  return () => {
    value = (value + 0x6d2b79f5) | 0;
    let mixed = Math.imul(value ^ (value >>> 15), 1 | value);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

function weighted<T extends { weight: number }>(items: readonly T[], roll: number): T {
  let left = roll * items.reduce((sum, item) => sum + item.weight, 0);
  for (const item of items) {
    left -= item.weight;
    if (left <= 0) return item;
  }
  return items[items.length - 1]!;
}

/** Tonight's shuffle: which graves are fresh, the fog, the patrol, any rivals, and what Wren wants. */
export function nightFor(seed: number, day: number, robbed: readonly string[]): Night {
  const random = seeded(Math.imul(seed, 31) + day);
  const untouched = notices.filter(({ id }) => !robbed.includes(id));
  const pool = untouched.length >= nightData.offered ? [...untouched] : [...notices];
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [pool[i], pool[j]] = [pool[j]!, pool[i]!];
  }
  return {
    notices: pool.slice(0, nightData.offered),
    fog: weighted(nightData.fog, random()),
    patrolStart: random(),
    patrolReversed: random() < 0.5,
    rival: random() < nightData.rivalChance,
    request: nightData.requests[Math.floor(random() * nightData.requests.length)]!,
  };
}
