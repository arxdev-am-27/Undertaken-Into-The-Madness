const VIDEO = `${import.meta.env.BASE_URL}assets/video/arx_labz_sting.mp4`;
/** What to hear and when, in seconds. The strikes land on the render's frames 52, 100 and 148, at 24 frames a second. */
const CUES: [number, string, number][] = [
  [0.1, 'bubbles', 0.6],
  [2.17, 'glass_knock', 0.7],
  [2.2, 'glass_crack', 0.45],
  [3.2, 'bubbles', 0.5],
  [4.17, 'glass_knock', 0.9],
  [4.2, 'glass_crack', 0.8],
  [6.17, 'glass_shatter', 1],
  [6.3, 'logo_stinger', 0.9],
];

/** The Arx Labz logo breaks out of its test tube. Any failure just moves on, because a logo must never block the game. */
export function playLogoSting(parent: HTMLElement, play: (id: string, volume: number) => void): Promise<void> {
  return new Promise((resolve) => {
    const root = document.createElement('div');
    root.className = 'logo-sting';
    const video = document.createElement('video');
    video.src = VIDEO;
    video.muted = true;
    video.playsInline = true;
    root.append(video);
    parent.append(root);

    let next = 0;
    let timer = 0;
    const finish = () => {
      window.clearInterval(timer);
      window.removeEventListener('keydown', onKey);
      root.remove();
      resolve();
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.code === 'Escape' || event.code === 'Enter') finish();
    };
    timer = window.setInterval(() => {
      while (next < CUES.length && video.currentTime >= CUES[next]![0]) {
        const [, id, volume] = CUES[next]!;
        play(id, volume);
        next++;
      }
    }, 30);
    root.addEventListener('pointerdown', finish);
    window.addEventListener('keydown', onKey);
    video.addEventListener('ended', finish);
    video.addEventListener('error', finish);
    video.play().catch(finish);
  });
}
