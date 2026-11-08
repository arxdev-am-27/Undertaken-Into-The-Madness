import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import { CreateTorus } from '@babylonjs/core/Meshes/Builders/torusBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import { Config } from '../core/Config';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { angleDelta, damp } from '../core/Vec3';
import type { InputManager } from '../input/InputManager';
import { stepMotor } from '../player/KinematicMotor';
import type { MotorState } from '../player/KinematicMotor';
import type { PlayerController } from '../player/PlayerController';
import type { Madness } from '../systems/Madness';
import type { CharacterModel } from '../world/CharacterModel';
import type { CollisionWorld } from '../world/CollisionWorld';
import { CombatActor } from './CombatActor';
import { assistTarget, lockTarget } from './CombatTargeting';
import { enemies as enemyDefinitions, rules } from './CombatData';
import type { EnemyDefinition } from './CombatData';
import { combatClip } from './combatClips';
import { resolveHit } from './DamageResolver';
import type { HitOutcome } from './DamageResolver';
import { AttackTurns, EnemyBrain } from './EnemyBrain';
import type { Point } from './EnemyBrain';
import { inArc } from './HitDetection';
import { inSightCone, sightRange } from '../stealth/Perception';
import { stealth } from '../stealth/StealthData';

export interface EnemySpawn {
  id: string;
  kind: 'watchman' | 'rival' | 'constable' | 'bruiser';
  x: number;
  y: number;
  z: number;
  model: CharacterModel;
  route?: readonly Point[];
}

interface Enemy {
  definition: EnemyDefinition;
  actor: CombatActor;
  brain: EnemyBrain;
  model: CharacterModel;
  motor: MotorState;
  stride: number;
  /** Set once a body has fallen, so its sounds and events fire only once. */
  down: boolean;
}

const TURN_RATE = 9;
const STRIDE = 1.4;
const IMPACT: Partial<Record<HitOutcome['result'], number>> = { hit: 0.05, blocked: 0.04, parried: 0.12, guardBroken: 0.1, staggered: 0.1, knockedDown: 0.12, killed: 0.14 };
const SOUND: Record<HitOutcome['result'], string> = { dodged: '', parried: 'parry', blocked: 'hit_block', guardBroken: 'hit_block', hit: 'hit_flesh', staggered: 'hit_flesh', knockedDown: 'hit_flesh', killed: 'hit_flesh' };

