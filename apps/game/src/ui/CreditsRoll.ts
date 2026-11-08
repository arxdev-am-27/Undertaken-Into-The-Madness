import credits from '@undertaken/shared/data/credits.json';

const SECONDS = 34;

/** The full roll, from the same data as the opening. Any touch or key ends it. */
export function playCredits(parent: HTMLElement): Promise<void> {
  const root = document.createElement('div');
  root.className = 'credits-roll';
  const roll = document.createElement('div');
  roll.className = 'credits-scroll';
  roll.style.animationDuration = `${SECONDS}s`;
  const line = (tag: string, text: string) => {
    const element = document.createElement(tag);
    element.textContent = text;
    roll.append(element);
  };
  line('h2', 'UNDERTAKEN');
  line('p', 'Into the Madness');
  line('p', credits.line);
  for (const { role, name } of credits.people) {
    line('span', role);
    line('strong', name);
  }
  line('span', 'Music and sound');
  for (const { work, by } of credits.audio) line('strong', `${work}, ${by}`);
  line('span', credits.dedication.role);
  line('strong', credits.dedication.name);
  line('p', credits.dedication.dates);
  for (const work of credits.dedication.works) line('em', work);
  line('p', credits.footer);
  root.append(roll);
  parent.append(root);
  return new Promise((resolve) => {
    const finish = () => {
      window.removeEventListener('keydown', finish);
      root.remove();
      resolve();
    };
    root.addEventListener('pointerdown', finish);
    window.addEventListener('keydown', finish);
    roll.addEventListener('animationend', finish);
  });
}
