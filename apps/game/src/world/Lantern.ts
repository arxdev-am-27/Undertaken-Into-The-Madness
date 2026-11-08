import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { PointLight } from '@babylonjs/core/Lights/pointLight';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { GameSystem } from '../core/GameSystem';
import type { EventBus } from '../core/EventBus';
import { LanternPlugin } from './LanternPlugin';
import type { LanternLight } from './LanternPlugin';
import type { PlayerController } from '../player/PlayerController';

const OPEN = { power: 2.3, range: 9.5 };
const SHUT = { power: 0.3, range: 3 };
const EASE = 9;
const HEIGHT = 1.0;

/** Anselm's dark lantern: the main light at night, and the first thing to shutter when someone comes. */
export class Lantern implements GameSystem {
  private readonly glow: PointLight;
  private readonly light: LanternLight = { x: 0, y: 0, z: 0, intensity: OPEN.power, range: OPEN.range };
  private player!: () => PlayerController | null;
  private time = 0;

  constructor(scene: Scene) {
    this.glow = new PointLight('light_lantern', Vector3.Zero(), scene);
    this.glow.diffuse = Color3.FromHexString('#D9A441');
    this.glow.range = OPEN.range;
    for (const material of scene.materials) {
      if (material instanceof StandardMaterial && material.disableLighting) new LanternPlugin(material, this.light);
    }
  }

  /** The player arrives after the location is built. */
  follow(player: () => PlayerController | null): void {
    this.player = player;
  }

  init(_state: GameState, _bus: EventBus): void {}

  update(dt: number): void {
    const player = this.player?.();
    if (!player) return;
    this.time += dt;
    const target = player.lanternOpen ? OPEN : SHUT;
    const flicker = 1 + 0.05 * Math.sin(this.time * 11) * Math.sin(this.time * 7.3);
    const ease = 1 - Math.exp(-EASE * dt);
    const { light, glow } = this;
    light.intensity += (target.power - light.intensity) * ease;
    light.range += (target.range - light.range) * ease;
    const { x, y, z } = player.motor;
    const side = player.heading + 0.5;
    light.x = x + Math.sin(side) * 0.4;
    light.y = y + HEIGHT;
    light.z = z + Math.cos(side) * 0.4;
    glow.position.set(light.x, light.y, light.z);
    glow.intensity = light.intensity * flicker * 2.2;
    glow.range = light.range;
  }

  dispose(): void {}
}
