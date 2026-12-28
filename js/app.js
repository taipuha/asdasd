import { Game, N } from './logic.js';
import { sfx, setSoundEnabled, isSoundEnabled, unlockAudio } from './audio.js';
import { PeerTransport, BtTransport, makeCode, hasBluetoothBridge } from './transport.js';

const $ = (id) => document.getElementById(id);
const boardEl = $('board');
const trayEl = $('tray');
const dragEl = $('drag');

const scoreEl = $('score');
const bestEl = $('best');
const timerEl = $('timer');
const duelbarEl = $('duelbar');
const oppScoreEl = $('oppScore');
const oppMiniEl = $('oppMini');

const SCREENS = [
  'screenMenu', 'screenHow', 'screenNet', 'screenBt', 'screenOver', 'screenDuelEnd', 'screenPause',
];

const DUEL_MS = 150000; // 2:30 на дуэль

function readBest() {
  try {
    return Number(localStorage.getItem('bb_best') || 0) || 0;
  } catch (e) {
    return 0;
  }
}

const state = {
  game: null,
  mode: 'solo',
  playing: false,
  selected: null,
  best: readBest(),
  screen: 'screenMenu',
  duel: null,
  drag: null,
  timerId: null,
  sendingTimer: 0,
};

/* ============================ отрисовка ============================ */
const cells = [];
for (let i = 0; i < N * N; i++) {
  const d = document.createElement('div');
  d.className = 'cell';
  boardEl.appendChild(d);
  cells.push(d);
}

const miniCells = [];
for (let i = 0; i < N * N; i++) {
  const d = document.createElement('i');
  oppMiniEl.appendChild(d);
  miniCells.push(d);
}

function paintBoard(newCells) {
  const fresh = new Set(newCells || []);
  for (let i = 0; i < N * N; i++) {
    const v = state.game ? state.game.board[i] : 0;
    const el = cells[i];
    el.className = 'cell' + (v ? ` block b${v}` : '');
    if (v && fresh.has(i)) {
      el.classList.add('block');
    }
  }
}

