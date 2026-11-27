import type { District, GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { arrestDue, concealBody, dawn, districtOf, leaveEvidence, levelName, openMurder, raise, shedHood } from './Law';

/** Suspicion and Evidence. They only ever change here, in answer to what happened. */
export class LawSystem implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];
  private seen = 0;
  private lastDay = 1;

  constructor(private readonly random: () => number = Math.random) {}

  private get district(): District {
    return districtOf(this.state.location);
  }

  private record(reason: string): void {
    raise(this.state, this.district, reason, this.state.hooded);
    this.bus.emit('campaign:changed', {});
  }

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('witness:spotted', () => this.record('witness')),
      bus.on('combat:alarm', () => this.record('alarm')),
      bus.on('combat:gunshot', () => this.record('gunshot')),
      bus.on('combat:kill', ({ id }) => {
        this.record(id === 'constable' ? 'harmed_constable' : 'kill');
        leaveEvidence(state, 'body', this.district, state.hooded, id);
      }),
      bus.on('body:hidden', ({ kind }) => {
        concealBody(state, kind);
        this.record('body_hidden');
      }),
      bus.on('law:raise', ({ reason }) => this.record(reason)),
      bus.on('stealth:awareness', ({ level }) => {
        this.seen = level;
      }),
      bus.on('hood:changed', ({ on }) => {
        // Pulling it off in front of the watchman gives the game away.
        if (on || this.seen >= 0.4) return;
        if (shedHood(state, this.district) > 0) bus.emit('banner:show', { title: 'Hood down', line: 'They were looking for a hooded man. Just a student, walking home.' });
        bus.emit('campaign:changed', {});
      }),
      bus.on('night:ended', () => {
        for (const _grave of state.openGraves) leaveEvidence(state, 'open_grave', 'st_ambrose', state.hooded);
        state.openGraves = [];
        if (state.hearse.at !== 'home' && state.calendar.phase !== 'morning') this.record('hearse_after_dark');
      }),
      bus.on('time:changed', () => this.morning()),
    );
  }

  private morning(): void {
    const { state, bus } = this;
    if (state.calendar.day === this.lastDay) return;
    this.lastDay = state.calendar.day;
    // A watchman or a constable left lying where he fell: by first light it's murder, and the trail leads to the shop.
    if (openMurder(state)) {
      bus.emit('game:over', { reason: 'arrested', detail: 'murder' });
      return;
    }
    const found = dawn(state, this.random);
    if (found > 0) bus.emit('imp:speaks', { text: 'They found it. Read the papers, go on.' });
    bus.emit('campaign:changed', {});
    if (arrestDue(state)) bus.emit('game:over', { reason: 'arrested' });
  }

  /** The clock line's reading of the district he's in. */
  get reading(): string {
    return levelName(this.state.suspicion[this.district]);
  }

  /** After a load. */
  restore(): void {
    this.lastDay = this.state.calendar.day;
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
