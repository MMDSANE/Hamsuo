import { useEffect, useRef, useSyncExternalStore } from 'react';
import { subscribe, onStatus, getStatus } from '../services/realtime/socket';

export function useRealtimeStatus() {
  return useSyncExternalStore(onStatus, getStatus);
}

// types: یک رشته یا آرایه‌ای از Eventها؛ handler همیشه آخرین نسخه است
export function useRealtimeEvent(types, handler) {
  const ref = useRef(handler);
  useEffect(() => {
    ref.current = handler;
  });

  const key = Array.isArray(types) ? types.join('|') : types;

  useEffect(() => {
    const list = Array.isArray(types) ? types : [types];
    const offs = list.map((t) => subscribe(t, (payload, type) => ref.current(payload, type)));
    return () => offs.forEach((off) => off());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
}