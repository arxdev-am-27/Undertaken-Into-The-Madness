const HOLD_MS = 240;

/** The title while a place loads, silently. A walk between rooms gets a blink of dark instead. */
export class LoadingScreen {
  private readonly root = document.createElement('div');
  private shownAt = 0;

  constructor(parent: HTMLElement) {
    this.root.className = 'loading-screen';
    this.root.hidden = true;
    const title = document.createElement('h1');
    title.textContent = 'UNDERTAKEN';
    const subtitle = document.createElement('p');
    subtitle.textContent = 'Into the Madness';
    this.root.append(title, subtitle);
    parent.append(this.root);
  }

  show(quiet: boolean): void {
    this.shownAt = performance.now();
    this.root.classList.toggle('quiet', quiet);
    this.root.hidden = false;
  }

  hide(): void {
    const left = HOLD_MS - (performance.now() - this.shownAt);
    window.setTimeout(() => {
      this.root.hidden = true;
    }, Math.max(0, left));
  }
}
