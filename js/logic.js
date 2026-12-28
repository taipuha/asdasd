// Чистая игровая логика Block Blast Duel.
// Не зависит от DOM — используется и в браузере, и в тестах (node).

export const N = 8;
export const COLORS = 7;

/* ---------- генератор случайных чисел ---------- */
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* ---------- фигуры ---------- */
const BASE_PATTERNS = [
  'X',
  'XX',
  'XXX',
  'XXXX',
  'XXXXX',
  'XX|XX',
  'XXX|XXX',
  'XXX|XXX|XXX',
  'X.|XX',
  'X.|X.|XX',
  'X..|X..|XXX',
  'X..|XX.|XXX',
  'XXX|X..|X..',
  'XXX|.X.',
  'XX|XX|X.',
  'XX.|XX.|.XX',
  'X.|XX|.X',
  'XX.|.XX',
  'X...|XXXX',
  'XXX.|..XX',
  'X..|XX.|.X',
  'XX|X.|XX',
];

function normalize(cells) {
  let minR = Infinity;
  let minC = Infinity;
  for (const [r, c] of cells) {
    if (r < minR) minR = r;
    if (c < minC) minC = c;
  }
  return cells
    .map(([r, c]) => [r - minR, c - minC])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
}

function rotate(cells) {
  return normalize(cells.map(([r, c]) => [c, -r]));
}

function parse(pattern) {
  const rows = pattern.split('|');
  const cells = [];
  rows.forEach((row, r) => {
    [...row].forEach((ch, c) => {
      if (ch === 'X') cells.push([r, c]);
    });
  });
  return normalize(cells);
}

function sameShape(a, b) {
  if (a.length !== b.length) return false;
  return a.every((cell, i) => cell[0] === b[i][0] && cell[1] === b[i][1]);
}

function buildShapes() {
  const shapes = [];
  for (const pattern of BASE_PATTERNS) {
    let cells = parse(pattern);
    for (let i = 0; i < 4; i++) {
      if (!shapes.some((s) => sameShape(s.cells, cells))) {
        const w = Math.max(...cells.map((c) => c[1])) + 1;
        const h = Math.max(...cells.map((c) => c[0])) + 1;
        shapes.push({ id: shapes.length, cells, w, h });
      }
      cells = rotate(cells);
    }
  }
  return shapes;
}

export const SHAPES = buildShapes();

// Все фигуры из одной клетки получают вес меньше, чтобы игра не была скучной.
function weightOf(shape) {
  const n = shape.cells.length;
  if (n === 1) return 1;
  if (n === 2) return 2;
  if (n === 3) return 3;
  if (n === 4) return 3;
  if (n === 5) return 2;
  return 1;
}

const WEIGHTED = SHAPES.map((shape) => ({ shape, weight: weightOf(shape) }));
const TOTAL_WEIGHT = WEIGHTED.reduce((sum, item) => sum + item.weight, 0);

export function randomShape(rng) {
  let roll = rng() * TOTAL_WEIGHT;
  for (const item of WEIGHTED) {
    roll -= item.weight;
    if (roll <= 0) return item.shape;
  }
  return WEIGHTED[WEIGHTED.length - 1].shape;
}

/* ---------- доска ---------- */
export function createBoard() {
  return new Uint8Array(N * N);
}

export function idx(r, c) {
  return r * N + c;
}

export function canPlace(board, shape, row, col) {
  if (row < 0 || col < 0 || row + shape.h > N || col + shape.w > N) return false;
  for (const [r, c] of shape.cells) {
    if (board[idx(row + r, col + c)] !== 0) return false;
  }
  return true;
}

export function canPlaceAnywhere(board, shape) {
  for (let r = 0; r <= N - shape.h; r++) {
    for (let c = 0; c <= N - shape.w; c++) {
      if (canPlace(board, shape, r, c)) return true;
    }
  }
  return false;
}

