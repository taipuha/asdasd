// Транспорт для дуэли: P2P через WebRTC (PeerJS) или Bluetooth (нативный мост APK).
// Общий интерфейс: onOpen / onMessage / onError / onClose + send(obj) / close().

const ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
export const PEER_PREFIX = 'bblast-duel-';

export function makeCode(len = 4) {
  let out = '';
  const rnd = new Uint8Array(len);
  (window.crypto || window.msCrypto).getRandomValues(rnd);
  for (let i = 0; i < len; i++) out += ALPHABET[rnd[i] % ALPHABET.length];
  return out;
}

export function hasBluetoothBridge() {
  return typeof window.BB !== 'undefined' && window.BB && typeof window.BB.startServer === 'function';
}

class BaseTransport {
  constructor() {
    this.handlers = { open: [], message: [], error: [], close: [] };
    this.open = false;
    this.closed = false;
  }
  on(event, cb) {
    (this.handlers[event] || (this.handlers[event] = [])).push(cb);
    return this;
  }
  emit(event, payload) {
    for (const cb of this.handlers[event] || []) {
      try {
        cb(payload);
      } catch (e) {
        console.error(e);
      }
    }
  }
  send() {}
  close() {
    this.closed = true;
  }
}

/* ---------------- WebRTC через облако PeerJS ---------------- */
export class PeerTransport extends BaseTransport {
  constructor(role, code) {
    super();
    this.role = role;
    this.code = (code || '').toUpperCase();
    this.peerId = PEER_PREFIX + this.code.toLowerCase();
    this.conn = null;
    this.peer = null;
    if (typeof window.Peer === 'undefined') {
      setTimeout(() => this.emit('error', 'Ошибка: не загрузился сетевой модуль'), 0);
      return;
    }
    this.startTimeout = setTimeout(() => {
      if (!this.open) this.emit('error', 'Не удалось подключиться. Проверьте интернет и код комнаты.');
    }, 25000);
    try {
      this.peer = this.role === 'host'
        ? new window.Peer(this.peerId, { debug: 0 })
        : new window.Peer(undefined, { debug: 0 });
    } catch (e) {
      setTimeout(() => this.emit('error', 'Не удалось создать соединение'), 0);
      return;
    }
    this.peer.on('error', (err) => {
      const type = (err && err.type) || '';
      if (type === 'peer-unavailable') {
        this.emit('error', 'Комната с таким кодом не найдена');
      } else if (type === 'unavailable-id') {
        this.emit('error', 'Код занят, попробуйте снова');
      } else if (type === 'network' || type === 'server-error' || type === 'socket-error') {
        this.emit('error', 'Проблемы с сетью. Проверьте интернет.');
      } else {
        this.emit('error', 'Ошибка соединения: ' + (err && err.message ? err.message : type));
      }
    });
    this.peer.on('open', () => {
      if (this.role === 'guest') this.connectToHost();
      else this.emit('ready');
    });
    if (this.role === 'host') {
      this.peer.on('connection', (conn) => {
        if (this.conn) {
          try {
            conn.close();
          } catch (e) {
            /* ignore */
          }
          return;
        }
        this.bindConn(conn);
      });
    }
  }

  connectToHost() {
    const conn = this.peer.connect(this.peerId, { reliable: true });
    this.bindConn(conn);
  }

  bindConn(conn) {
    this.conn = conn;
    conn.on('open', () => {
      clearTimeout(this.startTimeout);
      this.open = true;
      this.emit('open');
    });
    conn.on('data', (data) => this.emit('message', data));
    conn.on('close', () => {
      if (!this.closed) this.emit('close');
      this.closed = true;
    });
    conn.on('error', () => {
      this.emit('error', 'Соединение прервано');
    });
  }

  send(obj) {
    if (this.conn && this.open) {
      try {
        this.conn.send(obj);
      } catch (e) {
        console.error(e);
      }
    }
  }

  close() {
    super.close();
    clearTimeout(this.startTimeout);
    try {
      if (this.conn) this.conn.close();
    } catch (e) {
      /* ignore */
    }
    try {
      if (this.peer) this.peer.destroy();
    } catch (e) {
      /* ignore */
    }
  }
}

/* ---------------- Bluetooth (нативный мост Android) ---------------- */
export class BtTransport extends BaseTransport {
  constructor(role, address) {
    super();
    this.role = role;
    this.address = address;
    this.buffer = '';
    this.waitUntil = Date.now() + 40000;
    window.btOnConnected = () => {
      this.open = true;
      this.emit('open');
    };
    window.btOnLine = (line) => {
      if (line) this.emit('message', line);
    };
    window.btOnError = (msg) => {
      this.emit('error', msg || 'Ошибка Bluetooth');
    };
    window.btOnDisconnected = () => {
      if (!this.closed) this.emit('close');
      this.closed = true;
    };
    const bridge = window.BB;
    if (!bridge) {
      setTimeout(() => this.emit('error', 'Bluetooth доступен только в приложении'), 0);
      return;
    }
    const perm = bridge.ensurePermissions ? String(bridge.ensurePermissions()) : 'granted';
    if (perm === 'denied') {
      setTimeout(() => this.emit('error', 'Нет разрешения на Bluetooth'), 0);
      return;
    }
    const start = () => {
      try {
        if (this.role === 'host') {
          const ok = bridge.startServer();
          if (!ok) this.emit('error', 'Не удалось включить Bluetooth. Проверьте, что он включён.');
        } else {
          const ok = bridge.connect(address);
          if (!ok) this.emit('error', 'Не удалось подключиться к устройству');
        }
      } catch (e) {
        this.emit('error', 'Bluetooth: ' + (e.message || e));
      }
    };
    if (perm === 'requested') {
      window.btPermissionsResult = (granted) => {
        if (granted) start();
        else this.emit('error', 'Нет разрешения на Bluetooth');
      };
    } else {
      start();
    }
  }

  send(obj) {
    if (this.closed) return;
    const bridge = window.BB;
    if (!bridge) return;
    try {
      bridge.sendLine(JSON.stringify(obj));
    } catch (e) {
      console.error(e);
    }
  }

  close() {
    super.close();
    try {
      if (window.BB) window.BB.stopBt();
    } catch (e) {
      /* ignore */
    }
  }
}
