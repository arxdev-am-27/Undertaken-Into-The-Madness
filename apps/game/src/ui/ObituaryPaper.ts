import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { Campaign } from '../systems/Campaign';

/** Tonight's deaths on paper. Choosing one picks the night's grave. */
export class ObituaryPaper {
  private readonly root = document.createElement('div');

  constructor(parent: HTMLElement, private readonly bus: EventBus, private readonly state: GameState, private readonly campaign: Campaign) {
    this.root.className = 'paper';
    this.root.hidden = true;
    parent.append(this.root);
    bus.on('paper:open', () => this.open());
  }

  private close(): void {
    this.root.hidden = true;
    this.bus.emit('ui:modal', { open: false });
  }

  private open(): void {
    this.root.replaceChildren();
    const { notices, fog, request } = this.campaign.night;
    const header = document.createElement('p');
    header.className = 'paper-header';
    header.textContent = `${fog.line} ${request.line}`;
    const cards = document.createElement('div');
    cards.className = 'paper-cards';
    for (const notice of notices) {
      const card = document.createElement('button');
      card.type = 'button';
      card.className = 'notice';
      const name = document.createElement('strong');
      name.textContent = notice.name;
      const text = document.createElement('span');
      text.textContent = notice.text;
      const where = document.createElement('em');
      where.textContent = `St. Ambrose, ${notice.where}`;
      card.append(name, text, where);
      card.addEventListener('pointerup', (event) => {
        event.preventDefault();
        this.state.target = notice.id;
        this.close();
        this.bus.emit('objective:set', { text: `St. Ambrose after dark: ${notice.name}, ${notice.where}` });
        this.bus.emit('story:signal', { id: 'target:chosen' });
      });
      cards.append(card);
    }
    const leave = document.createElement('button');
    leave.type = 'button';
    leave.className = 'paper-close';
    leave.textContent = 'Put them down';
    leave.addEventListener('pointerup', (event) => {
      event.preventDefault();
      this.close();
    });
    this.root.append(header, cards, leave);
    this.root.hidden = false;
    if (document.pointerLockElement) document.exitPointerLock();
    this.bus.emit('ui:modal', { open: true });
  }
}
