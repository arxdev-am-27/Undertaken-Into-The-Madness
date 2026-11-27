import { describe, expect, it } from 'vitest';
import { ROADS, edgeCrossed, routeBetween, wayTo } from '../../src/vehicles/Roads';
import type { District } from '../../src/vehicles/Roads';

const zones = Object.keys(ROADS) as District[];

describe('the map of New Providence', () => {
  it('follows the owner\'s zones: each joined only to its neighbours, both ways', () => {
    const joins = (zone: District) => ROADS[zone].edges.map((edge) => edge.to).sort();
    expect(joins('ashworth_grounds')).toEqual(['blackwater_hill']);
    expect(joins('blackwater_hill')).toEqual(['ashworth_grounds', 'docks', 'old_quarter']);
    expect(joins('docks')).toEqual(['blackwater_hill']);
    expect(joins('old_quarter')).toEqual(['blackwater_hill', 'merchants_row']);
    expect(joins('merchants_row')).toEqual(['college_hill', 'old_quarter']);
    expect(joins('college_hill')).toEqual(['merchants_row']);
    for (const zone of zones) {
      for (const { to } of ROADS[zone].edges) {
        expect(ROADS[to].edges.some((edge) => edge.to === zone)).toBe(true);
        // Arriving from a neighbour has a way in.
        expect(ROADS[to].arrivals[zone]).toBeDefined();
      }
    }
  });

  it('goes through each zone in turn to reach the next', () => {
    expect(routeBetween('college_hill', 'old_quarter')).toEqual(['college_hill', 'merchants_row', 'old_quarter']);
    expect(routeBetween('old_quarter', 'docks')).toEqual(['old_quarter', 'blackwater_hill', 'docks']);
    expect(routeBetween('college_hill', 'ashworth_grounds')).toEqual(['college_hill', 'merchants_row', 'old_quarter', 'blackwater_hill', 'ashworth_grounds']);
    expect(wayTo('college_hill', 'old_quarter')?.to).toBe('merchants_row');
    expect(wayTo('docks', 'docks')).toBeNull();
    for (const a of zones) for (const b of zones) expect(routeBetween(a, b).length).toBeGreaterThan(0);
  });

  it('asks only past the fog at a street end, not before it', () => {
    expect(edgeCrossed('old_quarter', 0, 57)).toBeNull();
    expect(edgeCrossed('old_quarter', 0, 59)?.to).toBe('merchants_row');
    expect(edgeCrossed('old_quarter', -65, -13)?.to).toBe('blackwater_hill');
    expect(edgeCrossed('blackwater_hill', 67, 29)?.to).toBe('docks');
  });
});
