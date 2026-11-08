/** Triangles of an axis-aligned box. */
export function box(minX: number, minY: number, minZ: number, maxX: number, maxY: number, maxZ: number): number[] {
  const c = [
    [minX, minY, minZ], [maxX, minY, minZ], [maxX, maxY, minZ], [minX, maxY, minZ],
    [minX, minY, maxZ], [maxX, minY, maxZ], [maxX, maxY, maxZ], [minX, maxY, maxZ],
  ];
  const faces = [[0, 1, 2, 3], [5, 4, 7, 6], [4, 0, 3, 7], [1, 5, 6, 2], [3, 2, 6, 7], [4, 5, 1, 0]];
  return faces.flatMap(([a, b, d, e]) => [...c[a!]!, ...c[b!]!, ...c[d!]!, ...c[a!]!, ...c[d!]!, ...c[e!]!]);
}

export function quad(a: number[], b: number[], c: number[], d: number[]): number[] {
  return [...a, ...b, ...c, ...a, ...c, ...d];
}

export const floor = (size = 40, y = 0) => quad([-size, y, -size], [size, y, -size], [size, y, size], [-size, y, size]);