/* ---------- игра ---------- */
export class Game {
  constructor(seed = (Date.now() >>> 0), options = {}) {
    this.seed = seed >>> 0;
    this.rng = mulberry32(this.seed);
    this.board = createBoard();
    this.tray = [];
    this.score = 0;
    this.combo = 0;
    this.lines = 0;
    this.placedCount = 0;
    this.dead = false;
    this.colorSeq = 0;
    this.refill();
    if (options.prefill) {
      // для режима дуэли можно стартовать с одинаковой пустой доски
    }
  }

  nextColor() {
    this.colorSeq = (this.colorSeq % COLORS) + 1;
    return this.colorSeq;
  }

  refill() {
    this.tray = [0, 1, 2].map(() => {
      const shape = randomShape(this.rng);
      return { shape, color: this.nextColor() };
    });
  }

  /** Можно ли поставить фигуру из лотка с индексом i в (row, col) */
  canPlaceAt(slot, row, col) {
    const piece = this.tray[slot];
    if (!piece) return false;
    return canPlace(this.board, piece.shape, row, col);
  }

  /**
   * Ставит фигуру. Возвращает описание результата для анимаций.
   */
  place(slot, row, col) {
    const piece = this.tray[slot];
    if (!piece || this.dead) return { ok: false };
    const { shape, color } = piece;
    if (!canPlace(this.board, shape, row, col)) return { ok: false };

    const filled = [];
    for (const [r, c] of shape.cells) {
      const at = idx(row + r, col + c);
      this.board[at] = color;
      filled.push(at);
    }
    this.tray[slot] = null;
    this.placedCount += 1;

    // ищем заполненные строки и столбцы
    const rows = [];
    const cols = [];
    for (let r = 0; r < N; r++) {
      let full = true;
      for (let c = 0; c < N; c++) {
        if (this.board[idx(r, c)] === 0) {
          full = false;
          break;
        }
      }
      if (full) rows.push(r);
    }
    for (let c = 0; c < N; c++) {
      let full = true;
      for (let r = 0; r < N; r++) {
        if (this.board[idx(r, c)] === 0) {
          full = false;
          break;
        }
      }
      if (full) cols.push(c);
    }

    const clearedSet = new Set();
    if (rows.length || cols.length) {
      for (const r of rows) for (let c = 0; c < N; c++) clearedSet.add(idx(r, c));
      for (const c of cols) for (let r = 0; r < N; r++) clearedSet.add(idx(r, c));
      this.combo += 1;
    } else {
      this.combo = 0;
    }
    const clearedArr = [...clearedSet];
    const clearedColors = clearedArr.map((at) => this.board[at]);
    for (const at of clearedArr) this.board[at] = 0;

    const lineCount = rows.length + cols.length;
    const uniqueCleared = clearedArr.length;
    let points = shape.cells.length;
    if (lineCount > 0) {
      const comboMult = Math.min(this.combo, 5);
      points += uniqueCleared * 10 * lineCount * Math.max(1, comboMult);
      this.lines += lineCount;
    }
    this.score += points;

    if (this.tray.every((p) => p === null)) this.refill();
    this.checkDead();

    return {
      ok: true,
      filled,
      rows,
      cols,
      clearedCells: clearedArr,
      clearedColors,
      lineCount,
      points,
      combo: this.combo,
      dead: this.dead,
    };
  }

  hasMoves() {
    for (const slot of [0, 1, 2]) {
      const piece = this.tray[slot];
      if (!piece) continue;
      if (canPlaceAnywhere(this.board, piece.shape)) return true;
    }
    return false;
  }

  checkDead() {
    if (this.tray.every((p) => p === null)) return;
    if (!this.hasMoves()) this.dead = true;
  }

  /** маска занятых клеток в виде hex-строки (для мини-доски соперника) */
  mask() {
    let out = '';
    for (let r = 0; r < N; r++) {
      let byte = 0;
      for (let c = 0; c < N; c++) if (this.board[idx(r, c)] !== 0) byte |= 1 << c;
      out += byte.toString(16).padStart(2, '0');
    }
    return out;
  }
}
