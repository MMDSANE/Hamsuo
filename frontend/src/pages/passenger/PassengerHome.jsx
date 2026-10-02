import { useEffect } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { getMe } from '../../services/auth/authApi';
import DriverApplyForm from '../../components/driver/DriverApplyForm';
import { T, FONT, glass, card } from '../../components/common/ui';

const CSS = `
.hp-root{min-height:100vh;min-height:100dvh;background:${T.bg};color:${T.text};font-family:${FONT}}
.hp-bar{position:sticky;top:0;z-index:40;display:flex;align-items:center;justify-content:space-between;
  max-width:520px;margin:0 auto;box-sizing:border-box;
  padding:calc(8px + env(safe-area-inset-top, 0px)) 16px 8px;
  background:linear-gradient(${T.bg} 70%, transparent)}
.hp-main{max-width:520px;margin:0 auto;box-sizing:border-box;padding:8px 16px calc(32px + env(safe-area-inset-bottom, 0px));
  display:grid;gap:12px;align-content:start}

.hp-root input,.hp-root select,.hp-root textarea{font-family:inherit;outline:none}
.hp-root input::placeholder,.hp-root textarea::placeholder{color:${T.textMuted}}
.hp-root input:not([type=range]):focus,.hp-root textarea:focus{border-color:${T.accent}!important;box-shadow:0 0 0 3px rgba(6,182,212,.18)}
.hp-root button:not(:disabled):active{transform:scale(.98)}
`;

export default function PassengerHome() {
  const { user, setUser, setRole, logout } = useAuthStore();

  // اگر ادمین درخواست راننده را تأیید کرده باشد، نقش از /me عوض می‌شود
  // و ProtectedRoute خودکار کاربر را به /driver می‌برد
  useEffect(() => {
    getMe()
      .then((me) => {
        setUser(me);
        setRole(me.role);
      })
      .catch(() => {});
  }, [setUser, setRole]);

  return (
    <div dir="rtl" className="hp-root">
      <style>{CSS}</style>

      <header className="hp-bar">
        <div
          style={{
            ...glass,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            height: 40,
            padding: '0 14px',
            fontSize: 14,
            fontWeight: 700,
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: '50%', background: T.accent }} />
          پنل مسافر
        </div>

        <button
          onClick={logout}
          aria-label="خروج"
          style={{
            ...glass,
            height: 40,
            padding: '0 12px',
            color: T.textSecondary,
            fontFamily: 'inherit',
            fontSize: 13,
            fontWeight: 600,
            cursor: 'pointer',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
          }}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
            strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
          خروج
        </button>
      </header>

      <main className="hp-main">
        {/* حساب کاربر */}
        <section style={{ ...card, gridTemplateColumns: 'auto 1fr auto', alignItems: 'center', gap: 12 }}>
          <div
            style={{
              width: 44,
              height: 44,
              borderRadius: '50%',
              background: T.accentSoft,
              color: '#67E8F9',
              display: 'grid',
              placeItems: 'center',
            }}
          >
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
          </div>

          <div style={{ display: 'grid', gap: 2 }}>
            <span style={{ fontSize: 12, color: T.textSecondary }}>شماره‌ی موبایل</span>
            <b dir="ltr" style={{ fontSize: 16, textAlign: 'right' }}>{user?.phone_number}</b>
          </div>

          <span
            style={{
              background: 'rgba(37,99,235,.18)',
              color: '#60A5FA',
              borderRadius: 8,
              padding: '3px 10px',
              fontSize: 12,
              fontWeight: 700,
            }}
          >
            مسافر
          </span>
        </section>

        {/* اطلاع‌رسانی */}
        <section
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            background: 'rgba(6,182,212,.08)',
            border: `1px solid ${T.accent}44`,
            borderRadius: 14,
            padding: '14px 16px',
          }}
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke={T.accent}
            strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ flex: 'none' }}>
            <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
            <circle cx="12" cy="10" r="3" />
          </svg>
          <span style={{ fontSize: 14, color: T.textSecondary, lineHeight: 1.8 }}>
            ثبت درخواست سفر به‌زودی فعال می‌شود.
          </span>
        </section>

        <DriverApplyForm />
      </main>
    </div>
  );
}