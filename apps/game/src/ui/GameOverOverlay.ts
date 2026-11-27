import type { EventBus, GameEvents } from '../core/EventBus';

const ENDINGS: Record<GameEvents['game:over']['reason'], { title: string; line: string }> = {
  mission_failed: { title: 'Anselm Kovary is dead', line: 'They found him among the stones at first light.' },
  expelled_tuition: { title: 'Expelled', line: 'The bill went unpaid. Ashcombe struck the name of Kovary from its rolls, and the trust stayed shut.' },
  expelled_grades: { title: 'Expelled', line: 'The board read his marks aloud, once. A Kovary, and he failed anatomy.' },
  arrested: { title: 'Taken', line: 'Inspector Hale wrote it down in a clear hand. The Kovary name made the morning papers after all.' },
};

const DETAILS: Record<string, { title: string; line: string }> = {
  specimen_lost: { title: 'The sack was lost', line: 'Dr. Wren does not take excuses, and the bill doesn\'t either.' },
  caught: { title: 'Taken', line: 'A constable\'s hand on his collar, and nothing left to explain it with.' },
  murder: { title: 'Taken', line: 'They found the watchman where he fell. By first light there were constables at the door of Kovar & Sons, and Inspector Hale on the stair asking for the nephew.' },
  deadline: { title: 'Too late', line: 'The day came and went, and Anselm had nothing to show for it.' },
};

/** Every failure ends here, and every failure reloads a save. None of them deletes one. */
export class GameOverOverlay {
  constructor(parent: HTMLElement, bus: EventBus) {
    const root = document.createElement('div');
    root.className = 'game-over';
    root.hidden = true;
    const title = document.createElement('h2');
    const line = document.createElement('p');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Load the last save';
    button.addEventListener('click', (event) => {
      event.preventDefault();
      root.hidden = true;
      bus.emit('game:retry', {});
    });
    root.append(title, line, button);
    parent.append(root);
    bus.on('game:over', ({ reason, detail }) => {
      const ending = (detail && DETAILS[detail]) || ENDINGS[reason];
      title.textContent = ending.title;
      line.textContent = ending.line;
      root.hidden = false;
      if (document.pointerLockElement) document.exitPointerLock();
    });
  }
}
