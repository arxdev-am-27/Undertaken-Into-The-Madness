import type { EventBus } from '../core/EventBus';
import { keyFor } from '../core/Settings';
import type { KeyAction } from '../core/Settings';
import type { InputManager } from '../input/InputManager';
import { iconUrl } from './icons';
import { Panel } from './Panel';

/** What each control does, in the order Tobias explains them. `pad` is the controller button, by its usual name. */
export interface ControlRow {
  icon: string;
  name: string;
  what: string;
  key?: KeyAction | string;
  pad: string;
  /** Shown only when this is on screen: on foot with a weapon, or at the reins. */
  when?: 'combat' | 'driving';
}

export const CONTROLS: { title: string; rows: ControlRow[] }[] = [
  {
    title: 'Getting about',
    rows: [
      { icon: 'walk', name: 'Move', what: 'The stick on the left of the screen, or the keys. Drag the right side of the screen to look round.', key: 'WASD', pad: 'Left stick, right stick to look' },
      { icon: 'sprint', name: 'Dodge', what: 'A roll out of harm\'s way. Tap it while moving to roll that way; standing still, he steps back.', key: 'dodge', pad: 'B' },
      { icon: 'hand', name: 'Use', what: 'Appears when there is something to do: a door, a desk, a person. Press it to act.', key: 'interact', pad: 'A' },
      { icon: 'journal', name: 'Ledger', what: 'Money, the day, the bills, what is owed and what comes next. Also the place to save.', key: 'ledger', pad: 'Back / View' },
      { icon: 'eye', name: 'Hood', what: 'Up for the night\'s work, down for daylight. A hooded man is remembered.', key: 'hood', pad: 'D-pad left' },
    ],
  },
  {
    title: 'At night, with a weapon',
    rows: [
      { icon: 'swords', name: 'Strike', what: 'A quick blow. Costs a little stamina.', key: 'attack', pad: 'X', when: 'combat' },
      { icon: 'axe', name: 'Heavy', what: 'A slow, hard blow. Costs more, and leaves you open.', key: 'heavy', pad: 'Y', when: 'combat' },
      { icon: 'fist', name: 'Guard', what: 'Hold it to block with the shovel. Time it as a blow lands to parry.', key: 'guard', pad: 'LB', when: 'combat' },
      { icon: 'lock', name: 'Lock', what: 'Keeps your eyes on one man.', key: 'lockOn', pad: 'RB', when: 'combat' },
      { icon: 'slots', name: 'Swap', what: 'Changes weapon, once you own another.', key: 'swapWeapon', pad: 'D-pad down', when: 'combat' },
      { icon: 'crouch', name: 'Crouch', what: 'Quieter and lower, for creeping past a watchman.', key: 'crouch', pad: 'LT', when: 'combat' },
      { icon: 'lantern', name: 'Lantern', what: 'Open to see, shut to be unseen.', key: 'lantern', pad: 'D-pad up', when: 'combat' },
    ],
  },
  {
    title: 'At the reins',
    rows: [
      { icon: 'cancel', name: 'Brake', what: 'Hold to stop the hearse. Steer and drive with the stick or the movement keys.', key: 'dodge', pad: 'LT (RT to go)', when: 'driving' },
      { icon: 'bag', name: 'False floor', what: 'Hides what is in the back before a constable looks.', key: 'hood', pad: 'D-pad left', when: 'driving' },
    ],
  },
  {
    title: 'The gauges',
    rows: [
      { icon: 'heart', name: 'Health', what: 'The red bar. It comes back with rest and a doctor. At nothing, the night is over.', pad: '' },
      { icon: 'brain', name: 'Madness', what: 'Fills with violence and sleepless nights. High, and the Imp is louder.', pad: '' },
      { icon: 'eye', name: 'Suspicion', what: 'How closely the law is looking. Lay low and it fades.', pad: '' },
      { icon: 'compass', name: 'Compass and clock', what: 'The red mark is where you are bound. The clock moves the sky, never the calendar: only what you do ends a day.', pad: '' },
    ],
  },
];

/** The keyboard's name for a key code, as printed on the key. */
export function keyLabel(code: string): string {
  if (code.startsWith('Key')) return code.slice(3);
  if (code.startsWith('Digit')) return code.slice(5);
  const names: Record<string, string> = { Space: 'Space', ShiftLeft: 'Shift', ShiftRight: 'Shift', Tab: 'Tab', Escape: 'Esc', Enter: 'Enter', ControlLeft: 'Ctrl', AltLeft: 'Alt' };
  return names[code] ?? code;
}

/** The card Tobias hands over on the first morning, and the same card from Settings any time after. */
export class ControlsScreen extends Panel {
  constructor(parent: HTMLElement, bus: EventBus, private readonly input: InputManager) {
    super(parent, bus, 'controls');
    bus.on('screen:open', ({ id }) => {
      if (id !== 'controls') return;
      this.render();
      this.show();
    });
  }

  private render(): void {
    this.sheet.replaceChildren();
    const source = this.input.frame.source;
    this.heading('How things work', source === 'touch' ? 'The buttons on the screen, and what they mean.' : source === 'gamepad' ? 'The controller, and what each button does.' : 'The keys, and what each one does. Every key can be changed in Settings.');
    for (const { title, rows } of CONTROLS) {
      const header = document.createElement('h3');
      header.textContent = title;
      this.sheet.append(header);
      const list = document.createElement('div');
      list.className = 'controls-list';
      for (const row of rows) {
        const item = document.createElement('div');
        item.className = 'controls-row';
        const icon = document.createElement('span');
        icon.className = 'controls-icon';
        icon.style.backgroundImage = iconUrl(row.icon);
        const text = document.createElement('div');
        const name = document.createElement('strong');
        name.textContent = row.name;
        const what = document.createElement('span');
        what.textContent = row.what;
        text.append(name, what);
        const bind = document.createElement('kbd');
        bind.textContent = source === 'gamepad' ? row.pad : source === 'touch' ? '' : row.key ? (row.key in KEYS ? keyLabel(keyFor(row.key as KeyAction)) : row.key) : '';
        bind.hidden = bind.textContent === '';
        item.append(icon, text, bind);
        list.append(item);
      }
      this.sheet.append(list);
    }
    this.button('Understood', () => this.close()).classList.add('panel-close');
  }
}

const KEYS: Record<string, true> = { forward: true, back: true, left: true, right: true, sprint: true, interact: true, dodge: true, attack: true, heavy: true, guard: true, lockOn: true, swapWeapon: true, crouch: true, lantern: true, hood: true, ledger: true };
