import type { GameState } from '@undertaken/shared';
import { migrations, saveFile, SCHEMA_VERSION } from './SaveSchema';
import type { SaveFile } from './SaveSchema';
import type { SaveStore } from './SaveStore';

export const SLOTS = ['slot_1', 'slot_2', 'slot_3'] as const;
const AUTOSAVES = ['auto_a', 'auto_b'] as const;
const QUARANTINE = 'quarantine:';

export interface SaveEntry {
  slot: string;
  file: SaveFile;
}

export interface Quarantined {
  key: string;
  text: string;
}

function migrate(raw: Record<string, unknown>): Record<string, unknown> {
  let file = raw;
  for (let version = Number(file.schemaVersion); version < SCHEMA_VERSION; version++) {
    const step = migrations[version];
    if (!step) throw new Error(`No migration from schema ${version}`);
    file = { ...step(file), schemaVersion: version + 1 };
  }
  return file;
}

/** Parses, migrates and validates, or throws. */
export function readSave(text: string): SaveFile {
  const file = saveFile.parse(migrate(JSON.parse(text) as Record<string, unknown>)) as SaveFile;
  if (file.schemaVersion !== SCHEMA_VERSION) throw new Error(`Save is from a newer game: schema ${file.schemaVersion}`);
  return file;
}

export class SaveManager {
  private autosaving: Promise<unknown> = Promise.resolve();

  constructor(private readonly store: SaveStore, private readonly now: () => Date = () => new Date()) {}

  private encode(state: GameState): string {
    const file: SaveFile = { schemaVersion: SCHEMA_VERSION, contentVersion: state.contentVersion, savedAt: this.now().toISOString(), state };
    return JSON.stringify(file);
  }

  /** Writes beside the slot, proves the copy reads back, and only then swaps it in. */
  private async write(slot: string, text: string): Promise<void> {
    const temp = `${slot}.tmp`;
    await this.store.put(temp, text);
    readSave((await this.store.get(temp)) ?? '');
    await this.store.put(slot, text);
    await this.store.remove(temp);
  }

  save(slot: string, state: GameState): Promise<void> {
    return this.write(slot, this.encode(state));
  }

  /** Always the older of the pair, so a bad write can't take the only good save with it. One at a time, or two could pick the same slot. */
  autosave(state: GameState): Promise<string> {
    const text = this.encode(state);
    const run = this.autosaving.catch(() => undefined).then(async () => {
      const [a, b] = await Promise.all(AUTOSAVES.map((slot) => this.peek(slot)));
      const slot = !a ? AUTOSAVES[0] : !b ? AUTOSAVES[1] : a.savedAt <= b.savedAt ? AUTOSAVES[0] : AUTOSAVES[1];
      await this.write(slot, text);
      return slot;
    });
    this.autosaving = run;
    return run;
  }

  /** Null for an empty slot. A save that can't be read is set aside, never deleted, and never blocks anything. */
  private async peek(slot: string): Promise<SaveFile | null> {
    const text = await this.store.get(slot);
    if (text === null) return null;
    try {
      return readSave(text);
    } catch {
      await this.store.put(`${QUARANTINE}${slot}:${this.now().toISOString()}`, text);
      await this.store.remove(slot);
      return null;
    }
  }

  load(slot: string): Promise<SaveFile | null> {
    return this.peek(slot);
  }

  /** Every readable save, newest first. */
  async list(): Promise<SaveEntry[]> {
    const entries: SaveEntry[] = [];
    for (const slot of [...AUTOSAVES, ...SLOTS]) {
      const file = await this.peek(slot);
      if (file) entries.push({ slot, file });
    }
    return entries.sort((a, b) => b.file.savedAt.localeCompare(a.file.savedAt));
  }

  async newest(): Promise<SaveEntry | null> {
    return (await this.list())[0] ?? null;
  }

  async quarantined(): Promise<Quarantined[]> {
    const keys = (await this.store.keys()).filter((key) => key.startsWith(QUARANTINE));
    return Promise.all(keys.map(async (key) => ({ key, text: (await this.store.get(key)) ?? '' })));
  }

  /** Throws on anything that isn't a good save, leaving the slot as it was. */
  async importText(slot: string, text: string): Promise<void> {
    readSave(text);
    await this.write(slot, text);
  }

  async exportText(slot: string): Promise<string | null> {
    return this.store.get(slot);
  }
}
