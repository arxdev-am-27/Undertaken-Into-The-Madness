import type { Engine } from '@babylonjs/core/Engines/engine';
import { detectPreset, isQualityName, presets, QualityWatch, qualityOrder, renderLines } from './QualityPresets';
import type { QualityName, QualityPreset } from './QualityPresets';

const STORAGE_KEY = 'undertaken.quality';

interface Stored {
  name: QualityName;
  /** A player's own choice is never overridden by the frame-time watch. */
  chosen: boolean;
}

function readStored(): Stored | null {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null') as Stored | null;
    return stored && isQualityName(stored.name) ? stored : null;
  } catch {
    return null;
  }
}

function writeStored(stored: Stored): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
  } catch {
    // Without storage the preset is detected again next launch, which is harmless.
  }
}

/** Picks the preset and sizes the low-resolution target. Order: `?quality=`, saved choice, first-run detection. */
export class Quality {
  name: QualityName;
  private chosen: boolean;
  private readonly watch = new QualityWatch();

  constructor(private readonly engine: Engine, private readonly canvas: HTMLCanvasElement) {
    const forced = new URLSearchParams(location.search).get('quality');
    const stored = readStored();
    if (isQualityName(forced)) {
      this.name = forced;
      this.chosen = true;
    } else if (stored) {
      ({ name: this.name, chosen: this.chosen } = stored);
    } else {
      this.name = detectPreset({
        renderer: engine.getGlInfo().renderer,
        memoryGb: (navigator as Navigator & { deviceMemory?: number }).deviceMemory,
        mobile: navigator.maxTouchPoints > 0,
      });
      this.chosen = false;
    }
    this.apply();
  }

  get preset(): QualityPreset {
    return presets[this.name];
  }

  /** The height actually rendered. */
  get lines(): number {
    return this.engine.getRenderHeight();
  }

  apply(): void {
    const height = this.canvas.clientHeight || window.innerHeight;
    this.engine.setHardwareScalingLevel(height / renderLines(this.preset, height, window.devicePixelRatio));
    this.canvas.classList.toggle('nearest', this.preset.upscale === 'nearest');
  }

  /** For the debug panel: steps to the next preset and keeps it. */
  cycle(): void {
    this.set(qualityOrder[(qualityOrder.indexOf(this.name) + 1) % qualityOrder.length]!, true);
  }

  private set(name: QualityName, chosen: boolean): void {
    this.name = name;
    this.chosen = chosen;
    this.watch.reset();
    writeStored({ name, chosen });
    this.apply();
  }

  update(frameSeconds: number): void {
    if (this.chosen || this.name === 'low' || !this.watch.sample(frameSeconds)) return;
    this.set(qualityOrder[qualityOrder.indexOf(this.name) - 1]!, false);
  }
}
