import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';
import type { GameState } from '@undertaken/shared';
import type { AudioManager } from './AudioManager';

const HEARING_RANGE = 26;
/** One track for each kind of place. Sources and licences are in `credits.json`. */
const MUSIC: Record<string, string> = {
  old_quarter: 'music_wind', merchants_row: 'music_wind', college_hill: 'music_wind', docks: 'music_wind', city_roads: 'music_wind',
  kovar_parlor: 'music_piano', kovar_house: 'music_piano', ashcombe: 'music_piano', ashcombe_mansion: 'music_piano',
  st_ambrose: 'music_horror', moll_warehouse: 'music_cellar',
};
const SILENT_BELOW = 8;

/** Turns game events into sound. It lives for the whole session, because audio carries across locations. */
export class AudioSystem implements GameSystem {
  private unsubscribe: (() => void)[] = [];
  private listener: Vec3 = { x: 0, y: 0, z: 0 };
  private madness = 0;
  private beat = 0;
  private whisperIn = 18;

  constructor(private readonly audio: AudioManager) {}

  init(_state: GameState, bus: EventBus): void {
    this.unsubscribe.push(
      bus.on('player:moved', ({ position }) => {
        this.listener = position;
      }),
      bus.on('sound', ({ id, volume = 1, rate = 1, at }) => {
        let level = volume;
        if (at) level *= Math.max(0, 1 - Math.hypot(at.x - this.listener.x, at.z - this.listener.z) / HEARING_RANGE) ** 1.5;
        if (level > 0.01) this.audio.play(id, level, rate);
      }),
      bus.on('location:entered', ({ id, ambience }) => {
        this.audio.setAmbience(ambience);
        this.audio.setMusic(MUSIC[id] ?? null);
      }),
      bus.on('hearse:status', (status) => {
        if (status) this.audio.setDrone('hearse_hum', 0.25 + status.speed * 0.05, 0.7 + status.speed * 0.07);
        else this.audio.setDrone(null);
      }),
      bus.on('madness:changed', ({ value }) => {
        this.madness = value;
        this.audio.setMuffle(Math.max(0, value - 45) / 55);
      }),
    );
  }

  /** The heartbeat is the signature sound: it quickens and swells with Madness. */
  update(dt: number): void {
    if (this.madness >= SILENT_BELOW) {
      this.beat -= dt;
      if (this.beat <= 0) {
        this.beat = 60 / (56 + this.madness * 1.1);
        this.audio.play('heartbeat', 0.2 + (this.madness / 100) * 0.8);
      }
    }
    if (this.madness >= 25) {
      this.whisperIn -= dt;
      if (this.whisperIn <= 0) {
        this.whisperIn = 10 + Math.random() * 18;
        this.audio.play('whisper', 0.25 + (this.madness / 100) * 0.5);
      }
    }
  }

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
