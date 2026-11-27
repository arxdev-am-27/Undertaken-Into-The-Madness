import { Color3 } from '@babylonjs/core/Maths/math.color';
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Texture } from '@babylonjs/core/Materials/Textures/texture';
import { CreatePlane } from '@babylonjs/core/Meshes/Builders/planeBuilder';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import { ROADS, ZONE_NAMES, edgeCrossed } from '../vehicles/Roads';
import type { District, Edge } from '../vehicles/Roads';

/** A street end that can't be taken yet, and what Anselm is told. */
export type EdgeGate = (edge: Edge, state: GameState) => { title: string; line: string } | null;

/** How far past the edge the next zone's view hangs in the fog, and how big it is. */
const VISTA_BEYOND = 7;
const VISTA_HEIGHT = 18;
/** Stepped back this far when he turns away, so the question isn't asked again at once. */
const STEP_BACK = 1.8;

export const vistaFile = (from: District, to: District) => `${import.meta.env.BASE_URL}assets/vistas/${from}_${to}.jpg`;

/**
 * Where a zone's streets run into the fog. The next zone shows through it, blurred; walking or driving into the fog asks
 * whether to go on, and going on loads the next zone behind a loading screen, on foot or at the reins as Anselm was.
 * A closed way turns him back with a word why.
 */
export class StreetEdges implements GameSystem {
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];
  private driving = false;
  private gone = false;
  private asking: Edge | null = null;
  private refused: Edge | null = null;

  constructor(private readonly district: District, private readonly gate: EdgeGate = () => null, scene?: Scene) {
    if (scene) this.hangVistas(scene);
  }

  /** The next zone, blurred, standing in the fog past each street end. Feathered at the edges so it has no frame. */
  private hangVistas(scene: Scene): void {
    const feather = new DynamicTexture('vista_feather', { width: 128, height: 64 }, scene, false);
    const context = feather.getContext() as CanvasRenderingContext2D;
    const across = context.createLinearGradient(0, 0, 128, 0);
    across.addColorStop(0, 'rgba(255,255,255,0)');
    across.addColorStop(0.22, 'rgba(255,255,255,1)');
    across.addColorStop(0.78, 'rgba(255,255,255,1)');
    across.addColorStop(1, 'rgba(255,255,255,0)');
    context.fillStyle = across;
    context.fillRect(0, 0, 128, 64);
    context.globalCompositeOperation = 'destination-in';
    const down = context.createLinearGradient(0, 0, 0, 64);
    down.addColorStop(0, 'rgba(255,255,255,0)');
    down.addColorStop(0.3, 'rgba(255,255,255,1)');
    down.addColorStop(0.92, 'rgba(255,255,255,1)');
    down.addColorStop(1, 'rgba(255,255,255,0.6)');
    context.fillStyle = down;
    context.fillRect(0, 0, 128, 64);
    feather.update();
    feather.hasAlpha = true;
    for (const edge of ROADS[this.district].edges) {
      const width = Math.max(18, edge.width * 2.4);
      const plane = CreatePlane(`vista_${edge.to}`, { width, height: VISTA_HEIGHT }, scene);
      const beyond = edge.at + edge.sign * VISTA_BEYOND;
      if (edge.axis === 'z') plane.position.set(edge.lane, VISTA_HEIGHT / 2 - 1.2, beyond);
      else plane.position.set(beyond, VISTA_HEIGHT / 2 - 1.2, edge.lane);
      // A plane faces -z; turn it to face back into this zone.
      plane.rotation.y = edge.axis === 'z' ? (edge.sign > 0 ? 0 : Math.PI) : (edge.sign > 0 ? -Math.PI / 2 : Math.PI / 2);
      const material = new StandardMaterial(`mat_vista_${edge.to}`, scene);
      const view = new Texture(vistaFile(this.district, edge.to), scene, true, true, Texture.BILINEAR_SAMPLINGMODE);
      material.emissiveTexture = view;
      material.diffuseColor = Color3.Black();
      material.specularColor = Color3.Black();
      material.disableLighting = true;
      material.opacityTexture = feather;
      material.alpha = 0.85;
      material.backFaceCulling = false;
      plane.material = material;
      plane.isPickable = false;
    }
  }

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    this.unsubscribe.push(
      bus.on('hearse:status', (status) => {
        this.driving = status !== null;
      }),
      bus.on('player:moved', ({ position }) => this.step(position.x, position.z)),
      bus.on('interact:used', ({ id }) => {
        const edge = this.asking;
        if (!edge || id !== `edge_go_${edge.to}`) return;
        this.go(edge);
      }),
      bus.on('ui:modal', ({ open }) => {
        // Turned away: the box closed without going on. Step back from the fog.
        if (!open && this.asking && !this.gone) {
          const edge = this.asking;
          window.setTimeout(() => {
            if (this.gone || this.asking !== edge) return;
            this.asking = null;
            this.back(edge);
          }, 0);
        }
      }),
    );
  }

  private back(edge: Edge): void {
    this.bus.emit('player:pushBack', { x: edge.axis === 'x' ? -edge.sign * STEP_BACK : 0, z: edge.axis === 'z' ? -edge.sign * STEP_BACK : 0 });
  }

  private step(x: number, z: number): void {
    if (this.gone || this.asking) return;
    const edge = edgeCrossed(this.district, x, z);
    if (!edge) {
      this.refused = null;
      return;
    }
    const closed = this.gate(edge, this.state);
    if (closed) {
      if (this.refused !== edge) this.bus.emit('banner:show', closed);
      this.refused = edge;
      this.back(edge);
      return;
    }
    const name = ZONE_NAMES[edge.to];
    this.asking = edge;
    this.bus.emit('interact:offer', { title: name, question: `The fog closes over the road ahead. Go on to ${name}?`, options: [{ id: `edge_go_${edge.to}`, prompt: `Go on to ${name}` }] });
  }

  private go(edge: Edge): void {
    this.gone = true;
    this.asking = null;
    this.bus.emit('location:travel', { to: edge.to, entry: `${this.driving ? 'drive' : 'walk'}:${this.district}` });
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
  }
}
