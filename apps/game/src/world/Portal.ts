import type { GameState } from '@undertaken/shared';
import type { Vec3 } from '../core/Vec3';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';

/** A door between locations. Travel happens through the Game, which owns the location change. */
export class Portal implements GameSystem {
  private bus!: EventBus;
  private unsubscribe: (() => void) | null = null;

  constructor(private readonly id: string, private readonly position: Vec3, private readonly prompt: string, private readonly destination: string, private readonly refuse?: () => { title: string; line: string } | null, private readonly entry?: string) {}

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    bus.emit('interactable:added', { id: this.id, position: this.position, prompt: this.prompt });
    this.unsubscribe = bus.on('interact:used', ({ id }) => {
      if (id !== this.id) return;
      const refusal = this.refuse?.();
      if (refusal) {
        bus.emit('banner:show', refusal);
        return;
      }
      bus.emit('location:travel', { to: this.destination, entry: this.entry });
    });
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
    this.bus.emit('interactable:removed', { id: this.id });
  }
}
