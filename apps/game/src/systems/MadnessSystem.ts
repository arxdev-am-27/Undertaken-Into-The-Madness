import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { Madness, madnessData } from './Madness';

const pick = <T>(items: readonly T[]): T => items[Math.floor(Math.random() * items.length)]!;

/** Lives for the whole session. Listens to the fight and drives what the player sees and hears. */
export class MadnessSystem implements GameSystem {
  readonly madness = new Madness();
  private bus!: EventBus;
  private unsubscribe: (() => void)[] = [];
  private reported = -1;
  private reportedState = '';
  private nextVision = 16;
  private state!: GameState;

  init(state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.state = state;
    const { gains, perverseFloorRise } = madnessData;
    this.unsubscribe.push(
      bus.on('combat:hit', ({ target, result }) => {
        if (target === 'player' && result !== 'dodged' && result !== 'parried') this.madness.add(gains.hurt);
      }),
      bus.on('madness:adjust', ({ amount }) => {
        if (amount < 0) this.madness.relieve(-amount);
        else this.madness.add(amount);
      }),
      bus.on('combat:knockout', () => this.madness.add(gains.knockout)),
      bus.on('combat:kill', () => this.madness.add(gains.kill)),
      bus.on('combat:execution', ({ perverse }) => {
        this.madness.add(perverse ? gains.perverseExecution : gains.execution);
        if (perverse) this.madness.raiseFloor(perverseFloorRise);
      }),
    );
  }

  /** After a load. */
  restore(): void {
    Object.assign(this.madness, this.state.madness);
  }

  update(dt: number): void {
    const { madness, bus } = this;
    madness.update(dt);
    const { state, value } = madness;
    this.state.madness = { value, floor: madness.floor };
    if (Math.round(value) !== this.reported || state !== this.reportedState) {
      if (state !== this.reportedState && state === 'frenzy') bus.emit('imp:speaks', { text: pick(madnessData.impLines) });
      this.reported = Math.round(value);
      this.reportedState = state;
      bus.emit('madness:changed', { value, state });
    }
    if (state !== 'unstable' && state !== 'frenzy') return;
    this.nextVision -= dt;
    if (this.nextVision > 0) return;
    this.nextVision = 14 + Math.random() * 20;
    const roll = Math.random();
    if (roll < 0.4) bus.emit('imp:speaks', { text: pick(madnessData.impLines) });
    else if (roll < 0.7) bus.emit('madness:falseAlert', { text: pick(madnessData.falseAlerts) });
    else bus.emit('madness:vision', {});
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
