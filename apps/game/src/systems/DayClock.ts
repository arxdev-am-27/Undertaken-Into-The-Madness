import type { GameState, Phase } from '@undertaken/shared';
import { Config } from '../core/Config';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';

/** Where each phase of the day begins and ends, on a 24-hour clock that runs past midnight into the small hours. */
export const PHASE_HOURS: Record<Phase, readonly [number, number]> = {
  morning: [6, 12],
  afternoon: [12, 18],
  evening: [18, 22],
  night: [22, 29],
};

/** Minutes of the last hour a phase can reach: only an action ends a phase, so the clock waits there for one. */
const HOLD_BEFORE_END = 0.25;
const TICK_HOURS = 1 / 12;

export function phaseStart(phase: Phase): number {
  return PHASE_HOURS[phase][0];
}

/** The clock after `seconds` of play. It stops short of the phase's end, and never moves the calendar. */
export function advance(hour: number, phase: Phase, seconds: number, secondsPerPhase: number): number {
  const [start, end] = PHASE_HOURS[phase];
  const last = end - HOLD_BEFORE_END;
  return Math.min(last, Math.max(start, hour) + (seconds / secondsPerPhase) * (end - start));
}

export function hourText(hour: number): string {
  const whole = ((Math.floor(hour) % 24) + 24) % 24;
  const minutes = Math.floor((hour - Math.floor(hour)) * 60 / 5) * 5;
  const shown = whole % 12 === 0 ? 12 : whole % 12;
  return `${shown}:${String(minutes).padStart(2, '0')} ${whole < 12 ? 'am' : 'pm'}`;
}

/**
 * The hour on the clock face. It runs in real time and moves the sky, but calendar time still advances only
 * through explicit actions: the phase holds until the player does something that ends it.
 */
export class DayClock implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void) | null = null;
  private told = -1;

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe = bus.on('time:changed', () => this.turn());
    this.turn();
  }

  /** A new phase: the hands jump to its start. */
  private turn(): void {
    this.state.hour = phaseStart(this.state.calendar.phase);
    this.tell(true);
  }

  private tell(force: boolean): void {
    const tick = Math.floor((this.state.hour ?? 0) / TICK_HOURS);
    if (!force && tick === this.told) return;
    this.told = tick;
    this.bus.emit('clock:hour', { hour: this.state.hour ?? 0, text: hourText(this.state.hour ?? 0) });
  }

  update(dt: number): void {
    const { state } = this;
    state.hour = advance(state.hour ?? phaseStart(state.calendar.phase), state.calendar.phase, dt, Config.clock.secondsPerPhase);
    this.tell(false);
  }

  /** After a load: a save written mid-phase keeps its hour. */
  restore(): void {
    const [start, end] = PHASE_HOURS[this.state.calendar.phase];
    const hour = this.state.hour ?? start;
    this.state.hour = hour >= start && hour < end ? hour : start;
    this.tell(true);
  }

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
  }
}
