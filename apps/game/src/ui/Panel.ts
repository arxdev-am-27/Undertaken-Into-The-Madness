import type { EventBus } from '../core/EventBus';

/** A parchment screen over the game. While one is open, play holds still. */
export class Panel {
  protected readonly root = document.createElement('div');
  protected readonly sheet = document.createElement('div');

  constructor(parent: HTMLElement, protected readonly bus: EventBus, className: string) {
    this.root.className = `panel ${className}`;
    this.root.hidden = true;
    this.sheet.className = 'panel-sheet';
    this.root.append(this.sheet);
    parent.append(this.root);
  }

  get opened(): boolean {
    return !this.root.hidden;
  }

  protected show(): void {
    if (document.pointerLockElement) document.exitPointerLock();
    if (this.root.hidden) this.bus.emit('ui:modal', { open: true });
    this.root.hidden = false;
  }

  close(): void {
    if (this.root.hidden) return;
    this.root.hidden = true;
    this.bus.emit('ui:modal', { open: false });
  }

  protected heading(text: string, line?: string): void {
    const title = document.createElement('h2');
    title.textContent = text;
    this.sheet.append(title);
    if (line) this.note(line);
  }

  protected note(text: string): HTMLElement {
    const line = document.createElement('p');
    line.textContent = text;
    this.sheet.append(line);
    return line;
  }

  protected button(label: string, use: () => void, enabled = true, parent: HTMLElement = this.sheet): HTMLButtonElement {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label;
    button.disabled = !enabled;
    button.addEventListener('click', use);
    parent.append(button);
    return button;
  }

  protected row(label: string, detail: string, action: string, use: () => void, enabled = true): void {
    const row = document.createElement('div');
    row.className = 'panel-row';
    const text = document.createElement('div');
    const name = document.createElement('strong');
    name.textContent = label;
    const line = document.createElement('span');
    line.textContent = detail;
    text.append(name, line);
    row.append(text);
    this.button(action, use, enabled, row);
    this.sheet.append(row);
  }

  protected closeButton(label = 'Close'): void {
    this.button(label, () => this.close()).classList.add('panel-close');
  }
}
