import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { jobData, settle } from './Jobs';

const MARK = 'job_mark';

/** Puts the job's door in the world, and pays when it's done. Finishing one takes the rest of the phase. */
export class JobSystem implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('location:entered', ({ id }) => this.mark(id)),
      bus.on('campaign:changed', () => this.mark(state.location)),
      bus.on('interact:used', ({ id }) => {
        if (id === MARK) this.finish();
      }),
      bus.on('job:delivered', () => this.finish()),
    );
  }

  private mark(location: string): void {
    const job = this.state.job ? jobData.jobs[this.state.job.id] : undefined;
    this.bus.emit('interactable:removed', { id: MARK });
    if (job?.kind === 'collect' && job.location === location) this.bus.emit('interactable:added', { id: MARK, position: { x: job.x!, y: 0, z: job.z! }, prompt: job.prompt });
  }

  private finish(): void {
    const result = settle(this.state);
    if (!result) return;
    this.bus.emit('banner:show', { title: `$${result.pay}`, line: result.line });
    this.bus.emit('sound', { id: 'paper' });
    this.bus.emit('interactable:removed', { id: MARK });
    this.bus.emit('time:spend', { action: 'job' });
    this.bus.emit('campaign:changed', {});
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
