export interface RayHit {
  distance: number;
  nx: number;
  ny: number;
  nz: number;
}

type TriVisitor = (ax: number, ay: number, az: number, bx: number, by: number, bz: number, cx: number, cy: number, cz: number) => void;

const CELL_SIZE = 4;
const cellOf = (v: number) => Math.floor(v / CELL_SIZE);
const cellKey = (ix: number, iz: number) => (ix + 32768) * 65536 + (iz + 32768);

let closestX = 0;
let closestY = 0;
let closestZ = 0;

/** Closest point on triangle abc to p (Ericson, Real-Time Collision Detection). Writes closestX/Y/Z. */
function closestOnTriangle(
  px: number, py: number, pz: number,
  ax: number, ay: number, az: number,
  bx: number, by: number, bz: number,
  cx: number, cy: number, cz: number,
): void {
  const abx = bx - ax, aby = by - ay, abz = bz - az;
  const acx = cx - ax, acy = cy - ay, acz = cz - az;
  const apx = px - ax, apy = py - ay, apz = pz - az;
  const d1 = abx * apx + aby * apy + abz * apz;
  const d2 = acx * apx + acy * apy + acz * apz;
  if (d1 <= 0 && d2 <= 0) { closestX = ax; closestY = ay; closestZ = az; return; }

  const bpx = px - bx, bpy = py - by, bpz = pz - bz;
  const d3 = abx * bpx + aby * bpy + abz * bpz;
  const d4 = acx * bpx + acy * bpy + acz * bpz;
  if (d3 >= 0 && d4 <= d3) { closestX = bx; closestY = by; closestZ = bz; return; }

  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) {
    const v = d1 / (d1 - d3);
    closestX = ax + abx * v; closestY = ay + aby * v; closestZ = az + abz * v;
    return;
  }

  const cpx = px - cx, cpy = py - cy, cpz = pz - cz;
  const d5 = abx * cpx + aby * cpy + abz * cpz;
  const d6 = acx * cpx + acy * cpy + acz * cpz;
  if (d6 >= 0 && d5 <= d6) { closestX = cx; closestY = cy; closestZ = cz; return; }

  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) {
    const w = d2 / (d2 - d6);
    closestX = ax + acx * w; closestY = ay + acy * w; closestZ = az + acz * w;
    return;
  }

  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
    const w = (d4 - d3) / (d4 - d3 + (d5 - d6));
    closestX = bx + (cx - bx) * w; closestY = by + (cy - by) * w; closestZ = bz + (cz - bz) * w;
    return;
  }

  const denom = 1 / (va + vb + vc);
  const v = vb * denom;
  const w = vc * denom;
  closestX = ax + abx * v + acx * w;
  closestY = ay + aby * v + acy * w;
  closestZ = az + abz * v + acz * w;
}

/**
 * Triangle soup built from `COL_` meshes, queried by the character controller and the camera.
 * Plain TypeScript with no engine dependency. Triangles are 9 numbers each (ax, ay, az, bx, ...).
 */
export class CollisionWorld {
  private readonly tris: number[] = [];
  private readonly grid = new Map<number, number[]>();
  private readonly dynamics = new Map<string, ArrayLike<number>>();
  private stamps = new Uint32Array(0);
  private stamp = 0;
  private readonly castTris: number[] = [];

  addStatic(triangles: ArrayLike<number>): void {
    for (let i = 0; i + 8 < triangles.length; i += 9) {
      const index = this.tris.length / 9;
      for (let j = 0; j < 9; j++) this.tris.push(triangles[i + j]!);
      const ax = triangles[i]!, az = triangles[i + 2]!;
      const bx = triangles[i + 3]!, bz = triangles[i + 5]!;
      const cx = triangles[i + 6]!, cz = triangles[i + 8]!;
      const minX = cellOf(Math.min(ax, bx, cx)), maxX = cellOf(Math.max(ax, bx, cx));
      const minZ = cellOf(Math.min(az, bz, cz)), maxZ = cellOf(Math.max(az, bz, cz));
      for (let ix = minX; ix <= maxX; ix++) {
        for (let iz = minZ; iz <= maxZ; iz++) {
          const key = cellKey(ix, iz);
          let cell = this.grid.get(key);
          if (!cell) {
            cell = [];
            this.grid.set(key, cell);
          }
          cell.push(index);
        }
      }
    }
    this.stamps = new Uint32Array(this.tris.length / 9);
    this.stamp = 0;
  }

  /** Replaces the triangles of a moving collider such as a door. Pass null to remove it. */
  setDynamic(id: string, triangles: ArrayLike<number> | null): void {
    if (triangles) this.dynamics.set(id, triangles);
    else this.dynamics.delete(id);
  }

  private visit(minX: number, maxX: number, minZ: number, maxZ: number, visitor: TriVisitor): void {
    const tris = this.tris;
    this.stamp++;
    for (let ix = cellOf(minX); ix <= cellOf(maxX); ix++) {
      for (let iz = cellOf(minZ); iz <= cellOf(maxZ); iz++) {
        const cell = this.grid.get(cellKey(ix, iz));
        if (!cell) continue;
        for (const index of cell) {
          if (this.stamps[index] === this.stamp) continue;
          this.stamps[index] = this.stamp;
          const i = index * 9;
          visitor(tris[i]!, tris[i + 1]!, tris[i + 2]!, tris[i + 3]!, tris[i + 4]!, tris[i + 5]!, tris[i + 6]!, tris[i + 7]!, tris[i + 8]!);
        }
      }
    }
    for (const t of this.dynamics.values()) {
      for (let i = 0; i + 8 < t.length; i += 9) {
        visitor(t[i]!, t[i + 1]!, t[i + 2]!, t[i + 3]!, t[i + 4]!, t[i + 5]!, t[i + 6]!, t[i + 7]!, t[i + 8]!);
      }
    }
  }

