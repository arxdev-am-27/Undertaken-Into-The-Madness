import { z } from 'zod';
import madnessJson from '@undertaken/shared/data/madness.json';

const stateId = z.enum(['composed', 'uneasy', 'agitated', 'unstable', 'frenzy']);
export type MadnessState = z.infer<typeof stateId>;

export const madnessData = z.object({
  states: z.array(z.object({ id: stateId, from: z.number() })),
  gains: z.object({ hurt: z.number(), knockout: z.number(), kill: z.number(), execution: z.number(), perverseExecution: z.number(), grave: z.number(), child: z.number() }),
  decayPerSecond: z.number(),
  calmAfterSeconds: z.number(),
  agitatedDamage: z.number(),
  frenzyDamage: z.number(),
  frenzySeconds: z.number(),
  crashTo: z.number(),
  perverseFloorRise: z.number(),
  impLines: z.array(z.string()),
  falseAlerts: z.array(z.string()),
}).parse(madnessJson);

/** Madness 0 to 100. The numbers never change secretly: only what the player is shown can lie. */
export class Madness {
  value = 0;
  /** Perverse Executions raise this for good. */
  floor = 0;
  /** Skills slow it. */
  gainFactor = 1;
  private calm = 0;
  private frenzy = 0;

  get state(): MadnessState {
    if (this.frenzy > 0) return 'frenzy';
    let current: MadnessState = 'composed';
    for (const { id, from } of madnessData.states) if (this.value >= from) current = id;
    return current;
  }

  get damageFactor(): number {
    if (this.state === 'frenzy') return madnessData.frenzyDamage;
    return this.value >= 50 ? madnessData.agitatedDamage : 1;
  }

  /** Resolve rises fastest when Madness is high. */
  get resolveFactor(): number {
    return 1 + this.value / 100;
  }

  add(amount: number): void {
    this.calm = madnessData.calmAfterSeconds;
    this.value = Math.min(100, this.value + amount * this.gainFactor);
    if (this.value >= 100 && this.frenzy <= 0) this.frenzy = madnessData.frenzySeconds;
  }

  /** Rest and medicine. Never below the floor. */
  relieve(amount: number): void {
    this.value = Math.max(this.floor, this.value - amount);
  }

  raiseFloor(amount: number): void {
    this.floor = Math.min(100, this.floor + amount);
    this.value = Math.max(this.value, this.floor);
  }

  update(dt: number): void {
    if (this.frenzy > 0) {
      this.frenzy -= dt;
      if (this.frenzy <= 0) {
        this.frenzy = 0;
        this.value = Math.max(this.floor, madnessData.crashTo);
        this.calm = madnessData.calmAfterSeconds;
      }
      return;
    }
    if (this.calm > 0) {
      this.calm -= dt;
      return;
    }
    if (this.value > this.floor) this.value = Math.max(this.floor, this.value - madnessData.decayPerSecond * dt);
  }
}
