export interface StickReading {
  x: number;
  y: number;
  magnitude: number;
}

/** Turns a thumb offset in pixels into a stick value. y is positive when pushed up the screen. */
export function readStick(dx: number, dy: number, radius: number, deadZone: number): StickReading {
  const distance = Math.hypot(dx, dy);
  const raw = Math.min(distance / radius, 1);
  if (raw <= deadZone) return { x: 0, y: 0, magnitude: 0 };
  const magnitude = (raw - deadZone) / (1 - deadZone);
  return { x: (dx / distance) * magnitude, y: (-dy / distance) * magnitude, magnitude };
}