/** Runs one location's fights: enemy bodies, swings landing, and what each hit sets off. */
export class CombatSystem implements GameSystem {
  private readonly turns = new AttackTurns();
  readonly enemies: Enemy[] = [];
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];
  private lock: CombatActor | null = null;
  private readonly marker: Mesh;
  private ghost: { model: CharacterModel; x: number; z: number; alive: boolean } | null = null;
  private finishable = false;
  private fallingStone: { mesh: Mesh; y: number } | null = null;

  constructor(
    private readonly scene: Scene,
    private readonly input: InputManager,
    private readonly world: CollisionWorld,
    private readonly player: PlayerController,
    spawns: EnemySpawn[],
    private readonly madness: Madness,
    bell: { x: number; z: number } | null,
    ghostModel: CharacterModel | null,
    /** How much tonight's fog shortens everyone's sight. */
    private readonly fog = 1,
    random: () => number = Math.random,
  ) {
    for (const spawn of spawns) {
      const definition = enemyDefinitions[spawn.kind]!;
      const actor = new CombatActor({ id: spawn.id, health: definition.health, poise: definition.poise, weapon: definition.weapon });
      Object.assign(actor, { x: spawn.x, z: spawn.z });
      this.enemies.push({
        definition,
        actor,
        brain: new EnemyBrain(actor, definition, this.turns, random, spawn.kind === 'watchman' ? bell : null, spawn.kind === 'rival', spawn.route ?? []),
        model: spawn.model,
        motor: { x: spawn.x, y: spawn.y, z: spawn.z, verticalSpeed: 0, grounded: false },
        stride: 0,
        down: false,
      });
    }
    if (ghostModel) {
      ghostModel.place(0, -50, 0, 0);
      ghostModel.visibility = 0.42;
      this.ghost = { model: ghostModel, x: 0, z: 0, alive: false };
    }
    this.marker = CreateTorus('lock_marker', { diameter: 0.9, thickness: 0.03, tessellation: 18 }, scene);
    const material = new StandardMaterial('mat_lock_marker', scene);
    material.emissiveColor = Color3.FromHexString('#7A1E1E');
    material.disableLighting = true;
    this.marker.material = material;
    this.marker.isPickable = false;
    this.marker.setEnabled(false);
  }

  init(state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.state = state;
    this.unsubscribe.push(
      bus.on('madness:vision', () => this.summonGhost()),
      bus.on('noise:made', ({ x, z, radius }) => {
        for (const { brain, actor } of this.enemies) {
          if (Math.hypot(actor.x - x, actor.z - z) <= radius) brain.hear({ x, z });
        }
      }),
      bus.on('combat:alarm', () => {
        for (const { brain } of this.enemies) brain.alert();
      }),
    );
  }

  private get foes(): CombatActor[] {
    return this.enemies.map((enemy) => enemy.actor);
  }

  private handleInput(): void {
    const { player, input } = this;
    const { frame } = input;
    const actor = player.actor;
    if (frame.lockOn) {
      this.lock = this.lock ? null : lockTarget(actor, this.foes);
    }
    if (this.lock?.state === 'dead' || this.lock?.state === 'finished') this.lock = null;

    const aim = this.lock ?? assistTarget(actor, this.foes);
    const victim = this.foes.find((foe) => foe.canBeFinished && Math.hypot(foe.x - actor.x, foe.z - actor.z) <= rules.finisherRange);
    if ((victim !== undefined) !== this.finishable) {
      this.finishable = victim !== undefined;
      this.bus.emit('combat:finishable', { ready: this.finishable });
    }
    if ((frame.attack || frame.heavy) && player.carrying) {
      this.bus.emit('carry:drop', {});
    } else if (frame.attack || frame.heavy) {
      if (aim) player.faceTowards(aim.x, aim.z);
      if (frame.attack && victim && actor.beginFinisher(victim)) {
        player.faceTowards(victim.x, victim.z);
      } else if (frame.attack && actor.weaponId === 'pepperbox') {
        this.fire();
      } else {
        actor.pressAttack(frame.attack ? 'light' : 'heavy');
      }
    }
    if (this.lock) player.faceTowards(this.lock.x, this.lock.z, actor.state === 'windup' ? 1 : 0.2);

    this.bus.emit('combat:lock', { target: this.lock ? { x: this.lock.x, z: this.lock.z } : null });
    this.marker.setEnabled(this.lock !== null);
    if (this.lock) this.marker.position.set(this.lock.x, player.motor.y + 0.05, this.lock.z);
  }

  /** Heard across the whole churchyard, and remembered. */
  private fire(): void {
    const { actor, motor } = { actor: this.player.actor, motor: this.player.motor };
    if (actor.busy) return;
    if (this.state.shots <= 0) {
      this.bus.emit('sound', { id: 'hit_block', volume: 0.3, rate: 1.8 });
      return;
    }
    this.state.shots -= 1;
    actor.pressAttack('light');
    this.bus.emit('sound', { id: 'gunshot' });
    this.bus.emit('combat:impact', { seconds: 0.08 });
    this.bus.emit('combat:gunshot', {});
    this.bus.emit('noise:made', { x: motor.x, z: motor.z, radius: stealth.noise.gunshot });
    this.bus.emit('campaign:changed', {});
  }

  private updateEnemy(enemy: Enemy, dt: number): void {
    const { actor, brain, model, motor } = enemy;
    const partnerDown = this.enemies.some((other) => other !== enemy && !other.actor.health.alive);
    const order = brain.update(dt, this.player.actor, partnerDown, this.sees(enemy));
    if (brain.spotted) {
      this.bus.emit('sound', { id: 'sting_low', volume: 0.6, rate: 1.5 });
      this.bus.emit('witness:spotted', {});
    }
    if (brain.rang) {
      this.bus.emit('combat:alarm', { x: actor.x, z: actor.z });
      this.bus.emit('sound', { id: 'bell_alarm', volume: 1 });
    }

    const free = actor.canMove && brain.state !== 'gone' && brain.state !== 'surrendered';
    const length = Math.hypot(order.moveX, order.moveZ) || 1;
    const speed = free ? order.speed : 0;
    const beforeX = motor.x;
    const beforeZ = motor.z;
    stepMotor(motor, (order.moveX / length) * speed, (order.moveZ / length) * speed, dt, this.world, Config.motor);
    const moved = Math.hypot(motor.x - beforeX, motor.z - beforeZ);

    enemy.stride += moved;
    if (enemy.stride > STRIDE) {
      enemy.stride = 0;
      this.bus.emit('sound', { id: `step_${this.player.surface}`, volume: 0.5, at: motor });
    }

    if (actor.canMove || actor.state === 'windup') actor.heading += angleDelta(actor.heading, order.face) * damp(TURN_RATE, dt);
    actor.x = motor.x;
    actor.z = motor.z;
    actor.update(dt, moved > 0);
    model.place(motor.x, motor.y, motor.z, actor.heading);

    const clip = combatClip(actor);
    if (clip) model.play(clip.name, clip.loop, clip.speed);
    else if (brain.state === 'surrendered') model.play('exhausted');
    else if (brain.state === 'gone') model.place(0, -50, 0, 0);
    else if (moved / dt > 2.5) model.play('run', true, moved / dt / 5.6);
    else if (moved > 0.001) model.play('walk', true, Math.max(0.6, moved / dt / 2.2));
    else model.play('idle');

    if (actor.state === 'windup' && actor.attackTime < 40) this.bus.emit('sound', { id: 'swing_heavy', volume: 0.35, rate: 0.7, at: motor });
  }

  /** Sight needs a clear line as well as range, so stones and walls hide the player. */
  private sees(enemy: Enemy): { seen: boolean; range: number } {
    const { actor, definition } = enemy;
    const hero = this.player.motor;
    const range = sightRange(definition.sight, this.player.posture(this.madness.value >= 50), this.fog);
    if (!inSightCone(actor.x, actor.z, actor.heading, hero.x, hero.z, range)) return { seen: false, range };
    const dx = hero.x - actor.x;
    const dz = hero.z - actor.z;
    const distance = Math.hypot(dx, dz);
    const eye = enemy.motor.y + 1.5;
    const blocked = this.world.sphereCast(actor.x, eye, actor.z, dx / distance, (hero.y + (this.player.crouched ? 0.8 : 1.4) - eye) / distance, dz / distance, distance, 0.05) < distance - 0.5;
    return { seen: !blocked, range };
  }

  private land(attacker: CombatActor, targets: CombatActor[]): void {
    const { attack } = attacker;
    if (attacker.state !== 'attacking' || !attack) return;
    for (const target of targets) {
      if (attacker.struck.has(target) || !inArc(attacker, target, attack.range, attack.arcDegrees)) continue;
      if (!target.health.alive || target.state === 'finished') continue;
      attacker.struck.add(target);
      const modifiers = attacker.isPlayer ? { damageFactor: this.madness.damageFactor, resolveFactor: this.madness.resolveFactor } : undefined;
      const outcome = resolveHit(attacker, target, attack, modifiers);
      this.enemies.find((enemy) => enemy.actor === target)?.brain.alert();
      this.bus.emit('noise:made', { x: attacker.x, z: attacker.z, radius: stealth.noise.fight });
      this.bus.emit('combat:hit', { attacker: attacker.id, target: target.id, result: outcome.result, damage: outcome.damage });
      if (SOUND[outcome.result]) this.bus.emit('sound', { id: SOUND[outcome.result], at: target });
      const impact = IMPACT[outcome.result];
      if (impact) this.bus.emit('combat:impact', { seconds: impact });
    }
  }

  private fall(enemy: Enemy, finishedBy: 'kill' | 'execution'): void {
    if (enemy.down) return;
    enemy.down = true;
    enemy.actor.die();
    this.bus.emit('sound', { id: 'body_fall', at: enemy.motor });
    this.bus.emit('combat:kill', { id: enemy.actor.id });
    if (finishedBy === 'execution') {
      const perverse = this.madness.state === 'frenzy';
      this.bus.emit('combat:execution', { id: enemy.actor.id, perverse });
      if (perverse) this.dropStone(enemy);
    }
  }

  /** The Perverse Execution: a headstone brought down on the body. It earns rare reagents and leaves a mark. */
  private dropStone(enemy: Enemy): void {
    const material = new StandardMaterial('mat_fallen_stone', this.scene);
    material.diffuseColor = Color3.FromHexString('#4A5048');
    material.specularColor = Color3.Black();
    const mesh = CreateBox('fallen_stone', { width: 0.9, height: 0.16, depth: 1.5 }, this.scene);
    mesh.material = material;
    mesh.position.set(enemy.motor.x, enemy.motor.y + 2.4, enemy.motor.z);
    mesh.rotation.y = enemy.actor.heading;
    this.fallingStone = { mesh, y: enemy.motor.y + 0.1 };
    this.bus.emit('reagent:gained', {});
  }

  private summonGhost(): void {
    const { ghost, player } = this;
    if (!ghost || ghost.alive) return;
    const angle = Math.random() * Math.PI * 2;
    ghost.alive = true;
    ghost.x = player.motor.x + Math.sin(angle) * 11;
    ghost.z = player.motor.z + Math.cos(angle) * 11;
  }

  /** A hallucinated attacker runs in and comes apart at a touch. It can't hurt anyone. */
  private updateGhost(dt: number): void {
    const { ghost, player } = this;
    if (!ghost?.alive) return;
    const dx = player.motor.x - ghost.x;
    const dz = player.motor.z - ghost.z;
    const distance = Math.hypot(dx, dz);
    if (distance < 1.5) {
      ghost.alive = false;
      ghost.model.place(0, -50, 0, 0);
      this.bus.emit('sound', { id: 'whisper', volume: 0.9 });
      return;
    }
    ghost.x += (dx / distance) * 4.2 * dt;
    ghost.z += (dz / distance) * 4.2 * dt;
    ghost.model.place(ghost.x, player.motor.y, ghost.z, Math.atan2(dx, dz));
    ghost.model.play('run');
  }

  update(dt: number): void {
    const actor = this.player.actor;
    this.handleInput();
    this.turns.update(dt);
    this.bus.emit('stealth:awareness', { level: this.alarm });
    for (const enemy of this.enemies) this.updateEnemy(enemy, dt);
    this.updateGhost(dt);

    this.land(actor, this.foes);
    for (const enemy of this.enemies) this.land(enemy.actor, [actor]);

    const finished = this.player.finishedActor;
    for (const enemy of this.enemies) {
      if (enemy.actor === finished) this.fall(enemy, 'execution');
      else if (!enemy.actor.health.alive) this.fall(enemy, 'kill');
    }

    if (this.fallingStone) {
      const stone = this.fallingStone;
      stone.mesh.position.y -= 14 * dt;
      if (stone.mesh.position.y <= stone.y) {
        stone.mesh.position.y = stone.y;
        this.fallingStone = null;
        this.bus.emit('sound', { id: 'impact_stone' });
        this.bus.emit('combat:impact', { seconds: 0.18 });
      }
    }
  }

  /** The most alarmed anyone is right now, for the HUD's eye. */
  private get alarm(): number {
    return this.enemies.reduce((top, { brain, actor }) => (actor.health.alive ? Math.max(top, brain.awareness.level) : top), 0);
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
    this.bus.emit('combat:lock', { target: null });
    this.bus.emit('stealth:awareness', { level: 0 });
  }
}
