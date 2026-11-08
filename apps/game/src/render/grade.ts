export type Rgb = [number, number, number];

const AMBER_HUE = 40;
const CRIMSON_HUE = 0;
const MUTED_SATURATION = 0.58;
const CONTRAST = 0.12;
/** Keeps night readable: the darkest tones lift a little instead of crushing to black. */
const LIFT = 0.018;

function hueOf(r: number, g: number, b: number): number {
  const max = Math.max(r, g, b);
  const chroma = max - Math.min(r, g, b);
  if (chroma === 0) return 0;
  const sector = max === r ? ((g - b) / chroma + 6) % 6 : max === g ? (b - r) / chroma + 2 : (r - g) / chroma + 4;
  return sector * 60;
}

/** 1 at the centre of a hue band, falling to 0 at its edge. */
function hueBand(hue: number, centre: number, width: number): number {
  const distance = Math.abs(((hue - centre + 540) % 360) - 180);
  return Math.max(0, 1 - distance / width);
}

const smooth = (x: number) => x * x * (3 - 2 * x);
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));

/** The Art Bible's palette rule: everything is muted except gaslight and blood. Input and output are display colours, 0 to 1. */
export function grade(r: number, g: number, b: number): Rgb {
  const luma = 0.299 * r + 0.587 * g + 0.114 * b;
  const hue = hueOf(r, g, b);
  const keep = Math.max(hueBand(hue, AMBER_HUE, 34), hueBand(hue, CRIMSON_HUE, 24));
  const saturation = MUTED_SATURATION + (1 - MUTED_SATURATION) * keep;

  // Cold shadows, faintly warm highlights, then a gentle S-curve.
  const shadow = (1 - luma) ** 2;
  const light = luma ** 2;
  return [
    [r, 0.012 * light - 0.002 * shadow],
    [g, 0.004 * light + 0.004 * shadow],
    [b, -0.012 * light + 0.016 * shadow],
  ].map(([channel, tint]) => {
    const muted = luma + (channel! - luma) * saturation + tint!;
    return clamp01(muted + (smooth(clamp01(muted)) - muted) * CONTRAST + LIFT * shadow);
  }) as Rgb;
}

/** Bakes `grade` into a strip of `size` slices, blue increasing left to right. */
export function buildLut(size: number): Uint8Array {
  const data = new Uint8Array(size * size * size * 4);
  const top = size - 1;
  let i = 0;
  for (let green = 0; green < size; green++) {
    for (let blue = 0; blue < size; blue++) {
      for (let red = 0; red < size; red++) {
        const [r, g, b] = grade(red / top, green / top, blue / top);
        data[i++] = Math.round(r * 255);
        data[i++] = Math.round(g * 255);
        data[i++] = Math.round(b * 255);
        data[i++] = 255;
      }
    }
  }
  return data;
}
