import { useAuthStore } from '../../services/auth/authStore';
import { T, FONT, btn, toman } from '../common/ui';
import { isDriverRole } from '../../utils/roles';

const CSS = `
@keyframes te-pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes te-ring{0%{transform:scale(1);opacity:.5}100%{transform:scale(1.9);opacity:0}}
.te-badge{animation:te-pop .45s cubic-bezier(.34,1.56,.64,1) both}
.te-ring{position:absolute;inset:0;border-radius:50%;animation:te-ring 1.8s ease-out infinite}
.te-root button:not(:disabled):active{transform:scale(.98)}
`;

export default function TripEnded({ ended, onClose }) {
  const role = useAuthStore((s) => s.role);
  const completed = ended.kind === 'completed';
  const fare = ended.trip?.final_fare;
  const tone = completed ? T.success : T.danger;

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

        {completed && fare == null && !isDriverRole(role) && (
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

        <button onClick={onClose} style={{ ...btn(T.primary, '#fff'), width: '100%' }}>
          بستن
        </button>
      </div>
    </div>
  );
}