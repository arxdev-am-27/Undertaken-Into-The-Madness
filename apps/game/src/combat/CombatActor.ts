import { attacks, rules, weapons } from './CombatData';
import type { Attack, Weapon } from './CombatData';
import { Health } from './Health';
import { Stamina } from './Stamina';

export type CombatState = 'idle' | 'windup' | 'attacking' | 'recovery' | 'dodging' | 'blocking' | 'flinch' | 'staggered' | 'knockedDown' | 'finishing' | 'finished' | 'dead';
export type AttackKind = 'light' | 'heavy';

export interface CombatActorOptions {
  id: string;
  health: number;
  poise: number;
  weapon: string;
  /** Only the player flinches at every hit and pays stamina. Enemies shrug hits off until their poise breaks. */
  player?: boolean;
}

/** One fighter's rules: states, timing and stamina. No rendering and no positions beyond what hit checks need. */
export class CombatActor {
  readonly id: string;
  readonly isPlayer: boolean;
  readonly poise: number;
  readonly health: Health;
  readonly stamina = new Stamina();
  state: CombatState = 'idle';
  attack: Attack | null = null;
  attackKind: AttackKind | null = null;
  weaponId: string;
  x = 0;
  z = 0;
  heading = 0;
  stagger = 0;
  invulnerable = false;
  /** Skills widen the parry and shorten heavy recovery. */
  parryFactor = 1;
  heavyRecoveryFactor = 1;
  /** Everyone this swing has already connected with. */
  readonly struck = new Set<CombatActor>();
  private time = 0;
  private duration = 0;
  private blockHeld = 0;
  private buffered: AttackKind | null = null;
  private bufferTime = 0;
  private victim: CombatActor | null = null;

  constructor({ id, health, poise, weapon, player = false }: CombatActorOptions) {
    this.id = id;
    this.isPlayer = player;
    this.poise = poise;
    this.health = new Health(health);
    this.weaponId = weapon;
  }

  get weapon(): Weapon {
    return weapons[this.weaponId]!;
  }

  /** Milliseconds into the current attack. */
  get attackTime(): number {
    return this.time * 1000;
  }

  get busy(): boolean {
    return this.state !== 'idle' && this.state !== 'blocking';
  }

  get canMove(): boolean {
    return this.state === 'idle' || this.state === 'blocking' || this.state === 'dodging';
  }

  /** True during the milliseconds a tap of block counts as a parry. */
  get parrying(): boolean {
    return this.state === 'blocking' && this.weapon.canBlock && this.blockHeld * 1000 <= rules.parryWindowMs * this.parryFactor;
  }

  get canBeFinished(): boolean {
    return this.state === 'staggered' || this.state === 'knockedDown';
  }

  private enter(state: CombatState, duration = 0): void {
    this.state = state;
    this.time = 0;
    this.duration = duration;
  }

  pressAttack(kind: AttackKind): void {
    this.buffered = kind;
    this.bufferTime = rules.bufferSeconds;
  }

  private startAttack(kind: AttackKind): boolean {
    const attack = attacks[`${this.weaponId}_${kind}`];
    if (!attack) return false;
    const { lightCost, heavyCost } = this.weapon;
    if (this.isPlayer && !this.stamina.spend(kind === 'light' ? lightCost : heavyCost)) return false;
    this.attack = attack;
    this.attackKind = kind;
    this.struck.clear();
    this.enter('windup');
    return true;
  }

  setBlock(held: boolean): void {
    if (held && this.state === 'idle' && this.weapon.canBlock && !this.stamina.exhausted) {
      this.enter('blocking');
      this.blockHeld = 0;
    } else if (!held && this.state === 'blocking') {
      this.enter('idle');
    }
  }

  beginDodge(): boolean {
    if (this.state !== 'idle' && this.state !== 'blocking' && this.state !== 'recovery') return false;
    if (this.isPlayer && !this.stamina.spend(rules.dodgeCost)) return false;
    this.attack = null;
    this.buffered = null;
    this.enter('dodging');
    return true;
  }

  endDodge(): void {
    if (this.state === 'dodging') this.enter('idle');
  }

  beginFinisher(victim: CombatActor): boolean {
    if (this.state !== 'idle' || !victim.canBeFinished) return false;
    if (this.isPlayer && !this.stamina.spend(rules.finisherCost)) return false;
    this.buffered = null;
    this.victim = victim;
    victim.enter('finished', rules.finisherSeconds);
    this.enter('finishing', rules.finisherSeconds);
    return true;
  }

  flinch(): void {
    this.attack = null;
    this.enter('flinch', rules.flinchSeconds);
  }

  staggerNow(): void {
    this.attack = null;
    this.stagger = 0;
    this.enter('staggered', rules.staggerSeconds);
  }

  knockDown(): void {
    this.attack = null;
    this.stagger = 0;
    this.enter('knockedDown', rules.knockdownSeconds);
  }

  die(): void {
    this.attack = null;
    this.enter('dead');
  }

  /** Returns the actor this one just finished off, if a finisher landed this frame. */
  update(dt: number, moving: boolean): CombatActor | null {
    const blocking = this.state === 'blocking';
    if (this.isPlayer) this.stamina.update(dt, blocking ? 'blocking' : moving || this.state !== 'idle' ? 'moving' : 'idle');
    this.health.update(dt);
    this.stagger = Math.max(0, this.stagger - rules.staggerDecayPerSecond * dt);
    this.time += dt;
    if (blocking) this.blockHeld += dt;

    if (this.bufferTime > 0) this.bufferTime -= dt;
    else this.buffered = null;

    if (this.state === 'windup' && this.attack && this.attackTime >= this.attack.activeStartMs) this.state = 'attacking';
    if (this.state === 'attacking' && this.attack && this.attackTime >= this.attack.activeEndMs) this.state = 'recovery';
    if (this.state === 'recovery' && this.attack && this.attackTime >= this.attack.recoveryMs * (this.attackKind === 'heavy' ? this.heavyRecoveryFactor : 1)) {
      this.attack = null;
      this.enter('idle');
    }

    let finished: CombatActor | null = null;
    if (this.duration > 0 && this.time >= this.duration) {
      const previous = this.state;
      if (previous === 'finishing') {
        finished = this.victim;
        this.victim = null;
      }
      if (previous !== 'finished') this.enter('idle');
    }

    if (this.state === 'idle' && this.buffered) {
      const kind = this.buffered;
      this.buffered = null;
      this.bufferTime = 0;
      this.startAttack(kind);
    }
    return finished;
  }
}
