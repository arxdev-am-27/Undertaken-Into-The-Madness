import type { EventBus } from '../core/EventBus';

/** Anselm has entered the Society's service: the end of Act I, and of everything written so far. Nights can go on. */
export class EndCard {
  constructor(parent: HTMLElement, bus: EventBus) {
    const root = document.createElement('div');
    root.className = 'end-card';
    const title = document.createElement('h2');
    title.textContent = 'END OF ACT I';
    const line = document.createElement('p');
    line.textContent = 'The Resurrectionist. Act II, The Imp of the Perverse, is still to come. Anselm\'s nights go on: there are graves at St. Ambrose, a Lent bill to pay, and a gentleman who calls of an evening.';
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Keep going';
    button.addEventListener('click', () => {
      root.remove();
      bus.emit('ui:modal', { open: false });
    });
    root.append(title, line, button);
    parent.append(root);
    if (document.pointerLockElement) document.exitPointerLock();
    bus.emit('ui:modal', { open: true });
  }
}
