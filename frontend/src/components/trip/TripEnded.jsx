import { useState } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { T, FONT, btn, toman } from '../common/ui';
import { isDriverRole } from '../../utils/roles';
import PayButton from './PayButton';

const CSS = `
@keyframes te-pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes te-ring{0%{transform:scale(1);opacity:.5}100%{transform:scale(1.9);opacity:0}}
@keyframes te-star{0%{transform:scale(1)}50%{transform:scale(1.35) rotate(-8deg)}100%{transform:scale(1)}}
@keyframes te-fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.te-badge{animation:te-pop .45s cubic-bezier(.34,1.56,.64,1) both}
.te-ring{position:absolute;inset:0;border-radius:50%;animation:te-ring 1.8s ease-out infinite}
.te-star{background:none;border:0;padding:4px;cursor:pointer;line-height:0;transition:transform .15s}
.te-star:hover{transform:scale(1.15)}
.te-star.on svg{animation:te-star .35s ease}
.te-thanks{animation:te-fade .3s ease both}
.te-root button:not(:disabled):active{transform:scale(.98)}
`;

const LABELS = ['خیلی بد', 'بد', 'معمولی', 'خوب', 'عالی'];
const STAR = 'M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z';

// امتیازدهی نمایشی: هیچ‌جا ذخیره یا ارسال نمی‌شود
function FakeRating({ target }) {
  const [value, setValue] = useState(0);
  const [hover, setHover] = useState(0);
  const shown = hover || value;

  return (
    <div
      style={{
        width: '100%',
        boxSizing: 'border-box',
        background: T.surface,
        border: `1px solid ${T.border}`,
        borderRadius: 16,
        padding: '16px 18px',
        display: 'grid',
        gap: 8,
        justifyItems: 'center',
      }}
    >
      <span style={{ color: T.textSecondary, fontSize: 13 }}>به {target} امتیاز بده</span>

      <div dir="ltr" style={{ display: 'flex', gap: 4 }} onMouseLeave={() => setHover(0)}>
        {[1, 2, 3, 4, 5].map((n) => {
          const on = n <= shown;
          return (
            <button
              key={n}
              type="button"
              aria-label={`${n} از ۵`}
              className={`te-star${n === value ? ' on' : ''}`}
              onMouseEnter={() => setHover(n)}
              onClick={() => setValue(n)}
              key={`${n}-${value === n}`}
            >
              <svg width="34" height="34" viewBox="0 0 24 24"
                fill={on ? '#fbbf24' : 'none'}
                stroke={on ? '#fbbf24' : T.textSecondary}
                strokeWidth="1.6" strokeLinejoin="round">
                <path d={STAR} />
              </svg>
            </button>
          );
        })}
      </div>

      <span
        key={shown}
        className={shown ? 'te-thanks' : undefined}
        style={{ fontSize: 13, minHeight: 20, color: shown ? T.text : T.textSecondary }}
      >
        {shown ? LABELS[shown - 1] : 'روی ستاره‌ها بزن'}
        {value > 0 && !hover && ' · ممنون از امتیازت!'}
      </span>
    </div>
  );
}

export default function TripEnded({ ended, onClose }) {
  const role = useAuthStore((s) => s.role);
  const completed = ended.kind === 'completed';
  const fare = ended.trip?.final_fare;
  const tone = completed ? T.success : T.danger;
  const driver = isDriverRole(role);
  const canPay = completed && !driver && ended.trip?.id && fare != null;

  return (
    <div
      dir="rtl"
      className="te-root"
      style={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        padding: 16,
        boxSizing: 'border-box',
        background: T.bg,
        color: T.text,
        fontFamily: FONT,
      }}
    >
      <style>{CSS}</style>

      <div style={{ width: '100%', maxWidth: 420, display: 'grid', gap: 20, justifyItems: 'center', textAlign: 'center' }}>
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
                strokeLinecap="round" strokeLinejoin="round">
                <polyline points="20 6 9 17 4 12" />
              </svg>
            ) : (
              <svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
                strokeLinecap="round" strokeLinejoin="round">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            )}
          </div>
        </div>

        <div style={{ display: 'grid', gap: 4 }}>
          <b style={{ fontSize: 22 }}>{completed ? 'سفر تمام شد' : 'سفر لغو شد'}</b>
          <span style={{ fontSize: 14, color: T.textSecondary, lineHeight: 1.8 }}>
            {completed ? 'ممنون که با همسو سفر کردی.' : 'این سفر دیگر فعال نیست.'}
          </span>
        </div>

        {completed && fare != null && (
          <div
            style={{
              width: '100%',
              boxSizing: 'border-box',
              background: T.surface,
              border: `1px solid ${T.border}`,
              borderRadius: 16,
              padding: '16px 18px',
              display: 'grid',
              gap: 4,
            }}
          >
            <span style={{ color: T.textSecondary, fontSize: 13 }}>کرایه‌ی نهایی</span>
            <span style={{ fontSize: 28, fontWeight: 800 }}>{toman(Math.round(Number(fare)))}</span>
          </div>
        )}

        {completed && fare == null && !driver && (
          <div
            style={{
              width: '100%',
              boxSizing: 'border-box',
              background: 'rgba(6,182,212,.08)',
              border: `1px solid ${T.accent}44`,
              borderRadius: 14,
              padding: '12px 14px',
              color: T.textSecondary,
              fontSize: 13,
              lineHeight: 1.8,
            }}
          >
            مبلغ نهایی در مرحله‌ی پرداخت نمایش داده می‌شود.
          </div>
        )}

        {completed && <FakeRating target={driver ? 'مسافر' : 'راننده'} />}

        {canPay && <PayButton tripId={ended.trip.id} />}

        <button
          onClick={onClose}
          style={{ ...btn(canPay ? T.surface2 : T.primary, canPay ? T.text : '#fff'), width: '100%' }}
        >
          {canPay ? 'پرداخت نقدی' : 'بستن'}
        </button>
      </div>
    </div>
  );
}