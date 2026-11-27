import { angleDelta } from '../core/Vec3';
import { Awareness } from '../stealth/Perception';
import { stealth } from '../stealth/StealthData';
import { attacks, rules } from './CombatData';
import type { EnemyDefinition } from './CombatData';
import type { CombatActor } from './CombatActor';

export type BrainState = 'waiting' | 'patrolling' | 'investigating' | 'chasing' | 'circling' | 'attacking' | 'fleeing' | 'ringing' | 'surrendered' | 'gone';

export interface Point {
  x: number;
  z: number;
}

export interface BrainOrder {
  moveX: number;
  moveZ: number;
  speed: number;
  /** World heading to turn toward. */
  face: number;
}

/** Shared by everyone in a fight, so enemies take turns instead of swarming. */
export class AttackTurns {
  private cooldown = 0;
  private holder: CombatActor | null = null;

  update(dt: number): void {
    if (this.holder?.state === 'idle' || this.holder?.state === 'dead') this.holder = null;
    if (!this.holder && this.cooldown > 0) this.cooldown -= dt;
  }

  claim(actor: CombatActor): boolean {
    if (this.holder || this.cooldown > 0) return false;
    this.holder = actor;
    this.cooldown = 0.9;
    return true;
  }
}

const ENGAGE_RANGE = 3.1;
const ESCAPE_DISTANCE = 24;

/** Decides what one enemy wants this frame. `random` is injected so fights can be replayed in tests. */
export class EnemyBrain {
  state: BrainState = 'waiting';
  private timer = 0;
  private strafe = 1;
  private alarmRaised = false;
  /** Set for one frame when the bell is reached. */
  rang = false;
  readonly awareness = new Awareness();
  /** Set for one frame when the player is spotted. */
  spotted = false;
  private waypoint = 0;
  private pausing = false;
  private lost = 0;
  private searchPoint: Point | null = null;

  constructor(
    private readonly actor: CombatActor,
    private readonly definition: EnemyDefinition,
    private readonly turns: AttackTurns,
    private readonly random: () => number,
    private readonly bell: { x: number; z: number } | null,
    /** Rivals circle to the player's back instead of holding the front. */
    private readonly flanks: boolean,
    private readonly route: readonly Point[] = [],
  ) {
    if (route.length > 0) this.state = 'patrolling';
  }

  /** A noise reaches this enemy. Only the unaware go to look. */
  hear(point: Point): void {
    if (this.state === 'waiting' || this.state === 'patrolling' || this.state === 'investigating') {
      this.searchPoint = { ...point };
      this.state = 'investigating';
      this.timer = stealth.searchSeconds;
    }
  }

  /** Brought in by a hit, an alarm or being stood next to. */
  alert(): void {
    if (this.state === 'waiting' || this.state === 'patrolling' || this.state === 'investigating') this.spot();
  }

  private spot(): void {
    // A watchman's first thought is the bell: he runs to raise the others, unless he's stopped first.
    this.state = this.bell && !this.alarmRaised ? 'ringing' : 'chasing';
    this.spotted = true;
    this.awareness.level = 1;
    this.lost = 0;
  }

  private goTo(target: Point, speed: number): BrainOrder {
    const { dx, dz } = this.away(target);
    return { moveX: dx, moveZ: dz, speed, face: Math.atan2(dx, dz) };
  }

  /** `sight` is the perception result. Without it, an enemy simply notices anyone in range. */
  private senses(dt: number, player: Point, distance: number, sight: { seen: boolean; range: number } | undefined): void {
    const { definition, state } = this;
    if (!sight) {
      if (state === 'waiting' && distance < definition.sight) this.state = 'chasing';
      return;
    }
    const unaware = state === 'waiting' || state === 'patrolling' || state === 'investigating';
    // A rival resurrectionist doesn't wonder: the moment he sees Anselm, he comes for him.
    if (unaware && this.flanks && sight.seen) {
      this.spot();
      return;
    }
    if (unaware) {
      this.awareness.update(dt, sight.seen, distance, sight.range);
      if (this.awareness.level >= 1) this.spot();
      else if (sight.seen && this.awareness.level >= stealth.awareness.investigateAt) this.hear(player);
      return;
    }
    if (state === 'chasing' || state === 'circling') {
      this.lost = sight.seen ? 0 : this.lost + dt;
      if (this.lost > stealth.loseSightSeconds) {
        this.lost = 0;
        this.awareness.level = 0.5;
        this.searchPoint = { ...player };
        this.state = 'investigating';
        this.timer = stealth.searchSeconds;
      }
    }
  }

  private away(target: { x: number; z: number }) {
    const dx = target.x - this.actor.x;
    const dz = target.z - this.actor.z;
    const distance = Math.hypot(dx, dz) || 0.001;
    return { dx: dx / distance, dz: dz / distance, distance };
  }

