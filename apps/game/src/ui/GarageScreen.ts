import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { canFit, fit, garage } from '../vehicles/Garage';
import { Panel } from './Panel';

/** The bench in the carriage house. New parts are bought with money, and fitted on the spot. */
export class GarageScreen extends Panel {
  constructor(parent: HTMLElement, bus: EventBus, private readonly state: GameState) {
    super(parent, bus, 'garage');
    bus.on('screen:open', ({ id }) => {
      if (id !== 'garage') return;
      this.render();
      this.show();
    });
  }

  private render(): void {
    const { state } = this;
    this.sheet.replaceChildren();
    this.heading('The Carriage House', `$${state.money} in your pocket.`);
    for (const [id, part] of Object.entries(garage)) {
      const fitted = state.garage.includes(id);
      this.row(part.name, part.line, fitted ? 'Fitted' : `$${part.price}`, () => {
        fit(state, id);
        this.bus.emit('sound', { id: 'impact_stone', volume: 0.4 });
        this.bus.emit('campaign:changed', {});
        this.render();
      }, canFit(state, id));
    }
    this.closeButton('Leave');
  }
}
