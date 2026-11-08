import type { Vec3 } from './Vec3';

export interface Interactable {
  id: string;
  position: Vec3;
  prompt: string;
}

export type GameOverReason = 'expelled_tuition' | 'expelled_grades' | 'mission_failed' | 'arrested';
export type ScreenId = 'ledger' | 'trade' | 'shop' | 'desk' | 'exam' | 'garage' | 'jobs' | 'controls';

export interface GameEvents {
  'player:moved': { position: Vec3; heading: number };
  'camera:moved': { yaw: number; boom: number };
  'input:interact': Record<string, never>;
  'interactable:added': Interactable;
  'interactable:removed': { id: string };
  'interact:focus': { id: string | null; prompt: string | null };
  'interact:used': { id: string };
  /** `quiet` is a walk between rooms: a blink of dark, not the title. */
  'location:travel': { to: string; entry?: string; quiet?: boolean };
  'location:entered': { id: string; ambience: string | null };
  sound: { id: string; volume?: number; rate?: number; at?: { x: number; z: number } };
  'player:stats': { health: number; recoverable: number; stamina: number; exhausted: boolean; armed: boolean; weapon: string };
  'combat:hit': { attacker: string; target: string; result: string; damage: number };
  'combat:kill': { id: string };
  'combat:knockout': { id: string };
  'combat:execution': { id: string; perverse: boolean };
  'combat:alarm': { x: number; z: number };
  'combat:impact': { seconds: number };
  'combat:finishable': { ready: boolean };
  'combat:lock': { target: { x: number; z: number } | null };
  'reagent:gained': Record<string, never>;
  'noise:made': { x: number; z: number; radius: number };
  'stealth:awareness': { level: number };
  'carry:drop': Record<string, never>;
  /** Plays a conversation, then spends an action if one is named. */
  'dialogue:play': { id: string; then?: string; opens?: ScreenId };
  'clothes:soiled': { level: number };
  'hood:changed': { on: boolean };
  'paper:open': Record<string, never>;
  'objective:set': { text: string | null };
  'banner:show': { title: string; line: string };
  'work:progress': { share: number | null };
  'madness:changed': { value: number; state: string };
  'madness:vision': Record<string, never>;
  'madness:falseAlert': { text: string };
  'imp:speaks': { text: string };
  'game:over': { reason: GameOverReason; detail?: 'death' | 'specimen_lost' | 'caught' | 'deadline' };
  'madness:adjust': { amount: number };
  'story:signal': { id: string };
  /** Plays a cutscene, then returns to this location at `at`, spends `then`, and sends the story `signal`. */
  'cutscene:play': { id: string; then?: string; signal?: string; dialogue?: string; banner?: { title: string; line: string }; at?: { x: number; y: number; z: number; yaw: number } };
  'story:finished': Record<string, never>;
  talk: { who: string };
  'law:raise': { reason: string };
  'witness:spotted': Record<string, never>;
  'combat:gunshot': Record<string, never>;
  'hearse:status': { charge: number; speed: number; cargo: boolean; hidden: boolean; chased: boolean; guide: string; bearing: number } | null;
  'time:spend': { action: string };
  'time:changed': { slept: boolean };
  'campaign:changed': Record<string, never>;
  'night:ended': Record<string, never>;
  'tuition:paid': Record<string, never>;
  'save:auto': Record<string, never>;
  /** `detail` says which: a trade's buyer, or a shop's shelf. */
  'screen:open': { id: ScreenId; detail?: string };
  'screen:fade': Record<string, never>;
  'clock:hour': { hour: number; text: string };
  'job:delivered': Record<string, never>;
  'input:device': { source: 'keyboardMouse' | 'touch' | 'gamepad' };
  'settings:open': Record<string, never>;
  'ui:modal': { open: boolean };
  'game:retry': Record<string, never>;
}

type Handler<K extends keyof GameEvents> = (payload: GameEvents[K]) => void;

export class EventBus {
  private readonly handlers = new Map<keyof GameEvents, Set<Handler<never>>>();

  /** Returns the function that removes this subscription. */
  on<K extends keyof GameEvents>(type: K, handler: Handler<K>): () => void {
    let set = this.handlers.get(type);
    if (!set) {
      set = new Set();
      this.handlers.set(type, set);
    }
    set.add(handler as Handler<never>);
    return () => set.delete(handler as Handler<never>);
  }

  emit<K extends keyof GameEvents>(type: K, payload: GameEvents[K]): void {
    const set = this.handlers.get(type);
    if (!set) return;
    for (const handler of [...set]) (handler as Handler<K>)(payload);
  }
}
