import { useEffect, useState } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { getMe } from '../../services/auth/authApi';
import { usePassengerStore } from '../../services/passenger/passengerStore';
import { requestRide } from '../../services/passenger/passengerApi';
import { getErrorMessage } from '../../services/api/client';
import { TEHRAN } from '../../components/map/FixedCenterMapPicker';
import DriverApplyForm from '../../components/driver/DriverApplyForm';
import PickStep from '../../components/passenger/PickStep';
import OffersStep from '../../components/passenger/OffersStep';
import AcceptedStep from '../../components/passenger/AcceptedStep';
import { dangerSoft } from '../../components/common/Blocks';
import { T, glass, card } from '../../components/common/ui';

export default function PassengerHome() {
  const { userId, user, setUser, setRole, logout } = useAuthStore();
  const ps = usePassengerStore();
  const [menuOpen, setMenuOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    usePassengerStore.getState().claim(userId);
  }, [userId]);

  useEffect(() => {
    getMe()
      .then((me) => {
        setUser(me);
        setRole(me.role);
      })
      .catch(() => {});
  }, [setUser, setRole]);

  async function confirmDestination(point) {
    setCreating(true);
    setError('');
    try {
      const req = await requestRide(ps.origin, point);
      ps.startOffers(point, req);
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setCreating(false);
    }
  }

  const view =
    ps.phase === 'offers' && ps.request && ps.origin && ps.destination
      ? 'offers'
      : ps.phase === 'accepted' && ps.accepted && ps.origin && ps.destination
      ? 'accepted'
      : ps.phase === 'destination' && ps.origin
      ? 'destination'
      : 'origin';

  const menu = (
    <button
      onClick={() => setMenuOpen(true)}
      aria-label="منو"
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
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
        strokeLinecap="round" strokeLinejoin="round">
        <line x1="3" y1="12" x2="21" y2="12" />
        <line x1="3" y1="6" x2="21" y2="6" />
        <line x1="3" y1="18" x2="21" y2="18" />
      </svg>
      منو
    </button>
  );

  let body;
  if (view === 'offers') {
    body = <OffersStep menu={menu} />;
  } else if (view === 'accepted') {
    body = <AcceptedStep menu={menu} />;
  } else if (view === 'destination') {
    body = (
      <PickStep
        key="destination"
        kind="destination"
        initialCenter={ps.origin}
        onConfirm={confirmDestination}
        onBack={() => {
          setError('');
          ps.backToOrigin();
        }}
        busy={creating}
        error={error}
        menu={menu}
      />
    );
  } else {
    body = (
      <PickStep
        key="origin"
        kind="origin"
        initialCenter={ps.origin || TEHRAN}
        onConfirm={ps.confirmOrigin}
        menu={menu}
      />
    );
  }

  return (
    <>
      {body}

      {menuOpen && (
        <div
          dir="rtl"
          className="hm-root"
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 100,
            background: 'rgba(11, 15, 20, 0.97)',
            backdropFilter: 'blur(16px)',
            WebkitBackdropFilter: 'blur(16px)',
            overflowY: 'auto',
          }}
        >
          <div style={{ maxWidth: 520, margin: '0 auto', boxSizing: 'border-box', minHeight: '100%', display: 'flex', flexDirection: 'column' }}>
            <div
              style={{
                position: 'sticky',
                top: 0,
                zIndex: 10,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: 'calc(8px + env(safe-area-inset-top, 0px)) 16px 8px',
                background: `linear-gradient(${T.bg} 70%, transparent)`,
              }}
            >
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
                منو
              </div>
              <button
                onClick={() => setMenuOpen(false)}
                aria-label="بستن منو"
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
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
                  strokeLinecap="round" strokeLinejoin="round">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
                بستن
              </button>
            </div>

            <div style={{ padding: '8px 16px calc(32px + env(safe-area-inset-bottom, 0px))', display: 'grid', gap: 12, alignContent: 'start', flex: 1 }}>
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
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
                    strokeLinecap="round" strokeLinejoin="round">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                    <circle cx="12" cy="7" r="4" />
                  </svg>
                </div>

                <div style={{ display: 'grid', gap: 2 }}>
                  <span style={{ fontSize: 12, color: T.textSecondary }}>شماره‌ی موبایل</span>
                  <b dir="ltr" style={{ fontSize: 16, textAlign: 'right' }}>{user?.phone_number || '---'}</b>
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

              <DriverApplyForm />

              <button onClick={logout} style={{ ...dangerSoft(false), marginTop: 8 }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
                  strokeLinecap="round" strokeLinejoin="round">
                  <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                  <polyline points="16 17 21 12 16 7" />
                  <line x1="21" y1="12" x2="9" y2="12" />
                </svg>
                خروج از حساب کاربری
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}