function updateScore(animate) {
  const target = state.game ? state.game.score : 0;
  const from = Number(scoreEl.textContent) || 0;
  if (!animate) {
    scoreEl.textContent = String(target);
    return;
  }
  const start = performance.now();
  const dur = 260;
  const tick = (now) => {
    const k = Math.min(1, (now - start) / dur);
    const value = Math.round(from + (target - from) * (1 - Math.pow(1 - k, 3)));
    scoreEl.textContent = String(value);
    if (k < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

function updateBest() {
  if (state.game && state.game.score > state.best) {
    state.best = state.game.score;
    try {
      localStorage.setItem('bb_best', String(state.best));
    } catch (e) {
      /* ignore */
    }
  }
  bestEl.textContent = String(state.best);
  $('menuBest').textContent = state.best
    ? `Ваш рекорд: ${state.best}`
    : 'Перетаскивай фигуры и собирай линии';
}

function pieceSizeClasses(piece) {
  return `piece-cell b${piece.color}`;
}

function renderTray() {
  const game = state.game;
  for (const slotEl of trayEl.children) {
    const slot = Number(slotEl.dataset.slot);
    const piece = game ? game.tray[slot] : null;
    slotEl.innerHTML = '';
    slotEl.classList.toggle('empty', !piece);
    slotEl.classList.toggle('selected', state.selected === slot);
    if (!piece) continue;
    const { shape } = piece;
    const mini = document.createElement('div');
    mini.className = 'piece-mini';
    const w = slotEl.clientWidth || 90;
    const h = slotEl.clientHeight || 72;
    const size = Math.max(
      6,
      Math.min(26, (w - 18) / (shape.w + 0.6), (h - 16) / (shape.h + 0.4)),
    );
    mini.style.gridTemplateColumns = `repeat(${shape.w}, ${size}px)`;
    mini.style.gridAutoRows = `${size}px`;
    mini.style.gap = `${Math.max(1.5, size * 0.09)}px`;
    for (let r = 0; r < shape.h; r++) {
      for (let c = 0; c < shape.w; c++) {
        const filled = shape.cells.some(([rr, cc]) => rr === r && cc === c);
        const cell = document.createElement('div');
        if (filled) cell.className = pieceSizeClasses(piece);
        else cell.style.visibility = 'hidden';
        mini.appendChild(cell);
      }
    }
    slotEl.appendChild(mini);
  }
}

/* ============================ эффекты ============================ */
function vibrate(pattern) {
  if (navigator.vibrate) {
    try {
      navigator.vibrate(pattern);
    } catch (e) {
      /* ignore */
    }
  }
}

function toast(text) {
  const el = document.createElement('div');
  el.className = 'toast show';
  el.textContent = text;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 950);
}

function popAt(x, y, text) {
  const el = document.createElement('div');
  el.className = 'pop';
  el.textContent = text;
  el.style.left = `${x}px`;
  el.style.top = `${y}px`;
  const colors = ['#ffe27a', '#9ef7b6', '#a9c8ff', '#ffb3f0'];
  el.style.color = colors[Math.floor(Math.random() * colors.length)];
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 950);
}

function cellCenter(r, c) {
  const rect = cells[r * N + c].getBoundingClientRect();
  return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
}

/* ============================ игровой цикл ============================ */
function startSolo(seed) {
  closeDuelConnection();
  state.mode = 'solo';
  state.duel = null;
  state.game = new Game(seed);
  state.playing = true;
  state.selected = null;
  state.screen = null;
  showScreen(null);
  duelbarEl.classList.remove('on');
  stopTimer();
  paintBoard();
  renderTray();
  updateScore(false);
  updateBest();
}

function applyPlacement(slot, row, col) {
  const game = state.game;
  if (!game || !state.playing) return false;
  const res = game.place(slot, row, col);
  if (!res.ok) {
    sfx.fail();
    vibrate(30);
    return false;
  }
  state.selected = null;
  sfx.place();
  vibrate(10);
  paintBoard(res.filled);
  renderTray();
  updateScore(true);

  if (res.lineCount > 0) {
    sfx.clear(res.lineCount, res.combo);
    vibrate([12, 24, 12]);
    res.clearedCells.forEach((at, i) => {
      const el = cells[at];
      el.className = `cell block b${res.clearedColors[i] || 1} clear`;
    });
    const mid = res.clearedCells[Math.floor(res.clearedCells.length / 2)];
    const p = cellCenter(Math.floor(mid / N), mid % N);
    popAt(p.x - 12, p.y - 10, `+${res.points}`);
    const label = res.combo > 1
      ? `КОМБО x${Math.min(res.combo, 5)}`
      : res.lineCount > 1
        ? `${res.lineCount} ЛИНИИ!`
        : 'ЛИНИЯ!';
    if (res.lineCount > 1 || res.combo > 1) toast(label);
    setTimeout(() => {
      for (const at of res.clearedCells) cells[at].classList.remove('clear');
      paintBoard();
    }, 300);
  } else {
    const p = cellCenter(row, col);
    popAt(p.x - 8, p.y - 12, `+${res.points}`);
    setTimeout(() => paintBoard(), 180);
  }

  updateBest();
  sendProgress();
  if (res.dead) onLocalDead();
  return true;
}

function onLocalDead() {
  state.playing = false;
  state.selected = null;
  if (state.mode === 'duel') {
    sfx.over();
    toast('НЕТ ХОДОВ');
    send({ t: 'dead', s: state.game.score });
    // очки зафиксированы, ждём конца таймера
  } else {
    sfx.over();
    updateBest();
    $('overScore').textContent = String(state.game.score);
    $('overSub').textContent = state.best > state.game.score
      ? `Рекорд: ${state.best}`
      : 'Новый рекорд! 🎉';
    showScreen('screenOver');
  }
}

/* ============================ drag & drop ============================ */
function boardMetrics() {
  const a = cells[0].getBoundingClientRect();
  const b = cells[1].getBoundingClientRect();
  const d = cells[N].getBoundingClientRect();
  return {
    left: a.left,
    top: a.top,
    cellW: a.width,
    cellH: a.height,
    stepX: b.left - a.left,
    stepY: d.top - a.top,
  };
}

function buildDragPiece(piece, m) {
  const { shape } = piece;
  const gap = Math.max(2, m.stepX - m.cellW);
  dragEl.innerHTML = '';
  dragEl.style.display = 'grid';
  dragEl.style.gridTemplateColumns = `repeat(${shape.w}, ${m.cellW}px)`;
  dragEl.style.gridAutoRows = `${m.cellH}px`;
  dragEl.style.gap = `${gap}px`;
  for (let r = 0; r < shape.h; r++) {
    for (let c = 0; c < shape.w; c++) {
      const filled = shape.cells.some(([rr, cc]) => rr === r && cc === c);
      const cell = document.createElement('div');
      if (filled) cell.className = `piece-cell b${piece.color}`;
      else cell.style.visibility = 'hidden';
      dragEl.appendChild(cell);
    }
  }
  return {
    width: shape.w * m.cellW + (shape.w - 1) * gap,
    height: shape.h * m.cellH + (shape.h - 1) * gap,
  };
}

function clearGhost() {
  for (const el of cells) el.classList.remove('ghost-ok', 'ghost-bad');
}

function showGhost(slot, row, col) {
  clearGhost();
  const piece = state.game.tray[slot];
  if (!piece) return;
  const ok = state.game.canPlaceAt(slot, row, col);
  const { shape } = piece;
  if (row < -2 || col < -2 || row > N + 1 || col > N + 1) return;
  for (const [r, c] of shape.cells) {
    const rr = row + r;
    const cc = col + c;
    if (rr < 0 || cc < 0 || rr >= N || cc >= N) continue;
    cells[rr * N + cc].classList.add(ok ? 'ghost-ok' : 'ghost-bad');
  }
}

function startDrag(ev, slotEl) {
  const slot = Number(slotEl.dataset.slot);
  const piece = state.game && state.game.tray[slot];
  if (!piece || !state.playing) return;
  unlockAudio();
  sfx.pick();
  const m = boardMetrics();
  const size = buildDragPiece(piece, m);
  const pointer = { x: ev.clientX, y: ev.clientY };
  const isTouch = ev.pointerType !== 'mouse';
  const offsetY = isTouch ? size.height / 2 + 46 : 0;
  state.drag = { slot, size, m, moved: false, pointer, offsetY };
  moveDrag(ev.clientX, ev.clientY);
  dragEl.style.display = 'grid';
  state.selected = slot;
  renderTray();

  const onMove = (e) => {
    if (!state.drag) return;
    if (Math.abs(e.clientX - pointer.x) > 6 || Math.abs(e.clientY - pointer.y) > 6) {
      state.drag.moved = true;
    }
    moveDrag(e.clientX, e.clientY);
  };
  const onUp = (e) => {
    window.removeEventListener('pointermove', onMove);
    window.removeEventListener('pointerup', onUp);
    window.removeEventListener('pointercancel', onUp);
    endDrag(e);
  };
  window.addEventListener('pointermove', onMove, { passive: true });
  window.addEventListener('pointerup', onUp);
  window.addEventListener('pointercancel', onUp);
}

function moveDrag(x, y) {
  const d = state.drag;
  if (!d) return;
  const left = x - d.size.width / 2;
  const top = y - d.size.height / 2 - d.offsetY;
  dragEl.style.transform = `translate3d(${left}px, ${top}px, 0)`;
  const col = Math.round((left - d.m.left) / d.m.stepX);
  const row = Math.round((top - d.m.top) / d.m.stepY);
  d.target = { row, col };
  const piece = state.game.tray[d.slot];
  if (!piece) return;
  if (row + piece.shape.h > 0 && col + piece.shape.w > 0 && row < N && col < N) {
    showGhost(d.slot, row, col);
  } else {
    clearGhost();
  }
}

function endDrag() {
  const d = state.drag;
  state.drag = null;
  dragEl.style.display = 'none';
  dragEl.innerHTML = '';
  clearGhost();
  if (!d || !state.game) return;
  const piece = state.game.tray[d.slot];
  if (!piece) return;
  if (!d.moved && d.target) {
    // тап по лотку — только выбор фигуры
    state.selected = d.slot;
    renderTray();
    return;
  }
  if (!d.target) {
    state.selected = null;
    renderTray();
    return;
  }
  const { row, col } = d.target;
  if (applyPlacement(d.slot, row, col)) return;
  state.selected = null;
  renderTray();
}

function findAnchor(slot, row, col) {
  const piece = state.game.tray[slot];
  if (!piece) return null;
  const order = [];
  for (let dr = -2; dr <= 2; dr++) {
    for (let dc = -2; dc <= 2; dc++) {
      order.push([row + dr, col + dc, Math.abs(dr) + Math.abs(dc)]);
    }
  }
  order.sort((a, b) => a[2] - b[2]);
  for (const [r, c] of order) {
    if (state.game.canPlaceAt(slot, r, c)) return { row: r, col: c };
  }
  return null;
}

/* ============================ ввод ============================ */
for (const slotEl of trayEl.children) {
  slotEl.addEventListener('pointerdown', (ev) => {
    ev.preventDefault();
    if (!state.playing) return;
    startDrag(ev, slotEl);
  });
}

boardEl.addEventListener('pointerdown', (ev) => {
  if (!state.playing || state.selected === null || state.drag) return;
  ev.preventDefault();
  const m = boardMetrics();
  const col = Math.floor((ev.clientX - m.left + (m.stepX - m.cellW) / 2) / m.stepX);
  const row = Math.floor((ev.clientY - m.top + (m.stepY - m.cellH) / 2) / m.stepY);
  if (row < 0 || col < 0 || row >= N || col >= N) return;
  const anchor = findAnchor(state.selected, row, col);
  if (!anchor) {
    // попробуем поставить с текущей позиции как есть (для наглядности подсветки)
    applyPlacement(state.selected, row, col);
    return;
  }
  applyPlacement(state.selected, anchor.row, anchor.col);
});

/* ============================ экраны ============================ */
function showScreen(id) {
  state.screen = id;
  for (const s of SCREENS) {
    $(s).classList.toggle('on', s === id);
  }
}

function goMenu() {
  state.playing = false;
  state.selected = null;
  stopTimer();
  closeDuelConnection();
  duelbarEl.classList.remove('on');
  $('netChoice').style.display = 'flex';
  $('netHost').style.display = 'none';
  $('netJoin').style.display = 'none';
  $('btChoice').style.display = 'flex';
  $('btHostBox').style.display = 'none';
  $('btJoinBox').style.display = 'none';
  setStatus('hostStatus', 'Создаю комнату…', false);
  setStatus('joinStatus', 'Введите код комнаты друга', false);
  setStatus('btHostStatus', 'Ждём подключения друга…', false);
  setStatus('btJoinStatus', 'Выберите сопряжённое устройство', false);
  updateBest();
  showScreen('screenMenu');
}

function setStatus(id, text, isError) {
  const el = $(id);
  el.textContent = text;
  el.classList.toggle('err', !!isError);
}

/* ============================ дуэль: сеть ============================ */
function randomSeed() {
  const b = new Uint32Array(1);
  (window.crypto || window.msCrypto).getRandomValues(b);
  return b[0] >>> 0;
}

function setDuelUI(on) {
  duelbarEl.classList.toggle('on', on);
}

function resetOpponent() {
  oppScoreEl.textContent = '0';
  for (const m of miniCells) m.classList.remove('on');
}

function closeDuelConnection() {
  if (state.duel && state.duel.transport) {
    try {
      state.duel.transport.close();
    } catch (e) {
      /* ignore */
    }
  }
  const had = !!state.duel;
  state.duel = null;
  setDuelUI(false);
  if (had) resetOpponent();
}

function send(obj) {
  if (state.duel && state.duel.transport) state.duel.transport.send(obj);
}

function sendProgress() {
  if (!state.duel || state.mode !== 'duel' || !state.game) return;
  const now = Date.now();
  if (now - state.sendingTimer < 120) return;
  state.sendingTimer = now;
  send({ t: 'p', s: state.game.score, m: state.game.mask() });
}

function paintOpponent(mask) {
  if (!mask) return;
  for (let r = 0; r < N; r++) {
    const byte = parseInt(mask.substr(r * 2, 2), 16) || 0;
    for (let c = 0; c < N; c++) {
      miniCells[r * N + c].classList.toggle('on', (byte & (1 << c)) !== 0);
    }
  }
}

function beginDuel(seed) {
  state.mode = 'duel';
  state.game = new Game(seed);
  state.playing = true;
  state.selected = null;
  state.screen = null;
  showScreen(null);
  resetOpponent();
  setDuelUI(true);
  paintBoard();
  renderTray();
  updateScore(false);
  updateBest();
  const duel = state.duel;
  duel.seed = seed;
  duel.endsAt = Date.now() + DUEL_MS;
  duel.finished = false;
  duel.oppFinal = null;
  duel.oppDead = false;
  duel.oppScore = 0;
  updateTimerLabel();
  countdown(() => {
    duel.endsAt = Date.now() + DUEL_MS;
    startTimer();
    state.playing = true;
  });
}

function countdown(done) {
  state.playing = false;
  const seq = ['3', '2', '1', 'СТАРТ!'];
  let i = 0;
  const tick = () => {
    if (state.screen || !state.duel) return;
    if (i >= seq.length) {
      state.playing = true;
      done && done();
      return;
    }
    toast(seq[i]);
    sfx.tick();
    i++;
    setTimeout(tick, 520);
  };
  tick();
}

function startTimer() {
  stopTimer();
  updateTimerLabel();
  state.timerId = setInterval(() => {
    if (!state.duel || state.duel.finished) return;
    const left = state.duel.endsAt - Date.now();
    updateTimerLabel();
    if (left <= 0) {
      finishDuel('time');
    }
  }, 200);
}

function stopTimer() {
  if (state.timerId) {
    clearInterval(state.timerId);
    state.timerId = null;
  }
}

function updateTimerLabel() {
  if (!state.duel) {
    timerEl.textContent = '2:30';
    return;
  }
  const left = Math.max(0, state.duel.endsAt - Date.now());
  const total = Math.ceil(left / 1000);
  const mm = Math.floor(total / 60);
  const ss = String(total % 60).padStart(2, '0');
  timerEl.textContent = `${mm}:${ss}`;
  timerEl.classList.toggle('low', left <= 20000);
}

function finishDuel(reason) {
  const duel = state.duel;
  if (!duel) return;
  if (duel.finished) {
    // результат уже показан — просто обновляем счёт соперника, если он пришёл позже
    renderDuelResult();
    return;
  }
  duel.finished = true;
  state.playing = false;
  stopTimer();
  const mine = state.game ? state.game.score : 0;
  send({ t: 'end', s: mine });
  updateBest();
  duel.reason = reason;
  renderDuelResult();
}

function renderDuelResult() {
  const duel = state.duel;
  if (!duel) return;
  const mine = state.game ? state.game.score : 0;
  const oppFinal = duel.oppFinal != null ? duel.oppFinal : duel.oppScore;
  let title;
  let cls;
  if (mine > oppFinal) {
    title = 'ПОБЕДА!';
    cls = 'win';
    sfx.win();
  } else if (mine < oppFinal) {
    title = 'ПОРАЖЕНИЕ';
    cls = 'lose';
    sfx.lose();
  } else {
    title = 'НИЧЬЯ';
    cls = '';
    sfx.tick();
  }
  $('duelTitle').textContent = title;
  $('duelTitle').style.color = cls === 'win' ? '#67e39a' : cls === 'lose' ? '#ff8d98' : '';
  $('duelYou').textContent = String(mine);
  $('duelYou').className = cls;
  $('duelOpp').textContent = String(oppFinal);
  $('duelOpp').className = cls === 'win' ? 'lose' : cls === 'lose' ? 'win' : '';
  $('duelSub').textContent = duel.reason === 'disconnect'
    ? 'Соперник отключился.'
    : `Время вышло · ${state.best ? 'рекорд ' + state.best : ''}`;
  showScreen('screenDuelEnd');
}

function handleDuelMessage(msg) {
  if (!msg || typeof msg !== 'object') return;
  const duel = state.duel;
  if (!duel) return;
  switch (msg.t) {
    case 'hello':
      if (duel.role === 'host') {
        const seed = randomSeed();
        send({ t: 'start', seed, dur: DUEL_MS });
        beginDuel(seed);
      }
      break;
    case 'start':
      if (duel.role === 'guest' && (!state.playing || duel.finished)) {
        duel.started = true;
        beginDuel(msg.seed >>> 0);
      }
      break;
    case 'p':
      duel.oppScore = msg.s || 0;
      oppScoreEl.textContent = String(duel.oppScore);
      paintOpponent(msg.m);
      break;
    case 'dead':
      duel.oppDead = true;
      duel.oppScore = msg.s || duel.oppScore;
      oppScoreEl.textContent = String(duel.oppScore);
      toast('СОПЕРНИК ЗАСТРЯЛ');
      break;
    case 'end':
      duel.oppFinal = msg.s || 0;
      duel.oppScore = duel.oppFinal;
      oppScoreEl.textContent = String(duel.oppFinal);
      if (duel.finished) finishDuel('time');
      break;
    case 'rematch':
      if (duel.role === 'host') {
        const seed = randomSeed();
        send({ t: 'start', seed, dur: DUEL_MS });
        beginDuel(seed);
      }
      break;
    case 'bye':
      if (!duel.finished) {
        duel.oppFinal = 0;
        finishDuel('disconnect');
      }
      break;
    default:
      break;
  }
}

function wireTransport(transport, role) {
  state.duel = {
    transport,
    role,
    started: role === 'host',
    oppScore: 0,
    oppFinal: null,
    oppDead: false,
    finished: false,
  };
  transport.on('message', (msg) => handleDuelMessage(msg));
  transport.on('close', () => {
    if (state.duel && state.duel.transport === transport) {
      if (!state.duel.finished && state.playing) {
        state.duel.oppFinal = state.duel.oppScore;
        finishDuel('disconnect');
      }
    }
  });
}

/* ---------- сеть: создание / вход ---------- */
function createRoom() {
  unlockAudio();
  sfx.click();
  const code = makeCode(4);
  $('roomCode').textContent = code;
  $('netChoice').style.display = 'none';
  $('netHost').style.display = 'block';
  $('netJoin').style.display = 'none';
  setStatus('hostStatus', 'Создаю комнату…', false);
  const transport = new PeerTransport('host', code);
  wireTransport(transport, 'host');
  transport.on('ready', () => {
    setStatus('hostStatus', 'Комната готова. Ждём друга…', false);
  });
  transport.on('error', (msg) => setStatus('hostStatus', msg, true));
  transport.on('open', () => {
    setStatus('hostStatus', 'Друг подключился!', false);
  });
}

function joinRoom() {
  unlockAudio();
  sfx.click();
  const code = ($('joinCode').value || '').trim().toUpperCase();
  if (code.length < 4) {
    setStatus('joinStatus', 'Код из 4 символов', true);
    return;
  }
  setStatus('joinStatus', 'Подключаюсь…', false);
  const transport = new PeerTransport('guest', code);
  wireTransport(transport, 'guest');
  transport.on('error', (msg) => setStatus('joinStatus', msg, true));
  transport.on('open', () => {
    setStatus('joinStatus', 'Соединение установлено!', false);
    send({ t: 'hello' });
  });
}

/* ---------- bluetooth ---------- */
function btPermissionsThen(cb) {
  if (!hasBluetoothBridge()) {
    setStatus('btHostStatus', 'Bluetooth доступен только в приложении', true);
    return;
  }
  cb();
}

function btListDevices() {
  const list = $('btDevices');
  list.innerHTML = '';
  if (!hasBluetoothBridge()) {
    setStatus('btJoinStatus', 'Bluetooth доступен только в APK-версии', true);
    return;
  }
  let devices = [];
  try {
    devices = JSON.parse(window.BB.pairedDevices() || '[]');
  } catch (e) {
    devices = [];
  }
  if (!devices.length) {
    setStatus('btJoinStatus', 'Нет сопряжённых устройств. Сопрягите телефон в настройках Bluetooth.', true);
    return;
  }
  setStatus('btJoinStatus', 'Выберите устройство друга', false);
  for (const dev of devices) {
    const btn = document.createElement('button');
    btn.className = 'dev';
    btn.innerHTML = `${dev.name || 'Без имени'}<small>${dev.address || ''}</small>`;
    btn.addEventListener('click', () => {
      sfx.click();
      setStatus('btJoinStatus', `Подключаюсь к ${dev.name || dev.address}…`, false);
      const transport = new BtTransport('guest', dev.address);
      wireTransport(transport, 'guest');
      transport.on('open', () => {
        setStatus('btJoinStatus', 'Соединение установлено!', false);
        send({ t: 'hello' });
      });
      transport.on('error', (msg) => setStatus('btJoinStatus', msg, true));
    });
    list.appendChild(btn);
  }
}

function btHost() {
  unlockAudio();
  sfx.click();
  $('btChoice').style.display = 'none';
  $('btHostBox').style.display = 'block';
  setStatus('btHostStatus', 'Ждём подключения друга…', false);
  const transport = new BtTransport('host');
  wireTransport(transport, 'host');
  transport.on('open', () => setStatus('btHostStatus', 'Друг подключился!', false));
  transport.on('error', (msg) => setStatus('btHostStatus', msg, true));
}

/* ============================ кнопки ============================ */
$('btnSolo').addEventListener('click', () => {
  unlockAudio();
  sfx.click();
  startSolo();
});

$('btnNet').addEventListener('click', () => {
  sfx.click();
  state.screen = 'screenNet';
  $('netChoice').style.display = 'flex';
  $('netHost').style.display = 'none';
  $('netJoin').style.display = 'none';
  showScreen('screenNet');
});

$('btnBt').addEventListener('click', () => {
  sfx.click();
  $('btChoice').style.display = 'flex';
  $('btHostBox').style.display = 'none';
  $('btJoinBox').style.display = 'none';
  showScreen('screenBt');
});

$('btnHow').addEventListener('click', () => {
  sfx.click();
  showScreen('screenHow');
});

$('btnApk').addEventListener('click', () => {
  sfx.click();
  window.location.href = 'apk/BlockBlastDuel.apk';
});

document.querySelectorAll('[data-back]').forEach((btn) => {
  btn.addEventListener('click', () => {
    sfx.click();
    showScreen(btn.dataset.back);
  });
});

$('btnCreateRoom').addEventListener('click', createRoom);
$('btnJoinRoom').addEventListener('click', () => {
  sfx.click();
  $('netChoice').style.display = 'none';
  $('netJoin').style.display = 'block';
  $('joinCode').value = '';
  setStatus('joinStatus', 'Введите код комнаты друга', false);
  $('joinCode').focus();
});
$('btnJoinGo').addEventListener('click', joinRoom);
$('joinCode').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') joinRoom();
});
$('btnCopyCode').addEventListener('click', async () => {
  const code = $('roomCode').textContent;
  try {
    await navigator.clipboard.writeText(code);
    toast('КОД СКОПИРОВАН');
  } catch (e) {
    toast(code);
  }
});

