import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { GameSystem } from '../core/GameSystem';
import { skyAt } from '../render/skyAt';
import { phaseStart } from '../systems/DayClock';

const REFRESH_SECONDS = 2;

/** Windows seen from inside: the painted street beyond takes the colour of the hour, so it's dark at night and pale by day. */
export class WindowView implements GameSystem {
  private readonly material: StandardMaterial | null;
  private state!: GameState;
  private wait = 0;

  constructor(scene: Scene) {
    this.material = scene.materials.find((item) => item.name === 'mat_view') as StandardMaterial | undefined ?? null;
  }

  init(state: GameState): void {
    this.state = state;
  }

  update(dt: number): void {
    this.wait -= dt;
    if (this.wait > 0 || !this.material) return;
    this.wait = REFRESH_SECONDS;
    const { horizon, zenith } = skyAt(this.state.hour ?? phaseStart(this.state.calendar.phase));
    const glow = new Color3((horizon[0] + zenith[0]) * 0.75, (horizon[1] + zenith[1]) * 0.75, (horizon[2] + zenith[2]) * 0.75);
    this.material.emissiveColor = glow;
  }

  dispose(): void {}
}
