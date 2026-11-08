import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';

const ID = 'death_notices';

/** The parlor hears of a death before the paper does. These notices are the job board. */
export class Noticeboard implements GameSystem {
  private bus!: EventBus;
  private unsubscribe: (() => void) | null = null;

  constructor(private readonly position: Vec3) {}

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    bus.emit('interactable:added', { id: ID, position: this.position, prompt: 'Read the death notices' });
    this.unsubscribe = bus.on('interact:used', ({ id }) => {
      if (id !== ID) return;
      bus.emit('sound', { id: 'paper' });
      bus.emit('paper:open', {});
    });
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
    this.bus.emit('interactable:removed', { id: ID });
  }
}
