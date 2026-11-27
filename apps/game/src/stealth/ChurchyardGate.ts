import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';

const ID = 'gate_street';

/** The way out. Carrying a body through it is what ends the night's job. */
export class ChurchyardGate implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void) | null = null;
  private hadBody = false;

  constructor(private readonly position: Vec3) {}

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.announce();
    this.unsubscribe = bus.on('interact:used', ({ id }) => {
      if (id !== ID) return;
      const { carrying } = this.state;
      if (carrying) {
        this.state.specimens.push(carrying);
        this.state.robbed.push(carrying.id);
        this.state.carrying = null;
        this.state.target = null;
        bus.emit('banner:show', { title: 'Away clean', line: `${carrying.name} is out of St. Ambrose. Someone will pay for this.` });
      }
      bus.emit('sound', { id: 'gate_creak' });
      if (this.state.hearse.at === 'st_ambrose') {
        if (carrying) this.state.hearse.cargo = true;
        bus.emit('location:travel', { to: 'old_quarter', entry: 'ambrose_drive' });
        return;
      }
      bus.emit('night:ended', {});
      bus.emit('location:travel', { to: 'old_quarter' });
    });
  }

  private announce(): void {
    this.hadBody = this.state.carrying !== null;
    this.bus.emit('interactable:added', { id: ID, position: this.position, prompt: this.state.hearse.at === 'st_ambrose' ? (this.hadBody ? 'Load the sack into the hearse' : 'Back to the hearse') : this.hadBody ? 'Carry the sack out' : 'Back to the street' });
  }

  update(): void {
    if ((this.state.carrying !== null) !== this.hadBody) this.announce();
  }

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
    this.bus.emit('interactable:removed', { id: ID });
  }
}
