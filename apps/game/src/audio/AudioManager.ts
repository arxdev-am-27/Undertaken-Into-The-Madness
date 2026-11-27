const AUDIO = `${import.meta.env.BASE_URL}assets/audio`;
const MUSIC = `${import.meta.env.BASE_URL}assets/music`;
const AMBIENCE_FADE = 1.2;
/** Effects and ambience sit under the music: the owner found them too loud at 0.55 and 0.4 (v0.4.0). */
const EFFECTS_TRIM = 0.32;
const AMBIENCE_TRIM = 0.18;
const MUSIC_TRIM = 0.55;

/** Plays decoded clips through Web Audio. Everything stays silent, without error, until the browser allows sound. */
export class AudioManager {
  private readonly context: AudioContext | null;
  private readonly master: GainNode | null = null;
  private readonly filter: BiquadFilterNode | null = null;
  private readonly clips = new Map<string, AudioBuffer>();
  private readonly extension: string;
  private ambience: { name: string; source: AudioBufferSourceNode; gain: GainNode } | null = null;
  private effects: GainNode | null = null;
  private background: GainNode | null = null;
  private drone: { name: string; source: AudioBufferSourceNode; gain: GainNode } | null = null;
  private readonly music = new Audio();
  private musicName: string | null = null;
  private musicLevel = 1;
  private hushed = false;

  constructor() {
    this.extension = new Audio().canPlayType('audio/ogg; codecs=vorbis') ? 'ogg' : 'm4a';
    const Context = window.AudioContext as typeof AudioContext | undefined;
    this.context = Context ? new Context() : null;
    if (this.context) {
      this.master = this.context.createGain();
      this.filter = this.context.createBiquadFilter();
      this.filter.type = 'lowpass';
      this.filter.frequency.value = 20000;
      this.master.connect(this.filter).connect(this.context.destination);
      this.effects = this.context.createGain();
      this.background = this.context.createGain();
      this.effects.connect(this.master);
      this.background.connect(this.master);
    }
    for (const event of ['pointerdown', 'keydown'] as const) window.addEventListener(event, () => void this.context?.resume(), { capture: true });
  }

  async load(names: readonly string[]): Promise<void> {
    if (!this.context) return;
    await Promise.all(names.filter((name) => !this.clips.has(name)).map(async (name) => {
      const response = await fetch(`${AUDIO}/${name}.${this.extension}`);
      if (!response.ok) throw new Error(`Sound "${name}" failed to load: ${response.status}`);
      this.clips.set(name, await this.context!.decodeAudioData(await response.arrayBuffer()));
    }));
  }

  /** `id` may name a family: `step_stone` picks one of `step_stone_1`, `_2`, and so on. */
  private clip(id: string): AudioBuffer | undefined {
    const exact = this.clips.get(id);
    if (exact) return exact;
    const family = [...this.clips.keys()].filter((name) => name.startsWith(`${id}_`));
    return this.clips.get(family[Math.floor(Math.random() * family.length)] ?? '');
  }

  play(id: string, volume = 1, rate = 1): void {
    const clip = this.clip(id);
    if (!clip || !this.context || !this.master || this.context.state !== 'running') return;
    const source = this.context.createBufferSource();
    const gain = this.context.createGain();
    source.buffer = clip;
    source.playbackRate.value = rate;
    gain.gain.value = volume;
    source.connect(gain).connect(this.effects ?? this.master);
    source.start();
  }

  /** The player's two volume sliders. */
  setVolumes(effects: number, background: number): void {
    if (this.effects) this.effects.gain.value = effects * EFFECTS_TRIM;
    if (this.background) this.background.gain.value = background * AMBIENCE_TRIM;
    this.musicLevel = background * MUSIC_TRIM;
    this.music.volume = this.hushed ? 0 : this.musicLevel;
  }

  /** One held sound that rises and falls with what's happening, such as the hearse's motor. */
  setDrone(name: string | null, volume = 1, rate = 1): void {
    if (!this.context || !this.effects) return;
    if (this.drone && this.drone.name !== name) {
      this.drone.source.stop();
      this.drone = null;
    }
    if (!name) return;
    if (!this.drone) {
      const clip = this.clips.get(name);
      if (!clip) return;
      const source = this.context.createBufferSource();
      const gain = this.context.createGain();
      source.buffer = clip;
      source.loop = true;
      source.connect(gain).connect(this.effects);
      source.start();
      this.drone = { name, source, gain };
    }
    this.drone.gain.gain.setTargetAtTime(volume, this.context.currentTime, 0.15);
    this.drone.source.playbackRate.setTargetAtTime(rate, this.context.currentTime, 0.15);
  }

  setAmbience(name: string | null): void {
    if (!this.context || !this.master || this.ambience?.name === name) return;
    const { currentTime } = this.context;
    if (this.ambience) {
      const { source, gain } = this.ambience;
      gain.gain.setTargetAtTime(0, currentTime, AMBIENCE_FADE / 3);
      source.stop(currentTime + AMBIENCE_FADE * 2);
      this.ambience = null;
    }
    const clip = name ? this.clips.get(name) : undefined;
    if (!name || !clip) return;
    const source = this.context.createBufferSource();
    const gain = this.context.createGain();
    source.buffer = clip;
    source.loop = true;
    gain.gain.value = 0;
    gain.gain.setTargetAtTime(1, currentTime, AMBIENCE_FADE / 3);
    source.connect(gain).connect(this.background ?? this.master);
    source.start();
    this.ambience = { name, source, gain };
  }

  /** Nothing plays over a loading screen. */
  hush(on: boolean): void {
    if (!this.master || !this.context) return;
    this.master.gain.setTargetAtTime(on ? 0 : 1, this.context.currentTime, on ? 0.02 : 0.25);
    this.hushed = on;
    this.music.volume = on ? 0 : this.musicLevel;
  }

  /** Streamed, not decoded: a five-minute track would otherwise sit in memory. */
  setMusic(name: string | null): void {
    if (name === this.musicName) return;
    this.musicName = name;
    this.music.pause();
    if (!name) return;
    this.music.src = `${MUSIC}/${name}.${this.extension}`;
    this.music.loop = true;
    // Refused until the player has touched something. The next location asks again.
    void this.music.play().catch(() => {
      this.musicName = null;
    });
  }

  /** High Madness dulls the world, as if heard from underwater. */
  setMuffle(amount: number): void {
    if (this.filter && this.context) this.filter.frequency.setTargetAtTime(20000 - 15000 * amount, this.context.currentTime, 0.4);
  }

  get running(): boolean {
    return this.context?.state === 'running';
  }

  /** Names of clips ready to play, for tests. */
  get loaded(): number {
    return this.clips.size;
  }
}
