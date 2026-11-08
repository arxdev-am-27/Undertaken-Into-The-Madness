import { describe, expect, it } from 'vitest';
import { isNewer, latestVersion } from '../../src/core/Version';
import { bindKey, parseSettings } from '../../src/core/Settings';
import { newGameState } from '../../src/core/State';
import { readSave, SaveManager } from '../../src/save/SaveManager';
import { MemoryStore } from '../../src/save/SaveStore';

function manager() {
  let tick = 0;
  const store = new MemoryStore();
  return { store, saves: new SaveManager(store, () => new Date(Date.UTC(1898, 9, 3, 0, 0, tick++))) };
}

const game = (money = 7) => ({ ...newGameState('test', 7), money });

describe('saves', () => {
  it('round-trips the whole state', async () => {
    const { saves } = manager();
    const state = game(99);
    await saves.save('slot_1', state);
    expect((await saves.load('slot_1'))?.state).toEqual(state);
  });

  it('alternates the autosave pair, always overwriting the older', async () => {
    const { saves } = manager();
    expect(await saves.autosave(game(1))).toBe('auto_a');
    expect(await saves.autosave(game(2))).toBe('auto_b');
    expect(await saves.autosave(game(3))).toBe('auto_a');
    expect(await saves.autosave(game(4))).toBe('auto_b');
    expect((await saves.newest())?.file.state.money).toBe(4);
  });

  it('never lets a bad autosave take the last good one', async () => {
    const { saves, store } = manager();
    await saves.autosave(game(1));
    await store.put('auto_b', '{ broken');
    expect((await saves.newest())?.file.state.money).toBe(1);
    await saves.autosave(game(2));
    expect((await saves.list()).map(({ file }) => file.state.money)).toEqual([2, 1]);
  });

  it('quarantines a corrupt save without deleting it or blocking the rest', async () => {
    const { saves, store } = manager();
    await saves.save('slot_2', game(5));
    await store.put('slot_1', 'not json');
    expect((await saves.list()).map(({ slot }) => slot)).toEqual(['slot_2']);
    expect((await store.get('slot_1'))).toBeNull();
    expect((await saves.quarantined()).map(({ text }) => text)).toEqual(['not json']);
  });

  it('survives a crash halfway through a write', async () => {
    const { saves, store } = manager();
    await saves.save('slot_1', game(5));
    await store.put('slot_1.tmp', '{ half a fi');
    expect((await saves.load('slot_1'))?.state.money).toBe(5);
  });

  it('rejects a bad import and leaves the slot alone', async () => {
    const { saves } = manager();
    await saves.save('slot_1', game(5));
    await expect(saves.importText('slot_1', '{"schemaVersion":1}')).rejects.toThrow();
    expect((await saves.load('slot_1'))?.state.money).toBe(5);
  });

  it('exports text that imports elsewhere', async () => {
    const { saves } = manager();
    await saves.save('slot_1', game(5));
    const other = manager().saves;
    await other.importText('slot_3', (await saves.exportText('slot_1'))!);
    expect((await other.load('slot_3'))?.state.money).toBe(5);
  });

  it('refuses a save from a newer game', () => {
    const text = JSON.stringify({ schemaVersion: 99, contentVersion: '9', savedAt: 'x', state: game() });
    expect(() => readSave(text)).toThrow();
  });
});

describe('version check', () => {
  it('compares versions by number, not as text', () => {
    expect(isNewer('0.1.10', '0.1.9')).toBe(true);
    expect(isNewer('0.2.0', '0.1.9')).toBe(true);
    expect(isNewer('0.1.0', '0.1.0')).toBe(false);
    expect(isNewer('0.0.9', '0.1.0')).toBe(false);
  });

  it('treats no address as nothing to report', async () => {
    expect(await latestVersion('')).toBeNull();
  });
});

describe('autosaves at the same moment', () => {
  it('take turns, so neither overwrites the other', async () => {
    const { saves } = manager();
    await Promise.all([saves.autosave(game(1)), saves.autosave(game(2))]);
    expect((await saves.list()).map(({ file }) => file.state.money).sort()).toEqual([1, 2]);
  });
});

describe('settings', () => {
  it('falls back to the defaults on anything unreadable', () => {
    expect(parseSettings('garbage').sfx).toBe(1);
    expect(parseSettings(null).reduceMotion).toBe(false);
    expect(parseSettings('{"sfx":9}').sfx).toBe(1);
  });

  it('keeps what it can read', () => {
    expect(parseSettings('{"sfx":0.5,"reduceFlashes":true}')).toMatchObject({ sfx: 0.5, reduceFlashes: true });
  });

  it('swaps keys rather than leaving one action without any', () => {
    const current = parseSettings(null);
    bindKey(current, 'attack', 'KeyE');
    expect(current.keys.attack).toBe('KeyE');
    expect(current.keys.interact).toBe('KeyJ');
  });
});
