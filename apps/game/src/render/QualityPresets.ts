export type QualityName = 'low' | 'medium' | 'high';

export interface QualityPreset {
  /** Share of the screen's real pixels to render. */
  renderScale: number;
  /** Ceiling on the rendered height. */
  maxLines: number;
  /** How the browser upscales the low-resolution frame. */
  upscale: 'nearest' | 'bilinear';
  /** Multisampling on the scene, which takes the stair-steps off edges. 1 is off. */
  samples: number;
  grain: number;
  vignette: number;
}

/** No preset changes shadows or particles yet: the game has neither. */
export const presets: Record<QualityName, QualityPreset> = {
  low: { renderScale: 0.6, maxLines: 480, upscale: 'bilinear', samples: 2, grain: 0, vignette: 0.32 },
  medium: { renderScale: 0.85, maxLines: 720, upscale: 'bilinear', samples: 4, grain: 0.02, vignette: 0.35 },
  high: { renderScale: 1, maxLines: 1080, upscale: 'bilinear', samples: 4, grain: 0.02, vignette: 0.35 },
};

export const qualityOrder: QualityName[] = ['low', 'medium', 'high'];

export function isQualityName(value: string | null | undefined): value is QualityName {
  return qualityOrder.includes(value as QualityName);
}

export function renderLines(preset: QualityPreset, screenHeight: number, devicePixelRatio: number): number {
  return Math.round(Math.min(screenHeight * devicePixelRatio * preset.renderScale, preset.maxLines));
}

export interface DeviceInfo {
  renderer: string;
  /** `navigator.deviceMemory`, in GB. Browsers cap it at 8, and some don't report it. */
  memoryGb: number | undefined;
  mobile: boolean;
}

/** First-run guess from Technical Architecture §10's device tiers. `QualityWatch` corrects it on real frame times. */
export function detectPreset({ renderer, memoryGb, mobile }: DeviceInfo): QualityName {
  if (/swiftshader|llvmpipe|software/i.test(renderer)) return 'low';
  if (memoryGb !== undefined && memoryGb <= 3) return 'low';

  const adreno = /adreno[^\d]*(\d{3})/i.exec(renderer)?.[1];
  if (adreno) {
    const model = Number(adreno);
    if (model >= 730) return 'high';
    return model >= 640 ? 'medium' : 'low';
  }
  const mali = /mali-g(\d+)/i.exec(renderer)?.[1];
  if (mali) {
    // Older parts have two digits (G52, G76), newer ones three (G510, G710).
    const model = Number(mali);
    if (model < 100) return model >= 68 ? 'medium' : 'low';
    if (model >= 700) return 'high';
    return model >= 510 ? 'medium' : 'low';
  }
  if (/immortalis/i.test(renderer)) return 'high';
  if (mobile) return 'medium';
  return /nvidia|geforce|radeon|apple m\d/i.test(renderer) ? 'high' : 'medium';
}

const SETTLE_SECONDS = 3;
const WINDOW_SECONDS = 5;
const MINIMUM_FPS = 27;
/** Frames this long are loading hitches, not the device's real pace. */
const HITCH_SECONDS = 0.5;

/** Watches real frame times and asks for a lower preset when a device can't hold the target. */
export class QualityWatch {
  private settle = SETTLE_SECONDS;
  private elapsed = 0;
  private frames = 0;

  /** Returns true when a full window has run too slowly. */
  sample(frameSeconds: number): boolean {
    if (frameSeconds >= HITCH_SECONDS) {
      this.reset();
      return false;
    }
    if (this.settle > 0) {
      this.settle -= frameSeconds;
      return false;
    }
    this.elapsed += frameSeconds;
    this.frames++;
    if (this.elapsed < WINDOW_SECONDS) return false;
    const fps = this.frames / this.elapsed;
    this.reset();
    return fps < MINIMUM_FPS;
  }

  reset(): void {
    this.settle = SETTLE_SECONDS;
    this.elapsed = 0;
    this.frames = 0;
  }
}
