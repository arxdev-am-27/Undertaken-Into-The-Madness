import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { noticeFor } from '../stealth/StealthData';
import type { DialogueOverlay } from '../ui/DialogueOverlay';
import { currentStep, nextStep } from './Missions';
import barksJson from '@undertaken/shared/data/barks.json';

const barks = barksJson as Record<string, string[]>;
const TALKERS: Record<string, string> = { wren: 'Dr. Wren', hale: 'Inspector Hale', moll: 'Moll Garrity', prosper: 'Mr. Prosper' };

/** Runs the story missions as a list of steps, each ended by a signal from the world. */
export class StorySystem implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];

  constructor(private readonly dialogue: DialogueOverlay) {}

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      // A station acts first, and may need to see that the story is waiting for it.
      bus.on('interact:used', ({ id }) => queueMicrotask(() => this.signal(`use:${id}`))),
      bus.on('location:entered', ({ id }) => {
        this.signal(`enter:${id}`);
        this.showObjective();
      }),
      bus.on('night:ended', () => this.signal('night:ended')),
      bus.on('tuition:paid', () => this.signal('tuition:paid')),
      bus.on('story:signal', ({ id }) => this.signal(id)),
      bus.on('talk', ({ who }) => this.talk(who)),
    );
  }

  private talk(who: string): void {
    const step = currentStep(this.state);
    if (step?.until === `use:talk_${who}`) return;
    const lines = barks[who] ?? [];
    if (lines.length) this.bus.emit('banner:show', { title: TALKERS[who] ?? 'Tobias', line: lines[Math.floor(Math.random() * lines.length)]! });
  }

  /** Beginning a new game, after the opening. */
  begin(): void {
    this.state.missions.a_poor_welcome = 'active';
    this.showObjective();
  }

  showObjective(): void {
    const step = currentStep(this.state);
    if (step?.objective) this.bus.emit('objective:set', { text: step.objective.replace('{target}', noticeFor(this.state.target)?.name ?? 'the body') });
    else if (!step && this.state.story === null && this.state.flags.includes('story_finished')) this.bus.emit('objective:set', { text: null });
  }

  private signal(id: string): void {
    const { state, bus } = this;
    const step = currentStep(state);
    if (!step || step.until !== id) return;
    if (step.needsBody && state.specimens.length === 0 && !state.hearse.cargo) {
      bus.emit('game:over', { reason: 'mission_failed', detail: 'specimen_lost' });
      return;
    }
    state.flags.push(...step.flags.filter((flag) => !state.flags.includes(flag)));
    if (step.madness) bus.emit('madness:adjust', { amount: step.madness });
    const title = nextStep(state);
    bus.emit('campaign:changed', {});
    const finish = () => {
      // Choices made in the conversation can change what the world offers.
      bus.emit('campaign:changed', {});
      if (title) bus.emit('banner:show', { title, line: 'A new chapter' });
      this.showObjective();
      if (state.story === null && !state.flags.includes('story_finished')) {
        state.flags.push('story_finished');
        bus.emit('story:finished', {});
      }
      bus.emit('save:auto', {});
    };
    if (step.dialogue) this.dialogue.play(step.dialogue, finish);
    else finish();
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
