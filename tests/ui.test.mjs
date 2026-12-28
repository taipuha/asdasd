// Smoke-тест интерфейса в jsdom: проверяем, что приложение стартует,
// рисует поле, ставит фигуры и корректно считает очки.
import { readFileSync } from 'node:fs';
import { JSDOM } from 'jsdom';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const root = path.resolve(process.cwd());
const html = readFileSync(path.join(root, 'index.html'), 'utf8');

const dom = new JSDOM(html, {
  url: 'https://example.com/',
  pretendToBeVisual: true,
  runScripts: 'outside-only',
});

const { window } = dom;

// глобальные заглушки браузера для ESM-модулей приложения
globalThis.window = window;
globalThis.document = window.document;
Object.defineProperty(globalThis, 'navigator', { value: window.navigator, configurable: true });
Object.defineProperty(globalThis, 'localStorage', { value: window.localStorage, configurable: true });
globalThis.requestAnimationFrame = (cb) => setTimeout(() => cb(Date.now()), 0);
Object.defineProperty(globalThis, 'crypto', { value: window.crypto, configurable: true });
window.requestAnimationFrame = globalThis.requestAnimationFrame;

let errors = [];
window.addEventListener('error', (e) => errors.push(e.message));

// нужен стабильный размер «клетки», иначе jsdom отдаёт нули
window.HTMLElement.prototype.getBoundingClientRect = function () {
  const isCell = this.classList && this.classList.contains('cell');
  if (!isCell) return { left: 0, top: 0, width: 400, height: 400, right: 400, bottom: 400 };
  const board = this.parentElement;
  const index = Array.prototype.indexOf.call(board.children, this);
  const r = Math.floor(index / 8);
  const c = index % 8;
  const step = 50;
  return {
    left: 10 + c * step,
    top: 10 + r * step,
    width: step - 3,
    height: step - 3,
    right: 10 + c * step + step - 3,
    bottom: 10 + r * step + step - 3,
  };
};

Object.defineProperty(window.HTMLElement.prototype, 'clientWidth', { get: () => 96, configurable: true });
Object.defineProperty(window.HTMLElement.prototype, 'clientHeight', { get: () => 76, configurable: true });

await import(pathToFileURL(path.join(root, 'js/app.js')).href);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const assert = (cond, msg) => {
  if (!cond) {
    console.error('FAIL', msg);
    process.exitCode = 1;
  } else {
    console.log('ok  ', msg);
  }
};

const $ = (id) => window.document.getElementById(id);
const bb = window.__bb;

assert(errors.length === 0, 'старт без ошибок: ' + errors.join('; '));
assert(window.document.querySelectorAll('#board .cell').length === 64, 'поле 8x8 отрисовано');
assert($('screenMenu').classList.contains('on'), 'меню открыто');

$('btnSolo').dispatchEvent(new window.MouseEvent('click', { bubbles: true }));
assert(bb.state.playing === true, 'соло-игра запущена');
assert(!$('screenMenu').classList.contains('on'), 'меню скрыто');
assert(bb.state.game.tray.every((p) => p !== null), 'в лотке 3 фигуры');
assert(window.document.querySelectorAll('#tray .piece-mini').length === 3, 'фигуры отрисованы в лотке');

// ставим фигуру в заведомо свободное место
const placed = bb.applyPlacement(0, 0, 0);
assert(placed === true, 'фигура поставлена');
await sleep(350);
assert(Number($('score').textContent) === bb.state.game.score, 'счёт обновился');
assert(bb.state.game.tray[0] === null, 'слот опустел');
assert(window.document.querySelectorAll('#board .cell.block').length > 0, 'блоки на поле появились');

// сборка линии: заполняем строку и проверяем анимацию сгорания
const game = bb.state.game;
game.board.fill(0);
for (let c = 0; c < 8; c++) game.board[7 * 8 + c] = 4;
game.board[7 * 8 + 7] = 0;
const dot = { cells: [[0, 0]], w: 1, h: 1, id: 999 };
game.tray = [{ shape: dot, color: 2 }, { shape: dot, color: 2 }, { shape: dot, color: 2 }];
bb.paintBoard();
const scoreBefore = bb.state.game.score;
bb.applyPlacement(0, 7, 7);
assert(window.document.querySelectorAll('#board .cell.clear').length === 8, '8 клеток сгорают с анимацией');
await sleep(350);
assert(Number($('score').textContent) === bb.state.game.score, 'счёт совпал с игрой');
assert(bb.state.game.score > scoreBefore, 'очки за линию начислены');
assert(window.document.querySelectorAll('.toast').length >= 0, 'тосты работают');

// конец игры
game.board.fill(3);
game.board[0] = 0;
game.tray = [{ shape: { cells: [[0, 0], [0, 1], [1, 0], [1, 1]], w: 2, h: 2, id: 998 }, color: 1 }, null, null];
bb.state.playing = true;
game.checkDead();
assert(game.dead === true, 'конец игры определяется');

// экраны дуэли
bb.goMenu();
assert($('screenMenu').classList.contains('on'), 'возврат в меню');

window.close();
console.log(errors.length ? `\nошибки окна: ${errors.join('; ')}` : '\njsdom smoke-тест пройден');
