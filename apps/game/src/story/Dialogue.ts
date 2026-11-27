import { z } from 'zod';
import dialogueJson from '@undertaken/shared/data/dialogue.json';
import type { GameState } from '@undertaken/shared';

const effects = {
  set: z.array(z.string()).optional(),
  grades: z.number().optional(),
  madness: z.number().optional(),
  suspicion: z.string().optional(),
  standing: z.number().optional(),
  money: z.number().optional(),
  relation: z.object({ who: z.enum(['clara', 'moll', 'masque']), by: z.number() }).optional(),
};

const choiceSchema = z.object({
  text: z.string(),
  next: z.string().optional(),
  check: z.object({ chance: z.number(), pass: z.string(), fail: z.string() }).optional(),
  ...effects,
});

const nodeSchema = z.object({
  speaker: z.string().optional(),
  text: z.string(),
  next: z.string().optional(),
  end: z.boolean().optional(),
  choices: z.array(choiceSchema).optional(),
  ...effects,
});

const scriptSchema = z.object({
  start: z.union([z.string(), z.array(z.object({ if: z.string().optional(), node: z.string() }))]),
  /** Said first if Anselm walks in hooded. */
  wary: z.string().optional(),
  nodes: z.record(z.string(), nodeSchema),
});

export type Node = z.infer<typeof nodeSchema>;
export type Choice = z.infer<typeof choiceSchema>;
export type Script = z.infer<typeof scriptSchema>;

export const scripts = z.record(z.string(), scriptSchema).parse(dialogueJson);

/** A hood makes people wary: anything that has to be believed is that much less likely to be. */
const HOOD_BELIEF = 0.5;

export function checkChance(chance: number, state: GameState): number {
  return state.hooded ? chance * HOOD_BELIEF : chance;
}

export interface Effects {
  set?: string[];
  grades?: number;
  madness?: number;
  suspicion?: string;
  standing?: number;
  money?: number;
  relation?: { who: 'clara' | 'moll' | 'masque'; by: number };
}

/** Text and choices only. There is no voice acting anywhere in the game. */
export class Conversation {
  private node: Node | null;
  /** The hooded line, shown once before the rest. */
  private wary: string | null;

  constructor(private readonly script: Script, private readonly state: GameState, private readonly random: () => number) {
    this.wary = state.hooded ? script.wary ?? null : null;
    this.node = this.nodeAt(this.opening());
  }

  private opening(): string {
    const { start } = this.script;
    if (typeof start === 'string') return start;
    return start.find(({ if: flag }) => !flag || this.state.flags.includes(flag))!.node;
  }

  private nodeAt(id: string): Node {
    const node = this.script.nodes[id];
    if (!node) throw new Error(`No dialogue node "${id}"`);
    return node;
  }

  get finished(): boolean {
    return this.node === null;
  }

  get speaker(): string {
    return this.wary ? '' : this.node?.speaker ?? '';
  }

  get text(): string {
    return this.wary ?? this.node?.text ?? '';
  }

  get choices(): Choice[] {
    return this.wary ? [] : this.node?.choices ?? [];
  }

  /** The line on screen is the last: moving on closes the conversation. */
  get atEnd(): boolean {
    return !this.wary && this.node !== null && !this.node.next && !(this.node.choices?.length);
  }

  /** Moves on from a line with no choices. Returns what the line just left does to the world. */
  advance(): Effects | null {
    if (this.wary) {
      this.wary = null;
      return null;
    }
    const { node } = this;
    if (!node) return null;
    this.node = node.next ? this.nodeAt(node.next) : null;
    return node;
  }

  choose(index: number): Effects {
    const choice = this.choices[index]!;
    const { check } = choice;
    const target = check ? (this.random() < checkChance(check.chance, this.state) ? check.pass : check.fail) : choice.next;
    this.node = target ? this.nodeAt(target) : null;
    return choice;
  }
}