$('btnNetCancel').addEventListener('click', () => {
  sfx.click();
  goMenu();
});
$('btnBtCancel').addEventListener('click', () => {
  sfx.click();
  goMenu();
});
$('btnBtHost').addEventListener('click', btHost);
$('btnBtJoin').addEventListener('click', () => {
  sfx.click();
  $('btChoice').style.display = 'none';
  $('btJoinBox').style.display = 'block';
  btListDevices();
});
$('btnBtRefresh').addEventListener('click', () => {
  sfx.click();
  btListDevices();
});

$('btnAgain').addEventListener('click', () => {
  sfx.click();
  startSolo();
});
$('btnOverMenu').addEventListener('click', () => {
  sfx.click();
  goMenu();
});

$('btnRematch').addEventListener('click', () => {
  sfx.click();
  if (!state.duel) {
    goMenu();
    return;
  }
  if (state.duel.role === 'host') {
    const seed = randomSeed();
    send({ t: 'start', seed, dur: DUEL_MS });
    beginDuel(seed);
  } else {
    send({ t: 'rematch' });
    $('duelSub').textContent = 'Ждём ответа соперника…';
  }
});
$('btnDuelMenu').addEventListener('click', () => {
  sfx.click();
  send({ t: 'bye' });
  goMenu();
});

