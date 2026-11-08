import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { seen, soil } from './Society';

const MISSES = ['dodged', 'parried', 'blocked'];

/** Watches what happens to his clothes, and who sees them by daylight. */
export class SocietySystem implements GameSystem {
  private unsubscribe: (() => void)[] = [];

  init(state: GameState, bus: EventBus): void {
    this.unsubscribe.push(
      bus.on('clothes:soiled', ({ level }) => soil(state, level)),
      bus.on('combat:hit', ({ result }) => {
        if (!MISSES.includes(result)) soil(state, 2);
      }),
      bus.on('location:entered', ({ id }) => {
        const scandal = seen(state, id);
        if (!scandal) return;
        bus.emit('banner:show', scandal);
        bus.emit('campaign:changed', {});
      }),
    );
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
