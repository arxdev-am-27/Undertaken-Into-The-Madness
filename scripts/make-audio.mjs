import { copyFileSync, readdirSync } from 'node:fs';
// Synthesises the game's sound effects and ambience, so the audio is repeatable and owes nothing to a sound library.
// Needs ffmpeg. Writes .ogg and .m4a to apps/game/public/assets/audio.
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const out = join(root, 'apps/game/public/assets/audio');
const RATE = 22050;
const TAU = Math.PI * 2;
let state = 1898;
const random = () => {
  state = (state * 1664525 + 1013904223) >>> 0;
  return state / 4294967296;
};
const buffer = (seconds) => new Float32Array(Math.ceil(seconds * RATE));
const decay = (t, rate) => Math.exp(-t * rate);
const clamp01 = (x) => Math.min(1, Math.max(0, x));

/** One-pole low-pass, in place. `cutoff` can be a function of time. */
function lowpass(data, cutoff) {
  let value = 0;
  for (let i = 0; i < data.length; i++) {
    const hz = typeof cutoff === 'function' ? cutoff(i / RATE) : cutoff;
    const a = 1 - Math.exp((-TAU * hz) / RATE);
    value += (data[i] - value) * a;
    data[i] = value;
  }
  return data;
}

function highpass(data, cutoff) {
  const low = lowpass(Float32Array.from(data), cutoff);
  for (let i = 0; i < data.length; i++) data[i] -= low[i];
  return data;
}

function noise(seconds, shape = () => 1) {
  const data = buffer(seconds);
  for (let i = 0; i < data.length; i++) data[i] = (random() * 2 - 1) * shape(i / RATE);
  return data;
}

function tone(seconds, partials) {
  const data = buffer(seconds);
  for (const { hz, gain = 1, rate = 3, at = 0 } of partials) {
    for (let i = Math.floor(at * RATE); i < data.length; i++) {
      const t = i / RATE - at;
      data[i] += Math.sin(TAU * hz * t) * gain * decay(t, rate);
    }
  }
  return data;
}

function mix(...layers) {
  const data = buffer(Math.max(...layers.map(([layer, , at = 0]) => layer.length / RATE + at)));
  for (const [layer, gain = 1, at = 0] of layers) {
    const start = Math.floor(at * RATE);
    for (let i = 0; i < layer.length && i + start < data.length; i++) data[i + start] += layer[i] * gain;
  }
  return data;
}

function normalise(data, peak = 0.9) {
  let top = 1e-6;
  for (const v of data) top = Math.max(top, Math.abs(v));
  return data.map((v) => (v / top) * peak);
}

/** Crossfades the tail into the head, so a loop has no click. */
function seamless(data, fade = 1) {
  const n = Math.floor(fade * RATE);
  const result = data.slice(0, data.length - n);
  for (let i = 0; i < n; i++) {
    const k = i / n;
    result[i] = result[i] * k + data[data.length - n + i] * (1 - k);
  }
  return result;
}

const step = (cut, thump, length = 0.13) =>
  mix([lowpass(noise(length, (t) => decay(t, 60)), cut), 1], [tone(length, [{ hz: thump, rate: 40 }]), 0.5]);
const whoosh = (seconds, from, to) => {
  const data = noise(seconds, (t) => Math.sin(Math.PI * clamp01(t / seconds)) ** 2);
  lowpass(data, (t) => from + (to - from) * Math.sin(Math.PI * clamp01(t / seconds)));
  return highpass(data, 180);
};
const thud = (hz, seconds, crack) => mix([tone(seconds, [{ hz, rate: 14 }, { hz: hz * 1.6, gain: 0.5, rate: 22 }]), 1], [lowpass(noise(0.09, (t) => decay(t, 50)), crack), 0.7]);
const ring = (base, seconds, rate) => tone(seconds, [
  { hz: base, rate }, { hz: base * 1.92, gain: 0.6, rate: rate * 1.4 }, { hz: base * 2.81, gain: 0.4, rate: rate * 2 }, { hz: base * 4.13, gain: 0.25, rate: rate * 3 },
]);
const bell = (base, seconds) => tone(seconds, [
  { hz: base, rate: 1.2 }, { hz: base * 2, gain: 0.7, rate: 1.6 }, { hz: base * 2.4, gain: 0.5, rate: 2 }, { hz: base * 3, gain: 0.35, rate: 2.6 }, { hz: base * 4.2, gain: 0.3, rate: 4 }, { hz: base * 5.4, gain: 0.15, rate: 6 },
]);

