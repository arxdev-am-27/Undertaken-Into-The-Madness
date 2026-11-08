import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { jobData, offersFor } from '../systems/Jobs';
import { Panel } from './Panel';

const NAMES: Record<string, string> = { tobias: 'Tobias', wren: 'Dr. Wren', moll: 'Moll Garrity' };

/** Who's hiring: what's going, what it pays, and whether Anselm has one in hand. */
export class JobsScreen extends Panel {
  constructor(parent: HTMLElement, bus: EventBus, private readonly state: GameState) {
    super(parent, bus, 'jobs');
    bus.on('screen:open', ({ id, detail }) => {
      if (id !== 'jobs') return;
      this.render(detail ?? 'tobias');
      this.show();
    });
  }

  private render(giver: string): void {
    const { state, bus } = this;
    this.sheet.replaceChildren();
    if (state.job) {
      const held = jobData.jobs[state.job.id]!;
      this.heading(NAMES[giver]!, `You have one in hand: ${held.title}. ${held.brief}`);
      this.button('Give it up', () => {
        state.job = null;
        bus.emit('campaign:changed', {});
        this.render(giver);
      });
    } else {
      const offers = offersFor(state, giver);
      this.heading(NAMES[giver]!, offers.length ? 'There is this, if you want it.' : 'Nothing today. Come back in a day or two.');
      for (const id of offers) {
        const job = jobData.jobs[id]!;
        const row = this.button(`${job.title}, $${job.pay}`, () => {
          state.job = { id, loaded: false };
          bus.emit('banner:show', { title: job.title, line: job.kind === 'pickup' ? 'Take the hearse. The compass will show you the way.' : job.brief });
          bus.emit('campaign:changed', {});
          this.close();
        });
        row.title = job.brief;
        const line = document.createElement('p');
        line.textContent = job.brief;
        this.sheet.append(line);
      }
    }
    this.button('Not now', () => this.close()).classList.add('panel-close');
  }
}
