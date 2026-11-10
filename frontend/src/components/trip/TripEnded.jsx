import { useCallback, useEffect, useState } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { getLastTrip } from '../../services/trip/tripApi';
import { rateDriver } from '../../services/trust/ratingApi';
import { getErrorMessage } from '../../services/api/client';
import { useRealtimeEvent } from '../../hooks/useRealtime';
import { T, FONT, btn, num, toman } from '../common/ui';
import { isDriverRole } from '../../utils/roles';
import PayButton from './PayButton';
import { methodLabel } from './PaymentPanel';
import DriverFinance from './DriverFinance';
import PaymentToast from './PaymentToast';

const CSS = `
@keyframes te-pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes te-ring{0%{transform:scale(1);opacity:.5}100%{transform:scale(1.9);opacity:0}}
@keyframes te-star{0%{transform:scale(1)}50%{transform:scale(1.35) rotate(-8deg)}100%{transform:scale(1)}}
@keyframes te-fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes te-shimmer{0%{background-position:-200px 0}100%{background-position:200px 0}}
.te-badge{animation:te-pop .45s cubic-bezier(.34,1.56,.64,1) both}
.te-ring{position:absolute;inset:0;border-radius:50%;animation:te-ring 1.8s ease-out infinite}
.te-star{background:none;border:0;padding:4px;cursor:pointer;line-height:0;transition:transform .15s}
.te-star:hover{transform:scale(1.15)}
.te-star:focus-visible{outline:2px solid ${T.accent};outline-offset:2px;border-radius:8px}
.te-star.on svg{animation:te-star .35s ease}
.te-in{animation:te-fade .35s ease both}
.te-skel{height:92px;border-radius:16px;border:1px solid ${T.border};
  background:linear-gradient(90deg,${T.surface} 0,${T.surface2} 50%,${T.surface} 100%);
  background-size:400px 100%;animation:te-shimmer 1.3s linear infinite}
.te-root button:not(:disabled):active{transform:scale(.98)}
@media (prefers-reduced-motion: reduce){
  .te-badge,.te-ring,.te-in,.te-skel,.te-star.on svg{animation:none}
}
`;

const LABELS = ['خیلی بد', 'بد', 'معمولی', 'خوب', 'عالی'];
const STAR = 'M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z';

const cardBox = {
  width: '100%',
  boxSizing: 'border-box',
  background: T.surface,
  border: `1px solid ${T.border}`,
  borderRadius: 16,
  padding: '16px 18px',
  display: 'grid',
  gap: 10,
  textAlign: 'start',
};

const durationText = (start, end) => {
  if (!start || !end) return null;
  const sec = Math.max(0, Math.round((Date.parse(end) - Date.parse(start)) / 1000));
  const m = Math.floor(sec / 60);
  if (m < 1) return 'کمتر از ۱ دقیقه';
  if (m < 60) return `${num(m)} دقیقه`;
  return `${num(Math.floor(m / 60))} ساعت و ${num(m % 60)} دقیقه`;
};

const timeText = (iso) => {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleString('fa-IR', { dateStyle: 'medium', timeStyle: 'short' });
  } catch {
    return '';
  }
};

