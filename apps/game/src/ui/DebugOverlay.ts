import type { Engine } from '@babylonjs/core/Engines/engine';
import { SceneInstrumentation } from '@babylonjs/core/Instrumentation/sceneInstrumentation';
import type { Scene } from '@babylonjs/core/scene';
import type { PlayerController } from '../player/PlayerController';
import type { Quality } from '../render/Quality';

const REFRESH_SECONDS = 0.25;
const TAPS_TO_TOGGLE = 3;

/** FPS, draw calls and player state. Backtick toggles it, or three taps in the top-left corner on a phone. Tapping the panel changes the preset. */
export class DebugOverlay {
  private readonly panel = document.createElement('pre');
  private readonly corner = document.createElement('div');
  private instrumentation: SceneInstrumentation | null = null;
  private watchedScene: Scene | null = null;
  private elapsed = 0;
  private slowest = 0;
  private taps = 0;
  private lastTap = 0;

  constructor(
    parent: HTMLElement,
    private readonly engine: Engine,
    private readonly getScene: () => Scene | null,
    private readonly getPlayer: () => PlayerController | null,
    private readonly quality: Quality,
  ) {
    this.panel.className = 'debug';
    this.panel.hidden = true;
    this.corner.className = 'debug-corner';
    this.panel.addEventListener('pointerdown', () => quality.cycle());
    this.corner.addEventListener('pointerdown', (event) => {
      event.stopPropagation();
      this.tap();
    });
    parent.append(this.panel, this.corner);
  }

  private tap(): void {
    const now = performance.now();
    this.taps = now - this.lastTap < 500 ? this.taps + 1 : 1;
    this.lastTap = now;
    if (this.taps >= TAPS_TO_TOGGLE) {
      this.taps = 0;
      this.toggle();
    }
  }

  toggle(): void {
    this.panel.hidden = !this.panel.hidden;
  }

  update(dt: number): void {
    if (this.panel.hidden) return;
    const scene = this.getScene();
    if (!scene) return;
    if (scene !== this.watchedScene) {
      this.instrumentation?.dispose();
      this.instrumentation = new SceneInstrumentation(scene);
      this.watchedScene = scene;
    }

    this.slowest = Math.max(this.slowest, dt);
    this.elapsed += dt;
    if (this.elapsed < REFRESH_SECONDS) return;
    this.elapsed = 0;

    const player = this.getPlayer();
    const lines = [
      `${this.engine.getFps().toFixed(0)} FPS  worst ${(this.slowest * 1000).toFixed(0)} ms`,
      `draws ${this.instrumentation!.drawCallsCounter.current}  tris ${(scene.getActiveIndices() / 3).toFixed(0)}`,
      `meshes ${scene.getActiveMeshes().length}/${scene.meshes.length}  textures ${scene.textures.length}`,
      `${this.quality.name} preset  ${this.engine.getRenderWidth()}x${this.quality.lines}`,
      this.engine.getGlInfo().renderer.slice(0, 44),
      /(Android [\d.]+)/.exec(navigator.userAgent)?.[1] ?? navigator.platform,
      /Chrome\/([\d.]+)/.exec(navigator.userAgent)?.[0] ?? '',
    ];
    if (player) {
      const { x, y, z, grounded } = player.motor;
      lines.push(`pos ${x.toFixed(2)} ${y.toFixed(2)} ${z.toFixed(2)}  ${grounded ? 'ground' : 'air'}  ${player.speed.toFixed(1)} m/s`);
    }
    this.panel.textContent = lines.join('\n');
    this.slowest = 0;
  }
}
