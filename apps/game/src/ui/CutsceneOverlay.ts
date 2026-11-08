import type { Line } from '../core/Cutscene';

/** Letterbox, captions, title cards and the skip control. No voice acting: everything is read. */
export class CutsceneOverlay {
  private readonly root = document.createElement('div');
  private readonly fade = document.createElement('div');
  private readonly card = document.createElement('div');
  private readonly cardTitle = document.createElement('h1');
  private readonly cardSubtitle = document.createElement('p');
  private readonly caption = document.createElement('div');
  private readonly speaker = document.createElement('span');
  private readonly words = document.createElement('p');
  private readonly credit = document.createElement('div');
  private readonly creditRole = document.createElement('span');
  private readonly creditName = document.createElement('strong');
  private readonly skipButton = document.createElement('button');
  private onSkip: (() => void) | null = null;
  private shownLine: Line | null = null;

  constructor(parent: HTMLElement) {
    this.root.className = 'cinematic';
    this.root.hidden = true;
    this.fade.className = 'cinematic-fade';
    this.card.className = 'cinematic-card';
    this.card.hidden = true;
    this.card.append(this.cardTitle, this.cardSubtitle);
    this.caption.className = 'cinematic-caption';
    this.caption.hidden = true;
    this.speaker.className = 'cinematic-speaker';
    this.caption.append(this.speaker, this.words);
    this.skipButton.className = 'cinematic-skip';
    this.skipButton.type = 'button';
    this.skipButton.textContent = 'Skip';
    this.skipButton.addEventListener('click', (event) => {
      event.preventDefault();
      this.onSkip?.();
    });
    const top = document.createElement('div');
    top.className = 'cinematic-bar top';
    const bottom = document.createElement('div');
    bottom.className = 'cinematic-bar bottom';
    this.credit.className = 'cinematic-credit';
    this.credit.hidden = true;
    this.credit.append(this.creditRole, this.creditName);
    this.root.append(top, bottom, this.fade, this.card, this.credit, this.caption, this.skipButton);
    parent.append(this.root);
    window.addEventListener('keydown', (event) => {
      if (!this.root.hidden && (event.code === 'Escape' || event.code === 'Enter')) this.onSkip?.();
    });
  }

  show(onSkip: () => void): void {
    this.onSkip = onSkip;
    this.root.hidden = false;
    document.body.classList.add('in-cutscene');
  }

  hide(): void {
    this.root.hidden = true;
    this.onSkip = null;
    document.body.classList.remove('in-cutscene');
  }

  setFade(alpha: number): void {
    this.fade.style.opacity = String(alpha);
  }

  setCard(card: { title: string; subtitle?: string | undefined; style?: string | undefined } | null): void {
    this.card.hidden = card === null;
    this.card.classList.toggle('title', card?.style === 'title');
    this.cardTitle.textContent = card?.title ?? '';
    this.cardSubtitle.textContent = card?.subtitle ?? '';
  }

  setCredit(credit: { role?: string | undefined; name: string } | null): void {
    this.credit.hidden = credit === null;
    if (!credit) return;
    this.creditRole.textContent = credit.role ?? '';
    this.creditRole.hidden = !credit.role;
    this.creditName.textContent = credit.name;
  }

  setLine(line: Line | null): void {
    if (line === this.shownLine) return;
    this.shownLine = line;
    this.caption.hidden = line === null;
    if (!line) return;
    this.speaker.textContent = line.speaker ?? '';
    this.speaker.hidden = !line.speaker;
    this.words.textContent = line.text;
    this.caption.classList.toggle('narration', !line.speaker);
  }
}
