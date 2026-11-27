import { describe, expect, it } from 'vitest';
import { newGameState } from '../../src/core/State';
import { CONTROLS } from '../../src/ui/ControlsScreen';
import { complete, errandNotes, errandStage, meet, redeem } from '../../src/systems/Errands';
import { examScene, firstLectureScene, lectureScene, readingTime, sceneFor } from '../../src/story/scenes';
import { answerInLecture, examData, sitExam } from '../../src/systems/Exam';
import { lectures } from '../../src/systems/Society';
import { onTier, theatreCrowd, courtyardCrowd } from '../../src/world/crowds';
import guides from '@undertaken/shared/data/guides.json';
import dialogue from '@undertaken/shared/data/dialogue.json';

describe('lectures as cutscenes', () => {
  const all = [...lectures.flatMap((lecture) => [lectureScene(lecture, true), lectureScene(lecture, false)]), firstLectureScene(), examScene(7, 1, true), examScene(7, 1, false), sceneFor('pike_meet', newGameState('t', 1)), sceneFor('pike_thanks', newGameState('t', 1))];

  it('keeps every caption on screen long enough to read, inside its shot, one at a time', () => {
    for (const scene of all) {
      for (const shot of scene.shots) {
        for (const [i, line] of shot.lines.entries()) {
          expect(line.until).toBeLessThanOrEqual(shot.duration);
          expect(line.text.split(' ').length / (line.until - line.at)).toBeLessThan(3.6);
          if (i > 0) expect(line.at).toBeGreaterThanOrEqual(shot.lines[i - 1]!.until);
        }
      }
    }
    expect(readingTime('one two')).toBe(3);
  });

  it('has Anselm answer Dr. Wren himself: right if he studied and slept, wrong if not, with nothing to choose on screen', () => {
    const lecture = lectures[0]!;
    const said = (ready: boolean) => lectureScene(lecture, ready).shots.flatMap((shot) => shot.lines).filter((line) => line.speaker === 'ANSELM').map((line) => line.text);
    expect(said(true)).toEqual([lecture.question.right]);
    expect(said(false)).toEqual([lecture.question.wrong]);
    expect(firstLectureScene().shots.flatMap((shot) => shot.lines).some((line) => line.speaker === 'ANSELM' && line.text.includes('Anselm Kovary'))).toBe(true);

    const state = newGameState('t', 1);
    const grades = state.grades;
    state.studied = true;
    state.tired = false;
    expect(answerInLecture(state)).toBe(true);
    expect(state.grades).toBe(grades + examData.lecture.right);
    // The night's study is spent: the next lecture needs another.
    expect(answerInLecture(state)).toBe(false);
    expect(state.grades).toBe(grades + examData.lecture.right - examData.lecture.wrong);
    state.studied = true;
    state.tired = true;
    expect(sitExam(state)).toBe(false);
    expect(state.examsSat).toContain(state.calendar.term);
  });

  it('fills the theatre, and gives each day its own subject', () => {
    expect(all.every((scene) => scene.crowd)).toBe(true);
    expect(new Set(lectures.map(({ title }) => title)).size).toBe(lectures.length);
    expect(sceneFor('lecture', { ...newGameState('t', 1), calendar: { ...newGameState('t', 1).calendar, day: 2 } }).title).toBe(lectures[1]!.title);
  });

  it('stands the students on the tiers, facing the table', () => {
    const crowd = theatreCrowd();
    expect(crowd.length).toBeGreaterThanOrEqual(10);
    for (const person of crowd) {
      const toTable = Math.atan2(10 - person.x, -9 - person.z);
      expect(Math.abs(Math.atan2(Math.sin(toTable - person.heading), Math.cos(toTable - person.heading)))).toBeLessThan(1e-6);
      expect(person.y).toBeGreaterThan(0.4);
    }
    const front = onTier(0, Math.PI);
    expect(Math.hypot(front.x - 10, front.z + 9)).toBeCloseTo(3.55);
    expect(courtyardCrowd('night')).toEqual([]);
  });
});

describe('Edmund Pike and his father\'s saw', () => {
  it('runs from meeting him to the saw, paying Marsh\'s on the way', () => {
    const state = newGameState('t', 1);
    state.money = 5;
    expect(errandStage(state, 'bone_saw')).toBe('unmet');
    meet(state, 'bone_saw');
    expect(errandStage(state, 'bone_saw')).toBe('met');
    expect(redeem(state, 'bone_saw')).toBe(false);
    state.flags.push('pike_asked');
    expect(errandNotes(state)[0]).toContain('Marsh');
    expect(redeem(state, 'bone_saw')).toBe(true);
    expect(state.money).toBe(3);
    expect(complete(state, 'bone_saw')).toBe(true);
    expect(state.inventory).toContain('saw');
    expect(errandStage(state, 'bone_saw')).toBe('done');
    expect(complete(state, 'bone_saw')).toBe(false);
  });

  it('won\'t redeem the case without the money', () => {
    const state = newGameState('t', 1);
    state.money = 1;
    state.flags.push('pike_met', 'pike_asked');
    expect(redeem(state, 'bone_saw')).toBe(false);
    expect(state.money).toBe(1);
  });

  it('lets him be accepted or turned down', () => {
    const ask = (dialogue as Record<string, { nodes: Record<string, { choices?: { set?: string[] }[] }> }>).pike_ask!;
    const choices = ask.nodes.n0!.choices!;
    expect(choices.some((choice) => choice.set?.includes('pike_asked'))).toBe(true);
    expect(choices.some((choice) => !choice.set)).toBe(true);
  });
});

describe('Tobias\'s card', () => {
  it('explains every button on the screen and every gauge, with an icon each', () => {
    const names = CONTROLS.flatMap(({ rows }) => rows.map((row) => row.name));
    for (const name of ['Use', 'Dodge', 'Ledger', 'Hood', 'Strike', 'Heavy', 'Guard', 'Lock', 'Swap', 'Crouch', 'Lantern', 'Brake', 'False floor', 'Health', 'Madness', 'Suspicion']) expect(names).toContain(name);
    expect(CONTROLS.every(({ rows }) => rows.every((row) => row.icon && row.what.length > 10))).toBe(true);
  });

  it('is handed over by Tobias the first time Anselm is in the parlor', () => {
    expect(guides[0]).toMatchObject({ id: 'guide_controls', on: 'enter:kovar_parlor', opens: 'controls' });
    expect((dialogue as Record<string, unknown>).guide_controls).toBeDefined();
  });
});
