import credits from '@undertaken/shared/data/credits.json';

export type StartChoice = 'new' | 'continue';

export interface MenuActions {
  settings: () => void;
  credits: () => void;
}

/** The main menu. Its first touch is also what lets the browser play sound from the opening onward. */
export function showStartScreen(parent: HTMLElement, hasSave: boolean, update: Promise<string | null>, menu: MenuActions): Promise<StartChoice> {
  const root = document.createElement('div');
  root.className = 'start-screen';
  const footer = document.createElement('p');
  footer.className = 'studio';
  footer.textContent = credits.footer;
  const title = document.createElement('h1');
  title.textContent = 'UNDERTAKEN';
  const subtitle = document.createElement('p');
  subtitle.textContent = 'Into the Madness';
  root.append(title, subtitle);
  parent.append(root);
  void update.then((version) => {
    if (!version || !root.isConnected) return;
    const notice = document.createElement('p');
    notice.className = 'update-notice';
    notice.textContent = `Version ${version} is out. Download it from the site to keep your saves.`;
    root.insertBefore(notice, footer);
  });
  return new Promise((resolve) => {
    const offer = (label: string, choice: StartChoice) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = label;
      button.addEventListener('click', () => {
        root.remove();
        resolve(choice);
      }, { once: true });
      root.append(button);
    };
    if (hasSave) offer('Continue', 'continue');
    offer(hasSave ? 'New game' : 'Begin', 'new');
    const quiet = document.createElement('div');
    quiet.className = 'start-quiet';
    for (const [label, use] of [['Settings', menu.settings], ['Credits', menu.credits]] as const) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = label;
      button.addEventListener('click', use);
      quiet.append(button);
    }
    root.append(quiet, footer);
  });
}