  /** Nearest hit along a unit direction, with the normal facing the ray. */
  raycast(ox: number, oy: number, oz: number, dx: number, dy: number, dz: number, maxDistance: number): RayHit | null {
    const endX = ox + dx * maxDistance;
    const endZ = oz + dz * maxDistance;
    let bestT = maxDistance;
    let found = false;
    let nx = 0, ny = 0, nz = 0;

    this.visit(Math.min(ox, endX), Math.max(ox, endX), Math.min(oz, endZ), Math.max(oz, endZ), (ax, ay, az, bx, by, bz, cx, cy, cz) => {
      const e1x = bx - ax, e1y = by - ay, e1z = bz - az;
      const e2x = cx - ax, e2y = cy - ay, e2z = cz - az;
      const px = dy * e2z - dz * e2y;
      const py = dz * e2x - dx * e2z;
      const pz = dx * e2y - dy * e2x;
      const det = e1x * px + e1y * py + e1z * pz;
      if (Math.abs(det) < 1e-9) return;
      const inv = 1 / det;
      const tx = ox - ax, ty = oy - ay, tz = oz - az;
      const u = (tx * px + ty * py + tz * pz) * inv;
      if (u < 0 || u > 1) return;
      const qx = ty * e1z - tz * e1y;
      const qy = tz * e1x - tx * e1z;
      const qz = tx * e1y - ty * e1x;
      const v = (dx * qx + dy * qy + dz * qz) * inv;
      if (v < 0 || u + v > 1) return;
      const t = (e2x * qx + e2y * qy + e2z * qz) * inv;
      if (t < 0 || t >= bestT) return;
      bestT = t;
      found = true;
      nx = e1y * e2z - e1z * e2y;
      ny = e1z * e2x - e1x * e2z;
      nz = e1x * e2y - e1y * e2x;
    });

    if (!found) return null;
    const length = Math.hypot(nx, ny, nz) || 1;
    const facing = nx * dx + ny * dy + nz * dz > 0 ? -1 : 1;
    return { distance: bestT, nx: (nx / length) * facing, ny: (ny / length) * facing, nz: (nz / length) * facing };
  }

  /**
   * Farthest distance a sphere can travel along a unit direction before touching geometry.
   * Sphere tracing never steps farther than the clearance, so thin walls can't be skipped.
   */
  sphereCast(ox: number, oy: number, oz: number, dx: number, dy: number, dz: number, maxDistance: number, radius: number): number {
    const endX = ox + dx * maxDistance;
    const endZ = oz + dz * maxDistance;
    const near = this.castTris;
    near.length = 0;
    this.visit(Math.min(ox, endX) - radius, Math.max(ox, endX) + radius, Math.min(oz, endZ) - radius, Math.max(oz, endZ) + radius, (ax, ay, az, bx, by, bz, cx, cy, cz) => {
      near.push(ax, ay, az, bx, by, bz, cx, cy, cz);
    });

    let t = 0;
    for (let step = 0; step < 32; step++) {
      const px = ox + dx * t, py = oy + dy * t, pz = oz + dz * t;
      let nearestSq = Infinity;
      for (let i = 0; i < near.length; i += 9) {
        closestOnTriangle(px, py, pz, near[i]!, near[i + 1]!, near[i + 2]!, near[i + 3]!, near[i + 4]!, near[i + 5]!, near[i + 6]!, near[i + 7]!, near[i + 8]!);
        const ex = closestX - px, ey = closestY - py, ez = closestZ - pz;
        const distanceSq = ex * ex + ey * ey + ez * ez;
        if (distanceSq < nearestSq) nearestSq = distanceSq;
      }
      const clearance = Math.sqrt(nearestSq);
      if (clearance <= radius + 1e-3) return t;
      t += Math.max(clearance - radius, 0.02);
      if (t >= maxDistance) return maxDistance;
    }
    return Math.min(t, maxDistance);
  }

  /**
   * Pushes a vertical capsule axis out of nearby triangles, horizontally only: height belongs to
   * the ground probe. Returns the number of contacts and writes the result to `out`.
   */
  pushOutCapsule(x: number, z: number, bottomY: number, topY: number, radius: number, out: { x: number; z: number }): number {
    let contacts = 0;
    this.visit(x - radius, x + radius, z - radius, z + radius, (ax, ay, az, bx, by, bz, cx, cy, cz) => {
      // Alternating projection between the axis and the triangle finds their closest pair.
      let y = (bottomY + topY) / 2;
      for (let i = 0; i < 3; i++) {
        closestOnTriangle(x, y, z, ax, ay, az, bx, by, bz, cx, cy, cz);
        y = Math.min(topY, Math.max(bottomY, closestY));
      }
      closestOnTriangle(x, y, z, ax, ay, az, bx, by, bz, cx, cy, cz);
      const ex = x - closestX, ey = y - closestY, ez = z - closestZ;
      const distance = Math.sqrt(ex * ex + ey * ey + ez * ez);
      if (distance >= radius) return;
      const horizontal = Math.hypot(ex, ez);
      if (horizontal < 1e-4) return;
      // Move just far enough along the horizontal direction to clear the contact point.
      const needed = Math.sqrt(radius * radius - ey * ey) - horizontal;
      if (needed <= 0) return;
      x += (ex / horizontal) * needed;
      z += (ez / horizontal) * needed;
      contacts++;
    });
    out.x = x;
    out.z = z;
    return contacts;
  }
}
