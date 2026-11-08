import { describe, expect, it } from 'vitest';
import { buildLut, grade } from '../../src/render/grade';
import { detectPreset, presets, QualityWatch, renderLines } from '../../src/render/QualityPresets';

const hex = (value: string) => [1, 3, 5].map((i) => parseInt(value.slice(i, i + 2), 16) / 255) as [number, number, number];
const saturation = ([r, g, b]: number[]) => (Math.max(r!, g!, b!) - Math.min(r!, g!, b!)) / Math.max(r!, g!, b!);

describe('grade', () => {
  it('follows the palette rule: gaslight and blood stay vivid, everything else is muted', () => {
    expect(saturation(grade(...hex('#D9A441')))).toBeGreaterThan(saturation(hex('#D9A441')) * 0.9);
    expect(saturation(grade(...hex('#7A1E1E')))).toBeGreaterThan(saturation(hex('#7A1E1E')) * 0.9);
    expect(saturation(grade(...hex('#3060c0')))).toBeLessThan(saturation(hex('#3060c0')) * 0.8);
    expect(saturation(grade(...hex('#40a050')))).toBeLessThan(saturation(hex('#40a050')) * 0.8);
  });

  it('never reverses brightness', () => {
    let last = -1;
    for (let v = 0; v <= 1.0001; v += 1 / 32) {
      const [r, g, b] = grade(v, v, v);
      const level = r + g + b;
      expect(level).toBeGreaterThanOrEqual(last);
      last = level;
    }
  });

  it('keeps black from crushing, so night stays readable', () => {
    expect(grade(0.04, 0.04, 0.04)[1]).toBeGreaterThanOrEqual(0.03);
  });

  it('has no sudden jumps that would show as speckles', () => {
    const steps = 32;
    for (let r = 0; r < steps; r++) {
      for (let g = 0; g < steps; g++) {
        for (let b = 0; b < steps; b++) {
          const here = grade(r / steps, g / steps, b / steps);
          const next = grade((r + 1) / steps, g / steps, b / steps);
          for (const i of [0, 1, 2]) expect(Math.abs(here[i]! - next[i]!)).toBeLessThan(0.08);
        }
      }
    }
  });

  it('bakes into a strip with red across, green up and blue by slice', () => {
    const size = 16;
    const lut = buildLut(size);
    expect(lut.length).toBe(size ** 3 * 4);
    const at = (red: number, green: number, blue: number) => lut.slice((green * size * size + blue * size + red) * 4, (green * size * size + blue * size + red) * 4 + 3);
    expect([...at(4, 5, 3)]).toEqual(grade(4 / 15, 5 / 15, 3 / 15).map((v) => Math.round(v * 255)));
  });
});

describe('quality presets', () => {
  it('caps rendered lines so large screens keep the look', () => {
    expect(renderLines(presets.high, 2160, 1)).toBe(presets.high.maxLines);
    expect(renderLines(presets.low, 412, 2.6)).toBe(presets.low.maxLines);
    expect(renderLines(presets.medium, 720, 1)).toBe(612);
    expect(renderLines(presets.high, 1080, 1)).toBe(1080);
  });

  it.each([
    ['Adreno (TM) 610', 'low'],
    ['Adreno (TM) 640', 'medium'],
    ['Adreno (TM) 750', 'high'],
    ['Mali-G52 MC2', 'low'],
    ['Mali-G76', 'medium'],
    ['Mali-G510', 'medium'],
    ['Mali-G710', 'high'],
    ['Immortalis-G925', 'high'],
    ['PowerVR Rogue', 'medium'],
  ] as const)('reads %s as %s', (renderer, expected) => {
    expect(detectPreset({ renderer, memoryGb: 6, mobile: true })).toBe(expected);
  });

  it('treats software rendering and small memory as low', () => {
    expect(detectPreset({ renderer: 'ANGLE (Google, Vulkan (SwiftShader Device))', memoryGb: 8, mobile: false })).toBe('low');
    expect(detectPreset({ renderer: 'Adreno (TM) 750', memoryGb: 2, mobile: true })).toBe('low');
  });

  it('reads desktop GPUs', () => {
    expect(detectPreset({ renderer: 'ANGLE (NVIDIA, GeForce GTX 1060)', memoryGb: 8, mobile: false })).toBe('high');
    expect(detectPreset({ renderer: 'ANGLE (Intel, UHD Graphics 620)', memoryGb: 8, mobile: false })).toBe('medium');
  });
});

describe('QualityWatch', () => {
  const run = (watch: QualityWatch, seconds: number, fps: number) => {
    let dropped = false;
    for (let time = 0; time < seconds; time += 1 / fps) dropped ||= watch.sample(1 / fps);
    return dropped;
  };

  it('leaves a device that holds its frame rate alone', () => {
    expect(run(new QualityWatch(), 30, 32)).toBe(false);
  });

  it('flags a device that stays below the target', () => {
    expect(run(new QualityWatch(), 10, 20)).toBe(true);
  });

  it('ignores a slow start and loading hitches', () => {
    const watch = new QualityWatch();
    expect(run(watch, 2.5, 10)).toBe(false);
    expect(watch.sample(2)).toBe(false);
    expect(run(watch, 2.5, 10)).toBe(false);
  });
});
