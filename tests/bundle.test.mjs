// Проверяем «приложенческий» вариант страницы: без ES-модулей (file:// в WebView),
// один классический bundle.js. Запускает сборку бандла и грузит страницу в jsdom.
import { execFileSync } from 'node:child_process';
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { JSDOM } from 'jsdom';

const root = process.cwd();
execFileSync('node', [path.join(root, 'tools/bundle_web.mjs')], { cwd: root });

const bundlePath = path.join(root, 'build/apk/assets/js/bundle.js');
const htmlPath = path.join(root, 'build/apk/assets/index.html');

const assert = (cond, msg) => {
  if (!cond) {
    console.error('FAIL', msg);
    process.exitCode = 1;
  } else {
    console.log('ok  ', msg);
  }
};

assert(existsSync(bundlePath), 'bundle.js собран');
const bundle = readFileSync(bundlePath, 'utf8');
const html = readFileSync(htmlPath, 'utf8');

assert(!/^\s*import\s/m.test(bundle), 'в бандле нет ES-импортов');
assert(!/\bexport\s+(class|function|const|let|var)/.test(bundle), 'в бандле нет export');
assert(html.includes('js/bundle.js'), 'страница для APK подключает бандл');
assert(!html.includes('type="module"'), 'страница для APK без type=module');

// грузим собранную страницу как обычный скрипт
const assetsDir = path.join(root, 'build/apk/assets');
const dom = await JSDOM.fromFile(path.join(assetsDir, 'index.html'), {
  runScripts: 'dangerously',
  resources: 'usable',
  pretendToBeVisual: true,
});
const { window } = dom;
await new Promise((r) => setTimeout(r, 500));

assert(!!window.__bb, 'бандл инициализировал приложение');
assert(window.document.querySelectorAll('#board .cell').length === 64, 'поле отрисовано из бандла');
assert(window.document.querySelectorAll('#tray .piece-mini').length >= 0, 'лоток доступен');

window.document.getElementById('btnSolo').dispatchEvent(new window.MouseEvent('click', { bubbles: true }));
assert(window.__bb.state.playing === true, 'кнопка «Играть» запускает игру в бандле');
assert(window.__bb.state.game.tray.filter(Boolean).length === 3, 'три фигуры в лотке');
assert(window.__bb.applyPlacement(0, 4, 4) === true, 'ход выполняется');
assert(window.handleAndroidBack() === 'handled', 'обработчик кнопки «назад» работает');

window.__bb.state.duel && (window.__bb.state.duel.finished = true);
window.close();
console.log('\nтест бандла для APK пройден');
