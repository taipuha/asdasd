// Проверка протокола дуэли: две «страницы» приложения, соединённые
// фейковым транспортом (как WebRTC/Bluetooth, но без сети).
import { JSDOM } from 'jsdom';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const root = process.cwd();
execFileSync('node', [path.join(root, 'tools/bundle_web.mjs')], { cwd: root });
const page = path.join(root, 'build/apk/assets/index.html');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const assert = (cond, msg) => {
  if (!cond) {
    console.error('FAIL', msg);
    process.exitCode = 1;
  } else {
    console.log('ok  ', msg);
  }
};

async function loadPlayer(name) {
  const dom = await JSDOM.fromFile(page, {
    runScripts: 'dangerously',
    resources: 'usable',
    pretendToBeVisual: true,
  });
  await sleep(300);
  if (!dom.window.__bb) throw new Error('приложение не загрузилось: ' + name);
  return dom.window;
}

function fakeTransport() {
  return {
    handlers: {},
    peer: null,
    closed: false,
    on(event, cb) {
      (this.handlers[event] || (this.handlers[event] = [])).push(cb);
      return this;
    },
    emit(event, payload) {
      for (const cb of this.handlers[event] || []) cb(payload);
    },
    send(obj) {
      const copy = JSON.parse(JSON.stringify(obj));
      setTimeout(() => {
        if (!this.closed && this.peer && !this.peer.closed) this.peer.emit('message', copy);
      }, 0);
    },
    close() {
      this.closed = true;
      this.emit('close');
      if (this.peer) this.peer.closed = true;
    },
  };
}

function pairTransports() {
  const a = fakeTransport();
  const b = fakeTransport();
  a.peer = b;
  b.peer = a;
  return [a, b];
}

const host = await loadPlayer('host');
const guest = await loadPlayer('guest');

const [tHost, tGuest] = pairTransports();
host.__bb.wireTransport(tHost, 'host');
guest.__bb.wireTransport(tGuest, 'guest');

// гость здоровается → хост стартует матч
guest.__bb.send({ t: 'hello' });
await sleep(200);

assert(host.__bb.state.mode === 'duel', 'хост перешёл в режим дуэли');
assert(guest.__bb.state.mode === 'duel', 'гость перешёл в режим дуэли');
assert(
  host.__bb.state.game.seed === guest.__bb.state.game.seed,
  'одинаковый seed у обоих игроков',
);
const hostPieces = host.__bb.state.game.tray.filter(Boolean).map((p) => p.shape.id);
const guestPieces = guest.__bb.state.game.tray.filter(Boolean).map((p) => p.shape.id);
assert(
  JSON.stringify(hostPieces) === JSON.stringify(guestPieces),
  'одинаковые фигуры в лотке (честная дуэль)',
);
assert(host.document.getElementById('duelbar').classList.contains('on'), 'панель дуэли показана');

// ждём отсчёт 3-2-1
await sleep(2600);
assert(host.__bb.state.playing === true, 'хост может ходить после отсчёта');
assert(guest.__bb.state.playing === true, 'гость может ходить после отсчёта');
assert(host.__bb.state.duel.endsAt > Date.now(), 'таймер идёт');

// хост делает ход → счёт уходит сопернику
let moved = false;
for (let slot = 0; slot < 3 && !moved; slot++) {
  for (let r = 0; r < 8 && !moved; r++) {
    for (let c = 0; c < 8 && !moved; c++) {
      if (host.__bb.state.game.canPlaceAt(slot, r, c)) {
        moved = host.__bb.applyPlacement(slot, r, c);
      }
    }
  }
}
assert(moved === true, 'хост поставил фигуру');
await sleep(400);
assert(
  Number(guest.document.getElementById('oppScore').textContent) === host.__bb.state.game.score,
  'гость видит счёт хоста',
);
const onCells = guest.document.querySelectorAll('#oppMini i.on').length;
assert(onCells > 0, 'гость видит мини-доску соперника');

// конец времени у хоста → результат, гость доигрывает
host.__bb.state.duel.endsAt = Date.now() - 1;
await sleep(500);
assert(host.document.getElementById('screenDuelEnd').classList.contains('on'), 'хост видит итог дуэли');
await sleep(200);

// гость завершает игру сам
guest.__bb.finishDuel('time');
await sleep(300);
assert(guest.document.getElementById('screenDuelEnd').classList.contains('on'), 'гость видит итог дуэли');
const hostFinal = host.document.getElementById('duelOpp').textContent;
assert(hostFinal !== '', 'счёт соперника отображается в итоге');

// реванш: гость просит, хост начинает новый матч
guest.document.getElementById('btnRematch').dispatchEvent(new guest.MouseEvent('click', { bubbles: true }));
await sleep(300);
assert(host.__bb.state.duel.finished === false, 'хост начал реванш');
assert(
  host.__bb.state.game.seed === guest.__bb.state.game.seed,
  'в реванше снова одинаковый seed',
);

// выход в меню закрывает соединение
guest.document.getElementById('btnDuelMenu').dispatchEvent(new guest.MouseEvent('click', { bubbles: true }));
await sleep(200);
assert(guest.document.getElementById('screenMenu').classList.contains('on'), 'гость вернулся в меню');

// закрываем «браузеры», иначе интервалы таймеров держат процесс
host.__bb.state.duel && (host.__bb.state.duel.finished = true);
host.close();
guest.close();
console.log('\nтест дуэли пройден');
