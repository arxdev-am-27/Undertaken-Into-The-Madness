import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { iconUrl } from './icons';

const FLICKER_FROM = 75;

function meter(name: string, icon: string, ...fills: string[]): { root: HTMLElement; fills: HTMLElement[] } {
  const root = document.createElement('div');
  root.className = `meter ${name}`;
  const medal = document.createElement('div');
  medal.className = 'medal';
  medal.style.backgroundImage = iconUrl(icon);
  const trough = document.createElement('div');
  trough.className = 'trough';
  const made = fills.map((fill) => {
    const element = document.createElement('div');
    element.className = `meter-fill ${fill}`;
    trough.append(element);
    return element;
  });
  root.append(medal, trough);
  return { root, fills: made };
}

/** Health, Madness and Suspicion in brass, as on the owner's sheet, with stamina a pale line under health. */
export class StatsBars {
  private readonly root = document.createElement('div');
  private readonly stamina = document.createElement('div');
  private readonly staminaFill = document.createElement('div');
  private madness = 0;

  constructor(parent: HTMLElement, bus: EventBus, state: GameState, suspicion: (state: GameState) => number) {
    this.root.className = 'stats';
    const health = meter('health', 'heart', 'resolve', 'value');
    const madness = meter('madness', 'brain', 'value');
    const watched = meter('suspicion', 'eye', 'value');
    this.stamina.className = 'stamina-line';
    this.staminaFill.className = 'value';
    this.stamina.append(this.staminaFill);
    this.root.append(health.root, this.stamina, madness.root, watched.root);
    parent.append(this.root);

    bus.on('player:stats', ({ health: value, recoverable, stamina, exhausted }) => {
      health.fills[1]!.style.width = `${value * 100}%`;
      health.fills[0]!.style.width = `${(value + recoverable) * 100}%`;
      // At high Madness the bar may lie. The real number underneath never changes.
      const lie = this.madness >= FLICKER_FROM ? (Math.random() - 0.5) * 0.3 : 0;
      this.staminaFill.style.width = `${Math.min(1, Math.max(0, stamina + lie)) * 100}%`;
      this.stamina.classList.toggle('winded', exhausted);
    });
    bus.on('madness:changed', ({ value }) => {
      this.madness = value;
      madness.fills[0]!.style.width = `${value}%`;
    });
    const reading = () => {
      watched.fills[0]!.style.width = `${Math.min(1, suspicion(state)) * 100}%`;
    };
    bus.on('campaign:changed', reading);
    reading();
  }
}