$('btnMenu').addEventListener('click', () => {
  sfx.click();
  if (state.screen) {
    if (state.screen !== 'screenMenu') goMenu();
    return;
  }
  if (!state.game) return;
  $('pauseSub').textContent = state.mode === 'duel'
    ? 'Таймер дуэли не останавливается, выход = поражение'
    : `Счёт: ${state.game.score}`;
  showScreen('screenPause');
});
$('btnResume').addEventListener('click', () => {
  sfx.click();
  showScreen(null);
});
$('btnNewSolo').addEventListener('click', () => {
  sfx.click();
  startSolo();
});
$('btnPauseMenu').addEventListener('click', () => {
  sfx.click();
  if (state.mode === 'duel') send({ t: 'bye' });
  goMenu();
});

$('btnSound').addEventListener('click', () => {
  unlockAudio();
  const next = !isSoundEnabled();
  setSoundEnabled(next);
  $('btnSound').textContent = next ? '🔊' : '🔇';
  if (next) sfx.click();
});

/* ============================ общие обновления ============================ */
window.addEventListener('resize', () => {
  dragEl.style.display = 'none';
  renderTray();
});

document.addEventListener('visibilitychange', () => {
  if (document.hidden && state.game && state.playing && !state.duel) {
    // в соло можно паузить, в дуэли таймер идёт
  }
});

