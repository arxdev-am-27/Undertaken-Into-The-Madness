import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { PRACTICE_GAINS, PRACTICE_NAMES, XP, gain } from './Practice';
import type { Practised } from './Practice';

const LANDED = new Set(['hit', 'staggered', 'knockedDown', 'killed', 'guardBroken']);

/** Counts what Anselm does and tells him when he's got better at it. */
export class PracticeSystem implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('combat:hit', ({ attacker, result }) => {
        if (attacker === 'player' && LANDED.has(result)) this.add('melee', XP.strike);
      }),
      bus.on('combat:kill', () => this.add('melee', XP.kill, true)),
      bus.on('combat:execution', () => this.add('melee', XP.execution - XP.kill)),
      bus.on('practice:gain', ({ skill, amount }) => this.add(skill, amount)),
    );
  }

  private add(skill: Practised, amount: number, said = false): void {
    const level = gain(this.state, skill, amount);
    if (said || level) this.bus.emit('practice:tick', { text: `+${Math.round(amount)} ${PRACTICE_NAMES[skill]}` });
    if (!level) return;
    this.bus.emit('banner:show', { title: `${PRACTICE_NAMES[skill]} ${level}`, line: PRACTICE_GAINS[skill] });
    this.bus.emit('sound', { id: 'sting_low', volume: 0.35, rate: 1.4 });
    this.bus.emit('practice:changed', {});
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
