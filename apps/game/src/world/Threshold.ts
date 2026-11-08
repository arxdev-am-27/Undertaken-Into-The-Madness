import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';

type Refusal = { title: string; line: string } | null;

/** A doorway between rooms: no prompt, he just walks through. It waits until he's stepped clear, so arriving on one doesn't send him back. */
export class Threshold implements GameSystem {
  private unsubscribe: (() => void) | null = null;
  private armed = false;
  private crossed = false;

  constructor(private readonly position: Vec3, private readonly radius: number, private readonly cross: (bus: EventBus) => void, private readonly refuse?: () => Refusal) {}

  init(_state: GameState, bus: EventBus): void {
    this.unsubscribe = bus.on('player:moved', ({ position }) => {
      const distance = Math.hypot(position.x - this.position.x, position.z - this.position.z);
      const height = Math.abs(position.y - this.position.y);
      if (distance > this.radius + 0.5) {
        this.armed = true;
        return;
      }
      if (distance > this.radius || height > 1.5 || !this.armed || this.crossed) return;
      this.armed = false;
      const refusal = this.refuse?.();
      if (refusal) {
        bus.emit('banner:show', refusal);
        return;
      }
      this.crossed = true;
      this.cross(bus);
    });
  }

  /** Teleporting within a model needs it ready again for the way back. */
  rearm(): void {
    this.crossed = false;
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
  }
}
