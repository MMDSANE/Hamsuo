import { useEffect, useRef, useState } from 'react';
import useTripPolling from '../../hooks/useTripPolling';
import TripScreen from './TripScreen';
import TripEnded from './TripEnded';
import { useAuthStore } from '../../services/auth/authStore';
import { usePassengerStore } from '../../services/passenger/passengerStore';
import { T, FONT, glass } from '../common/ui';
import { isDriverRole } from '../../utils/roles';

const CSS = `
@keyframes tg-rot{to{transform:rotate(360deg)}}
@keyframes tg-blink{50%{opacity:.35}}
.tg-spin{width:28px;height:28px;border-radius:50%;border:3px solid ${T.border};border-top-color:${T.accent};animation:tg-rot .8s linear infinite}
.tg-dot{width:8px;height:8px;border-radius:50%;background:${T.warning};animation:tg-blink 1.2s ease-in-out infinite;flex:none}
`;

export default function TripGate({ children }) {
  const role = useAuthStore((s) => s.role);
  const { trip, setTrip, ready, offline } = useTripPolling();
  const [ended, setEnded] = useState(null);
  const prev = useRef(null); // آخرین سفر فعالِ دیده‌شده

  useEffect(() => {
    if (trip) prev.current = trip;
  }, [trip]);

  // سفر فعال شد: صفحه‌ی «پایان» قبلی و وضعیت محلی پیشنهادهای مسافر دیگر معتبر نیستند
  useEffect(() => {
    if (!trip?.id) return;
    setEnded(null);
    if (!isDriverRole(role)) usePassengerStore.getState().reset();
  }, [trip?.id, role]);

  // سفر از پاسخ Polling ناپدید شد (طرف مقابل پایان داده یا لغو کرده)
  // تا قبل از Realtime: ongoing → پایان‌یافته، pending → لغوشده
  useEffect(() => {
    if (trip || !ready || !prev.current) return;
    const last = prev.current;
    prev.current = null;
    setEnded({ kind: last.status === 'ongoing' ? 'completed' : 'cancelled', trip: last });
  }, [trip, ready]);

  // وقتی خود کاربر سفر را پایان یا لغو می‌کند، پاسخ سرور دقیق‌تر از حدس بالاست
  const finish = (kind, t) => {
    prev.current = null;
    setTrip(null);
    setEnded({ kind, trip: t });
  };

  if (!ready) {
    return (
      <div
        dir="rtl"
        style={{
          minHeight: '100vh',
          display: 'grid',
          placeContent: 'center',
          justifyItems: 'center',
          gap: 12,
          background: T.bg,
          color: T.textSecondary,
          fontFamily: FONT,
          fontSize: 14,
        }}
      >
        <style>{CSS}</style>
        <div className="tg-spin" />
        در حال بارگذاری...
      </div>
    );
  }

  if (trip) return <TripScreen trip={trip} onChange={setTrip} onFinish={finish} />;
  if (ended) return <TripEnded ended={ended} onClose={() => setEnded(null)} />;

  return (
    <>
      {offline && (
        <div
          dir="rtl"
          style={{
            ...glass,
            position: 'fixed',
            top: 'calc(56px + env(safe-area-inset-top, 0px))',
            left: 12,
            right: 12,
            maxWidth: 456,
            margin: '0 auto',
            zIndex: 200,
            padding: '10px 14px',
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            background: 'rgba(245,158,11,.14)',
            border: `1px solid ${T.warning}66`,
            color: '#FCD34D',
            fontFamily: FONT,
            fontSize: 13,
            lineHeight: 1.7,
          }}
        >
          <style>{CSS}</style>
          <span className="tg-dot" />
          ارتباط با سرور برقرار نیست؛ در حال تلاش دوباره...
        </div>
      )}
      {children}
    </>
  );
}