import { XP } from '../systems/Practice';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import { CreateCapsule } from '@babylonjs/core/Meshes/Builders/capsuleBuilder';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import { CombatActor } from '../combat/CombatActor';
import { rules } from '../combat/CombatData';
import { combatClip } from '../combat/combatClips';
import { Config } from '../core/Config';
import { stealth } from '../stealth/StealthData';
import type { SkillModifiers } from '../systems/Skills';
import type { Posture } from '../stealth/Perception';
import { angleDelta, clamp, damp } from '../core/Vec3';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { InputManager } from '../input/InputManager';
import type { CharacterModel } from '../world/CharacterModel';
import type { Spawn, Surface } from '../world/Locations/Location';
import type { CollisionWorld } from '../world/CollisionWorld';
import { Dodge } from './Dodge';
import { stepMotor } from './KinematicMotor';
import type { MotorState } from './KinematicMotor';

function approach(value: number, target: number, maxDelta: number): number {
  return Math.abs(target - value) <= maxDelta ? target : value + Math.sign(target - value) * maxDelta;
}

/** Placeholder Anselm: a capsule and a cap, with a brim that shows which way he's facing. */
function createPlaceholder(scene: Scene): { root: TransformNode; parts: Mesh[] } {
  const root = new TransformNode('chr_anselm_placeholder', scene);
  const coat = new StandardMaterial('mat_anselm_coat', scene);
  coat.diffuseColor = Color3.FromHexString('#14110F');
  coat.specularColor = Color3.Black();
  const skin = new StandardMaterial('mat_anselm_skin', scene);
  skin.diffuseColor = Color3.FromHexString('#D8CBA8');
  skin.specularColor = Color3.Black();

  const body = CreateCapsule('anselm_body', { radius: 0.3, height: 1.45 }, scene);
  body.position.y = 0.725;
  body.material = coat;
  const head = CreateBox('anselm_head', { size: 0.26 }, scene);
  head.position.y = 1.58;
  head.material = skin;
  const brim = CreateBox('anselm_brim', { width: 0.3, height: 0.05, depth: 0.22 }, scene);
  brim.position.set(0, 1.72, 0.08);
  brim.material = coat;

  const parts = [body, head, brim];
  for (const part of parts) {
    part.parent = root;
    part.isPickable = false;
  }
  return { root, parts };
}

const FALL_LIMIT = -3;

export class PlayerController implements GameSystem {
  readonly motor: MotorState;
  heading: number;
  speed = 0;
  private bus!: EventBus;
  private unsubscribe: (() => void) | null = null;
  private readonly root: TransformNode;
  private readonly parts: AbstractMesh[];
  private cameraYaw: number;
  private velocityX = 0;
  private velocityZ = 0;
  private readonly dodge = new Dodge();
  private safeX = 0;
  private safeY = 0;
  private safeZ = 0;
  /** The clip this controller last asked for, for tests. */
  clip = 'idle';
  readonly actor: CombatActor;
  /** Set for one frame when a finisher lands. */
  finishedActor: CombatActor | null = null;
  private walked = 0;
  private wasDead = false;
  crouched = false;
  /** The body in the sack slows everything down. */
  carrying = false;
  private lastSwing = 0;
  /** Practice: a carrier who has done it before walks faster under the load. */
  carryFactor = 1;
  private carried = 0;
  /** A clip held while working, such as digging. Work ends when the player moves. */
  task: string | null = null;
  lanternOpen = true;
  /** Skills earned with Insight. Set once per location. */
  applySkills(skills: SkillModifiers): void {
    const { actor } = this;
    actor.stamina.max = rules.max + skills.stamina;
    actor.stamina.value = actor.stamina.max;
    actor.stamina.regenFactor = skills.regen;
    actor.parryFactor = skills.parryWindow;
    actor.heavyRecoveryFactor = skills.heavyRecovery;
    actor.health.windowFactor = skills.resolveWindow;
  }

  /** Set through `setHood`, which also shows the cloak. */
  hooded = false;

