/**
 * New Providence as zones, the same streets walked and driven, each loaded on its own with a loading screen between.
 * You pass through a zone to reach the next (the owner's map, 2026-11-08):
 *
 *   Ashworth Grounds - Blackwater Hill - the Docks
 *                            |
 *                      the Old Quarter - Merchants Row - College Hill
 *
 * Every street end runs on into fog. Walking or driving into it asks whether to go on, and the next zone shows blurred
 * through the fog. Positions here are game space (Blender x and y negated); the Blender builders put the matching
 * spawns and street ends in place.
 */

export type District = 'old_quarter' | 'merchants_row' | 'college_hill' | 'docks' | 'blackwater_hill' | 'ashworth_grounds';

export const ZONE_NAMES: Record<District, string> = {
  old_quarter: 'The Old Quarter',
  merchants_row: 'Merchants Row',
  college_hill: 'College Hill',
  docks: 'The Docks',
  blackwater_hill: 'Blackwater Hill',
  ashworth_grounds: 'Ashworth Grounds',
};

export interface Edge {
  /** Which way the street leaves: crossing past `at` along this axis and sign loads `to`. */
  axis: 'x' | 'z';
  sign: 1 | -1;
  at: number;
  to: District;
  /** The street's centre line on the other axis, for steering and for hanging the fog's view of the next zone. */
  lane: number;
  /** How wide the street is there, kerb line to kerb line of its buildings. */
  width: number;
}

export interface RoadStop {
  id: 'home' | 'st_ambrose' | 'college' | 'docks' | 'morgue';
  name: string;
  x: number;
  z: number;
  /** Which way the hearse faces when it sets off from here, or is left here. */
  heading: number;
  prompt: string;
}

export interface Road {
  edges: Edge[];
  stops: RoadStop[];
  /** Spawns for people and the hearse arriving from each neighbour: heading is into the zone. */
  arrivals: Partial<Record<District, { heading: number }>>;
}

export const ROADS: Record<District, Road> = {
  old_quarter: {
    edges: [
      { axis: 'z', sign: 1, at: 58, to: 'merchants_row', lane: 0, width: 10.8 },
      // Wharf Lane, east past Kovar & Sons, climbs to Blackwater Hill.
      { axis: 'x', sign: -1, at: -64, to: 'blackwater_hill', lane: -13.4, width: 10.8 },
    ],
    stops: [
      { id: 'home', name: 'Kovar & Sons', x: -1.9, z: 7.75, heading: Math.PI, prompt: 'Back into the garage' },
      { id: 'st_ambrose', name: 'St. Ambrose', x: -1.9, z: -31.5, heading: 0, prompt: 'Stop by the side gate of St. Ambrose' },
      // The City Morgue, down Hill Road: its back door, for the unclaimed dead.
      { id: 'morgue', name: 'City Morgue', x: 44, z: 9.6, heading: Math.PI / 2, prompt: 'Knock at the morgue\'s back door' },
    ],
    arrivals: { merchants_row: { heading: Math.PI }, blackwater_hill: { heading: Math.PI / 2 } },
  },
  merchants_row: {
    edges: [
      { axis: 'z', sign: -1, at: -58, to: 'old_quarter', lane: 0, width: 10.8 },
      { axis: 'z', sign: 1, at: 58, to: 'college_hill', lane: 0, width: 10.8 },
    ],
    stops: [],
    arrivals: { old_quarter: { heading: 0 }, college_hill: { heading: Math.PI } },
  },
  college_hill: {
    edges: [{ axis: 'z', sign: -1, at: -58, to: 'merchants_row', lane: 0, width: 10.8 }],
    stops: [{ id: 'college', name: 'Ashcombe', x: -1.9, z: 0, heading: Math.PI, prompt: 'Pull round to the college\'s back door' }],
    arrivals: { merchants_row: { heading: 0 } },
  },
  docks: {
    edges: [{ axis: 'z', sign: 1, at: 58, to: 'blackwater_hill', lane: -1, width: 20 }],
    stops: [{ id: 'docks', name: 'The Docks', x: -3, z: 36, heading: Math.PI, prompt: 'Stop on the quay' }],
    arrivals: { blackwater_hill: { heading: Math.PI } },
  },
  blackwater_hill: {
    edges: [
      { axis: 'z', sign: 1, at: 62, to: 'old_quarter', lane: 0, width: 15 },
      // Harbour Road, west off the avenue, down to the water.
      { axis: 'x', sign: 1, at: 66, to: 'docks', lane: 29, width: 10 },
      { axis: 'z', sign: -1, at: -62, to: 'ashworth_grounds', lane: 0, width: 15 },
    ],
    stops: [],
    arrivals: { old_quarter: { heading: Math.PI }, docks: { heading: -Math.PI / 2 }, ashworth_grounds: { heading: 0 } },
  },
  ashworth_grounds: {
    edges: [{ axis: 'z', sign: 1, at: 62, to: 'blackwater_hill', lane: 0, width: 12 }],
    stops: [],
    arrivals: { blackwater_hill: { heading: Math.PI } },
  },
};

export const isStreet = (location: string): location is District => location in ROADS;

/** The edge crossed by a step to (x, z), if any. */
export function edgeCrossed(district: District, x: number, z: number): Edge | null {
  return ROADS[district].edges.find((edge) => (edge.axis === 'x' ? x : z) * edge.sign > edge.at * edge.sign) ?? null;
}

/** Where a stop of the hearse's lies. */
export function stopDistrict(id: RoadStop['id']): District {
  for (const [district, road] of Object.entries(ROADS) as [District, Road][]) if (road.stops.some((stop) => stop.id === id)) return district;
  return 'old_quarter';
}

/** The zones to pass through, in order, from one to another: the shortest way through the map. */
export function routeBetween(from: District, to: District): District[] {
  const previous = new Map<District, District | null>([[from, null]]);
  const queue: District[] = [from];
  while (queue.length) {
    const here = queue.shift()!;
    if (here === to) break;
    for (const { to: next } of ROADS[here].edges) {
      if (previous.has(next)) continue;
      previous.set(next, here);
      queue.push(next);
    }
  }
  if (!previous.has(to)) return [];
  const route: District[] = [];
  for (let at: District | null = to; at; at = previous.get(at) ?? null) route.unshift(at);
  return route;
}

/** The first street end to take on the way from one zone to another. */
export function wayTo(from: District, to: District): Edge | null {
  const next = routeBetween(from, to)[1];
  return next ? ROADS[from].edges.find((edge) => edge.to === next) ?? null : null;
}

/** A point at an edge, on its street's centre line, to steer for. */
export function edgePoint(edge: Edge): { x: number; z: number } {
  return edge.axis === 'z' ? { x: edge.lane, z: edge.at } : { x: edge.at, z: edge.lane };
}

/** Arrival spawn names in the zone builders. */
export const arrivalSpawn = (from: string, driving: boolean) => `SPAWN_${driving ? 'from' : 'walk'}_${from}`;

/** Where the hearse stands when it's out: on the street of one zone. */
export interface Spot {
  location: District;
  x: number;
  z: number;
  heading: number;
}
