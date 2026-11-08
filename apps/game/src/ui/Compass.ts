import type { EventBus } from '../core/EventBus';
import { iconUrl } from './icons';

/** North in every location is where St. Ambrose lies: the game's -z, a heading of pi. */
const NORTH = Math.PI;

/** A turning compass card under a fixed mark, a red pip for where the night's business lies, and the hour. */
export class Compass {
  constructor(parent: HTMLElement, bus: EventBus) {
    const root = document.createElement('div');
    root.className = 'compass';
    const card = document.createElement('div');
    card.className = 'compass-card';
    card.style.backgroundImage = iconUrl('compass');
    const mark = document.createElement('div');
    mark.className = 'compass-mark';
    const goal = document.createElement('div');
    goal.className = 'compass-goal';
    goal.hidden = true;
    const hour = document.createElement('div');
    hour.className = 'compass-hour';
    root.append(card, goal, mark, hour);
    parent.append(root);

    let facing = 0;
    const turn = () => {
      card.style.transform = `rotate(${NORTH - facing}rad)`;
    };
    bus.on('camera:moved', ({ yaw }) => {
      facing = yaw;
      turn();
    });
    bus.on('hearse:status', (status) => {
      goal.hidden = status === null;
      if (status) goal.style.transform = `rotate(${status.bearing}rad)`;
    });
    bus.on('player:moved', ({ heading }) => {
      if (!document.body.classList.contains('driving')) return;
      facing = heading;
      turn();
    });
    bus.on('clock:hour', ({ text }) => {
      hour.textContent = text;
    });
  }
}
