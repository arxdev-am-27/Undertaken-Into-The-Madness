import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { Compass } from './Compass';
import { StatsBars } from './StatsBars';

const LINE_SECONDS = 3.6;
/** A banner stays long enough to read, and no longer: the owner found the old 4.2 s plus a beat a word too long. */
const BANNER_SECONDS = 2.6;
const BANNER_MAX = 6.5;
const HINT_SECONDS = 20;

interface Notice {
  /** The words, so the same notice queued twice shows once. */
  key: string;
  element: HTMLElement;
  fill: () => void;
  seconds: number;
}

/**
 * Banners and the Imp's lines take turns: one at a time, never over a cutscene or a conversation,
 * and the interaction prompt steps aside while one is up.
 */
class Notices {
  private readonly queue: Notice[] = [];
  private current: Notice | null = null;
  private left = 0;
  private last = performance.now();

  constructor() {
    window.setInterval(() => this.tick(), 100);
  }

  add(notice: Notice): void {
    // The same words twice in a row are said once.
    const tail = this.queue[this.queue.length - 1] ?? this.current;
    if (tail?.key === notice.key) return;
    this.queue.push(notice);
    this.tick();
  }

  private get blocked(): boolean {
    const { classList } = document.body;
    return classList.contains('in-cutscene') || classList.contains('modal');
  }

  private tick(): void {
    const now = performance.now();
    const dt = (now - this.last) / 1000;
    this.last = now;
    if (this.current) {
      if (this.blocked) {
        // Put it back to be shown in full once the scene or conversation is over.
        this.current.element.hidden = true;
        this.queue.unshift(this.current);
        this.current = null;
      } else {
        this.left -= dt;
        if (this.left > 0) return;
        this.current.element.hidden = true;
        this.current = null;
      }
    }
    document.body.classList.toggle('announcing', false);
    if (this.blocked) return;
    const next = this.queue.shift();
    if (!next) return;
    next.fill();
    next.element.hidden = false;
    this.current = next;
    this.left = next.seconds;
    document.body.classList.toggle('announcing', true);
  }
}

export class Hud {
  private readonly prompt = document.createElement('div');
  private readonly unsubscribe: () => void;
  private readonly notices = new Notices();

  constructor(parent: HTMLElement, bus: EventBus, touchDevice: boolean, state: GameState, suspicion: (state: GameState) => number) {
    this.prompt.className = 'prompt';
    this.prompt.hidden = true;
    parent.append(this.prompt);

    if (!touchDevice) {
      const hint = document.createElement('div');
      hint.className = 'hint';
      hint.textContent = 'Click to capture the mouse · M opens the ledger, and all the keys are under Settings';
      parent.append(hint);
      window.setTimeout(() => hint.remove(), HINT_SECONDS * 1000);
    }

    new StatsBars(parent, bus, state, suspicion);
    new Compass(parent, bus);
    const driving = document.createElement('div');
    driving.className = 'drive-status';
    driving.hidden = true;
    parent.append(driving);
    bus.on('hearse:status', (status) => {
      driving.hidden = status === null;
      if (!status) return;
      const cargo = status.cargo ? (status.hidden ? 'Cargo under the floor' : 'Cargo in plain sight: stop to hide it') : 'Bay empty';
      const lines = [status.guide, `Charge ${Math.round(status.charge * 100)}%`, cargo].map((text) => {
        const line = document.createElement('span');
        line.textContent = text;
        return line;
      });
      driving.replaceChildren(...lines);
      driving.classList.toggle('low', status.charge < 0.2);
    });
    bus.on('screen:fade', () => {
      const fade = document.createElement('div');
      fade.className = 'fade';
      fade.addEventListener('animationend', () => fade.remove());
      parent.append(fade);
    });
    const finish = document.createElement('div');
    finish.className = 'finish-hint';
    finish.textContent = 'Strike to finish';
    finish.hidden = true;
    parent.append(finish);
    bus.on('combat:finishable', ({ ready }) => {
      finish.hidden = !ready;
    });
    this.stealth(parent, bus);
    // Experience earned, a small figure that fades: never over a banner, a conversation or a cutscene.
    const tick = document.createElement('div');
    tick.className = 'practice-tick';
    tick.hidden = true;
    parent.append(tick);
    let tickTimer = 0;
    bus.on('practice:tick', ({ text }) => {
      tick.textContent = text;
      tick.hidden = false;
      tick.classList.remove('rise');
      void tick.offsetWidth;
      tick.classList.add('rise');
      clearTimeout(tickTimer);
      tickTimer = window.setTimeout(() => {
        tick.hidden = true;
      }, 1600);
    });
    this.line(parent, bus, 'imp-line', 'imp:speaks');
    this.line(parent, bus, 'false-alert', 'madness:falseAlert');

    let text = '';
    let key = '[E] ';
    let many = false;
    const show = () => {
      this.prompt.textContent = text ? `${key}${text}` : '';
      this.prompt.classList.toggle('many', many);
    };
    bus.on('input:device', ({ source }) => {
      key = source === 'gamepad' ? '[A] ' : source === 'touch' ? '' : '[E] ';
      show();
    });
    this.unsubscribe = bus.on('interact:focus', ({ prompt, options = [], group }) => {
      this.prompt.hidden = prompt === null;
      many = options.length > 1;
      // Several offers in one place: name the place, and the box lists them when used.
      text = many ? `${group ?? 'Choose'}: ${options.map((option) => option.prompt).join(' \u00b7 ')}` : prompt ?? '';
      show();
    });
  }

  private stealth(parent: HTMLElement, bus: EventBus): void {
    const objective = document.createElement('div');
    objective.className = 'objective';
    objective.hidden = true;
    const eye = document.createElement('div');
    eye.className = 'eye';
    const work = document.createElement('div');
    work.className = 'work-bar';
    work.hidden = true;
    const fill = document.createElement('div');
    work.append(fill);
    const banner = document.createElement('div');
    banner.className = 'banner';
    banner.hidden = true;
    const title = document.createElement('h2');
    const line = document.createElement('p');
    banner.append(title, line);
    parent.append(objective, eye, work, banner);

    bus.on('objective:set', ({ text }) => {
      objective.hidden = text === null;
      objective.textContent = text;
    });
    bus.on('stealth:awareness', ({ level }) => eye.style.setProperty('--seen', `${level}`));
    bus.on('work:progress', ({ share }) => {
      work.hidden = share === null;
      if (share !== null) fill.style.width = `${share * 100}%`;
    });
    bus.on('banner:show', ({ title: heading, line: text }) => {
      this.notices.add({
        key: `${heading}|${text}`,
        element: banner,
        seconds: Math.min(BANNER_MAX, BANNER_SECONDS + text.split(/\s+/).length / 5),
        fill: () => {
          title.textContent = heading;
          line.textContent = text;
        },
      });
    });
  }

  private line(parent: HTMLElement, bus: EventBus, className: string, event: 'imp:speaks' | 'madness:falseAlert'): void {
    const element = document.createElement('div');
    element.className = className;
    element.hidden = true;
    parent.append(element);
    bus.on(event, ({ text }) => {
      this.notices.add({
        key: text,
        element,
        seconds: LINE_SECONDS,
        fill: () => {
          element.textContent = text;
        },
      });
    });
  }

  dispose(): void {
    this.unsubscribe();
  }
}
