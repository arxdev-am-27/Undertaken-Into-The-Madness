import type { GameState } from '@undertaken/shared';
import type { EventBus } from './EventBus';

export interface GameSystem {
  init(state: GameState, bus: EventBus): void;
  update(dt: number): void;
  dispose(): void;
}
