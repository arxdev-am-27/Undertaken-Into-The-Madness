import { rules } from './CombatData';

/** Health plus Resolve: part of each wound can be won back by hitting in time. */
export class Health {
  value: number;
  recoverable = 0;
  /** Skills stretch how long a wound can be won back. */
  windowFactor = 1;

  constructor(readonly max: number) {
    this.value = max;
  }

  get fraction(): number {
    return this.value / this.max;
  }

  get alive(): boolean {
    return this.value > 0;
  }

  damage(amount: number): void {
    const dealt = Math.min(this.value, amount);
    this.value -= dealt;
    this.recoverable = Math.min(this.max - this.value, this.recoverable + dealt * rules.rallyShare);
    if (!this.alive) this.recoverable = 0;
  }

  /** `resolveFactor` rises with Madness: violence steadies him. */
  rally(damageDealt: number, resolveFactor = 1): number {
    if (!this.alive) return 0;
    const healed = Math.min(this.recoverable, damageDealt * rules.rallyRate * resolveFactor);
    this.value += healed;
    this.recoverable -= healed;
    return healed;
  }

  update(dt: number): void {
    if (this.recoverable > 0) this.recoverable = Math.max(0, this.recoverable - (this.max * rules.rallyShare * dt) / (rules.rallyWindowSeconds * this.windowFactor));
  }
}
