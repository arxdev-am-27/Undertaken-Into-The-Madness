import { z } from 'zod';

const KEY = 'undertaken.settings';

export const DEFAULT_KEYS = {
  forward: 'KeyW',
  back: 'KeyS',
  left: 'KeyA',
  right: 'KeyD',
  sprint: 'ShiftLeft',
  interact: 'KeyE',
  dodge: 'Space',
  attack: 'KeyJ',
  heavy: 'KeyK',
  guard: 'KeyQ',
  lockOn: 'Tab',
  swapWeapon: 'KeyR',
  crouch: 'KeyC',
  lantern: 'KeyL',
  hood: 'KeyH',
  ledger: 'KeyM',
} as const;

export type KeyAction = keyof typeof DEFAULT_KEYS;

const schema = z.object({
  sfx: z.number().min(0).max(1).default(1),
  ambience: z.number().min(0).max(1).default(1),
  reduceMotion: z.boolean().default(false),
  reduceFlashes: z.boolean().default(false),
  textScale: z.number().min(1).max(1.5).default(1),
  keys: z.record(z.string(), z.string()).default({}),
});

export type Settings = z.infer<typeof schema>;

/** Anything unreadable falls back to the defaults, and never stops the game starting. */
export function parseSettings(text: string | null): Settings {
  try {
    return schema.parse(JSON.parse(text ?? '{}'));
  } catch {
    return schema.parse({});
  }
}

function stored(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

/** Shared by the whole game. Changes take effect at once, and `saveSettings` keeps them. */
export const settings: Settings = parseSettings(stored());

export function saveSettings(): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(settings));
  } catch {
    // Blocked storage only means they last until the page closes.
  }
}

export const keyFor = (action: KeyAction): string => settings.keys[action] ?? DEFAULT_KEYS[action];

/** A key can only do one thing, so giving it to one action takes it from any other. */
export function bindKey(current: Settings, action: KeyAction, code: string): void {
  for (const other of Object.keys(DEFAULT_KEYS) as KeyAction[]) {
    if (other !== action && (current.keys[other] ?? DEFAULT_KEYS[other]) === code) current.keys[other] = current.keys[action] ?? DEFAULT_KEYS[action];
  }
  current.keys[action] = code;
}
