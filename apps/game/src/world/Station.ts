import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';

type Prompt = (state: GameState) => string | null;

/** Something in the world to use, whose offer can change with the hour. A null prompt hides it. */
export class Station implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];

  constructor(private readonly id: string, private readonly position: Vec3, private readonly prompt: Prompt, private readonly use: (bus: EventBus, state: GameState) => void, private readonly group?: string) {}

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.announce();
    this.unsubscribe.push(
      bus.on('interact:used', ({ id }) => {
        if (id === this.id) this.use(bus, state);
      }),
      bus.on('campaign:changed', () => this.announce()),
    );
  }

  private announce(): void {
    const prompt = this.prompt(this.state);
    this.bus.emit('interactable:removed', { id: this.id });
    if (prompt) this.bus.emit('interactable:added', { id: this.id, position: this.position, prompt, ...(this.group ? { group: this.group } : {}) });
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
    this.bus.emit('interactable:removed', { id: this.id });
  }
}
