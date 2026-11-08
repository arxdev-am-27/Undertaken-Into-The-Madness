import { stealth } from './StealthData';

export type GraveStage = 'mound' | 'digging' | 'open' | 'empty' | 'filling' | 'filled';

/** One grave's progress. Pure, so the timing can be tested without a scene. */
export class GraveDig {
  stage: GraveStage = 'mound';
  progress = 0;
  private cycle = 0;

  /** Share of the dig at which the mound gives way to the open pit. */
  static readonly breakGround = 0.5;

  /** Dirt starts flying as soon as digging starts, and resumes where it left off. */
  startDigging(): void {
    if (this.stage === 'mound') this.stage = 'digging';
  }

  takeBody(): boolean {
    if (this.stage !== 'open') return false;
    this.stage = 'empty';
    return true;
  }

  startFilling(): boolean {
    if (this.stage !== 'empty') return false;
    this.stage = 'filling';
    this.progress = 0;
    return true;
  }

  get broken(): boolean {
    return this.stage !== 'mound' && this.stage !== 'filled' && (this.stage !== 'digging' || this.progress >= GraveDig.breakGround);
  }

  /** Advances the work, and returns true on each stroke of the shovel. Each stroke is a noise. */
  work(dt: number): boolean {
    if (this.stage !== 'digging' && this.stage !== 'filling') return false;
    const seconds = this.stage === 'digging' ? stealth.digSeconds : stealth.fillSeconds;
    this.progress = Math.min(1, this.progress + dt / seconds);
    if (this.progress >= 1) this.stage = this.stage === 'digging' ? 'open' : 'filled';
    this.cycle += dt;
    if (this.cycle < stealth.digCycleSeconds) return false;
    this.cycle -= stealth.digCycleSeconds;
    return true;
  }
}
