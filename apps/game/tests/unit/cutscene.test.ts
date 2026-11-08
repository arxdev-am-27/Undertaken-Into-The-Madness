import { describe, expect, it } from 'vitest';
import aPoorWelcome from '@undertaken/shared/data/cutscenes/a_poor_welcome.json';
import { evaluateShot, parseCutscene } from '../../src/core/Cutscene';

const cutscene = parseCutscene(aPoorWelcome);

const shot = parseCutscene({
  id: 't', title: 't',
  shots: [{
    location: 'x', duration: 10, fadeIn: 2, fadeOut: 2,
    camera: { from: [0, 0, 0], to: [10, 0, 0], lookFrom: [0, 0, 5], lookTo: [0, 0, 5] },
    actors: { a: { from: [0, 0, 0], to: [0, 0, 4], clip: 'walk', then: 'idle', moveEnd: 4, faces: [5, 4] } },
    lines: [{ at: 1, until: 3, text: 'first' }, { at: 5, until: 6, speaker: 'B', text: 'second' }],
  }],
}).shots[0]!;

describe('evaluateShot', () => {
  it('eases the camera between its two ends', () => {
    expect(evaluateShot(shot, 0).position[0]).toBe(0);
    expect(evaluateShot(shot, 5).position[0]).toBeCloseTo(5);
    expect(evaluateShot(shot, 10).position[0]).toBe(10);
  });

  it('walks an actor, then changes clip and turns to face its mark', () => {
    const walking = evaluateShot(shot, 2).actors['a']!;
    expect(walking.position[2]).toBeCloseTo(2);
    expect(walking.clip).toBe('walk');
    expect(walking.heading).toBeCloseTo(0);
    const arrived = evaluateShot(shot, 6).actors['a']!;
    expect(arrived.position[2]).toBe(4);
    expect(arrived.clip).toBe('idle');
    expect(arrived.heading).toBeCloseTo(Math.PI / 2);
  });

  it('shows a line only during its window', () => {
    expect(evaluateShot(shot, 0.5).line).toBeNull();
    expect(evaluateShot(shot, 2).line?.text).toBe('first');
    expect(evaluateShot(shot, 4).line).toBeNull();
    expect(evaluateShot(shot, 5.5).line?.speaker).toBe('B');
  });

  it('fades in and out', () => {
    expect(evaluateShot(shot, 0).fade).toBe(1);
    expect(evaluateShot(shot, 1).fade).toBeCloseTo(.5);
    expect(evaluateShot(shot, 5).fade).toBe(0);
    expect(evaluateShot(shot, 10).fade).toBe(1);
  });
});

describe('Mission 01 cutscene data', () => {
  const words = JSON.stringify(aPoorWelcome);

  it('keeps every line on screen long enough to read and inside its shot', () => {
    for (const s of cutscene.shots) {
      for (const line of s.lines) {
        const seconds = line.until - line.at;
        expect(line.until).toBeLessThanOrEqual(s.duration);
        expect(line.text.split(' ').length / seconds).toBeLessThan(3.6);
      }
    }
  });

  it('never overlaps two captions', () => {
    for (const s of cutscene.shots) {
      for (let i = 1; i < s.lines.length; i++) expect(s.lines[i]!.at).toBeGreaterThanOrEqual(s.lines[i - 1]!.until);
    }
  });

  it('holds to the narrative canon', () => {
    expect(words).not.toMatch(/\bheat\b/i);
    expect(words).not.toMatch(/murder|killed|Imp\b/i);
  });
});

describe('opening credits', () => {
  const cutscene = parseCutscene(aPoorWelcome);
  const credits = cutscene.shots.flatMap((shot) => shot.credits);

  it('names the studio and credits Poe', () => {
    expect(credits.map(({ name }) => name)).toEqual(expect.arrayContaining(['An Arx Labz Production', 'Edgar Allan Poe', 'Anderson C. Marcano']));
  });

  it('gives each credit time to be read, inside its shot', () => {
    for (const shot of cutscene.shots) {
      for (const { at, until } of shot.credits) {
        expect(until - at).toBeGreaterThanOrEqual(2.2);
        expect(until).toBeLessThanOrEqual(shot.duration);
      }
    }
  });
});
