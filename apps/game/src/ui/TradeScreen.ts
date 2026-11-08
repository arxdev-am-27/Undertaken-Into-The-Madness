import type { GameState, Specimen } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { buy, canBuy, buyers, consume, priceFor, sell, shop } from '../systems/Economy';
import type { Campaign } from '../systems/Campaign';
import { Panel } from './Panel';

const describe = ({ freshness, condition, cause }: Specimen) => `${cause}. ${freshness > 0.75 ? 'Fresh' : freshness > 0.5 ? 'Turning' : 'Spoiling'}, ${condition > 0.7 ? 'sound' : condition > 0.45 ? 'marked' : 'badly damaged'}.`;

const LINES: Record<string, string> = {
  moll: 'Teeth, hair, bones. She buys what Wren won\'t.',
  masque: 'He takes only the unmarked, and he pays in gold.',
};

/** Selling. Dr. Wren pays cash and asks nothing, Moll takes what's left, and Mr. Prosper is particular. */
export class TradeScreen extends Panel {
  private sold = false;
  private buyer = 'wren';

  constructor(parent: HTMLElement, bus: EventBus, private readonly state: GameState, private readonly campaign: Campaign) {
    super(parent, bus, 'trade');
    bus.on('screen:open', ({ id, detail }) => {
      if (id !== 'trade') return;
      this.buyer = detail ?? 'wren';
      this.render();
      this.show();
    });
  }

  private render(): void {
    const { buyer, state } = this;
    this.sheet.replaceChildren();
    const request = buyer === 'wren' ? this.campaign.night.request : null;
    this.heading(buyers[buyer]!.name, request?.line ?? LINES[buyer]);
    if (state.specimens.length === 0) this.note('You have nothing to offer today.');
    for (const specimen of state.specimens) {
      const price = priceFor(specimen, buyer, request);
      this.row(specimen.name, describe(specimen), price ? `Sell for $${price}` : 'Not wanted', () => {
        sell(state, specimen.id, buyer, request);
        if (state.specimens.length === 0) state.hearse.cargo = false;
        if (buyer === 'masque') {
          state.relations.masque += 1;
          this.bus.emit('madness:adjust', { amount: 4 });
        }
        this.bus.emit('sound', { id: 'paper' });
        this.bus.emit('campaign:changed', {});
        this.render();
        this.sold = true;
      }, price > 0);
    }
    this.button('Leave', () => {
      this.close();
      if (this.sold) this.bus.emit('story:signal', { id: buyer === 'wren' ? 'sold' : `sold:${buyer}` });
      this.sold = false;
    }).classList.add('panel-close');
  }
}

const SHELVES: Record<string, string> = { tailor: 'E. Vance, Dry Goods and Tailoring', gunsmith: 'Hobb & Son, Gunsmiths', medical: 'Pruitt\'s Surgical Supply', auction: 'Marsh\'s Auction Rooms' };

/** A shop counter on Merchants Row. Going costs the phase, once something is bought. */
export class ShopScreen extends Panel {
  private bought = false;
  private shelf = 'medical';

  constructor(parent: HTMLElement, bus: EventBus, private readonly state: GameState) {
    super(parent, bus, 'shop');
    bus.on('screen:open', ({ id, detail }) => {
      if (id !== 'shop') return;
      this.bought = false;
      this.shelf = detail ?? 'medical';
      this.render();
      this.show();
    });
  }

  private render(): void {
    this.sheet.replaceChildren();
    this.heading(SHELVES[this.shelf]!, `$${this.state.money} in your pocket. Buying takes up the rest of this part of the day.`);
    for (const [id, item] of Object.entries(shop)) {
      if (item.shelf !== this.shelf) continue;
      const owned = this.state.inventory.filter((held) => held === id).length;
      const sold = item.once && owned > 0;
      this.row(item.name, item.line, sold ? 'Owned' : `$${item.price}`, () => {
        if (buy(this.state, id)) this.bought = true;
        this.bus.emit('sound', { id: 'paper' });
        this.bus.emit('campaign:changed', {});
        this.render();
      }, canBuy(this.state, id));
    }
    this.button('Leave', () => {
      this.close();
      if (this.bought) this.bus.emit('time:spend', { action: 'shop' });
    }).classList.add('panel-close');
  }
}

/** Drinks a tonic from the ledger. */
export function useTonic(state: GameState, bus: EventBus): boolean {
  if (!consume(state, 'tonic')) return false;
  bus.emit('madness:adjust', { amount: shop.tonic!.madness });
  bus.emit('campaign:changed', {});
  return true;
}
