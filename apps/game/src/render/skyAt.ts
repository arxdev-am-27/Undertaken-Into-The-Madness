/** The look of the sky at one hour. Colours are linear-free hex floats, 0 to 1. */
export interface SkyLook {
  zenith: readonly [number, number, number];
  horizon: readonly [number, number, number];
  /** How much of the district's fog to lay on: thicker through the night. */
  fog: number;
  /** Multiplies a location's baked light. */
  light: number;
  /** 0 by day, 1 with every lamp lit. */
  lamps: number;
  /** 0 hidden, 1 clear of the cloud. */
  moon: number;
  /** How dark the skyline stands against the sky. */
  silhouette: number;
}

type Key = readonly [hour: number, zenith: readonly [number, number, number], horizon: readonly [number, number, number], fog: number, light: number, lamps: number, moon: number, silhouette: number];

const rgb = (hex: number) => [(hex >> 16 & 255) / 255, (hex >> 8 & 255) / 255, (hex & 255) / 255] as const;

const KEYS: readonly Key[] = [
  [0, rgb(0x0c1119), rgb(0x2c3542), 1.25, 0.86, 1, 1, 0.82],
  [4.5, rgb(0x0d1219), rgb(0x2e3744), 1.3, 0.86, 1, 0.8, 0.82],
  [6, rgb(0x39404b), rgb(0x8a7f78), 1.3, 0.85, 0.7, 0.1, 0.55],
  [8, rgb(0x69737e), rgb(0x9aa0a4), 1.05, 1.05, 0, 0, 0.32],
  [12, rgb(0x747e89), rgb(0xa2a7aa), 0.85, 1.1, 0, 0, 0.3],
  [16, rgb(0x626b77), rgb(0x8e8f92), 0.95, 1, 0, 0, 0.36],
  [18, rgb(0x3b4250), rgb(0x8f7360), 1.05, 0.85, 0.45, 0.2, 0.55],
  [19.5, rgb(0x1c2230), rgb(0x54505a), 1.15, 0.82, 1, 0.7, 0.72],
  [22, rgb(0x0e131c), rgb(0x303947), 1.25, 0.86, 1, 1, 0.82],
  [24, rgb(0x0c1119), rgb(0x2c3542), 1.25, 0.86, 1, 1, 0.82],
];

const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const mixColour = (a: readonly [number, number, number], b: readonly [number, number, number], t: number) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)] as const;

/** `hour` may run past 24 into the small hours. */
export function skyAt(hour: number): SkyLook {
  const h = ((hour % 24) + 24) % 24;
  const after = KEYS.findIndex(([at]) => at > h);
  const b = KEYS[after === -1 ? KEYS.length - 1 : after]!;
  const a = KEYS[after <= 0 ? 0 : after - 1]!;
  const t = b[0] === a[0] ? 0 : (h - a[0]) / (b[0] - a[0]);
  return {
    zenith: mixColour(a[1], b[1], t),
    horizon: mixColour(a[2], b[2], t),
    fog: mix(a[3], b[3], t),
    light: mix(a[4], b[4], t),
    lamps: mix(a[5], b[5], t),
    moon: mix(a[6], b[6], t),
    silhouette: mix(a[7], b[7], t),
  };
}
