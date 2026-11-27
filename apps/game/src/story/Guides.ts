import type { GameState } from '@undertaken/shared';
import guidesJson from '@undertaken/shared/data/guides.json';
import type { EventBus, ScreenId } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { DialogueOverlay } from '../ui/DialogueOverlay';

interface Guide {
  id: string;
  /** `enter:<location>`, `focus:<interactable>`, or `drive` for the first time at the reins. */
  on: string;
  needs?: 'specimens';
  /** A screen to open once the lesson is said. */
  opens?: ScreenId;
}

const guides = guidesJson as Guide[];
const SETTLE_SECONDS = 0.8;

/** Teaches a thing once, at the moment it first matters, in someone's own words. */
export class Guides implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];
  private waiting: Guide | null = null;
  private wait = 0;
  /** Browser tests drive the game by script, and a lesson would stop them dead. */
  private readonly enabled = !new URLSearchParams(location.search).has('test') || new URLSearchParams(location.search).has('guides');

  constructor(private readonly dialogue: DialogueOverlay, private readonly loading: () => boolean) {}

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('location:entered', ({ id }) => this.signal(`enter:${id}`)),
      bus.on('interact:focus', ({ id, options }) => {
        // Any offer in the box counts: the hearse's lesson is about getting in, even if plugging in is listed first.
        for (const offer of options ?? (id ? [{ id }] : [])) this.signal(`focus:${offer.id}`);
      }),
      bus.on('hearse:status', (status) => {
        if (status) this.signal('drive');
      }),
    );
  }

  private signal(signal: string): void {
    if (!this.enabled || this.waiting) return;
    const guide = guides.find(({ id, on, needs }) => on === signal && !this.state.flags.includes(id) && (needs !== 'specimens' || this.state.specimens.length > 0));
    if (!guide) return;
    this.waiting = guide;
    this.wait = SETTLE_SECONDS;
  }

  update(dt: number): void {
    if (!this.waiting) return;
    this.wait -= dt;
    // A story scene goes first: this waits its turn behind it.
    if (this.wait > 0 || this.dialogue.active || this.loading()) return;
    const { id, opens } = this.waiting;
    this.waiting = null;
    this.state.flags.push(id);
    this.bus.emit('dialogue:play', { id, ...(opens ? { opens } : {}) });
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
