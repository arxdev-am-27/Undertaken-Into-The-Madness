import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { GameState } from '@undertaken/shared';
import type { Vec3 } from '../core/Vec3';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { CollisionWorld } from './CollisionWorld';
import { trianglesOf } from './collisionFromScene';

const OPEN_ANGLE = 1.6;
const SWING_RATE = 2.4;

export class Door implements GameSystem {
  angle = 0;
  private open = false;
  private bus!: EventBus;
  private unsubscribe: (() => void) | null = null;

  constructor(
    private readonly id: string,
    private readonly hinge: TransformNode,
    private readonly collider: AbstractMesh,
    private readonly world: CollisionWorld,
    private readonly position: Vec3,
  ) {}

  init(_state: GameState, bus: EventBus): void {
    this.bus = bus;
    this.announce();
    this.syncCollider();
    this.unsubscribe = bus.on('interact:used', ({ id }) => {
      if (id !== this.id) return;
      this.open = !this.open;
      this.announce();
    });
  }

  private announce(): void {
    this.bus.emit('interactable:added', { id: this.id, position: this.position, prompt: this.open ? 'Close door' : 'Open door' });
  }

  private syncCollider(): void {
    this.hinge.rotation.y = this.angle;
    this.hinge.computeWorldMatrix(true);
    this.world.setDynamic(this.id, trianglesOf(this.collider));
  }

  update(dt: number): void {
    const target = this.open ? OPEN_ANGLE : 0;
    if (this.angle === target) return;
    const step = SWING_RATE * dt;
    this.angle = Math.abs(target - this.angle) <= step ? target : this.angle + Math.sign(target - this.angle) * step;
    this.syncCollider();
  }

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
    this.bus.emit('interactable:removed', { id: this.id });
    this.world.setDynamic(this.id, null);
  }
}
