import assert from 'node:assert/strict';
import {
  N, SHAPES, Game, createBoard, canPlace, canPlaceAnywhere, idx, mulberry32,
} from '../js/logic.js';

let passed = 0;
function test(name, fn) {
  try {
    fn();
    passed++;
    console.log('ok  ', name);
  } catch (e) {
    console.error('FAIL', name, '\n', e.message);
    process.exitCode = 1;
  }
}

test('фигур достаточно и они не дублируются', () => {
  assert.ok(SHAPES.length >= 30, `shapes=${SHAPES.length}`);
  const keys = new Set(SHAPES.map((s) => JSON.stringify(s.cells)));
  assert.equal(keys.size, SHAPES.length);
});

test('все фигуры влезают в 8x8 и не пустые', () => {
  for (const s of SHAPES) {
    assert.ok(s.cells.length > 0);
    assert.ok(s.w <= N && s.h <= N, `bad shape ${JSON.stringify(s.cells)}`);
    assert.equal(Math.max(...s.cells.map((c) => c[1])), s.w - 1);
    assert.equal(Math.max(...s.cells.map((c) => c[0])), s.h - 1);
  }
});

test('canPlace учитывает границы и занятость', () => {
  const b = createBoard();
  b[idx(0, 0)] = 3;
  const dot = SHAPES.find((s) => s.cells.length === 1);
  assert.equal(canPlace(b, dot, 0, 0), false);
  assert.equal(canPlace(b, dot, 7, 7), true);
  assert.equal(canPlace(b, dot, 8, 0), false);
  const line5 = SHAPES.find((s) => s.cells.length === 5 && s.h === 1 && s.w === 5);
  assert.equal(canPlace(b, line5, 0, 4), false, 'вылезает за правый край');
  assert.equal(canPlace(b, line5, 1, 3), true);
});

test('очистка строки начисляет очки и обнуляет клетки', () => {
  const g = new Game(1);
  for (let c = 0; c < N; c++) g.board[idx(5, c)] = 1;
  g.board[idx(5, 7)] = 0;
  const dot = SHAPES.find((s) => s.cells.length === 1);
  g.tray = [{ shape: dot, color: 2 }, { shape: dot, color: 2 }, { shape: dot, color: 2 }];
  const res = g.place(0, 5, 7);
  assert.equal(res.ok, true);
  assert.equal(res.lineCount, 1);
  assert.equal(res.clearedCells.length, N);
  assert.equal(g.board[idx(5, 0)], 0);
  assert.ok(res.points > 0);
  assert.ok(g.score > 0);
});

test('комбо растёт при серии очисток', () => {
  const g = new Game(2);
  const dot = SHAPES.find((s) => s.cells.length === 1);
  const hline = (row) => {
    for (let c = 0; c < N; c++) g.board[idx(row, c)] = 1;
  };
  hline(0);
  g.board[idx(0, 0)] = 0;
  g.tray = [{ shape: dot, color: 1 }, { shape: dot, color: 1 }, { shape: dot, color: 1 }];
  g.place(0, 0, 0);
  assert.equal(g.combo, 1);
  hline(1);
  g.board[idx(1, 0)] = 0;
  g.tray[0] = { shape: dot, color: 1 };
  g.place(0, 1, 0);
  assert.equal(g.combo, 2);
});

test('двойная очистка (строка + столбец) считается как 2 линии', () => {
  const g = new Game(3);
  for (let c = 1; c < N; c++) g.board[idx(3, c)] = 1;
  for (let r = 0; r < N; r++) g.board[idx(r, 0)] = 1;
  g.board[idx(3, 0)] = 0;
  const dot = SHAPES.find((s) => s.cells.length === 1);
  g.tray = [{ shape: dot, color: 4 }, null, null];
  const res = g.place(0, 3, 0);
  assert.equal(res.lineCount, 2);
  assert.equal(res.clearedCells.length, 2 * N - 1);
});

test('лоток пополняется после трёх фигур', () => {
  const g = new Game(4);
  const dot = SHAPES.find((s) => s.cells.length === 1);
  g.tray = [{ shape: dot, color: 1 }, { shape: dot, color: 1 }, { shape: dot, color: 1 }];
  g.place(0, 0, 0);
  g.place(1, 1, 1);
  g.place(2, 2, 2);
  assert.ok(g.tray.every((p) => p !== null));
});

test('определяется конец игры, когда ходов нет', () => {
  const g = new Game(5);
  const big = SHAPES.find((s) => s.w === 3 && s.h === 3);
  g.board = createBoard().fill(2);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) g.board[idx(r, c)] = 2;
  // оставим только одну свободную клетку
  g.board[idx(0, 0)] = 0;
  g.tray = [{ shape: big, color: 1 }, null, null];
  assert.equal(canPlaceAnywhere(g.board, big), false);
  g.checkDead();
  assert.equal(g.dead, true);
});

test('одинаковый seed -> одинаковая последовательность фигур (честная дуэль)', () => {
  const a = new Game(12345);
  const b = new Game(12345);
  const seqA = [];
  const seqB = [];
  for (let i = 0; i < 6; i++) {
    seqA.push(a.tray.filter(Boolean).map((p) => p.shape.id));
    seqB.push(b.tray.filter(Boolean).map((p) => p.shape.id));
    // ставим как получится, чтобы прокрутить лоток
    outer: for (let slot = 0; slot < 3; slot++) {
      for (let r = 0; r < N; r++) {
        for (let c = 0; c < N; c++) {
          if (a.canPlaceAt(slot, r, c) && b.canPlaceAt(slot, r, c)) {
            a.place(slot, r, c);
            b.place(slot, r, c);
            break outer;
          }
        }
      }
    }
  }
  assert.deepEqual(seqA, seqB);
});

test('mulberry32 детерминирован', () => {
  const a = mulberry32(42);
  const b = mulberry32(42);
  for (let i = 0; i < 5; i++) assert.equal(a(), b());
});

test('маска доски описывает занятые клетки', () => {
  const g = new Game(6);
  g.board[idx(0, 0)] = 1;
  g.board[idx(7, 7)] = 1;
  const mask = g.mask();
  assert.equal(mask.length, N * 2);
  assert.equal(mask.slice(0, 2), '01');
  assert.equal(mask.slice(-2), '80');
});

test('длинная партия не падает и доска остаётся валидной', () => {
  const g = new Game(777);
  let moves = 0;
  while (!g.dead && moves < 4000) {
    let done = false;
    for (let slot = 0; slot < 3 && !done; slot++) {
      for (let r = 0; r < N && !done; r++) {
        for (let c = 0; c < N && !done; c++) {
          if (g.canPlaceAt(slot, r, c)) {
            g.place(slot, r, c);
            moves++;
            done = true;
          }
        }
      }
    }
    if (!done) break;
    assert.equal(g.board.length, N * N);
    for (const v of g.board) assert.ok(v >= 0 && v <= 7);
  }
  assert.ok(moves > 8, `moves=${moves}`);
  console.log(`     партия: ${moves} ходов, ${g.score} очков, линий ${g.lines}`);
});

console.log(`\n${passed} тестов пройдено`);