  update(dt: number, player: CombatActor, partnerDown: boolean, sight?: { seen: boolean; range: number }): BrainOrder {
    const { actor, definition } = this;
    const still: BrainOrder = { moveX: 0, moveZ: 0, speed: 0, face: actor.heading };
    this.rang = false;
    this.spotted = false;
    if (actor.state === 'dead' || actor.state === 'finished') return still;

    const { dx, dz, distance } = this.away(player);
    const toPlayer = Math.atan2(dx, dz);
    this.checkMorale(partnerDown);
    this.senses(dt, player, distance, sight);

    switch (this.state) {
      case 'gone':
      case 'surrendered':
        return still;
      case 'fleeing': {
        if (distance > ESCAPE_DISTANCE) this.state = 'gone';
        return { moveX: -dx, moveZ: -dz, speed: definition.runSpeed, face: Math.atan2(-dx, -dz) };
      }
      case 'ringing': {
        const bell = this.away(this.bell!);
        if (bell.distance < 1.2) {
          this.rang = true;
          this.alarmRaised = true;
          this.state = 'chasing';
          return still;
        }
        return { moveX: bell.dx, moveZ: bell.dz, speed: definition.runSpeed, face: Math.atan2(bell.dx, bell.dz) };
      }
      case 'waiting':
        return sight ? still : { ...still, face: toPlayer };
      case 'patrolling': {
        const point = this.route[this.waypoint]!;
        if (this.away(point).distance < 1) {
          if (!this.pausing) this.timer = stealth.patrolPauseSeconds;
          this.pausing = true;
          this.timer -= dt;
          if (this.timer > 0) return still;
          this.pausing = false;
          this.waypoint = (this.waypoint + 1) % this.route.length;
        }
        return this.goTo(this.route[this.waypoint]!, definition.walkSpeed);
      }
      case 'investigating': {
        const point = this.searchPoint;
        if (!point || this.away(point).distance < 1.2) {
          this.timer -= dt;
          if (this.timer > 0) return { ...still, face: actor.heading + Math.sin(this.timer * 1.6) * dt * 4 };
          this.state = this.route.length > 0 ? 'patrolling' : 'waiting';
          return still;
        }
        return this.goTo(point, definition.walkSpeed * 1.4);
      }
      case 'chasing':
        if (distance < ENGAGE_RANGE) {
          this.state = 'circling';
          this.timer = 0.6 + this.random() * 1.4;
          this.strafe = this.random() < 0.5 ? -1 : 1;
        }
        return { moveX: dx, moveZ: dz, speed: definition.runSpeed, face: toPlayer };
      case 'circling':
        return this.circle(dt, player, dx, dz, distance, toPlayer);
      case 'attacking':
        if (!actor.busy) this.state = 'circling';
        return { ...still, face: actor.state === 'windup' ? toPlayer : actor.heading };
    }
  }

  private circle(dt: number, player: CombatActor, dx: number, dz: number, distance: number, toPlayer: number): BrainOrder {
    const { actor, definition } = this;
    if (distance > ENGAGE_RANGE + 1.5) {
      this.state = 'chasing';
      return { moveX: dx, moveZ: dz, speed: definition.runSpeed, face: toPlayer };
    }
    this.timer -= dt;
    const attack = attacks[`${actor.weaponId}_light`]!;
    if (this.timer <= 0 && !actor.busy && player.state !== 'dead') {
      if (distance <= attack.range - 0.1 && this.turns.claim(actor)) {
        actor.pressAttack(this.random() < definition.heavyChance ? 'heavy' : 'light');
        this.state = 'attacking';
        return { moveX: 0, moveZ: 0, speed: 0, face: toPlayer };
      }
      return { moveX: dx, moveZ: dz, speed: definition.walkSpeed, face: toPlayer };
    }
    let sideways = this.strafe;
    if (this.flanks) sideways = angleDelta(toPlayer, player.heading) > 0 ? -1 : 1;
    return { moveX: -dz * sideways + dx * (distance - 2.4) * 0.5, moveZ: dx * sideways + dz * (distance - 2.4) * 0.5, speed: definition.walkSpeed, face: toPlayer };
  }

  private checkMorale(partnerDown: boolean): void {
    const { health } = this.actor;
    const { breakAt, response, fleesWithPartner } = this.definition.morale;
    if (this.state === 'fleeing' || this.state === 'gone' || this.state === 'surrendered' || this.state === 'ringing') return;
    if (!partnerDown && (this.state === 'waiting' || this.state === 'patrolling' || this.state === 'investigating')) return;
    if (this.actor.busy && this.actor.state !== 'attacking' && this.actor.state !== 'recovery' && this.actor.state !== 'windup') return;
    const broken = health.fraction <= breakAt;
    if (fleesWithPartner && partnerDown) this.state = 'fleeing';
    else if (broken && response === 'flee') this.state = 'fleeing';
    else if (broken && response === 'surrender') this.state = 'surrendered';
    else if (broken && response === 'alarm' && this.bell && !this.alarmRaised) this.state = 'ringing';
  }
}

export const finisherRange = rules.finisherRange;
