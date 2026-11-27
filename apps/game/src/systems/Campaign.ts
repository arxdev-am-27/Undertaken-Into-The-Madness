import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { vehicleData } from '../vehicles/VehicleData';
import { actionData, canSpend, dateLine, spend } from './Days';
import { nightFor } from './NightGenerator';
import type { Night } from './NightGenerator';

/** The calendar and everything that hangs off it. Lives for the whole session. */
const TRICKLE_SECONDS = 240;

export const pluggedIn = (state: GameState): boolean => state.vehicle === 'hearse' && state.hearse.at === 'home' && state.hearse.plugged === true;

export class Campaign implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('time:spend', ({ action }) => this.pass(action)),
      bus.on('night:ended', () => {
        if (this.state.calendar.phase === 'night') this.pass('night');
        this.state.flags = this.state.flags.filter((flag) => flag !== 'alarm_raised');
        bus.emit('save:auto', {});
      }),
    );
  }

  get night(): Night {
    const { nightSeed, calendar, robbed } = this.state;
    return nightFor(nightSeed, calendar.day, robbed);
  }

  private pass(action: string): void {
    const { state, bus } = this;
    if (!canSpend(state, action)) return;
    const { failure, madness } = spend(state, action);
    if (madness) bus.emit('madness:adjust', { amount: madness });
    const slept = actionData[action]!.rests;
    this.charge();
    bus.emit('time:changed', { slept });
    bus.emit('campaign:changed', {});
    if (failure) {
      bus.emit('game:over', { reason: failure });
      return;
    }
    if (slept) bus.emit('banner:show', { title: dateLine(state.calendar), line: 'Anselm wakes to fog at the window.' });
    if (state.calendar.phase === 'night') bus.emit('save:auto', {});
  }

  /** It charges only on the dynamo's leads, in the garage at home. */
  private charge(): void {
    const { hearse } = this.state;
    if (pluggedIn(this.state)) hearse.charge = Math.min(1, hearse.charge + vehicleData.hearse.rechargePerPhase);
  }

  /** On the leads it also fills while Anselm goes about the house: empty to full in four minutes. */
  update(dt: number): void {
    const { hearse } = this.state;
    if (!pluggedIn(this.state) || hearse.charge >= 1) return;
    const before = Math.floor(hearse.charge * 20);
    hearse.charge = Math.min(1, hearse.charge + dt / TRICKLE_SECONDS);
    if (Math.floor(hearse.charge * 20) !== before) this.bus.emit('campaign:changed', {});
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
