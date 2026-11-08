import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { Conversation, scripts } from '../story/Dialogue';
import type { Effects } from '../story/Dialogue';
import { changeStanding } from '../systems/Society';

/** Words on parchment at the bottom of the screen, and the responses to choose from. */
export class DialogueOverlay {
  private readonly root = document.createElement('div');
  private readonly speaker = document.createElement('strong');
  private readonly words = document.createElement('p');
  private readonly choices = document.createElement('div');
  private conversation: Conversation | null = null;
  private done: (() => void) | null = null;

  constructor(parent: HTMLElement, private readonly bus: EventBus, private readonly state: GameState) {
    this.root.className = 'dialogue';
    this.root.hidden = true;
    this.choices.className = 'dialogue-choices';
    this.root.append(this.speaker, this.words, this.choices);
    parent.append(this.root);
    this.root.addEventListener('click', () => this.next());
    window.addEventListener('keydown', (event) => {
      if (!this.conversation) return;
      if (event.code === 'Space' || event.code === 'Enter' || event.code === 'KeyE') this.next();
      const digit = /^Digit([1-9])$/.exec(event.code)?.[1];
      if (digit && this.conversation.choices.length >= Number(digit)) this.pick(Number(digit) - 1);
    });
  }

  get active(): boolean {
    return this.conversation !== null;
  }

  play(id: string, done: () => void): void {
    this.conversation = new Conversation(scripts[id]!, this.state, Math.random);
    this.done = done;
    this.root.hidden = false;
    if (document.pointerLockElement) document.exitPointerLock();
    this.bus.emit('ui:modal', { open: true });
    this.render();
  }

  private next(): void {
    const { conversation } = this;
    if (!conversation || conversation.choices.length > 0) return;
    this.apply(conversation.advance());
    this.after();
  }

  private pick(index: number): void {
    const { conversation } = this;
    if (!conversation) return;
    this.apply(conversation.choose(index));
    this.after();
  }

  private after(): void {
    if (this.conversation?.finished) this.close();
    else this.render();
  }

  private apply(effects: Effects | null): void {
    if (!effects) return;
    const { state, bus } = this;
    for (const flag of effects.set ?? []) if (!state.flags.includes(flag)) state.flags.push(flag);
    if (effects.grades) state.grades = Math.min(100, state.grades + effects.grades);
    if (effects.madness) bus.emit('madness:adjust', { amount: effects.madness });
    if (effects.suspicion) bus.emit('law:raise', { reason: effects.suspicion });
    if (effects.standing) changeStanding(state, effects.standing);
    if (effects.money) state.money = Math.max(0, state.money + effects.money);
    if (effects.relation) state.relations[effects.relation.who] += effects.relation.by;
  }

  private render(): void {
    const { conversation } = this;
    if (!conversation) return;
    const { speaker, text, choices } = conversation;
    this.speaker.textContent = speaker;
    this.speaker.hidden = speaker === '';
    this.root.classList.toggle('imp', speaker === 'THE IMP');
    this.words.textContent = text;
    this.choices.replaceChildren();
    choices.forEach((choice, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = `${index + 1}. ${choice.text}`;
      button.addEventListener('click', (event) => {
        event.stopPropagation();
        this.pick(index);
      });
      this.choices.append(button);
    });
    this.bus.emit('sound', { id: 'paper', volume: 0.3 });
  }

  private close(): void {
    this.conversation = null;
    this.root.hidden = true;
    this.bus.emit('ui:modal', { open: false });
    const { done } = this;
    this.done = null;
    done?.();
  }
}
