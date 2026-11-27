import { jobData } from '../systems/Jobs';
import { Capacitor } from '@capacitor/core';
import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { dateLine, daysToPay, termFor } from '../systems/Days';
import { nextSkill, skillData, TRACKS, learn } from '../systems/Skills';
import { readSave, SLOTS } from '../save/SaveManager';
import { exportToDocuments } from '../save/CapacitorStore';
import type { SaveManager } from '../save/SaveManager';
import { Panel } from './Panel';
import { errandNotes } from '../systems/Errands';
import { useTonic } from './TradeScreen';
import { MAX_LEVEL, PRACTICE_NAMES, PRACTISED, levelFor, practice, progressFor } from '../systems/Practice';

const LABELS: Record<string, string> = { auto_a: 'Autosave', auto_b: 'Autosave', slot_1: 'Slot 1', slot_2: 'Slot 2', slot_3: 'Slot 3' };

const whenSaved = (iso: string) => new Date(iso).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });

/** The always-visible date and purse. */
export class Clock {
  constructor(parent: HTMLElement, bus: EventBus, state: GameState) {
    const root = document.createElement('div');
    root.className = 'clock';
    const update = () => {
      const left = daysToPay(state.calendar);
      const bill = state.tuitionPaid ? 'tuition paid' : `$${termFor(state.calendar).tuition} due ${left <= 1 ? 'today' : `in ${left} days`}`;
      const job = state.job ? ` · ${jobData.jobs[state.job.id]!.title}` : '';
      root.textContent = `${dateLine(state.calendar)} · $${state.money} · ${bill}${job}`;
    };
    bus.on('campaign:changed', update);
    bus.on('time:changed', update);
    update();
    parent.append(root);
  }
}

/** Anselm's own account of the term: money, marks, bodies, and every save. */
export class Ledger extends Panel {
  constructor(parent: HTMLElement, bus: EventBus, private readonly state: GameState, private readonly saves: SaveManager, private readonly load: (slot: string) => void) {
    super(parent, bus, 'ledger');
    bus.on('screen:open', ({ id }) => {
      if (id === 'ledger') void this.open(false);
      if (id === 'desk') void this.open(true);
    });
  }

  /** At the attic desk he can also spend Insight and write a save. */
  private async open(atDesk: boolean): Promise<void> {
    await this.render(atDesk);
    this.show();
  }

  toggle(): void {
    if (this.opened) this.close();
    else void this.open(false);
  }

  private async render(atDesk: boolean): Promise<void> {
    const { state } = this;
    const entries = await this.saves.list();
    this.sheet.replaceChildren();
    const { name, tuition, passingGrades } = termFor(state.calendar);
    this.heading(dateLine(state.calendar), `${name} term. Tuition $${tuition}: ${state.tuitionPaid ? 'paid' : `${daysToPay(state.calendar)} days left to pay`}.`);
    this.note(`Money $${state.money} · Grades ${Math.round(state.grades)} (pass ${passingGrades}) · Standing ${Math.round(state.standing)} · Insight ${state.insight}`);
    if (state.soiled > 0) this.note(state.soiled > 1 ? 'There is blood on your clothes. Change at the attic wardrobe before the Hill sees you.' : 'Grave dirt on your clothes. Change at the attic wardrobe before the Hill sees you.');
    for (const specimen of state.specimens) this.note(`In the cellar: ${specimen.name}${specimen.preserved ? ', embalmed' : ''}.`);
    for (const line of errandNotes(state)) this.note(line);
    this.practice();
    const tonics = state.inventory.filter((item) => item === 'tonic').length;
    if (tonics) this.button(`Take a nerve tonic (${tonics})`, () => {
      useTonic(state, this.bus);
      void this.render(atDesk);
    });

    if (atDesk) {
      for (const track of TRACKS) {
        const next = nextSkill(state, track);
        const taken = skillData.tracks[track].slice(0, state.skills[track]).map((skill) => skill.name).join(', ');
        const title = track[0]!.toUpperCase() + track.slice(1);
        if (!next) this.note(`${title}: ${taken}. Nothing more to learn yet.`);
        else this.row(`${title}: ${next.name}`, next.line, `${next.cost} Insight`, () => {
          learn(state, track);
          this.bus.emit('campaign:changed', {});
          void this.render(atDesk);
        }, state.insight >= next.cost);
      }
      for (const slot of SLOTS) {
        const saved = entries.find((entry) => entry.slot === slot);
        this.row(LABELS[slot]!, saved ? dateLine(saved.file.state.calendar) : 'Empty', 'Save here', () => {
          void this.saves.save(slot, state).then(() => this.render(atDesk));
        });
      }
    }

    for (const { slot, file } of entries) {
      this.row(LABELS[slot]!, `${dateLine(file.state.calendar)}, saved ${whenSaved(file.savedAt)}`, 'Load', () => {
        this.close();
        this.load(slot);
      });
    }
    const tools = document.createElement('div');
    tools.className = 'panel-tools';
    this.button('Settings', () => {
      this.close();
      this.bus.emit('settings:open', {});
    }, true, tools);
    if (entries[0]) this.button('Export save', () => void this.exportNewest(entries[0]!.slot), true, tools);
    this.button('Import save', () => this.importFile(atDesk), true, tools);
    this.sheet.append(tools);
    this.closeButton();
  }

  /** What he's got better at by doing it: a level and a bar for each. */
  private practice(): void {
    const book = practice(this.state);
    const list = document.createElement('div');
    list.className = 'practice-list';
    for (const skill of PRACTISED) {
      const level = levelFor(book[skill]);
      const row = document.createElement('div');
      row.className = 'practice-row';
      const name = document.createElement('span');
      name.textContent = `${PRACTICE_NAMES[skill]} ${level}${level >= MAX_LEVEL ? ' (mastered)' : ''}`;
      const bar = document.createElement('span');
      bar.className = 'practice-bar';
      const fill = document.createElement('span');
      fill.style.width = `${Math.round(progressFor(book[skill]) * 100)}%`;
      bar.append(fill);
      row.append(name, bar);
      list.append(row);
    }
    this.sheet.append(list);
  }

  private async exportNewest(slot: string): Promise<void> {
    const text = await this.saves.exportText(slot);
    if (text === null) return;
    if (Capacitor.isNativePlatform()) {
      await exportToDocuments(text);
      this.bus.emit('banner:show', { title: 'Save exported', line: 'It\'s in the phone\'s Documents folder, under Undertaken.' });
      return;
    }
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
    link.download = 'undertaken-save.json';
    link.click();
    URL.revokeObjectURL(link.href);
  }

  private importFile(atDesk: boolean): void {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'application/json,.json';
    input.addEventListener('change', () => {
      void input.files?.[0]?.text().then(async (text) => {
        try {
          readSave(text);
          await this.saves.importText(SLOTS[0], text);
          this.bus.emit('banner:show', { title: 'Save imported', line: 'It waits in Slot 1.' });
        } catch {
          this.bus.emit('banner:show', { title: 'Not a save', line: 'That file could not be read.' });
        }
        await this.render(atDesk);
      });
    });
    input.click();
  }
}
