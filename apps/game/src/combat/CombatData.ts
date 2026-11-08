import { z } from 'zod';
import attacksJson from '@undertaken/shared/data/combat/attacks.json';
import enemiesJson from '@undertaken/shared/data/combat/enemies.json';
import staminaJson from '@undertaken/shared/data/combat/stamina.json';
import weaponsJson from '@undertaken/shared/data/combat/weapons.json';

const attackSchema = z.object({
  windupMs: z.number(),
  activeStartMs: z.number(),
  activeEndMs: z.number(),
  recoveryMs: z.number(),
  shape: z.literal('arc'),
  range: z.number(),
  arcDegrees: z.number(),
  damage: z.number(),
  stagger: z.number(),
});

const weaponSchema = z.object({ name: z.string(), canBlock: z.boolean(), lightCost: z.number(), heavyCost: z.number(), blockCost: z.number() });

const enemySchema = z.object({
  name: z.string(),
  health: z.number(),
  poise: z.number(),
  weapon: z.string(),
  walkSpeed: z.number(),
  runSpeed: z.number(),
  sight: z.number(),
  heavyChance: z.number(),
  morale: z.object({ breakAt: z.number(), response: z.enum(['alarm', 'flee', 'surrender']), fleesWithPartner: z.boolean().default(false) }),
});

const rulesSchema = z.object({
  max: z.number(),
  regenIdle: z.number(),
  regenMoving: z.number(),
  regenBlocking: z.number(),
  regenDelaySeconds: z.number(),
  sprintPerSecond: z.number(),
  dodgeCost: z.number(),
  parryCost: z.number(),
  finisherCost: z.number(),
  exhaustedSeconds: z.number(),
  parryWindowMs: z.number(),
  blockDamageShare: z.number(),
  exhaustedBlockDamageShare: z.number(),
  rallyShare: z.number(),
  rallyWindowSeconds: z.number(),
  rallyRate: z.number(),
  bufferSeconds: z.number(),
  flinchSeconds: z.number(),
  staggerSeconds: z.number(),
  knockdownSeconds: z.number(),
  staggerDecayPerSecond: z.number(),
  finisherSeconds: z.number(),
  finisherRange: z.number(),
});

export type Attack = z.infer<typeof attackSchema>;
export type Weapon = z.infer<typeof weaponSchema>;
export type EnemyDefinition = z.infer<typeof enemySchema>;
export type CombatRules = z.infer<typeof rulesSchema>;

export const attacks = z.record(z.string(), attackSchema).parse(attacksJson);
export const weapons = z.record(z.string(), weaponSchema).parse(weaponsJson);
export const enemies = z.record(z.string(), enemySchema).parse(enemiesJson);
export const rules = rulesSchema.parse(staminaJson);