function creak(seconds, from, to) {
  const data = buffer(seconds);
  let phase = 0;
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    const k = t / seconds;
    const hz = from + (to - from) * k + 14 * Math.sin(t * 31) + 8 * Math.sin(t * 7);
    phase += hz / RATE;
    const stutter = 0.5 + 0.5 * Math.sign(Math.sin(t * (40 + 30 * k)));
    data[i] = (phase % 1) * 2 - 1;
    data[i] *= stutter * Math.sin(Math.PI * k) ** 0.5;
  }
  return highpass(lowpass(data, 1800), 180);
}

function wind(seconds, cutoff, seedMotion) {
  const data = noise(seconds, (t) => 0.5 + 0.3 * Math.sin(t * seedMotion) + 0.2 * Math.sin(t * seedMotion * 2.3 + 1));
  lowpass(data, (t) => cutoff * (1 + 0.5 * Math.sin(t * seedMotion * 0.7)));
  return data;
}

function drips(seconds, count) {
  const data = buffer(seconds);
  for (let n = 0; n < count; n++) {
    const at = random() * (seconds - 0.2);
    const hz = 700 + random() * 700;
    for (let i = 0; i < 0.09 * RATE; i++) {
      const t = i / RATE;
      data[Math.floor(at * RATE) + i] += Math.sin(TAU * (hz + 900 * t) * t) * decay(t, 60) * (0.3 + random() * 0.15);
    }
  }
  return data;
}

function musicBox(notes, beat) {
  const seconds = notes.length * beat + 2.5;
  const data = buffer(seconds);
  notes.forEach((midi, index) => {
    if (midi === null) return;
    const hz = 440 * 2 ** ((midi - 69) / 12) * (1 + (random() - 0.5) * 0.004);
    const pluck = tone(2.4, [{ hz, rate: 2.6 }, { hz: hz * 3.01, gain: 0.3, rate: 7 }, { hz: hz * 5.2, gain: 0.12, rate: 14 }]);
    const start = Math.floor(index * beat * RATE);
    for (let i = 0; i < pluck.length; i++) data[start + i] += pluck[i];
  });
  return data;
}

function drone(seconds) {
  const data = buffer(seconds);
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    const swell = Math.sin(Math.PI * clamp01(t / seconds)) ** 1.5;
    data[i] = (Math.sin(TAU * 55 * t) + 0.6 * Math.sin(TAU * 55.8 * t) + 0.4 * Math.sin(TAU * 82.6 * t) + 0.25 * Math.sin(TAU * 165.9 * t)) * swell;
  }
  return data;
}

function whisper(seconds, bursts) {
  const data = noise(seconds, (t) => {
    const k = t / seconds;
    return Math.sin(Math.PI * k) * (0.5 + 0.5 * Math.sin(t * bursts + 2 * Math.sin(t * 3.1))) ** 2;
  });
  const formant = highpass(lowpass(Float32Array.from(data), 3200), 900);
  return formant;
}

function heartbeat() {
  const lub = tone(0.2, [{ hz: 58, rate: 18 }, { hz: 92, gain: 0.4, rate: 26 }]);
  const dub = tone(0.2, [{ hz: 72, rate: 22 }, { hz: 118, gain: 0.3, rate: 30 }]);
  return mix([lub, 1], [dub, 0.7, 0.27]);
}

function footTrail(seconds) {
  return mix([drips(seconds, 2), 0.5]);
}

