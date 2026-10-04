// کلاینت Singleton برای ws/realtime/ — قالب پیام‌ها: {event_type, payload}

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function wsUrl(token) {
  // http → ws و https → wss؛ اگر Backend روی آدرس دیگری است VITE_WS_URL را ست کن
  const base = import.meta.env.VITE_WS_URL || API.replace(/^http/i, 'ws');
  return `${base.replace(/\/$/, '')}/ws/realtime/?token=${encodeURIComponent(token)}`;
}

// function wsUrl(token) {
//   const base = 'ws://192.168.1.105:8000';
//   return `${base}/ws/realtime/?token=${encodeURIComponent(token)}`;
// }

let ws = null;
let token = null;
let tag = '';
let status = 'idle'; // idle | connecting | open | closed
let retry = 0;
let retryTimer = null;
let manualClose = false;
let fatal = false; // 4001 / 4003: تلاش مجدد بی‌فایده است

const listeners = new Map(); // eventType | '*' → Set<handler>
const statusListeners = new Set();

function setStatus(next) {
  if (next === status) return;
  status = next;
  statusListeners.forEach((fn) => fn(next));
}

function emit(type, payload) {
  if (import.meta.env.DEV) console.debug('[ws]', type, payload);
  [...(listeners.get(type) || []), ...(listeners.get('*') || [])].forEach((fn) => {
    try {
      fn(payload, type);
    } catch (e) {
      console.error('[ws] handler error', type, e);
    }
  });
}

function open() {
  if (!token) return;
  clearTimeout(retryTimer);
  setStatus('connecting');

  const socket = new WebSocket(wsUrl(token));
  ws = socket;

  socket.onopen = () => {
    retry = 0;
    setStatus('open');
  };

  socket.onmessage = (e) => {
    let msg;
    try {
      msg = JSON.parse(e.data);
    } catch {
      return;
    }
    if (msg?.event_type) emit(msg.event_type, msg.payload ?? {});
  };

  socket.onclose = (e) => {
    if (ws !== socket) return; // سوکت قدیمی که عمداً بسته شده
    ws = null;
    setStatus('closed');
    if (manualClose || !token) return;
    if (e.code === 4001 || e.code === 4003) {
      fatal = true;
      return;
    }
    const delay = Math.min(15000, 1000 * 2 ** retry);
    retry += 1;
    retryTimer = setTimeout(open, delay);
  };

  socket.onerror = () => {}; // بعدش onclose صدا زده می‌شود
}

function closeCurrent() {
  if (!ws) return;
  const old = ws;
  ws = null;
  old.close();
}

/** tag: مثلاً نقش کاربر؛ با تغییر آن اتصال دوباره ساخته می‌شود (گروه Channels به نقش وابسته است) */
export function connect(newToken, newTag = '') {
  if (!newToken) return;
  const alive = ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING);
  if (alive && token === newToken && tag === newTag) return;

  manualClose = false;
  fatal = false;
  token = newToken;
  tag = newTag;
  retry = 0;
  closeCurrent();
  open();
}

export function disconnect() {
  manualClose = true;
  token = null;
  tag = '';
  clearTimeout(retryTimer);
  closeCurrent();
  setStatus('idle');
}

export function subscribe(type, handler) {
  if (!listeners.has(type)) listeners.set(type, new Set());
  listeners.get(type).add(handler);
  return () => listeners.get(type)?.delete(handler);
}

export function onStatus(fn) {
  statusListeners.add(fn);
  return () => statusListeners.delete(fn);
}

export const getStatus = () => status;

// بعد از برگشت اینترنت یا برگشت به تب، اگر قطع بود دوباره وصل شو
function kick() {
  if (token && !manualClose && !fatal && !ws) {
    retry = 0;
    open();
  }
}
window.addEventListener('online', kick);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) kick();
});