import { rules } from './CombatData';

export type RegenMode = 'idle' | 'moving' | 'blocking';

/** Costs, regen delay and exhaustion. Spending the last of it leaves Anselm winded for a moment. */
export class Stamina {
  value = rules.max;
  max = rules.max;
  exhausted = false;
  /** Skills speed this up. */
  regenFactor = 1;
  private delay = 0;
  private exhaustion = 0;

  /** An action needs some stamina to start, but may spend more than is left. */
  spend(cost: number): boolean {
    if (this.exhausted || (this.value <= 0 && cost > 0)) return false;
    this.value = Math.max(0, this.value - cost);
    this.delay = rules.regenDelaySeconds;
    if (this.value === 0) this.exhaust();
    return true;
  }

  /** Continuous drain, like sprinting. Unlike `spend`, this doesn't pause regen. */
  drain(amount: number): void {
    if (this.exhausted) return;
    this.value = Math.max(0, this.value - amount);
    if (this.value === 0) this.exhaust();
  }

  private exhaust(): void {
    this.exhausted = true;
    this.exhaustion = rules.exhaustedSeconds;
  }

  update(dt: number, mode: RegenMode): void {
    if (this.exhausted) {
      this.exhaustion -= dt;
      if (this.exhaustion > 0) return;
      this.exhausted = false;
    }
    if (this.delay > 0) {
      this.delay -= dt;
      return;
    }
    const rate = mode === 'idle' ? rules.regenIdle : mode === 'moving' ? rules.regenMoving : rules.regenBlocking;
    this.value = Math.min(this.max, this.value + rate * this.regenFactor * dt);
  }
}