function Hero({ completed }) {
  const tone = completed ? T.success : T.danger;

  return (
    <div style={{ display: 'grid', gap: 14, justifyItems: 'center', textAlign: 'center' }}>
      <div style={{ position: 'relative', width: 84, height: 84 }}>
        <span className="te-ring" style={{ background: `${tone}33` }} />
        <div
          className="te-badge"
          style={{
            position: 'relative',
            width: 84,
            height: 84,
            borderRadius: '50%',
            background: `${tone}22`,
            border: `2px solid ${tone}`,
            color: tone,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          {completed ? (
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12" />
            </svg>
          ) : (
            <svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          )}
        </div>
      </div>

      <div style={{ display: 'grid', gap: 4 }}>
        <b style={{ fontSize: 22 }}>{completed ? 'سفر با موفقیت تمام شد' : 'سفر لغو شد'}</b>
        <span style={{ fontSize: 14, color: T.textSecondary, lineHeight: 1.8 }}>
          {completed ? 'ممنون که با همسو سفر کردی.' : 'این سفر دیگر فعال نیست.'}
        </span>
      </div>
    </div>
  );
}

function Fact({ label, value }) {
  return (
    <div style={{ display: 'grid', gap: 2, minWidth: 0 }}>
      <span style={{ fontSize: 11.5, color: T.textSecondary }}>{label}</span>
      <b style={{ fontSize: 14, color: T.text, overflowWrap: 'anywhere' }}>{value}</b>
    </div>
  );
}

// خلاصه‌ی سفر + مبلغ (برای مسافر: سهم خودش، برای راننده: مبلغ کل)
function Summary({ trip, driver }) {
  const amount = driver ? (trip.total_fare ?? trip.final_fare) : trip.final_fare;
  const duration = durationText(trip.started_at, trip.ended_at);
  const discount = Number(trip.discount_percent || 0);
  const count = Number(trip.passenger_count || trip.passengers?.length || 0);

  return (
    <section className="te-in" style={cardBox} aria-label="خلاصه‌ی سفر">
      <div style={{ display: 'grid', gap: 2 }}>
        <span style={{ color: T.textSecondary, fontSize: 13 }}>
          {driver ? (count > 1 ? 'مبلغ کل سفر' : 'کرایه‌ی سفر') : 'سهم شما از کرایه'}
        </span>
        <span style={{ fontSize: 30, fontWeight: 800 }}>{amount != null ? toman(amount) : '—'}</span>
      </div>

      <div style={{ height: 1, background: T.border }} />

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 10 }}>
        <Fact label="مدت سفر" value={duration || '—'} />
        <Fact label="مسافران" value={count ? `${num(count)} نفر` : '—'} />
        <Fact label="تخفیف" value={discount > 0 ? `${num(discount)}٪` : '—'} />
      </div>
    </section>
  );
}

function Stars({ value, onChange, disabled }) {
  const [hover, setHover] = useState(0);
  const shown = hover || value;

  return (
    <>
      <div dir="ltr" role="radiogroup" aria-label="امتیاز به راننده" style={{ display: 'flex', gap: 4, justifyContent: 'center' }}
        onMouseLeave={() => setHover(0)}>
        {[1, 2, 3, 4, 5].map((n) => {
          const on = n <= shown;
          return (
            <button
              key={`${n}-${value === n}`}
              type="button"
              role="radio"
              aria-checked={value === n}
              aria-label={`${num(n)} از ۵`}
              disabled={disabled}
              className={`te-star${n === value ? ' on' : ''}`}
              onMouseEnter={() => !disabled && setHover(n)}
              onClick={() => onChange(n)}
            >
              <svg width="38" height="38" viewBox="0 0 24 24"
                fill={on ? '#fbbf24' : 'none'}
                stroke={on ? '#fbbf24' : T.textSecondary}
                strokeWidth="1.6" strokeLinejoin="round" aria-hidden="true">
                <path d={STAR} />
              </svg>
            </button>
          );
        })}
      </div>

      <span style={{ fontSize: 13, minHeight: 20, textAlign: 'center', color: shown ? T.text : T.textSecondary }}>
        {shown ? LABELS[shown - 1] : 'روی ستاره‌ها بزن'}
      </span>
    </>
  );
}

