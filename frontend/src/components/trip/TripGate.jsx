import {useEffect, useRef, useState} from 'react';
import useTripPolling from '../../hooks/useTripPolling';
import {useRealtimeEvent} from '../../hooks/useRealtime';
import TripScreen from './TripScreen';
import TripEnded from './TripEnded';
import {useAuthStore} from '../../services/auth/authStore';
import {usePassengerStore} from '../../services/passenger/passengerStore';
import {T, FONT, glass} from '../common/ui';
import SosButton from '../safety/SosButton';

export default function TripGate({children}) {
    const role = useAuthStore((s) => s.role);
    const {trip, setTrip, ready, offline} = useTripPolling();
    const [ended, setEnded] = useState(null);
    const prev = useRef(null); // آخرین سفر فعالِ دیده‌شده

    useEffect(() => {
        if (trip) prev.current = trip;
    }, [trip]);

    // سفر فعال شد: صفحه‌ی «پایان» قبلی و وضعیت محلی پیشنهادهای مسافر دیگر معتبر نیستند
    useEffect(() => {
        if (!trip?.id) return;
        setEnded(null);
        if (role === 'passenger') usePassengerStore.getState().reset();
    }, [trip?.id, role]);

    // شبکه‌ی ایمنی: سفر از پاسخ Polling ناپدید شد (مثلاً لغو توسط طرف مقابل)
    // ongoing → پایان‌یافته، pending → لغوشده
    useEffect(() => {
        if (trip || !ready || !prev.current) return;
        const last = prev.current;
        prev.current = null;
        setEnded({kind: last.status === 'ongoing' ? 'completed' : 'cancelled', trip: last});
    }, [trip, ready]);

    // وقتی خود کاربر سفر را پایان یا لغو می‌کند، پاسخ سرور دقیق‌تر است
    const finish = (kind, t) => {
        const last = prev.current;
        prev.current = null;
        setTrip(null);
        setEnded({kind, trip: t?.left ? last : t});
    };

    // Eventهای Realtime: بدون انتظار برای Polling
    const endFromEvent = (kind) => (payload) => {
        const last = prev.current;
        if (!last) return; // قبلاً توسط خود کاربر یا Polling مدیریت شده
        if (payload?.trip_id && payload.trip_id !== last.id) return;
        prev.current = null;
        setTrip(null);
        setEnded({kind, trip: {...last, final_fare: payload?.final_fare ?? last.final_fare}});
    };
    useRealtimeEvent('trip.completed', endFromEvent('completed'));
    useRealtimeEvent('trip.cancelled', endFromEvent('cancelled'));

    if (!ready) {
        return (
            <div
                dir="rtl"
                style={{
                    minHeight: '100dvh',
                    display: 'grid',
                    placeItems: 'center',
                    background: T.bg,
                    color: T.textSecondary,
                    fontFamily: FONT
                }}
            >
                در حال بارگذاری...
            </div>
        );
    }

    if (trip) {
        return (
            <>
                <TripScreen trip={trip} onChange={setTrip} onFinish={finish}/>
                {role === 'passenger' && <SosButton key={trip.id} tripId={trip.id}/>}
            </>
        );
    }
    if (ended) return <TripEnded ended={ended} onClose={() => setEnded(null)}/>;

    return (
        <>
            {offline && (
                <div
                    dir="rtl"
                    style={{
                        ...glass,
                        position: 'fixed',
                        top: 8,
                        left: 8,
                        right: 8,
                        zIndex: 200,
                        padding: '8px 12px',
                        color: T.warning,
                        fontSize: 13,
                        textAlign: 'center'
                    }}
                >
                    ارتباط با سرور برقرار نیست؛ در حال تلاش دوباره...
                </div>
            )}
            {children}
        </>
    );
}