import { useState, useEffect } from 'react';
import { Navigate, Link, useNavigate } from 'react-router-dom';
import { requestOtp, register, verifyOtp, getMe } from '../../services/auth/authApi';
import { getErrorMessage } from '../../services/api/client';
import { useAuthStore } from '../../services/auth/authStore';
import { normalizePhone, isValidPhone } from '../../utils/phone';
import { homePath } from '../../utils/roles';

const T = {
  bg: '#0B0F14',
  surface: '#151B23',
  surface2: '#1C2530',
  border: '#293442',
  primary: '#2563EB',
  primaryHover: '#3B82F6',
  accent: '#06B6D4',
  textPrimary: '#F8FAFC',
  textSecondary: '#94A3B8',
  textMuted: '#64748B',
  danger: '#EF4444',
};

export default function LoginPage() {
  const { access, role, setSession, setUser } = useAuthStore();
  const navigate = useNavigate();
  const [step, setStep] = useState('phone'); // 'phone' | 'otp'
  const [phone, setPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [timeLeft, setTimeLeft] = useState(120); // 2 minutes in seconds

  const home = access && homePath(role);
  if (home) return <Navigate to={home} replace />;

  // Timer Effect
  useEffect(() => {
    let interval = null;
    if (step === 'otp' && timeLeft > 0) {
      interval = setInterval(() => {
        setTimeLeft((prev) => prev - 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [step, timeLeft]);

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  // Core OTP fetching logic (reusable for initial send and resend)
  async function fetchOtp(p) {
    try {
      try {
        await requestOtp(p);
      } catch (err) {
        if (err.response?.status !== 400) throw err;
        // شماره جدید → ثبت‌نام خودکار
        try { await register(p); } catch { throw err; }
        await requestOtp(p);
      }
      return true;
    } catch (err) {
      setError(getErrorMessage(err));
      return false;
    }
  }

  async function sendOtp(e) {
    e.preventDefault();
    const p = normalizePhone(phone);
    if (!isValidPhone(p)) {
      setError('شماره موبایل معتبر نیست (مثال: 09123456789)');
      return;
    }
    setPhone(p);
    setError('');
    setLoading(true);

    const success = await fetchOtp(p);
    setLoading(false);

    if (success) {
      setStep('otp');
      setTimeLeft(120); // Reset timer
    }
  }

  async function handleResend() {
    setLoading(true);
    const success = await fetchOtp(phone);
    setLoading(false);

    if (success) {
      setOtp(''); // Clear previous OTP input
      setTimeLeft(120); // Reset timer
    }
  }

  async function verify(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await verifyOtp(phone, otp);
      setSession(data);

      const user = await getMe();
      setUser(user);

      // 👇 این خط هم ریدایرکت می‌کند و هم صفحه را رفرش می‌کند 👇
      const targetPath = homePath(user?.role || role);
      window.location.href = targetPath;

    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  const handleOtpChange = (e) => {
    const val = e.target.value.replace(/[^0-9]/g, '');
    setOtp(val);
  };

  return (
    <div
      dir="rtl"
      style={{
        minHeight: '100vh',
        background: T.bg,
        color: T.textPrimary,
        fontFamily: "'Vazirmatn', system-ui, sans-serif",
        display: 'grid',
        placeItems: 'center',
        padding: 24,
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800;900&display=swap');
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

        @keyframes login-fade-up {
          from { opacity: 0; transform: translateY(20px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes login-shake {
          0%, 100% { transform: translateX(0); }
          20%, 60% { transform: translateX(-6px); }
          40%, 80% { transform: translateX(6px); }
        }
        @keyframes login-spinner {
          to { transform: rotate(360deg); }
        }
        @keyframes login-glow {
          0%, 100% { box-shadow: 0 0 40px rgba(37, 99, 235, 0.2); }
          50% { box-shadow: 0 0 60px rgba(6, 182, 212, 0.3); }
        }

        .login-input {
          width: 100%;
          padding: 14px 16px;
          background: ${T.surface};
          border: 1.5px solid ${T.border};
          border-radius: 12px;
          color: ${T.textPrimary};
          font-size: 16px;
          font-family: inherit;
          outline: none;
          transition: all 0.2s;
          letter-spacing: 1px;
        }
        .login-input::placeholder { color: ${T.textMuted}; letter-spacing: 0; }
        .login-input:focus {
          border-color: ${T.primary};
          background: ${T.surface2};
          box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.15);
        }
        .login-input.error { border-color: ${T.danger}; }
        .login-input.error:focus { box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.15); }

        .login-btn {
          width: 100%;
          padding: 14px;
          background: ${T.primary};
          color: #fff;
          border: none;
          border-radius: 12px;
          font-size: 15px;
          font-weight: 600;
          font-family: inherit;
          cursor: pointer;
          transition: all 0.2s;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          box-shadow: 0 8px 24px -8px rgba(37, 99, 235, 0.6);
        }
        .login-btn:hover:not(:disabled) {
          background: ${T.primaryHover};
          transform: translateY(-1px);
          box-shadow: 0 12px 32px -8px rgba(37, 99, 235, 0.8);
        }
        .login-btn:active:not(:disabled) { transform: translateY(0); }
        .login-btn:disabled { opacity: 0.6; cursor: not-allowed; }

        .login-btn-secondary {
          width: 100%;
          padding: 12px;
          background: transparent;
          color: ${T.textSecondary};
          border: 1px solid ${T.border};
          border-radius: 12px;
          font-size: 14px;
          font-weight: 500;
          font-family: inherit;
          cursor: pointer;
          transition: all 0.2s;
        }
        .login-btn-secondary:hover {
          background: ${T.surface};
          color: ${T.textPrimary};
          border-color: ${T.textMuted};
        }

        .login-card { animation: login-fade-up 0.5s ease both; }
        .login-card.shake { animation: login-shake 0.4s ease; }
      `}</style>

      {/* Background Effects */}
      <div
        style={{
          position: 'fixed',
          inset: 0,
          backgroundImage: `
            linear-gradient(${T.border}12 1px, transparent 1px),
            linear-gradient(90deg, ${T.border}12 1px, transparent 1px)
          `,
          backgroundSize: '64px 64px',
          maskImage: 'radial-gradient(ellipse 60% 50% at 50% 50%, black 10%, transparent 70%)',
          WebkitMaskImage: 'radial-gradient(ellipse 60% 50% at 50% 50%, black 10%, transparent 70%)',
          pointerEvents: 'none',
        }}
      />
      <div
        style={{
          position: 'fixed',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          width: 600,
          height: 600,
          background: `radial-gradient(circle, ${T.primary}10 0%, ${T.accent}05 35%, transparent 65%)`,
          filter: 'blur(80px)',
          pointerEvents: 'none',
        }}
      />

      {/* Back to Home */}
      <Link
        to="/"
        style={{
          position: 'fixed',
          top: 24,
          right: 24,
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '10px 16px',
          background: `${T.surface}cc`,
          backdropFilter: 'blur(12px)',
          WebkitBackdropFilter: 'blur(12px)',
          border: `1px solid ${T.border}`,
          borderRadius: 12,
          color: T.textSecondary,
          textDecoration: 'none',
          fontSize: 13,
          fontWeight: 500,
          transition: 'all 0.2s',
          zIndex: 10,
        }}
        onMouseEnter={(e) => {
          e.currentTarget.style.color = T.textPrimary;
          e.currentTarget.style.borderColor = T.textMuted;
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.color = T.textSecondary;
          e.currentTarget.style.borderColor = T.border;
        }}
      >
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M19 12H5" />
          <path d="m12 19-7-7 7-7" />
        </svg>
        بازگشت به خانه
      </Link>

      {/* Main Card */}
      <div
        className={`login-card ${error ? 'shake' : ''}`}
        style={{
          position: 'relative',
          zIndex: 1,
          width: '100%',
          maxWidth: 400,
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 20,
          padding: '32px 28px',
          boxShadow: '0 40px 80px -20px rgba(0,0,0,0.6)',
        }}
      >
        {/* Header Icon */}
        <div
          style={{
            width: 64,
            height: 64,
            margin: '0 auto 20px',
            borderRadius: 16,
            background: `linear-gradient(135deg, ${T.primary}20, ${T.accent}10)`,
            border: `1px solid ${T.primary}30`,
            display: 'grid',
            placeItems: 'center',
            animation: 'login-glow 3s ease-in-out infinite',
          }}
        >
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke={T.primary} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
        </div>

        {/* Titles */}
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <h1 style={{ fontSize: 22, fontWeight: 800, marginBottom: 8, letterSpacing: '-0.02em' }}>
            {step === 'phone' ? 'ورود یا ثبت‌نام' : 'تأیید شماره موبایل'}
          </h1>
          <p style={{ fontSize: 14, color: T.textSecondary, lineHeight: 1.7, whiteSpace: 'pre-line' }}>
            {step === 'phone'
              ? 'برای شروع، شماره موبایل خود را وارد کنید.'
              : `کد ۶ رقمی ارسال‌شده به\n${phone} را وارد کنید.`}
          </p>
        </div>

        {/* Forms */}
        {step === 'phone' ? (
          <form onSubmit={sendOtp} style={{ display: 'grid', gap: 16 }}>
            <div>
              <label style={{ display: 'block', fontSize: 13, color: T.textSecondary, marginBottom: 8, fontWeight: 500 }}>
                شماره موبایل
              </label>
              <input
                type="tel"
                dir="ltr"
                inputMode="numeric"
                className={`login-input ${error ? 'error' : ''}`}
                placeholder="09123456789"
                value={phone}
                onChange={(e) => {
                  setPhone(e.target.value);
                  if (error) setError('');
                }}
                autoFocus
              />
            </div>

            <button type="submit" className="login-btn" disabled={loading || phone.length < 10}>
              {loading ? (
                <>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" style={{ animation: 'login-spinner 0.8s linear infinite' }}>
                    <path d="M21 12a9 9 0 1 1-6.219-8.56" />
                  </svg>
                  در حال ارسال...
                </>
              ) : (
                <>
                  دریافت کد تأیید
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M19 12H5" />
                    <path d="m12 19-7-7 7-7" />
                  </svg>
                </>
              )}
            </button>
          </form>
        ) : (
          <form onSubmit={verify} style={{ display: 'grid', gap: 16 }}>
            <div>
              <label style={{ display: 'block', fontSize: 13, color: T.textSecondary, marginBottom: 8, fontWeight: 500 }}>
                کد تأیید
              </label>
              <input
                dir="ltr"
                inputMode="numeric"
                maxLength={6}
                className={`login-input ${error ? 'error' : ''}`}
                placeholder="• • • • • •"
                value={otp}
                onChange={handleOtpChange}
                autoFocus
                style={{ textAlign: 'center', fontSize: 24, letterSpacing: '8px', fontVariantNumeric: 'tabular-nums' }}
              />
            </div>

            <button type="submit" className="login-btn" disabled={loading || otp.length !== 6}>
              {loading ? (
                <>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" style={{ animation: 'login-spinner 0.8s linear infinite' }}>
                    <path d="M21 12a9 9 0 1 1-6.219-8.56" />
                  </svg>
                  در حال بررسی...
                </>
              ) : (
                'تأیید و ورود به همسو'
              )}
            </button>

            {/* Timer & Resend Section */}
            <div style={{ textAlign: 'center', marginTop: 4 }}>
              {timeLeft > 0 ? (
                <span style={{ fontSize: 13, color: T.textMuted }}>
                  ارسال مجدد کد تا{' '}
                  <span style={{ color: T.textSecondary, fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                    {formatTime(timeLeft)}
                  </span>{' '}
                  دیگر
                </span>
              ) : (
                <button
                  type="button"
                  onClick={handleResend}
                  disabled={loading}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: T.primary,
                    fontSize: 14,
                    fontWeight: 600,
                    cursor: 'pointer',
                    fontFamily: 'inherit',
                    textDecoration: 'underline',
                    textDecorationColor: `${T.primary}40`,
                    textUnderlineOffset: '4px',
                    transition: 'color 0.2s',
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.color = T.primaryHover)}
                  onMouseLeave={(e) => (e.currentTarget.style.color = T.primary)}
                >
                  ارسال مجدد کد تأیید
                </button>
              )}
            </div>

            <button
              type="button"
              className="login-btn-secondary"
              onClick={() => {
                setStep('phone');
                setOtp('');
                setError('');
              }}
            >
              ویرایش شماره موبایل
            </button>
          </form>
        )}

        {/* Error Banner */}
        {error && (
          <div
            role="alert"
            style={{
              marginTop: 16,
              display: 'flex',
              alignItems: 'flex-start',
              gap: 10,
              padding: '12px 14px',
              background: `${T.danger}12`,
              border: `1px solid ${T.danger}30`,
              borderRadius: 12,
              fontSize: 13,
              color: T.danger,
              fontWeight: 500,
              lineHeight: 1.6,
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0, marginTop: 1 }}>
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <span>{error}</span>
          </div>
        )}

        {/* Admin Link */}
        <div style={{ marginTop: 24, paddingTop: 20, borderTop: `1px solid ${T.border}`, textAlign: 'center' }}>
          <Link
            to="/admin/login"
            style={{
              fontSize: 13,
              color: T.textMuted,
              textDecoration: 'none',
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              transition: 'color 0.2s',
            }}
            onMouseEnter={(e) => (e.currentTarget.style.color = T.textPrimary)}
            onMouseLeave={(e) => (e.currentTarget.style.color = T.textMuted)}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            </svg>
            ورود به پنل مدیریت
          </Link>
        </div>
      </div>
    </div>
  );
}