// امتیاز و نظر واقعی؛ ثبت در Backend و فقط یک‌بار برای هر سفر
function RatingCard({ trip, rated, onRated, focus }) {
  const [value, setValue] = useState(0);
  const [comment, setComment] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);

  async function submit() {
    setBusy(true);
    setError('');
    try {
      await rateDriver(trip.id, value, comment.trim());
      setDone(true);
      onRated();
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  if (rated || done) {
    return (
      <section className="te-in" style={{ ...cardBox, textAlign: 'center', justifyItems: 'center' }} aria-live="polite">
        <b style={{ color: T.success, fontSize: 15 }}>✓ امتیاز شما ثبت شد</b>
        <span style={{ fontSize: 13, color: T.textSecondary, lineHeight: 1.8 }}>
          از بازخوردت ممنونیم؛ به بهتر شدن سفرها کمک می‌کند.
        </span>
      </section>
    );
  }

  return (
    <section
      className="te-in"
      aria-label="امتیاز به راننده"
      style={{
        ...cardBox,
        justifyItems: 'center',
        gap: 12,
        borderColor: focus ? `${T.primary}88` : T.border,
        boxShadow: focus ? `0 0 0 4px ${T.primary}14` : 'none',
      }}
    >
      <b style={{ fontSize: 16 }}>سفرت چطور بود؟</b>
      <span style={{ color: T.textSecondary, fontSize: 13 }}>به راننده امتیاز بده</span>

      <Stars value={value} onChange={setValue} disabled={busy} />

      <textarea
        value={comment}
        onChange={(e) => setComment(e.target.value.slice(0, 300))}
        disabled={busy}
        rows={3}
        placeholder="نظرت را بنویس (اختیاری)"
        aria-label="نظر درباره‌ی سفر"
        style={{
          width: '100%',
          boxSizing: 'border-box',
          resize: 'vertical',
          minHeight: 76,
          padding: '10px 12px',
          borderRadius: 12,
          border: `1px solid ${T.border}`,
          background: T.surface2,
          color: T.text,
          fontFamily: 'inherit',
          fontSize: 14,
          lineHeight: 1.8,
        }}
      />

      {error && (
        <span role="alert" style={{ color: T.danger, fontSize: 13, textAlign: 'center' }}>
          {error}
        </span>
      )}

      <button
        type="button"
        onClick={submit}
        disabled={busy || value === 0}
        style={{ ...btn(T.primary, '#fff', busy || value === 0), width: '100%' }}
      >
        {busy ? 'در حال ثبت...' : 'ثبت امتیاز'}
      </button>
    </section>
  );
}

// مسافر هنوز پرداخت نکرده: همان گزینه‌های موجود پروژه (آنلاین / نقدی)
function PayCard({ trip, onCash }) {
  const payment = trip.payment;

  return (
    <section className="te-in" aria-label="پرداخت هزینه‌ی سفر" style={{ ...cardBox, borderColor: `${T.warning}55` }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
        <b style={{ fontSize: 15 }}>پرداخت هزینه‌ی سفر</b>
        <span style={{
          background: `${T.warning}1f`, color: T.warning, borderRadius: 999,
          padding: '2px 10px', fontSize: 12, fontWeight: 700,
        }}>
          پرداخت‌نشده
        </span>
      </div>

      <div style={{ display: 'grid', gap: 2 }}>
        <span style={{ fontSize: 12.5, color: T.textSecondary }}>مبلغ قابل پرداخت شما</span>
        <b style={{ fontSize: 24 }}>{toman(payment.remaining ?? payment.amount)}</b>
      </div>

      {payment.status === 'pending' && (
        <span style={{ fontSize: 12.5, color: T.warning, lineHeight: 1.8 }}>
          یک پرداخت در حال بررسی است. اگر مبلغ از حسابت کسر شده، چند لحظه صبر کن.
        </span>
      )}

      <PayButton tripId={trip.id} />

      <button type="button" onClick={onCash} style={{ ...btn(T.surface2, T.text), width: '100%' }}>
        پرداخت نقدی به راننده
      </button>
    </section>
  );
}

function PaidCard({ payment }) {
  return (
    <section className="te-in" aria-label="وضعیت پرداخت" style={{ ...cardBox, borderColor: `${T.success}55`, background: `${T.success}0f` }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
        <b style={{ color: T.success, fontSize: 15 }}>✓ پرداخت‌شده</b>
        <b style={{ fontSize: 16 }}>{toman(payment.paid_amount)}</b>
      </div>
      <span style={{ fontSize: 12.5, color: T.textSecondary, lineHeight: 1.8 }}>
        {methodLabel(payment.method)}
        {payment.paid_at ? ` · ${timeText(payment.paid_at)}` : ''}
        {payment.ref_id ? ` · کد پیگیری ${num(payment.ref_id, { useGrouping: false })}` : ''}
      </span>
    </section>
  );
}

export default function TripEnded({ ended, onClose }) {
  const role = useAuthStore((s) => s.role);
  const driver = isDriverRole(role);
  const completed = ended.kind === 'completed';

  const [trip, setTrip] = useState(ended.trip);
  const [loading, setLoading] = useState(completed);
  const [loadError, setLoadError] = useState(false);
  const [cash, setCash] = useState(false);
  const [rated, setRated] = useState(false);

  // وضعیت واقعی پرداخت/امتیاز از Backend (نه حدس فرانت)
  const load = useCallback(async () => {
    if (!completed) return;
    try {
      const fresh = await getLastTrip();
      if (fresh && (!ended.trip?.id || fresh.id === ended.trip.id)) {
        setTrip(fresh);
      }
      setLoadError(false);
    } catch {
      setLoadError(true);
    } finally {
      setLoading(false);
    }
  }, [completed, ended.trip?.id]);

  useEffect(() => {
    load();
  }, [load]);

  // پرداخت موفق (حتی از تب دیگر) → صفحه فوراً به حالت امتیازدهی می‌رود
  useRealtimeEvent('payment.paid', load);

  const payment = trip?.payment || null;
  const paid = Boolean(payment?.is_paid);
  const isRated = rated || Boolean(trip?.rated);

  return (
    <div
      dir="rtl"
      className="te-root"
      style={{
        minHeight: '100dvh',
        display: 'grid',
        justifyItems: 'center',
        alignContent: 'start',
        padding: 'max(24px, env(safe-area-inset-top, 0px)) 16px max(24px, env(safe-area-inset-bottom, 0px))',
        boxSizing: 'border-box',
        background: T.bg,
        color: T.text,
        fontFamily: FONT,
      }}
    >
      <style>{CSS}</style>
      {driver && <PaymentToast />}

      <div style={{ width: '100%', maxWidth: 440, display: 'grid', gap: 16 }}>
        <Hero completed={completed} />

        {completed && trip && <Summary trip={trip} driver={driver} />}

        {/* راننده: جمع‌بندی مالی همه‌ی مسافران */}
        {completed && driver && trip?.finance && (
          <>
            <DriverFinance finance={trip.finance} />
            {Number(trip.finance.unpaid_total) > 0 && (
              <div role="status" style={{
                ...cardBox, borderColor: `${T.warning}55`, background: `${T.warning}0f`,
                color: T.warning, fontSize: 13, lineHeight: 1.8,
              }}>
                مجموع {toman(trip.finance.unpaid_total)} از مسافران پرداخت‌نشده است؛ فقط از همین مسافران دریافت کن.
              </div>
            )}
          </>
        )}

        {/* مسافر: وضعیت پرداخت */}
        {completed && !driver && loading && !payment && <div className="te-skel" aria-busy="true" />}

        {completed && !driver && loadError && !payment && (
          <div role="alert" style={{ ...cardBox, borderColor: `${T.danger}55`, justifyItems: 'center', textAlign: 'center' }}>
            <span style={{ color: T.danger, fontSize: 13.5 }}>دریافت وضعیت پرداخت ناموفق بود.</span>
            <button type="button" onClick={load} style={btn(T.surface2, T.text)}>تلاش دوباره</button>
          </div>
        )}

        {completed && !driver && payment && paid && <PaidCard payment={payment} />}

        {completed && !driver && payment && !paid && !cash && (
          <PayCard trip={trip} onCash={() => setCash(true)} />
        )}

        {completed && !driver && payment && !paid && cash && (
          <div role="status" className="te-in" style={{
            ...cardBox, borderColor: `${T.accent}55`, background: 'rgba(6,182,212,.08)',
            fontSize: 13, color: T.textSecondary, lineHeight: 1.9,
          }}>
            هزینه‌ی سفر ({toman(payment.remaining ?? payment.amount)}) را نقدی به راننده بپرداز.
            <button type="button" onClick={() => setCash(false)}
              style={{ ...btn('transparent', T.accent), minHeight: 36, justifySelf: 'start', padding: 0 }}>
              ترجیح می‌دهم آنلاین پرداخت کنم
            </button>
          </div>
        )}

        {/* مسافر: امتیازدهی — بعد از پرداخت (یا انتخاب پرداخت نقدی) در مرکز توجه */}
        {completed && !driver && trip?.id && payment && (paid || cash) && (
          <RatingCard trip={trip} rated={isRated} onRated={() => setRated(true)} focus={paid} />
        )}

        <button type="button" onClick={onClose} style={{ ...btn(T.primary, '#fff'), width: '100%' }}>
          بازگشت به صفحه‌ی اصلی
        </button>
      </div>
    </div>
  );
}