  constructor(
    scene: Scene,
    private readonly input: InputManager,
    private readonly world: CollisionWorld,
    spawn: Spawn,
    readonly model: CharacterModel | null = null,
    readonly surface: Surface = 'stone',
    readonly armed = false,
    private readonly weapons: readonly string[] = ['shovel'],
    actor?: CombatActor,
  ) {
    this.actor = actor ?? new CombatActor({ id: 'player', health: Config.player.health, poise: Config.player.poise, weapon: weapons[0]!, player: true });
    this.motor = { x: spawn.x, y: spawn.y, z: spawn.z, verticalSpeed: 0, grounded: false };
    this.heading = spawn.yaw;
    this.cameraYaw = spawn.yaw;
    if (model) {
      this.root = model.root;
      this.parts = model.root.getChildMeshes();
      model.play('idle');
    } else {
      ({ root: this.root, parts: this.parts } = createPlaceholder(scene));
    }
  }

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.unsubscribe = bus.on('camera:moved', ({ yaw, boom }) => {
      this.cameraYaw = yaw;
      const { fadeStart, fadeEnd } = Config.camera;
      const visibility = clamp((boom - fadeEnd) / (fadeStart - fadeEnd), 0, 1);
      for (const part of this.parts) part.visibility = visibility;
    });
  }

  get dodgeKind() {
    return this.dodge.kind;
  }

  /** Turns toward a point. `share` of 1 snaps, as a swing commits to its target. */
  faceTowards(x: number, z: number, share = 1): void {
    this.heading += angleDelta(this.heading, Math.atan2(x - this.motor.x, z - this.motor.z)) * share;
  }

  /** Should anything ever let him through the ground, he comes back to the last place he stood. */
  private catchFall(): void {
    const { motor } = this;
    if (motor.grounded) {
      this.safeX = motor.x;
      this.safeY = motor.y;
      this.safeZ = motor.z;
    } else if (motor.y < FALL_LIMIT) {
      Object.assign(motor, { x: this.safeX, y: this.safeY + 0.1, z: this.safeZ, verticalSpeed: 0 });
    }
  }

  update(dt: number): void {
    this.catchFall();
    const { player } = Config;
    const { actor } = this;
    const dead = actor.state === 'dead';
    const { frame } = this.input;
    const { dodge, swapWeapon } = frame;
    const moveX = dead || !actor.canMove ? 0 : frame.moveX;
    const moveY = dead || !actor.canMove ? 0 : frame.moveY;
    const blocking = actor.state === 'blocking';
    if (frame.crouch && !this.carrying) this.crouched = !this.crouched;
    if (frame.hood) {
      this.setHood(!this.hooded);
      this.bus.emit('hood:changed', { on: this.hooded });
      this.bus.emit('sound', { id: 'swing_light', volume: .3, rate: .7 });
    }
    if (frame.lantern && this.armed) {
      this.lanternOpen = !this.lanternOpen;
      this.bus.emit('sound', { id: 'door_shut', volume: .22, rate: 2.4 });
    }
    const sprint = frame.sprint && !blocking && !this.carrying && !actor.stamina.exhausted && actor.stamina.value > 0;
    if (sprint) this.crouched = false;
    const amount = Math.hypot(moveX, moveY);

    if (swapWeapon && this.armed && !actor.busy) this.swapWeapon();
    if (this.armed) actor.setBlock(frame.block);

    const sin = Math.sin(this.cameraYaw);
    const cos = Math.cos(this.cameraYaw);
    const targetSpeed = amount > 0 ? (sprint ? player.sprintSpeed : player.walkSpeed * amount * (blocking ? player.guardSpeed : 1) * (this.crouched ? stealth.crouchSpeed : 1) * (this.carrying ? Math.min(1, stealth.carrySpeed * this.carryFactor) : 1)) : 0;
    const scale = amount > 0 ? targetSpeed / amount : 0;
    const targetX = (moveX * cos + moveY * sin) * scale;
    const targetZ = (-moveX * sin + moveY * cos) * scale;

    const wasDodging = this.dodge.kind !== null;
    this.dodge.update(dt, dodge && !dead && !this.carrying, moveX * cos + moveY * sin, -moveX * sin + moveY * cos, this.heading, () => {
      const rolled = actor.beginDodge();
      // A roll in the middle of a fight teaches more than one on an empty street.
      if (rolled) this.bus.emit('practice:gain', { skill: 'agility', amount: this.armed ? XP.dodge : 1 });
      return rolled;
    });
    if (wasDodging && !this.dodge.kind) actor.endDodge();
    if (this.dodge.started) {
      this.bus.emit('sound', { id: this.dodge.kind === 'forward' ? 'roll' : 'swing_light', volume: 0.7 });
      this.bus.emit('noise:made', { x: this.motor.x, z: this.motor.z, radius: stealth.noise.dodge });
    }
    actor.invulnerable = this.dodge.invulnerable || actor.state === 'finishing';
    if (this.dodge.kind) {
      this.velocityX = this.dodge.velocityX;
      this.velocityZ = this.dodge.velocityZ;
    } else {
      const accel = (amount > 0 ? player.acceleration : player.deceleration) * dt;
      this.velocityX = approach(this.velocityX, targetX, accel);
      this.velocityZ = approach(this.velocityZ, targetZ, accel);
    }

    const { motor } = this;
    const beforeX = motor.x;
    const beforeZ = motor.z;
    stepMotor(motor, this.velocityX, this.velocityZ, dt, this.world, Config.motor);

    // Keep only the speed the world allowed, so a wall stops the push instead of storing it.
    this.velocityX = dt > 0 ? (motor.x - beforeX) / dt : 0;
    this.velocityZ = dt > 0 ? (motor.z - beforeZ) / dt : 0;
    this.speed = Math.hypot(this.velocityX, this.velocityZ);

    if (this.dodge.kind === 'forward') {
      this.heading += angleDelta(this.heading, Math.atan2(this.dodge.velocityX, this.dodge.velocityZ)) * damp(player.turnRate, dt);
    } else if (!this.dodge.kind && amount > 0.05) {
      const wanted = Math.atan2(targetX, targetZ);
      this.heading += angleDelta(this.heading, wanted) * damp(player.turnRate, dt);
    }

    if (sprint && this.speed > player.walkSpeed) actor.stamina.drain(rules.sprintPerSecond * (this.hooded ? stealth.hood.sprintDrain : 1) * dt);
    this.footsteps(dt);
    if (this.carrying) {
      this.carried += this.speed * dt;
      if (this.carried >= 2) {
        this.bus.emit('practice:gain', { skill: 'carrying', amount: this.carried * XP.carryMetre });
        this.carried = 0;
      }
    }

    actor.x = motor.x;
    actor.z = motor.z;
    actor.heading = this.heading;
    this.finishedActor = actor.update(dt, this.speed > .2);
    if (actor.state === 'windup' && actor.attackTime < 34) this.bus.emit('sound', { id: actor.attackKind === 'light' ? 'swing_light' : 'swing_heavy' });

    this.animate();
    if (dead && !this.wasDead) {
      this.wasDead = true;
      this.bus.emit('sound', { id: 'body_fall' });
      this.bus.emit('player:fell', {});
    }
    if (actor.health.value <= 0 && actor.state !== 'dead') actor.die();
    this.bus.emit('player:stats', {
      health: actor.health.fraction,
      recoverable: actor.health.recoverable / actor.health.max,
      stamina: actor.stamina.value / actor.stamina.max,
      exhausted: actor.stamina.exhausted,
      armed: this.armed,
      weapon: actor.weapon.name,
    });
    this.root.position.set(motor.x, motor.y, motor.z);
    this.root.rotation.y = this.heading;
    this.bus.emit('player:moved', { position: motor, heading: this.heading });
  }

  setHood(on: boolean): void {
    this.hooded = on;
    this.model?.wearCloak(on);
  }

  /** What an onlooker has to go on. */
  posture(agitated: boolean): Posture {
    return { lanternOpen: this.lanternOpen, crouched: this.crouched, hooded: this.hooded, running: this.speed > Config.player.walkSpeed * 1.25, agitated };
  }

  private swapWeapon(): void {
    const { actor, weapons } = this;
    actor.weaponId = weapons[(weapons.indexOf(actor.weaponId) + 1) % weapons.length]!;
    this.model?.showProp(actor.weaponId);
  }

  private footsteps(dt: number): void {
    const { stride } = Config.player;
    if (!this.motor.grounded || this.dodge.kind) return;
    this.walked += this.speed * dt;
    const running = this.speed > Config.player.walkSpeed * 1.25;
    if (this.walked < (running ? stride.run : stride.walk)) return;
    this.walked = 0;
    this.bus.emit('sound', { id: `step_${this.surface}`, volume: this.crouched ? .12 : running ? .6 : .38, rate: .94 + Math.random() * .12 });
    const { noise } = stealth;
    this.bus.emit('noise:made', { x: this.motor.x, z: this.motor.z, radius: this.crouched ? noise.crouch : running ? noise.run : noise.walk });
  }

  private animate(): void {
    const { player } = Config;
    const fighting = combatClip(this.actor);
    if (fighting) {
      this.clip = fighting.name;
      const fresh = fighting.swing !== undefined && fighting.swing !== this.lastSwing;
      if (fighting.swing !== undefined) this.lastSwing = fighting.swing;
      this.model?.play(fighting.name, fighting.loop, fighting.speed, fresh);
      return;
    }
    if (this.dodge.kind) {
      this.clip = `dodge_${this.dodge.kind}`;
      // The hop's clip is shorter than the hop now that it covers 2.7 m.
      this.model?.play(this.clip, false, this.dodge.kind === 'back' ? 0.5 / Config.player.dodge.back.duration : 1, this.dodge.started);
    } else if (this.task && this.speed < .2) {
      this.clip = this.task;
      this.model?.play(this.task);
    } else if (this.carrying) {
      this.clip = this.speed < .2 ? 'carry_idle' : 'carry_walk';
      this.model?.play(this.clip);
    } else if (this.crouched) {
      this.clip = this.speed < .2 ? 'crouch_idle' : 'crouch_walk';
      this.model?.play(this.clip);
    } else if (this.speed < .2) {
      this.clip = this.actor.stamina.exhausted ? 'exhausted' : this.armed ? 'armed_idle' : 'idle';
      this.model?.play(this.clip);
    } else if (this.speed > player.walkSpeed * 1.25) {
      this.clip = this.armed ? 'armed_run' : 'run';
      this.model?.play(this.clip, true, this.speed / player.sprintSpeed);
    } else {
      this.clip = this.armed ? 'armed_walk' : 'walk';
      this.model?.play(this.clip, true, Math.max(.5, this.speed / player.walkSpeed));
    }
  }

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
  }
}
