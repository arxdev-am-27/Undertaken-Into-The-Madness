import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { Compass } from './Compass';
import { StatsBars } from './StatsBars';

const LINE_SECONDS = 3.6;
const HINT_SECONDS = 20;

export class Hud {
  private readonly prompt = document.createElement('div');
  private readonly unsubscribe: () => void;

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
      const cargo = status.cargo ? (status.hidden ? 'cargo under the floor' : 'cargo in plain sight, stop to hide it') : 'empty';
      driving.textContent = `${status.guide} · ${Math.round(status.charge * 100)}% charge · ${cargo}`;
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
    this.line(parent, bus, 'imp-line', 'imp:speaks');
    this.line(parent, bus, 'false-alert', 'madness:falseAlert');

    let text = '';
    let key = '[E] ';
    const show = () => {
      this.prompt.textContent = text ? `${key}${text}` : '';
    };
    bus.on('input:device', ({ source }) => {
      key = source === 'gamepad' ? '[A] ' : source === 'touch' ? '' : '[E] ';
      show();
    });
    this.unsubscribe = bus.on('interact:focus', ({ prompt }) => {
      this.prompt.hidden = prompt === null;
      text = prompt ?? '';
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
    let timer = 0;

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
      title.textContent = heading;
      line.textContent = text;
      banner.hidden = false;
      clearTimeout(timer);
      timer = window.setTimeout(() => {
        banner.hidden = true;
      }, 4200);
    });
  }

  private line(parent: HTMLElement, bus: EventBus, className: string, event: 'imp:speaks' | 'madness:falseAlert'): void {
    const element = document.createElement('div');
    element.className = className;
    element.hidden = true;
    parent.append(element);
    let timer = 0;
    bus.on(event, ({ text }) => {
      element.textContent = text;
      element.hidden = false;
      clearTimeout(timer);
      timer = window.setTimeout(() => {
        element.hidden = true;
      }, LINE_SECONDS * 1000);
    });
  }

  dispose(): void {
    this.unsubscribe();
  }
}
