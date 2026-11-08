import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';

const RANGE = 5;
const FROM_MADNESS = 25;
const BEAT_SECONDS = 1.3;

/** Under the parlor boards by the cellar door, something beats. Only a mind already slipping hears it. */
export class TellTaleBoards implements GameSystem {
  private unsubscribe: (() => void)[] = [];
  private bus!: EventBus;
  private madness = 0;
  private player: Vec3 | null = null;
  private beat = 0;

  constructor(private readonly position: Vec3) {}

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('madness:changed', ({ value }) => {
        this.madness = value;
      }),
      bus.on('player:moved', ({ position }) => {
        this.player = position;
      }),
    );
  }

  update(dt: number): void {
    if (!this.player || this.madness < FROM_MADNESS) return;
    const near = 1 - Math.hypot(this.player.x - this.position.x, this.player.z - this.position.z) / RANGE;
    this.beat -= dt;
    if (near <= 0 || this.beat > 0) return;
    this.beat = BEAT_SECONDS;
    this.bus.emit('sound', { id: 'heartbeat', volume: near * 0.7, rate: 0.72 });
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