window.handleAndroidBack = function () {
  if (state.screen === 'screenPause') {
    showScreen(null);
    return 'handled';
  }
  if (state.screen && state.screen !== 'screenMenu') {
    goMenu();
    return 'handled';
  }
  if (state.duel) {
    send({ t: 'bye' });
    goMenu();
    return 'handled';
  }
  if (state.screen === 'screenMenu' || !state.screen) {
    if (!state.screen) {
      goMenu();
      return 'handled';
    }
    return 'exit';
  }
  return 'handled';
};

// отладочный доступ (используется автотестами интерфейса)
window.__bb = {
  state,
  applyPlacement,
  startSolo,
  handleDuelMessage,
  finishDuel,
  showScreen,
  goMenu,
  paintBoard,
  renderTray,
  wireTransport,
  send,
  beginDuel,
  DUEL_MS,
};

/* ============================ старт ============================ */
$('btnSound').textContent = isSoundEnabled() ? '🔊' : '🔇';
if (!hasBluetoothBridge()) {
  // в браузере Bluetooth недоступен — прячем кнопку и ссылку на APK
  $('btnBt').style.display = 'none';
} else {
  $('btnApk').style.display = 'none';
}
state.game = null;
paintBoard();
renderTray();
updateBest();
showScreen('screenMenu');
