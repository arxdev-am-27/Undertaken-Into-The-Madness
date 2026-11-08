import type { GameState } from '@undertaken/shared';
import type { EventBus } from '../core/EventBus';
import { examData, gradesFor, paperFor, prepared, wrongAnswer } from '../systems/Exam';
import { Panel } from './Panel';

interface Question {
  part: string;
  prompt: string;
  right: string;
  wrong: string;
}

/** Three questions. The player only chooses to answer: what Anselm writes depends on whether he studied and slept. */
export class ExamScreen extends Panel {
  private questions: Question[] = [];
  private ready = false;

  constructor(parent: HTMLElement, bus: EventBus, private readonly state: GameState) {
    super(parent, bus, 'exam');
    bus.on('screen:open', ({ id }) => {
      if (id !== 'exam') return;
      const paper = paperFor(state.nightSeed, state.calendar.term);
      this.ready = prepared(state);
      const { identify, dissect, diagnose } = paper;
      this.questions = [
        { part: 'Part I: Identify', prompt: identify.prompt, right: identify.options[identify.answer]!, wrong: wrongAnswer(identify) },
        { part: 'Part II: Dissect', prompt: dissect.prompt, right: dissect.steps.join(', then '), wrong: [...dissect.steps].reverse().join(', then ') },
        { part: 'Part III: Diagnose', prompt: diagnose.prompt, right: diagnose.options[diagnose.answer]!, wrong: wrongAnswer(diagnose) },
      ];
      this.ask(0);
      this.show();
    });
  }

  private ask(index: number): void {
    const question = this.questions[index];
    if (!question) {
      this.finish();
      return;
    }
    this.sheet.replaceChildren();
    this.heading(question.part, question.prompt);
    this.button('Answer', () => this.answered(index));
  }

  private answered(index: number): void {
    const question = this.questions[index]!;
    this.sheet.replaceChildren();
    this.heading(question.part, this.ready ? `It comes to you at once. You write: ${question.right}.` : `Your mind is a white page. You write: ${question.wrong}.`);
    this.button('Next', () => this.ask(index + 1));
  }

  private finish(): void {
    const { state, bus, ready } = this;
    const change = gradesFor(ready);
    state.grades = Math.max(0, Math.min(100, state.grades + change));
    state.examsSat.push(state.calendar.term);
    state.studied = false;
    this.sheet.replaceChildren();
    this.heading('Papers In', ready
      ? `Every answer sound. The usher takes your paper without reading it. Grades up ${change}.`
      : `Not one of them right. You should have studied, and slept. Grades down ${examData.failed}.`);
    this.button('Leave the hall', () => {
      this.close();
      bus.emit('time:spend', { action: 'exam' });
    }).classList.add('panel-close');
    bus.emit('sound', { id: 'paper' });
    bus.emit('campaign:changed', {});
  }
}