const clock = (seconds) => {
  const data = buffer(seconds);
  for (let s = 0; s < seconds; s++) {
    const hz = s % 2 ? 1500 : 1260;
    for (let i = 0; i < 0.03 * RATE; i++) data[Math.floor(s * RATE) + i] += Math.sin((TAU * hz * i) / RATE) * decay(i / RATE, 200) * 0.3;
  }
  return data;
};

const paper = () => {
  const data = buffer(0.7);
  for (let n = 0; n < 7; n++) {
    const burst = highpass(noise(0.05, (t) => decay(t, 90)), 2200);
    const start = Math.floor(random() * 0.62 * RATE);
    for (let i = 0; i < burst.length; i++) data[start + i] += burst[i] * (0.4 + random() * 0.6);
  }
  return data;
};

const sounds = {
  step_stone_1: step(1300, 150),
  step_stone_2: step(1000, 130),
  step_stone_3: step(1500, 170),
  step_wood_1: step(700, 110, 0.16),
  step_wood_2: step(560, 96, 0.16),
  step_earth_1: step(420, 80, 0.15),
  step_earth_2: step(520, 92, 0.15),
  swing_light: whoosh(0.26, 500, 2200),
  swing_heavy: whoosh(0.5, 300, 1500),
  hearse_hum: mix([tone(1.6, [{ hz: 120, rate: 0 }, { hz: 240, gain: 0.4, rate: 0 }, { hz: 600, gain: 0.08, rate: 0 }]), 0.8], [lowpass(noise(1.6, () => 0.5), 900), 0.25]),
  whistle: tone(1.1, [{ hz: 2750, rate: 2 }, { hz: 2880, gain: 0.8, rate: 2 }, { hz: 5500, gain: 0.2, rate: 3 }]),
  hoof: mix([tone(0.14, [{ hz: 210, rate: 34 }, { hz: 420, gain: 0.5, rate: 50 }]), 1], [lowpass(noise(0.07, (t) => decay(t, 70)), 2400), 0.8]),
  gunshot: mix([noise(0.5, (t) => decay(t, 16)), 1], [tone(0.4, [{ hz: 90, rate: 12 }, { hz: 160, gain: 0.6, rate: 22 }]), 1.2]),
  roll: mix([lowpass(noise(0.6, (t) => Math.sin(Math.PI * clamp01(t / 0.6))), 700), 0.6], [thud(70, 0.25, 400), 0.8, 0.28]),
  hit_flesh_1: thud(84, 0.24, 1200),
  hit_flesh_2: thud(104, 0.22, 1700),
  hit_block: mix([ring(860, 0.4, 16), 0.8], [lowpass(noise(0.05, (t) => decay(t, 70)), 3000), 0.8]),
  parry: mix([ring(1240, 0.7, 7), 1], [lowpass(noise(0.05, (t) => decay(t, 80)), 4000), 0.7]),
  body_fall: mix([thud(58, 0.4, 500), 1], [lowpass(noise(0.22, (t) => decay(t, 16)), 700), 0.4, 0.05]),
  impact_stone: mix([thud(46, 0.6, 900), 1], [lowpass(noise(0.5, (t) => decay(t, 9)), 1600), 0.8]),
  door_creak: creak(1.1, 150, 320),
  door_shut: thud(66, 0.4, 700),
  gate_creak: creak(1.4, 300, 620),
  paper: paper(),
  dig_stab: mix([thud(90, 0.2, 700), 0.8], [lowpass(noise(0.14, (t) => decay(t, 24)), 1800), 0.9]),
  dig_throw: lowpass(noise(0.5, (t) => decay(Math.abs(t - 0.14), 11)), 900),
  bell_alarm: bell(520, 1.5),
  bell_toll: bell(196, 4.5),
  foghorn: lowpass(tone(4.2, [{ hz: 98, rate: 0.2 }, { hz: 196, gain: 0.6, rate: 0.2 }, { hz: 147, gain: 0.5, rate: 0.2 }, { hz: 294, gain: 0.3, rate: 0.2 }]).map((v, i, a) => v * Math.min(1, i / (0.5 * RATE)) * Math.min(1, (a.length - i) / (1.3 * RATE))), 700),
  heartbeat: heartbeat(),
  whisper_1: whisper(1.6, 19),
  whisper_2: whisper(2.1, 13),
  sting_low: drone(5),
  music_box: musicBox([69, 72, 76, 74, 72, 71, 69, null, 67, 71, 74, 72, 71, 69, 68, 69], 0.42),
  lab_hum: seamless(mix([lowpass(noise(7), 120), 0.5], [tone(7, [{ hz: 60, gain: 0.5, rate: 0 }, { hz: 120, gain: 0.25, rate: 0 }]), 0.4])),
  bubbles: mix(...Array.from({ length: 16 }, (_, i) => [tone(0.09, [{ hz: 500 + random() * 700, rate: 40 }]), 0.5, i * 0.17 + random() * 0.1])),
  glass_knock: mix([thud(110, 0.26, 2200), 0.8], [ring(2300, 0.5, 14), 0.5]),
  glass_crack: mix([ring(3100, 0.35, 22), 0.5], [highpass(noise(0.3, (t) => decay(t, 24) * (Math.sin(t * 900) > 0 ? 1 : 0.2)), 2500), 1]),
  glass_shatter: mix([thud(70, 0.5, 2600), 1], [highpass(noise(1.5, (t) => decay(t, 3.4)), 3000), 0.9], ...Array.from({ length: 26 }, (_, i) => [ring(2200 + random() * 3600, 0.3, 26), 0.28, 0.03 + i * 0.05 + random() * 0.06])),
  logo_stinger: mix([drone(4), 0.6], [ring(196, 3.6, 1.1), 0.6]),
  amb_street: seamless(mix([wind(13, 380, 0.7), 0.85], [drips(13, 9), 0.18])),
  amb_parlor: seamless(mix([lowpass(noise(9), 160), 0.5], [clock(9), 0.6], [footTrail(9), 0.1])),
  amb_churchyard: seamless(mix([wind(14, 520, 1.1), 1], [drips(14, 4), 0.12])),
};

