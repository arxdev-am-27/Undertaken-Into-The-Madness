import type { GameState } from '@undertaken/shared';
import { Config } from '../core/Config';
import { angleDelta } from '../core/Vec3';
import type { Vec3 } from '../core/Vec3';
import type { EventBus, Interactable } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';

/** Tracks which interactable the player is facing and turns the interact input into `interact:used`. */
export class InteractionSystem implements GameSystem {
  private bus!: EventBus;
  private readonly interactables = new Map<string, Interactable>();
  private readonly unsubscribe: (() => void)[] = [];
  private position: Vec3 = { x: 0, y: 0, z: 0 };
  private heading = 0;
  private focusId: string | null = null;
  private focusPrompt: string | null = null;

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('player:moved', ({ position, heading }) => {
        this.position = position;
        this.heading = heading;
      }),
      bus.on('interactable:added', (item) => this.interactables.set(item.id, item)),
      bus.on('interactable:removed', ({ id }) => this.interactables.delete(id)),
      bus.on('input:interact', () => {
        if (this.focusId) bus.emit('interact:used', { id: this.focusId });
      }),
    );
  }

  update(): void {
    const { range, facingCone } = Config.interaction;
    let best: Interactable | null = null;
    let bestDistance: number = range;
    for (const item of this.interactables.values()) {
      const dx = item.position.x - this.position.x;
      const dz = item.position.z - this.position.z;
      const distance = Math.hypot(dx, dz);
      if (distance >= bestDistance) continue;
      if (Math.abs(angleDelta(this.heading, Math.atan2(dx, dz))) > facingCone) continue;
      best = item;
      bestDistance = distance;
    }

    const id = best?.id ?? null;
    const prompt = best?.prompt ?? null;
    if (id === this.focusId && prompt === this.focusPrompt) return;
    this.focusId = id;
    this.focusPrompt = prompt;
    this.bus.emit('interact:focus', { id, prompt });
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe.length = 0;
    this.interactables.clear();
  }
}
