import {useEffect, useRef, useState} from 'react';
import useTripPolling from '../../hooks/useTripPolling';
import {getLastTrip} from '../../services/trip/tripApi';
import {useRealtimeEvent} from '../../hooks/useRealtime';
import TripScreen from './TripScreen';
import TripEnded from './TripEnded';
import {useAuthStore} from '../../services/auth/authStore';
import {usePassengerStore} from '../../services/passenger/passengerStore';
import {T, FONT, glass} from '../common/ui';
import SosButton from '../safety/SosButton';
import PaymentToast from './PaymentToast';

const DISMISS_KEY = 'hamsuo:endedDismissed';
const RECENT_MS = 24 * 60 * 60 * 1000;

// صفحه‌ی پایانی برای سفری که هنوز پرداخت/امتیازش کامل نشده، فقط تا زمانی
// که کاربر همان وضعیت را بسته باشد پنهان می‌ماند (با تغییر وضعیت پرداخت دوباره می‌آید)
const dismissSignature = (t) => `${t.id}|${t.payment?.is_paid ? 1 : 0}|${t.rated ? 1 : 0}`;

function wasDismissed(t) {
    try {
        return localStorage.getItem(DISMISS_KEY) === dismissSignature(t);
    } catch {
        return false;
    }
}

function rememberDismissed(t) {
    try {
        if (t?.id) localStorage.setItem(DISMISS_KEY, dismissSignature(t));
    } catch {
        // ذخیره‌سازی اختیاری است
    }
}

export default function TripGate({children}) {
    const role = useAuthStore((s) => s.role);
    const {trip, setTrip, ready, offline} = useTripPolling();
    const [ended, setEnded] = useState(null);
    const prev = useRef(null); // آخرین سفر فعالِ دیده‌شده
    const checkedLast = useRef(false);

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

    // ورود/رفرش بعد از پایان سفر (مثلاً برگشت از درگاه پرداخت): اگر پرداخت یا
    // امتیاز آخرین سفر مسافر کامل نشده، صفحه‌ی پایانی از وضعیت واقعی Backend می‌آید
    useEffect(() => {
        if (!ready || trip || ended || checkedLast.current) return;
        checkedLast.current = true;
        if (role !== 'passenger') return;

        (async () => {
            try {
                const last = await getLastTrip();
                if (!last || last.status !== 'completed') return;
                if (Date.now() - Date.parse(last.ended_at) > RECENT_MS) return;
                if (last.payment?.is_paid && last.rated) return;
                if (wasDismissed(last)) return;
                setEnded({kind: 'completed', trip: last});
            } catch {
                // اختیاری؛ شکست آن نباید اپ را مختل کند
            }
        })();
    }, [ready, trip, ended, role]);

    const closeEnded = () => {
        rememberDismissed(ended?.trip);
        setEnded(null);
    };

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
                {role === 'driver' && <PaymentToast/>}
            </>
        );
    }
    if (ended) return <TripEnded ended={ended} onClose={closeEnded}/>;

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