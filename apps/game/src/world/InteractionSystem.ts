import type { GameState } from '@undertaken/shared';
import { Config } from '../core/Config';
import { angleDelta } from '../core/Vec3';
import type { Vec3 } from '../core/Vec3';
import type { EventBus, Interactable, Offer } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';

/** Offers this close together, or under one name, are one place: one box lists them all. */
const SAME_PLACE = 1.0;
/** Offered from the hearse's box; everything else is for Anselm on foot. */
const FROM_THE_BOX = new Set(['hearse_stop', 'hearse_down', 'hearse_check']);

/** The offers in the same place as `best`, in the order they were made. */
export function offersAt(best: Interactable, all: Iterable<Interactable>): Interactable[] {
  return [...all].filter((item) => item === best || (best.group !== undefined && item.group === best.group) || Math.hypot(item.position.x - best.position.x, item.position.z - best.position.z) < SAME_PLACE);
}

/** Tracks which interactable the player is facing and turns the interact input into `interact:used`, or a choice when there are several. */
export class InteractionSystem implements GameSystem {
  private bus!: EventBus;
  private readonly interactables = new Map<string, Interactable>();
  private readonly unsubscribe: (() => void)[] = [];
  private position: Vec3 = { x: 0, y: 0, z: 0 };
  private heading = 0;
  private focusId: string | null = null;
  private focusPrompt: string | null = null;
  private options: Offer[] = [];
  private group: string | null = null;
  /** At the reins only the hearse's own offers count: no doors from the box. */
  private driving = false;

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('player:moved', ({ position, heading }) => {
        this.position = position;
        this.heading = heading;
      }),
      bus.on('interactable:added', (item) => this.interactables.set(item.id, item)),
      bus.on('hearse:status', (status) => {
        this.driving = status !== null;
      }),
      bus.on('interactable:removed', ({ id }) => this.interactables.delete(id)),
      bus.on('input:interact', () => {
        if (this.options.length > 1) bus.emit('interact:offer', { title: this.group ?? '', options: this.options });
        else if (this.focusId) bus.emit('interact:used', { id: this.focusId });
      }),
    );
  }

  update(): void {
    const { range, facingCone } = Config.interaction;
    let best: Interactable | null = null;
    let bestDistance: number = range;
    for (const item of this.interactables.values()) {
      if (this.driving !== FROM_THE_BOX.has(item.id)) continue;
      const dx = item.position.x - this.position.x;
      const dz = item.position.z - this.position.z;
      const distance = Math.hypot(dx, dz);
      if (distance >= bestDistance) continue;
      if (Math.abs(angleDelta(this.heading, Math.atan2(dx, dz))) > facingCone) continue;
      best = item;
      bestDistance = distance;
    }

    const here = best ? offersAt(best, [...this.interactables.values()].filter((item) => this.driving === FROM_THE_BOX.has(item.id))) : [];
    const options = here.map(({ id: offer, prompt: words }) => ({ id: offer, prompt: words }));
    const id = here[0]?.id ?? null;
    const prompt = options.map((option) => option.prompt).join(' \u00b7 ') || null;
    if (id === this.focusId && prompt === this.focusPrompt) return;
    this.focusId = id;
    this.focusPrompt = prompt;
    this.options = options;
    this.group = here.find((item) => item.group)?.group ?? null;
    this.bus.emit('interact:focus', { id, prompt, options, group: this.group });
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe.length = 0;
    this.interactables.clear();
  }
}