const gains = { lab_hum: 0.4, bubbles: 0.45, logo_stinger: 0.8, amb_street: 0.5, amb_parlor: 0.4, amb_churchyard: 0.55, foghorn: 0.8, sting_low: 0.75 };

function wav(data) {
  const pcm = Buffer.alloc(44 + data.length * 2);
  pcm.write('RIFF', 0);
  pcm.writeUInt32LE(36 + data.length * 2, 4);
  pcm.write('WAVEfmt ', 8);
  pcm.writeUInt32LE(16, 16);
  pcm.writeUInt16LE(1, 20);
  pcm.writeUInt16LE(1, 22);
  pcm.writeUInt32LE(RATE, 24);
  pcm.writeUInt32LE(RATE * 2, 28);
  pcm.writeUInt16LE(2, 32);
  pcm.writeUInt16LE(16, 34);
  pcm.write('data', 36);
  pcm.writeUInt32LE(data.length * 2, 40);
  data.forEach((v, i) => pcm.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v)) * 32767), 44 + i * 2));
  return pcm;
}

mkdirSync(out, { recursive: true });
const work = mkdtempSync(join(tmpdir(), 'undertaken-audio-'));
for (const [name, data] of Object.entries(sounds)) {
  const source = join(work, `${name}.wav`);
  writeFileSync(source, wav(normalise(data, gains[name] ?? 0.9)));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', source, '-c:a', 'libvorbis', '-q:a', '2', join(out, `${name}.ogg`)]);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', source, '-c:a', 'aac', '-b:a', '56k', '-movflags', '+faststart', join(out, `${name}.m4a`)]);
}
rmSync(work, { recursive: true, force: true });
console.log(`${Object.keys(sounds).length} sounds written to ${out}`);

// Recorded CC0 sounds replace the synthesized ones of the same name. Sources are in credits.json.
for (const file of readdirSync('art/audio/cc0')) if (/\.(ogg|m4a)$/.test(file)) copyFileSync(join('art/audio/cc0', file), join('apps/game/public/assets/audio', file));
