import { useCallback, useEffect, useRef, useState } from 'react';
import { getCurrentTrip } from '../services/trip/tripApi';

// Polling سبک روی trip/current؛ در فاز Realtime با Eventهای WebSocket جایگزین می‌شود
export default function useTripPolling(intervalMs = 4000) {
  const [trip, setTripState] = useState(null);
  const [ready, setReady] = useState(false);
  const [offline, setOffline] = useState(false);
  const epoch = useRef(0);

  const poll = useCallback(async () => {
    const mine = epoch.current;
    try {
      const t = await getCurrentTrip();
      if (mine !== epoch.current) return; // بین راه، state دستی عوض شده
      setTripState(t);
      setOffline(false);
    } catch {
      if (mine !== epoch.current) return;
      setOffline(true);
    } finally {
      setReady(true);
    }
  }, []);

  // تغییر دستی (مثلاً از پاسخ start/complete/cancel) پاسخ‌های Polling قدیمی را بی‌اثر می‌کند
  const setTrip = useCallback((t) => {
    epoch.current += 1;
    setTripState(t);
  }, []);

  useEffect(() => {
    poll();
    const id = setInterval(() => {
      if (!document.hidden) poll();
    }, intervalMs);
    const onVisible = () => {
      if (!document.hidden) poll();
    };
    const onRefresh = () => poll();

    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('hamsuo:refresh-trip', onRefresh);
    return () => {
      clearInterval(id);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('hamsuo:refresh-trip', onRefresh);
    };
  }, [poll, intervalMs]);

  return { trip, setTrip, ready, offline };
}