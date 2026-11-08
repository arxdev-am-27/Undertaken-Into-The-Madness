import { describe, expect, it } from 'vitest';
import type { GameState } from '@undertaken/shared';
import { newGameState } from '../../src/core/State';
import { checkChance, Conversation, scripts } from '../../src/story/Dialogue';
import { currentStep, missions, nextStep, wants } from '../../src/story/Missions';

const state = (): GameState => newGameState('test', 1);

function play(id: string, game: GameState, pick = 0): string[] {
  const conversation = new Conversation(scripts[id]!, game, () => 0);
  const seen: string[] = [];
  for (let guard = 0; guard < 80 && !conversation.finished; guard++) {
    seen.push(conversation.text);
    if (conversation.choices.length > 0) conversation.choose(Math.min(pick, conversation.choices.length - 1));
    else conversation.advance();
  }
  expect(conversation.finished).toBe(true);
  return seen;
}

describe('dialogue', () => {
  it('every script reaches an end down every first, second and third choice', () => {
    for (const id of Object.keys(scripts)) for (const pick of [0, 1, 2]) play(id, state(), pick);
  });

  it('every link points at a node that exists', () => {
    for (const script of Object.values(scripts)) {
      for (const node of Object.values(script.nodes)) {
        const links = [node.next, ...(node.choices ?? []).flatMap(({ next, check }) => [next, check?.pass, check?.fail])];
        for (const link of links) if (link) expect(script.nodes).toHaveProperty([link]);
        expect(node.next || node.end || node.choices?.length).toBeTruthy();
      }
    }
  });

  it('branches on what was chosen before', () => {
    const refused = state();
    refused.flags.push('refused_wren');
    expect(play('tobias_pushes', refused)[0]).toContain('I refused him');
    expect(play('tobias_pushes', state())[0]).toContain('He knew about your hearse');
  });

  it('a hood gets a wary opening, and makes a story harder to believe', () => {
    const game = state();
    expect(play('hale_first', game)[0]).not.toContain('writes something down');
    game.hooded = true;
    expect(play('hale_first', game)[0]).toContain('writes something down');
    expect(checkChance(0.8, game)).toBeCloseTo(0.4);
    game.hooded = false;
    expect(checkChance(0.8, game)).toBe(0.8);
  });

  it('checks fail on a bad roll', () => {
    const conversation = new Conversation(scripts.hale_first!, state(), () => 0.95);
    conversation.advance();
    conversation.advance();
    conversation.choose(0);
    expect(conversation.text).toContain('Your boots have seen more than a book');
  });

  it('keeps to the book\'s word for the law', () => {
    const all = JSON.stringify(scripts);
    expect(all).not.toMatch(/\bHeat\b/);
  });
});

describe('missions', () => {
  it('runs from the arrival through to the first tuition, in order', () => {
    const game = state();
    const seen: string[] = [];
    for (let guard = 0; guard < 40 && game.story; guard++) {
      seen.push(currentStep(game)!.until);
      nextStep(game);
    }
    expect(game.story).toBeNull();
    expect(seen.indexOf('lecture:attended')).toBeGreaterThan(-1);
    expect(seen.indexOf('lecture:attended')).toBeLessThan(seen.indexOf('use:wren_door'));
    expect(seen.indexOf('night:ended')).toBeLessThan(seen.indexOf('sold'));
    expect(seen.indexOf('sold')).toBeLessThan(seen.indexOf('tuition:paid'));
    expect(missions.map(({ id }) => game.missions[id])).toEqual(expect.arrayContaining(['done']));
  });

  it('says which uses belong to the story', () => {
    const game = state();
    expect(wants(game, 'use:bed')).toBe(true);
    expect(wants(game, 'use:bursar')).toBe(false);
  });

  it('every step\'s dialogue exists', () => {
    for (const mission of missions) for (const { dialogue } of mission.steps) if (dialogue) expect(scripts).toHaveProperty([dialogue]);
  });
});
