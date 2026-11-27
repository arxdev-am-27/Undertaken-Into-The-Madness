import type { GameState } from '@undertaken/shared';
import type { EventBus, Offer } from '../core/EventBus';
import { Conversation, scripts } from '../story/Dialogue';
import type { Effects } from '../story/Dialogue';
import { changeStanding } from '../systems/Society';

/** Words on parchment at the bottom of the screen, and the responses to choose from. */
export class DialogueOverlay {
  private readonly root = document.createElement('div');
  private readonly speaker = document.createElement('strong');
  private readonly words = document.createElement('p');
  private readonly choices = document.createElement('div');
  /** Says the words stay until the player moves them on. */
  private readonly more = document.createElement('div');
  private device: 'touch' | 'gamepad' | 'keyboard' = 'touch';
  private conversation: Conversation | null = null;
  private done: (() => void) | null = null;
  /** A short list of what can be done here, shown in the same box as talk. */
  private offers: { options: Offer[]; pick: (id: string | null) => void } | null = null;

  constructor(parent: HTMLElement, private readonly bus: EventBus, private readonly state: GameState) {
    this.root.className = 'dialogue';
    this.root.hidden = true;
    this.choices.className = 'dialogue-choices';
    this.more.className = 'dialogue-more';
    this.root.append(this.speaker, this.words, this.choices, this.more);
    bus.on('input:device', ({ source }) => {
      this.device = source === 'gamepad' ? 'gamepad' : source === 'touch' ? 'touch' : 'keyboard';
      if (this.conversation) this.render();
    });
    parent.append(this.root);
    this.root.addEventListener('click', () => this.next());
    window.addEventListener('keydown', (event) => {
      if (this.offers) {
        const digit = /^Digit([1-9])$/.exec(event.code)?.[1];
        if (digit && Number(digit) <= this.offers.options.length + 1) this.pickOffer(Number(digit) - 1);
        if (event.code === 'Escape') this.pickOffer(-1);
        return;
      }
      if (!this.conversation) return;
      if (event.code === 'Space' || event.code === 'Enter' || event.code === 'KeyE') this.next();
      const digit = /^Digit([1-9])$/.exec(event.code)?.[1];
      if (digit && this.conversation.choices.length >= Number(digit)) this.pick(Number(digit) - 1);
    });
  }

  get active(): boolean {
    return this.conversation !== null || this.offers !== null;
  }

  /** Lists the things that can be done in one place; picking one, or "Never mind", closes the box. */
  offer(title: string, options: Offer[], pick: (id: string | null) => void, question = 'What will it be?'): void {
    if (this.active) return;
    this.offers = { options, pick };
    this.root.hidden = false;
    this.root.classList.remove('imp');
    if (document.pointerLockElement) document.exitPointerLock();
    this.bus.emit('ui:modal', { open: true });
    this.speaker.textContent = title;
    this.speaker.hidden = title === '';
    this.words.textContent = question;
    this.more.hidden = true;
    this.choices.replaceChildren();
    [...options, { id: '', prompt: 'Never mind' }].forEach((option, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = `${index + 1}. ${option.prompt}`;
      button.addEventListener('click', (event) => {
        event.stopPropagation();
        this.pickOffer(index);
      });
      this.choices.append(button);
    });
    (this.choices.firstElementChild as HTMLElement | null)?.focus();
    this.bus.emit('sound', { id: 'paper', volume: 0.3 });
  }

  private pickOffer(index: number): void {
    const { offers } = this;
    if (!offers) return;
    this.offers = null;
    this.root.hidden = true;
    this.bus.emit('ui:modal', { open: false });
    offers.pick(offers.options[index]?.id ?? null);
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
    const imp = speaker === 'THE IMP';
    if (imp !== this.root.classList.contains('imp')) this.bus.emit('music:imp', { on: imp });
    this.root.classList.toggle('imp', imp);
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
    const last = choices.length === 0 && conversation.atEnd;
    this.more.hidden = choices.length > 0;
    this.more.textContent = `${this.device === 'touch' ? 'Tap' : this.device === 'gamepad' ? 'Press A' : 'Press E'} to ${last ? 'close' : 'continue'}`;
    this.bus.emit('sound', { id: 'paper', volume: 0.3 });
  }

  private close(): void {
    if (this.root.classList.contains('imp')) this.bus.emit('music:imp', { on: false });
    this.root.classList.remove('imp');
    this.conversation = null;
    this.root.hidden = true;
    this.bus.emit('ui:modal', { open: false });
    const { done } = this;
    this.done = null;
    done?.();
  }
}
