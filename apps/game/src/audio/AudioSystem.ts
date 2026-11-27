import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { Vec3 } from '../core/Vec3';
import type { GameState } from '@undertaken/shared';
import type { AudioManager } from './AudioManager';

const HEARING_RANGE = 26;
/** One track for each kind of place. Sources and licences are in `credits.json`. */
const MUSIC: Record<string, string> = {
  old_quarter: 'music_gnossienne_3', merchants_row: 'music_gnossienne_3', college_hill: 'music_gnossienne_3', docks: 'music_gnossienne_3', blackwater_hill: 'music_gnossienne_2', ashworth_grounds: 'music_horror',
  kovar_parlor: 'music_gnossienne_1', kovar_house: 'music_gnossienne_1', ashcombe: 'music_gnossienne_1', ashcombe_mansion: 'music_gnossienne_2',
  st_ambrose: 'music_horror', moll_warehouse: 'music_cellar',
};
/** Danse Macabre belongs to the Imp and to Madness: it takes over when he speaks, and while the mind is going. */
const MADNESS_TRACK = 'music_madness';
const MADNESS_FROM = 60;
const IMP_HOLD = 45;
const SILENT_BELOW = 8;

/** Turns game events into sound. It lives for the whole session, because audio carries across locations. */
export class AudioSystem implements GameSystem {
  private unsubscribe: (() => void)[] = [];
  private listener: Vec3 = { x: 0, y: 0, z: 0 };
  private madness = 0;
  private beat = 0;
  private whisperIn = 18;
  private place: string | null = null;
  private impFor = 0;
  private impTalking = false;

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
        this.place = MUSIC[id] ?? null;
        this.chooseMusic();
      }),
      bus.on('imp:speaks', () => {
        this.impFor = IMP_HOLD;
        this.chooseMusic();
      }),
      bus.on('music:imp', ({ on }) => {
        this.impTalking = on;
        if (on) this.impFor = IMP_HOLD;
        this.chooseMusic();
      }),
      bus.on('hearse:status', (status) => {
        if (status) this.audio.setDrone('hearse_hum', 0.25 + status.speed * 0.05, 0.7 + status.speed * 0.07);
        else this.audio.setDrone(null);
      }),
      bus.on('madness:changed', ({ value }) => {
        this.madness = value;
        this.audio.setMuffle(Math.max(0, value - 45) / 55);
        this.chooseMusic();
      }),
    );
  }

  private chooseMusic(): void {
    const imp = this.impTalking || this.impFor > 0 || this.madness >= MADNESS_FROM;
    this.audio.setMusic(imp ? MADNESS_TRACK : this.place);
  }

  /** The heartbeat is the signature sound: it quickens and swells with Madness. */
  update(dt: number): void {
    if (this.impFor > 0) {
      this.impFor -= dt;
      if (this.impFor <= 0) this.chooseMusic();
    }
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
