import { XP, factors } from '../systems/Practice';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { CreateCapsule } from '@babylonjs/core/Meshes/Builders/capsuleBuilder';
import { CreateTorus } from '@babylonjs/core/Meshes/Builders/torusBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState, Specimen } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';
import type { InputManager } from '../input/InputManager';
import type { PlayerController } from '../player/PlayerController';
import { wants } from '../story/Missions';
import { madnessData } from '../systems/Madness';
import { GraveDig } from './GraveDig';
import { noticeFor, stealth } from './StealthData';
import type { Notice } from './StealthData';

const DIG_ID = 'grave_work';
const SACK_ID = 'grave_sack';
const STAND_OFF = 1.25;

export interface GravePlot {
  index: number;
  position: Vec3;
  mound: TransformNode;
  open: TransformNode;
}

/** Tonight's job: one grave, dug by hand, with every stroke loud enough to be heard. */
export class GraveRobbery implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  /** Seconds dug since the last experience was counted. */
  private dug = 0;
  private unsubscribe: (() => void)[] = [];
  private notice: Notice | null = null;
  private plot: GravePlot | null = null;
  private readonly dig = new GraveDig();
  private working = false;
  private player!: () => PlayerController | null;
  private readonly sack: Mesh;
  private readonly wreath: Mesh;
  private sackDropped = false;
  private dropped: Specimen | null = null;
  private stroke = false;

  constructor(scene: Scene, private readonly plots: GravePlot[], private readonly input: InputManager) {
    const material = new StandardMaterial('mat_sack', scene);
    material.diffuseColor = Color3.FromHexString('#4a3f2e').scale(0.45);
    material.specularColor = Color3.Black();
    this.sack = CreateCapsule('prop_sack', { radius: 0.3, height: 1.5 }, scene);
    this.sack.material = material;
    this.sack.isPickable = false;
    this.sack.setEnabled(false);
    const flowers = new StandardMaterial('mat_wreath', scene);
    flowers.diffuseColor = Color3.FromHexString('#4a4a3a').scale(0.45);
    flowers.specularColor = Color3.Black();
    this.wreath = CreateTorus('prop_wreath', { diameter: 0.36, thickness: 0.06, tessellation: 10 }, scene);
    this.wreath.material = flowers;
    this.wreath.isPickable = false;
    this.wreath.setEnabled(false);
  }

  follow(player: () => PlayerController | null): void {
    this.player = player;
  }

  get progress(): number {
    return this.dig.progress;
  }

  get stage(): string {
    return this.dig.stage;
  }

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.notice = noticeFor(state.target);
    this.plot = this.plots.find((plot) => plot.index === this.notice?.grave) ?? null;
    for (const plot of this.plots) {
      const opened = state.openGraves.includes(plot.index);
      plot.mound.setEnabled(!opened);
      plot.open.setEnabled(opened);
    }
    if (state.openGraves.includes(this.plot?.index ?? -1)) this.plot = null;
    this.unsubscribe.push(
      bus.on('interact:used', ({ id }) => {
        if (id === DIG_ID) this.useGrave();
        if (id === SACK_ID) this.pickUpSack();
      }),
      bus.on('carry:drop', () => this.dropSack()),
      bus.on('campaign:changed', () => {
        if (!this.working) this.offerWork();
      }),
    );
    this.offerWork();
    if (this.plot) {
      // A fresh wreath, so the right mound can be told from the others.
      this.wreath.position.set(this.plot.position.x, 0.38, this.plot.position.z);
      this.wreath.setEnabled(true);
    }
    if (state.target && !state.carrying) bus.emit('objective:set', { text: this.plot ? `${this.notice!.name}: ${this.notice!.where}` : null });
    else if (state.carrying) bus.emit('objective:set', { text: `Get ${state.carrying.name} out through the gate` });
    else bus.emit('objective:set', { text: 'Read the death notices at the parlor first' });
  }

  private offerWork(): void {
    if (!this.plot) return;
    const prompt = this.promptFor();
    this.bus.emit('interactable:removed', { id: DIG_ID });
    if (prompt) this.bus.emit('interactable:added', { id: DIG_ID, position: this.plot.position, prompt });
  }

  private promptFor(): string | null {
    switch (this.dig.stage) {
      case 'mound':
      case 'digging':
        return this.dig.progress > 0 ? 'Keep digging' : `Dig for ${this.notice!.name}`;
      case 'open':
        if (this.state.carrying) return null;
        if (wants(this.state, 'grave:opened')) return 'Lift the lid';
        if (this.spared) return this.state.flags.includes('premature_rescued') ? 'Carry him out of the grave' : 'Close the lid';
        return 'Take the body';
      case 'empty':
        return 'Fill in the grave';
      case 'filling':
        return 'Keep filling';
      default:
        return null;
    }
  }

  private useGrave(): void {
    const player = this.player?.();
    if (!player || !this.plot) return;
    const { stage } = this.dig;
    if (stage === 'open') {
      this.take();
      return;
    }
    if (stage === 'mound' || stage === 'digging') this.dig.startDigging();
    else if (stage === 'empty') this.dig.startFilling();
    else if (stage !== 'filling') return;
    this.working = true;
    player.crouched = false;
    player.task = 'dig';
    player.faceTowards(this.plot.position.x, this.plot.position.z);
    this.bus.emit('interactable:removed', { id: DIG_ID });
  }

  /** Mission 06's grave, once Anselm has decided to leave its occupant no use to him. */
  private get spared(): boolean {
    const { flags, story } = this.state;
    return story?.mission === 'the_premature_burial' && (flags.includes('premature_rescued') || flags.includes('premature_reburied'));
  }

  private take(): void {
    const { notice, state, bus } = this;
    if (!notice || state.carrying) return;
    if (wants(state, 'grave:opened')) {
      bus.emit('story:signal', { id: 'grave:opened' });
      return;
    }
    if (this.spared) {
      this.dig.takeBody();
      state.openGraves.push(notice.grave);
      bus.emit('sound', { id: 'door_shut', volume: 0.5 });
      bus.emit('objective:set', { text: 'Fill in the grave, then go home' });
      this.offerWork();
      return;
    }
    const { type, freshness, condition, traits } = notice.specimen;
    const specimen: Specimen = { id: notice.id, name: notice.name, type, freshness, condition, age: notice.age, cause: notice.cause, traits };
    if (state.story?.mission === 'the_premature_burial') {
      if (state.flags.includes('premature_silenced')) Object.assign(specimen, { freshness: 1, condition: 0.9, traits: [...traits.filter((trait) => trait !== 'unmarked'), 'unmarked'] });
      if (state.flags.includes('premature_sold')) Object.assign(specimen, { freshness: 1, condition: 0.9, traits: [...traits, 'living'] });
    }
    state.carrying = specimen;
    this.dig.takeBody();
    state.openGraves.push(notice.grave);
    bus.emit('sound', { id: 'body_fall', volume: 0.5 });
    bus.emit('madness:adjust', { amount: traits.includes('child') ? madnessData.gains.child : madnessData.gains.grave });
    bus.emit('story:signal', { id: 'body:taken' });
    bus.emit('objective:set', { text: `Get ${notice.name} out through the gate` });
    const player = this.player?.();
    if (player) player.carrying = true;
    this.offerWork();
  }

  private dropSack(): void {
    const player = this.player?.();
    if (!player || !player.carrying) return;
    player.carrying = false;
    this.sackDropped = true;
    // Whatever is on the ground is not going out through the gate.
    this.dropped = this.state.carrying;
    this.state.carrying = null;
    const { x, y, z } = player.motor;
    this.sack.position.set(x, y + 0.3, z);
    this.sack.rotation.z = Math.PI / 2;
    this.sack.setEnabled(true);
    this.bus.emit('sound', { id: 'body_fall', volume: 0.6 });
    this.bus.emit('noise:made', { x, z, radius: stealth.noise.sackDrop });
    this.bus.emit('interactable:added', { id: SACK_ID, position: { x, y, z }, prompt: 'Pick up the sack' });
  }

  private pickUpSack(): void {
    const player = this.player?.();
    if (!player || !this.sackDropped) return;
    player.carrying = true;
    this.state.carrying = this.dropped;
    this.dropped = null;
    this.sackDropped = false;
    this.sack.setEnabled(false);
    this.bus.emit('interactable:removed', { id: SACK_ID });
  }

  private stopWork(): void {
    this.working = false;
    const player = this.player?.();
    if (player) player.task = null;
    this.offerWork();
    this.bus.emit('work:progress', { share: null });
  }

  update(dt: number): void {
    const player = this.player?.();
    if (!player) return;
    this.syncSack(player);
    if (!this.working || !this.plot) return;
    const { moveX, moveY, dodge, attack, heavy } = this.input.frame;
    const interrupted = moveX !== 0 || moveY !== 0 || dodge || attack || heavy || player.actor.state !== 'idle';
    const far = Math.hypot(player.motor.x - this.plot.position.x, player.motor.z - this.plot.position.z) > STAND_OFF + 1.6;
    if (interrupted || far) {
      this.stopWork();
      return;
    }

    const filling = this.dig.stage === 'filling';
    // A practised digger moves the same earth in less time.
    this.stroke = this.dig.work(dt * factors(this.state).dig);
    this.dug += dt;
    if (this.dug >= 1) {
      this.bus.emit('practice:gain', { skill: 'digging', amount: Math.floor(this.dug) * XP.digSecond });
      this.dug -= Math.floor(this.dug);
    }
    this.bus.emit('work:progress', { share: this.dig.progress });
    if (this.stroke) {
      const { x, z } = player.motor;
      this.bus.emit('sound', { id: 'dig_stab', volume: 0.7 });
      this.bus.emit('sound', { id: 'dig_throw', volume: 0.55 });
      this.bus.emit('noise:made', { x, z, radius: filling ? stealth.noise.fill : stealth.noise.dig });
      this.bus.emit('clothes:soiled', { level: 1 });
    }
    this.plot.mound.setEnabled(!this.dig.broken);
    this.wreath.setEnabled(!this.dig.broken);
    this.plot.open.setEnabled(this.dig.broken);

    if (this.dig.stage === 'open' || this.dig.stage === 'filled') {
      if (this.dig.stage === 'filled') {
        this.state.openGraves = this.state.openGraves.filter((index) => index !== this.plot!.index);
        this.bus.emit('banner:show', { title: 'Filled in', line: 'Nothing here to raise a question by morning.' });
      }
      this.stopWork();
    }
  }

  private syncSack(player: PlayerController): void {
    if (!this.state.carrying) return;
    player.carrying = !this.sackDropped;
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
    this.bus.emit('interactable:removed', { id: DIG_ID });
    this.bus.emit('interactable:removed', { id: SACK_ID });
    this.bus.emit('work:progress', { share: null });
    this.bus.emit('objective:set', { text: null });
  }
}
