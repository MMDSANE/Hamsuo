import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { passwordLogin, getMe } from '../../services/auth/authApi';
import { getErrorMessage } from '../../services/api/client';
import { useAuthStore } from '../../services/auth/authStore';
import { normalizePhone } from '../../utils/phone';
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
  success: '#22C55E',
};

export default function AdminLoginPage() {
  const { access, role, setSession, setUser } = useAuthStore();
  const navigate = useNavigate();
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [focused, setFocused] = useState({ phone: false, password: false });

  const home = access && homePath(role);
  if (home) return <Navigate to={home} replace />;

  async function submit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await passwordLogin(normalizePhone(phone), password);

      if (data.role?.toLowerCase() !== 'admin') {
        setError('این بخش فقط برای مدیر است.');
        setLoading(false);
        return;
      }

      setSession(data);
      const user = await getMe();
      setUser(user);

      // 👇 این خط هم ریدایرکت می‌کند و هم صفحه را رفرش می‌کند 👇
      const targetPath = homePath(user?.role || role);
      window.location.href = targetPath;

    } catch (err) {
      setError(getErrorMessage(err));
      setLoading(false);
    }
  }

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

        @keyframes admin-float {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-8px); }
        }
        @keyframes admin-shield-pulse {
          0%, 100% { box-shadow: 0 0 40px rgba(37, 99, 235, 0.3); }
          50% { box-shadow: 0 0 80px rgba(6, 182, 212, 0.5); }
        }
        @keyframes admin-grid-move {
          from { background-position: 0 0; }
          to { background-position: 64px 64px; }
        }
        @keyframes admin-fade-up {
          from { opacity: 0; transform: translateY(20px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes admin-spinner {
          to { transform: rotate(360deg); }
        }
        @keyframes admin-shake {
          0%, 100% { transform: translateX(0); }
          25% { transform: translateX(-6px); }
          75% { transform: translateX(6px); }
        }

        .admin-input {
          width: 100%;
          padding: 14px 16px;
          background: ${T.surface};
          border: 1.5px solid ${T.border};
          border-radius: 12px;
          color: ${T.textPrimary};
          font-size: 15px;
          font-family: inherit;
          outline: none;
          transition: all 0.2s;
        }
        .admin-input::placeholder {
          color: ${T.textMuted};
        }
        .admin-input:focus {
          border-color: ${T.primary};
          background: ${T.surface2};
          box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.15);
        }
        .admin-input.error {
          border-color: ${T.danger};
        }
        .admin-input.error:focus {
          box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.15);
        }

        .admin-btn {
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
        .admin-btn:hover:not(:disabled) {
          background: ${T.primaryHover};
          transform: translateY(-1px);
          box-shadow: 0 12px 32px -8px rgba(37, 99, 235, 0.8);
        }
        .admin-btn:active:not(:disabled) {
          transform: translateY(0);
        }
        .admin-btn:disabled {
          opacity: 0.7;
          cursor: not-allowed;
        }

        .admin-card {
          animation: admin-fade-up 0.6s ease both;
        }
        .admin-card.shake {
          animation: admin-shake 0.4s ease;
        }
      `}</style>

      {/* Background Grid */}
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

      {/* Glow behind card */}
      <div
        style={{
          position: 'fixed',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          width: 700,
          height: 700,
          background: `radial-gradient(circle, ${T.primary}10 0%, ${T.accent}05 35%, transparent 65%)`,
          filter: 'blur(80px)',
          pointerEvents: 'none',
        }}
      />

      {/* Back Link */}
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
        بازگشت
      </Link>

      {/* Login Card */}
      <div
        className={`admin-card ${error ? 'shake' : ''}`}
        style={{
          position: 'relative',
          zIndex: 1,
          width: '100%',
          maxWidth: 420,
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 20,
          padding: 40,
          boxShadow: '0 40px 80px -20px rgba(0,0,0,0.6)',
        }}
      >
        {/* Shield Icon */}
        <div
          style={{
            width: 72,
            height: 72,
            margin: '0 auto 24px',
            borderRadius: 20,
            background: `linear-gradient(135deg, ${T.primary}20, ${T.accent}10)`,
            border: `1px solid ${T.primary}30`,
            display: 'grid',
            placeItems: 'center',
            animation: 'admin-shield-pulse 3s ease-in-out infinite',
          }}
        >
          <svg
            width="36"
            height="36"
            viewBox="0 0 24 24"
            fill="none"
            stroke={T.primary}
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            <path d="M9 12l2 2 4-4" stroke={T.accent} strokeWidth="2" />
          </svg>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div
            style={{
              display: 'inline-block',
              padding: '4px 12px',
              background: `${T.primary}12`,
              border: `1px solid ${T.primary}25`,
              borderRadius: 999,
              fontSize: 11,
              color: T.primary,
              fontWeight: 600,
              marginBottom: 12,
              letterSpacing: '0.02em',
            }}
          >
            پنل مدیریت
          </div>
          <h1
            style={{
              fontSize: 24,
              fontWeight: 800,
              marginBottom: 8,
              letterSpacing: '-0.02em',
            }}
          >
            ورود مدیر سیستم
          </h1>
          <p
            style={{
              fontSize: 14,
              color: T.textSecondary,
              lineHeight: 1.7,
            }}
          >
            برای دسترسی به داشبورد مدیریت، اطلاعات خود را وارد کنید.
          </p>
        </div>

        {/* Form */}
        <form onSubmit={submit} style={{ display: 'grid', gap: 14 }}>
          {/* Phone Input */}
          <div>
            <label
              style={{
                display: 'block',
                fontSize: 13,
                color: T.textSecondary,
                marginBottom: 8,
                fontWeight: 500,
              }}
            >
              شماره موبایل
            </label>
            <input
              dir="ltr"
              className={`admin-input ${error ? 'error' : ''}`}
              placeholder="09123456789"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              onFocus={() => setFocused({ ...focused, phone: true })}
              onBlur={() => setFocused({ ...focused, phone: false })}
              autoComplete="tel"
              autoFocus
            />
          </div>

          {/* Password Input */}
          <div>
            <label
              style={{
                display: 'block',
                fontSize: 13,
                color: T.textSecondary,
                marginBottom: 8,
                fontWeight: 500,
              }}
            >
              رمز عبور
            </label>
            <input
              dir="ltr"
              type="password"
              className={`admin-input ${error ? 'error' : ''}`}
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onFocus={() => setFocused({ ...focused, password: true })}
              onBlur={() => setFocused({ ...focused, password: false })}
              autoComplete="current-password"
            />
          </div>

          {/* Error Message */}
          {error && (
            <div
              role="alert"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '12px 14px',
                background: `${T.danger}12`,
                border: `1px solid ${T.danger}30`,
                borderRadius: 12,
                fontSize: 13,
                color: T.danger,
                fontWeight: 500,
              }}
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{ flexShrink: 0 }}
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
              <span>{error}</span>
            </div>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            className="admin-btn"
            disabled={loading || !phone || !password}
          >
            {loading ? (
              <>
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  style={{ animation: 'admin-spinner 0.8s linear infinite' }}
                >
                  <path d="M21 12a9 9 0 1 1-6.219-8.56" />
                </svg>
                در حال ورود...
              </>
            ) : (
              <>
                ورود به پنل مدیریت
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M19 12H5" />
                  <path d="m12 19-7-7 7-7" />
                </svg>
              </>
            )}
          </button>
        </form>

        {/* Footer Info */}
        <div
          style={{
            marginTop: 24,
            paddingTop: 20,
            borderTop: `1px solid ${T.border}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 6,
            fontSize: 12,
            color: T.textMuted,
          }}
        >
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
            <path d="M7 11V7a5 5 0 0 1 10 0v4" />
          </svg>
          <span>اتصال امن و رمزنگاری شده</span>
        </div>
      </div>

      {/* Bottom Branding */}
      <div
        style={{
          position: 'fixed',
          bottom: 24,
          left: 0,
          right: 0,
          textAlign: 'center',
          fontSize: 12,
          color: T.textMuted,
          zIndex: 1,
        }}
      >
        © ۱۴۰۵ Hamsuo — Admin Portal
      </div>
    </div>
  );
}