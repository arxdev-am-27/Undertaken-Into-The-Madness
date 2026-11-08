import curiosJson from '@undertaken/shared/data/curios.json';
import { z } from 'zod';
import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';

const curioSchema = z.object({ id: z.string(), x: z.number(), z: z.number(), prompt: z.string(), title: z.string(), line: z.string() });
const curios = z.record(z.string(), z.array(curioSchema)).parse(curiosJson);

/** Small nods to Poe, scattered about the world for anyone who stops to read them. */
export class Curios implements GameSystem {
  private bus!: EventBus;
  private unsubscribe: (() => void) | null = null;

  constructor(private readonly location: string) {}

  private get here() {
    return curios[this.location] ?? [];
  }

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    for (const { id, x, z: depth, prompt } of this.here) bus.emit('interactable:added', { id, position: { x, y: 0, z: depth }, prompt });
    this.unsubscribe = bus.on('interact:used', ({ id }) => {
      const curio = this.here.find((item) => item.id === id);
      if (curio) bus.emit('banner:show', { title: curio.title, line: curio.line });
    });
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
    for (const { id } of this.here) this.bus.emit('interactable:removed', { id });
  }
}
