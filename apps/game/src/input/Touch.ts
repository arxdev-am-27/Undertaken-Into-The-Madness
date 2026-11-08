import { Config } from '../core/Config';
import type { InputFrame, InputSource } from './InputManager';
import { readStick } from './stick';
import type { StickReading } from './stick';

export interface StickView {
  showStick(x: number, y: number): void;
  moveStick(dx: number, dy: number, sprinting: boolean): void;
  hideStick(): void;
}

const LEFT_ZONE = 0.45;

/** Left side of the screen is a floating stick, right side drags the camera. */
export class Touch implements InputSource {
  private readonly abort = new AbortController();
  private stickPointer: number | null = null;
  private lookPointer: number | null = null;
  private originX = 0;
  private originY = 0;
  private lastX = 0;
  private lastY = 0;
  private deltaX = 0;
  private deltaY = 0;
  private stick: StickReading = { x: 0, y: 0, magnitude: 0 };

  constructor(private readonly canvas: HTMLCanvasElement, private readonly view: StickView) {
    const { signal } = this.abort;
    canvas.addEventListener('pointerdown', (event) => this.down(event), { signal });
    canvas.addEventListener('pointermove', (event) => this.move(event), { signal });
    canvas.addEventListener('pointerup', (event) => this.up(event), { signal });
    canvas.addEventListener('pointercancel', (event) => this.up(event), { signal });
  }

  private down(event: PointerEvent): void {
    if (event.pointerType !== 'touch') return;
    if (event.clientX < window.innerWidth * LEFT_ZONE) {
      if (this.stickPointer !== null) return;
      this.stickPointer = event.pointerId;
      this.originX = event.clientX;
      this.originY = event.clientY;
      this.view.showStick(event.clientX, event.clientY);
    } else {
      if (this.lookPointer !== null) return;
      this.lookPointer = event.pointerId;
      this.lastX = event.clientX;
      this.lastY = event.clientY;
    }
    this.canvas.setPointerCapture(event.pointerId);
  }

  private move(event: PointerEvent): void {
    const { stickRadius, deadZone, sprintThreshold } = Config.touch;
    if (event.pointerId === this.stickPointer) {
      const dx = event.clientX - this.originX;
      const dy = event.clientY - this.originY;
      this.stick = readStick(dx, dy, stickRadius, deadZone);
      this.view.moveStick(dx, dy, this.stick.magnitude >= sprintThreshold);
    } else if (event.pointerId === this.lookPointer) {
      this.deltaX += event.clientX - this.lastX;
      this.deltaY += event.clientY - this.lastY;
      this.lastX = event.clientX;
      this.lastY = event.clientY;
    }
  }

  private up(event: PointerEvent): void {
    if (event.pointerId === this.stickPointer) {
      this.stickPointer = null;
      this.stick = { x: 0, y: 0, magnitude: 0 };
      this.view.hideStick();
    } else if (event.pointerId === this.lookPointer) {
      this.lookPointer = null;
    }
  }

  poll(frame: InputFrame): void {
    frame.moveX += this.stick.x;
    frame.moveY += this.stick.y;
    frame.lookX += this.deltaX * Config.input.touchSensitivity;
    frame.lookY += this.deltaY * Config.input.touchSensitivity;
    frame.sprint ||= this.stick.magnitude >= Config.touch.sprintThreshold;
    this.deltaX = 0;
    this.deltaY = 0;
  }

  dispose(): void {
    this.abort.abort();
  }
}
