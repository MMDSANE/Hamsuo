import {useCallback, useEffect, useRef, useState} from 'react';
import {getCurrentTrip} from '../services/trip/tripApi';
import {useRealtimeEvent, useRealtimeStatus} from './useRealtime';

const FAST = 4000; // WebSocket قطع است
const SAFETY = 10000; // WebSocket وصل است؛ فقط شبکه‌ی ایمنی (مثلاً لغو سفر که هنوز Event ندارد)

export default function useTripPolling() {
    const wsStatus = useRealtimeStatus();
    const intervalMs = wsStatus === 'open' ? SAFETY : FAST;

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

    // تغییر دستی پاسخ‌های Polling قدیمی را بی‌اثر می‌کند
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

    // Eventها فقط شناسه می‌دهند؛ طبق قرارداد بعدشان GET تکمیلی می‌زنیم
    useRealtimeEvent(
        [
            'auction.accepted',
            'trip.started',
            'trip.completed',
            'trip.cancelled',
            'trip.passenger_joined',
            'trip.passenger_left',
            'trip.joining_closed',
            'trip.passenger_picked_up',
            'payment.paid',
        ],
        poll
    );

    // بعد از هر اتصال یا اتصال مجدد، وضعیت فعلی را از سرور بگیر (Eventهای زمان قطعی گم شده‌اند)
    useEffect(() => {
        if (wsStatus === 'open') poll();
    }, [wsStatus, poll]);

    return {trip, setTrip, ready, offline};
}