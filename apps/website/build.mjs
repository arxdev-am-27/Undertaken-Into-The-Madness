// Builds the static site into apps/website/dist: pages, the game at /play, the APK at /download, and /version.json.
// Takes the release APK path as its argument, or finds the toolchain's latest build. No backend, nothing to run.
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '../..');
const out = join(here, 'dist');
const json = (path) => JSON.parse(readFileSync(join(root, path), 'utf8'));
const { version } = json('apps/game/package.json');
const credits = json('packages/shared/data/credits.json');
const changelog = json('packages/shared/data/changelog.json');
const apk = process.argv[2] ?? '/mnt/arx_primary/Archives/Android_Toolchain/build/undertaken/apps/android/app/build/outputs/apk/release/app-release.apk';
const escape = (text) => String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

const PAGES = [['/', 'Home'], ['/play/', 'Play'], ['/download/', 'Download'], ['/updates/', 'Updates'], ['/about/', 'About']];

function page(path, title, body, { hero = '' } = {}) {
  const links = PAGES.map(([href, label]) => `<a href="${href}"${href === path ? ' aria-current="page"' : ''}>${label}</a>`).join('');
  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escape(title)}</title>
<meta name="description" content="A Gothic action-RPG of grave robbing and tuition, set in 1898 New England, after the works of Edgar Allan Poe.">
<link rel="stylesheet" href="/assets/style.css">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#14110f">
</head>
<body>
<header><a class="mark" href="/">UNDERTAKEN</a><nav aria-label="Site">${links}</nav></header>
${hero}${body ? `<main>${body}</main>` : ''}
<footer>${escape(credits.footer)}. After the works of ${escape(credits.dedication.name)}.</footer>
</body>
</html>
`;
  const target = join(out, path, 'index.html');
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, html);
}

rmSync(out, { recursive: true, force: true });
mkdirSync(join(out, 'assets'), { recursive: true });
cpSync(join(here, 'style.css'), join(out, 'assets/style.css'));
cpSync(join(here, 'street.jpg'), join(out, 'assets/street.jpg'));
cpSync(join(root, 'apps/game/dist'), join(out, 'play'), { recursive: true });

const hasApk = existsSync(apk);
const fileName = `undertaken-${version}.apk`;
const download = { version, file: `/download/${fileName}`, size: 0, sha256: '', date: new Date().toISOString().slice(0, 10), minAndroid: '8.0 (WebView 91 or newer)' };
mkdirSync(join(out, 'download'), { recursive: true });
if (hasApk) {
  cpSync(apk, join(out, 'download', fileName));
  download.size = statSync(apk).size;
  download.sha256 = createHash('sha256').update(readFileSync(apk)).digest('hex');
}
writeFileSync(join(out, 'version.json'), `${JSON.stringify(download, null, 2)}\n`);
writeFileSync(join(out, 'manifest.webmanifest'), `${JSON.stringify({ name: 'Undertaken: Into the Madness', short_name: 'Undertaken', start_url: '/play/', display: 'fullscreen', orientation: 'landscape', background_color: '#14110f', theme_color: '#14110f' }, null, 2)}\n`);

page('/', 'Undertaken: Into the Madness', '', {
  hero: `<section class="hero">
<h1>UNDERTAKEN</h1>
<p class="sub">Into the Madness</p>
<div class="actions"><a class="button primary" href="/play/">Play in Browser</a><a class="button" href="/download/">Download APK</a></div>
</section>
<main>
<p>New England, 1898. Anselm Kovary crossed an ocean to take the degree that will free his dead father's money. His uncle's fine estate turns out to be a failing funeral parlor. The fees are due on Saturday, and Ashcombe College of Medicine is short of bodies.</p>
<p>By day, a student. By night, a resurrectionist with a shovel, a shuttered lantern and a silent electric hearse. And somewhere behind him, grinning with his own face, a voice that wants him caught.</p>
</main>`,
});

const size = hasApk ? `${(download.size / 1048576).toFixed(1)} MB` : 'not built yet';
page('/download/', 'Download Undertaken for Android', `<h1>Download for Android</h1>
${hasApk ? `<p><a class="button primary" href="${download.file}" download>Download version ${escape(version)}</a></p>` : '<p>The APK is not available yet.</p>'}
<dl>
<dt>Version</dt><dd>${escape(version)}</dd>
<dt>Size</dt><dd>${size}</dd>
<dt>Released</dt><dd>${download.date}</dd>
<dt>Needs</dt><dd>Android ${escape(download.minAndroid)}</dd>
<dt>SHA-256</dt><dd>${download.sha256 || 'not built yet'}</dd>
</dl>
<h2>Installing</h2>
<ol class="steps">
<li>Download the file on your phone.</li>
<li>Open it. Android will ask whether your browser may install unknown apps. Allow it for this one file.</li>
<li>Choose Install, then open Undertaken. It plays offline, in landscape.</li>
</ol>
<p class="fine">If the game won't start, update "Android System WebView" in the Play Store. Your saves stay in place when you install a newer version over this one.</p>`);

page('/updates/', 'Undertaken updates', `<h1>Updates</h1>${changelog.map(({ version: number, title, notes }) => `<h2>${escape(number)}: ${escape(title)}</h2><ul>${notes.map((note) => `<li>${escape(note)}</li>`).join('')}</ul>`).join('')}`);

page('/about/', 'About Undertaken', `<h1>About</h1>
<p>Undertaken: Into the Madness is ${escape(credits.line.replace(/^An /, 'an '))}. It is a third-person Gothic action-RPG made to look and feel like a game from the last great days of the PS2: fog, low polygons, painted textures and a heavy hand on the shovel.</p>
<h2>Credits</h2>
<dl>${credits.people.map(({ role, name }) => `<dt>${escape(role)}</dt><dd>${escape(name)}</dd>`).join('')}</dl>
<h2>${escape(credits.dedication.role)}</h2>
<p>${escape(credits.dedication.name)}, ${escape(credits.dedication.dates)}.</p>
<p class="fine">${credits.dedication.works.map(escape).join(', ')}.</p>
<p class="fine">This game deals with death, grave robbing and madness. It is meant for adults.</p>`);

console.log(`Site written to ${out}. APK ${hasApk ? size : 'missing'}.`);
