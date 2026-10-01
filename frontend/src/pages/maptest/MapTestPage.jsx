import { useEffect, useState } from 'react';
import FixedCenterMapPicker, { TEHRAN } from '../../components/map/FixedCenterMapPicker.jsx';
import RoutePreviewMap from '../../components/map/RoutePreviewMap.jsx';
import AddressSearch from '../../components/map/AddressSearch.jsx';
import { getRoute } from '../../services/map/geo.js';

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
  success: '#22C55E',
  danger: '#EF4444',
};

export default function MapTestPage() {
  const [step, setStep] = useState('origin');
  const [current, setCurrent] = useState(null);
  const [target, setTarget] = useState(null);
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);
  const [route, setRoute] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (step !== 'route') return;
    const ctrl = new AbortController();
    setRoute(null);
    setError('');
    getRoute(origin, destination, ctrl.signal)
      .then(setRoute)
      .catch((e) => {
        if (e.name !== 'AbortError') setError('مسیریابی ناموفق بود. لطفاً دوباره تلاش کنید.');
      });
    return () => ctrl.abort();
  }, [step, origin, destination]);

  const confirm = () => {
    if (step === 'origin') {
      setOrigin(current);
      setStep('destination');
    } else {
      setDestination(current);
      setStep('route');
    }
  };

  const reset = () => {
    setStep('origin');
    setOrigin(null);
    setDestination(null);
    setRoute(null);
    setTarget(null);
    setCurrent(null);
    setError('');
  };

  const stepInfo = {
    origin: { title: 'انتخاب مبدأ', color: T.primary, stepNum: 1 },
    destination: { title: 'انتخاب مقصد', color: T.accent, stepNum: 2 },
    route: { title: 'پیش‌نمایش مسیر', color: T.success, stepNum: 3 },
  };

  const currentStep = stepInfo[step];

  return (
    <div
      dir="rtl"
      style={{
        minHeight: '100vh',
        background: T.bg,
        color: T.textPrimary,
        fontFamily: "'Vazirmatn', system-ui, sans-serif",
        padding: '40px 20px',
        position: 'relative',
        overflowX: 'hidden',
      }}
    >
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500&display=swap');
        
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

        @keyframes fade-in-up {
          from { opacity: 0; transform: translateY(16px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes pulse-glow {
          0%, 100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.4); }
          50% { box-shadow: 0 0 0 6px rgba(37, 99, 235, 0); }
        }
        @keyframes spin { to { transform: rotate(360deg); } }

        .map-card {
          background: ${T.surface};
          border: 1px solid ${T.border};
          border-radius: 20px;
          padding: 32px;
          animation: fade-in-up 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
          box-shadow: 0 24px 48px -12px rgba(0,0,0,0.5);
        }

        .map-btn-primary {
          width: 100%;
          padding: 16px;
          background: linear-gradient(135deg, ${T.primary} 0%, ${T.primaryHover} 100%);
          color: #fff;
          border: none;
          border-radius: 14px;
          font-size: 15px;
          font-weight: 700;
          font-family: inherit;
          cursor: pointer;
          transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          box-shadow: 0 8px 24px -8px rgba(37, 99, 235, 0.5);
        }
        .map-btn-primary:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 12px 32px -8px rgba(37, 99, 235, 0.7);
        }
        .map-btn-primary:active:not(:disabled) { transform: translateY(0); }
        .map-btn-primary:disabled {
          background: ${T.surface2};
          color: ${T.textMuted};
          box-shadow: none;
          cursor: not-allowed;
        }

        .map-btn-secondary {
          width: 100%;
          padding: 14px;
          background: transparent;
          color: ${T.textSecondary};
          border: 1px dashed ${T.border};
          border-radius: 14px;
          font-size: 14px;
          font-weight: 600;
          font-family: inherit;
          cursor: pointer;
          transition: all 0.2s;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
        }
        .map-btn-secondary:hover {
          background: ${T.surface2};
          color: ${T.textPrimary};
          border-style: solid;
        }

        .map-viewport {
          border-radius: 16px;
          overflow: hidden;
          margin: 20px 0;
          border: 1px solid ${T.border};
          box-shadow: inset 0 2px 8px rgba(0,0,0,0.3);
        }

        .stat-widget {
          background: ${T.surface2};
          border: 1px solid ${T.border};
          border-radius: 16px;
          padding: 20px;
          text-align: center;
          transition: border-color 0.2s;
        }
        .stat-widget:hover { border-color: ${T.primary}40; }

        .code-inspector {
          background: #0d1117;
          border: 1px solid #30363d;
          border-radius: 12px;
          padding: 16px;
          font-family: 'Fira Code', monospace;
          font-size: 12px;
          line-height: 1.6;
          color: #e6edf3;
          overflow-x: auto;
          direction: ltr;
          text-align: left;
          position: relative;
        }
        .code-inspector::before {
          content: 'JSON Payload';
          position: absolute;
          top: -10px;
          right: 12px;
          background: #0d1117;
          padding: 0 8px;
          font-size: 10px;
          color: #8b949e;
          font-family: 'Vazirmatn', sans-serif;
          font-weight: 600;
        }
        
        /* Custom Scrollbar for code block */
        .code-inspector::-webkit-scrollbar { height: 6px; }
        .code-inspector::-webkit-scrollbar-track { background: transparent; }
        .code-inspector::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }
      `}</style>

      {/* Ambient Background Glow */}
      <div
        style={{
          position: 'fixed',
          top: '-20%',
          left: '50%',
          transform: 'translateX(-50%)',
          width: 800,
          height: 800,
          background: `radial-gradient(circle, ${T.primary}08 0%, ${T.accent}04 40%, transparent 70%)`,
          filter: 'blur(60px)',
          pointerEvents: 'none',
          zIndex: 0,
        }}
      />

      <div style={{ position: 'relative', zIndex: 1, maxWidth: 640, margin: '0 auto' }}>

        {/* Refined Header & Stepper */}
        <div style={{ marginBottom: 32, textAlign: 'center' }}>
          <h1 style={{ fontSize: 24, fontWeight: 800, marginBottom: 8, letterSpacing: '-0.02em' }}>
            تست هوشمند مسیریابی
          </h1>
          <p style={{ fontSize: 14, color: T.textSecondary, marginBottom: 24 }}>
            شبیه‌سازی جریان انتخاب مبدأ و مقصد
          </p>

          <div style={{ display: 'flex', justifyContent: 'center', gap: 12, alignItems: 'center' }}>
            {['origin', 'destination', 'route'].map((s, i) => {
              const isActive = step === s;
              const isPast = ['origin', 'destination', 'route'].indexOf(step) > i;
              return (
                <div key={s} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
                    <div
                      style={{
                        width: isActive ? 12 : 8,
                        height: isActive ? 12 : 8,
                        borderRadius: '50%',
                        background: isActive ? currentStep.color : (isPast ? T.primary : T.border),
                        boxShadow: isActive ? `0 0 12px ${currentStep.color}80` : 'none',
                        transition: 'all 0.4s cubic-bezier(0.16, 1, 0.3, 1)',
                      }}
                    />
                    <span style={{
                      fontSize: 11,
                      fontWeight: isActive ? 700 : 500,
                      color: isActive ? currentStep.color : T.textMuted,
                      transition: 'color 0.3s'
                    }}>
                      {stepInfo[s].title}
                    </span>
                  </div>
                  {i < 2 && (
                    <div style={{ width: 40, height: 2, background: T.border, borderRadius: 1, position: 'relative', top: -4 }}>
                      <div style={{
                        position: 'absolute', right: 0, top: 0, height: '100%',
                        width: isPast ? '100%' : '0%', background: T.primary, borderRadius: 1, transition: 'width 0.4s'
                      }} />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Main Content Card */}
        <div className="map-card">
          {step !== 'route' ? (
            <>
              <div style={{ textAlign: 'center', marginBottom: 24 }}>
                <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 8 }}>
                  {step === 'origin' ? 'مبدأ سفر کجاست؟' : 'مقصد شما کجاست؟'}
                </h2>
                <p style={{ fontSize: 13, color: T.textSecondary }}>
                  {step === 'origin'
                    ? 'آدرس را جستجو کنید یا روی نقشه انتخاب نمایید.'
                    : 'مقصد نهایی خود را برای محاسبه مسیر مشخص کنید.'}
                </p>
              </div>

              <div style={{ marginBottom: 20 }}>
                <AddressSearch
                  onSelect={(r) => setTarget({ latitude: r.latitude, longitude: r.longitude })}
                  placeholder={step === 'origin' ? 'جستجوی مبدأ (مثلاً: میدان ونک)' : 'جستجوی مقصد (مثلاً: فرودگاه امام)'}
                />
              </div>

              <div className="map-viewport">
                <FixedCenterMapPicker
                  key={step}
                  initialCenter={step === 'destination' ? origin : TEHRAN}
                  target={target}
                  onChange={setCurrent}
                  label={step === 'origin' ? 'مبدأ' : 'مقصد'}
                  color={step === 'origin' ? T.primary : T.accent}
                  origin={step === 'destination' ? origin : null}
                  height={380}
                />
              </div>

              <button
                onClick={confirm}
                disabled={!current}
                className="map-btn-primary"
              >
                {step === 'origin' ? 'تأیید و ادامه' : 'محاسبه مسیر'}
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </button>
            </>
          ) : (
            <>
              <div style={{ textAlign: 'center', marginBottom: 24 }}>
                <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 8 }}>پیش‌نمایش مسیر</h2>
                <p style={{ fontSize: 13, color: T.textSecondary }}>جزئیات سفر محاسبه‌شده بر اساس ترافیک لحظه‌ای</p>
              </div>

              <div className="map-viewport" style={{ minHeight: 320 }}>
                <RoutePreviewMap
                  origin={origin}
                  destination={destination}
                  positions={route?.positions}
                  height={320}
                />
              </div>

              {error && (
                <div style={{
                  padding: 16,
                  background: `${T.danger}10`,
                  border: `1px solid ${T.danger}30`,
                  borderRadius: 12,
                  color: T.danger,
                  fontSize: 14,
                  fontWeight: 600,
                  textAlign: 'center',
                  marginBottom: 20,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 8
                }}>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                  {error}
                </div>
              )}

              {!route && !error && (
                <div style={{ textAlign: 'center', padding: 40, color: T.textSecondary }}>
                  <div style={{
                    width: 40, height: 40, border: `3px solid ${T.border}`, borderTopColor: T.primary,
                    borderRadius: '50%', animation: 'spin 0.8s linear infinite', margin: '0 auto 16px'
                  }} />
                  <p style={{ fontSize: 14, fontWeight: 500 }}>در حال محاسبه‌ی بهینه‌ترین مسیر...</p>
                </div>
              )}

              {route && (
                <>
                  {/* Stats Widgets */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 24 }}>
                    <div className="stat-widget">
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, marginBottom: 8, color: T.textMuted, fontSize: 12, fontWeight: 600 }}>
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M2 12h20M2 12l4-4m-4 4l4 4"/></svg>
                        مسافت کل
                      </div>
                      <div style={{ fontSize: 28, fontWeight: 800, color: T.textPrimary, letterSpacing: '-0.02em' }}>
                        {route.distanceKm.toFixed(1)}
                        <span style={{ fontSize: 14, fontWeight: 500, color: T.textSecondary, marginRight: 4 }}>کیلومتر</span>
                      </div>
                    </div>
                    <div className="stat-widget">
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, marginBottom: 8, color: T.textMuted, fontSize: 12, fontWeight: 600 }}>
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                        زمان تخمینی
                      </div>
                      <div style={{ fontSize: 28, fontWeight: 800, color: T.primary, letterSpacing: '-0.02em' }}>
                        {Math.round(route.durationMin)}
                        <span style={{ fontSize: 14, fontWeight: 500, color: T.textSecondary, marginRight: 4 }}>دقیقه</span>
                      </div>
                    </div>
                  </div>

                  {/* API Inspector */}
                  <div style={{ marginBottom: 24 }}>
                    <pre className="code-inspector">
{`{
  "origin": {
    "latitude": ${origin.latitude},
    "longitude": ${origin.longitude}
  },
  "destination": {
    "latitude": ${destination.latitude},
    "longitude": ${destination.longitude}
  }
}`}
                    </pre>
                  </div>

                  {/* Reset Button */}
                  <button onClick={reset} className="map-btn-secondary">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 12" />
                      <path d="M3 3v9h9" />
                    </svg>
                    شروع تست مجدد
                  </button>
                </>
              )}
            </>
          )}
        </div>

        {/* Footer Branding */}
        <div style={{ textAlign: 'center', marginTop: 32, fontSize: 12, color: T.textMuted }}>
          Hamsuo Map Engine v1.0 • Built with React & Leaflet
        </div>
      </div>
    </div>
  );
}