import {Link} from 'react-router-dom';
import {useAuthStore} from '../services/auth/authStore';
import {homePath} from '../utils/roles';
import logo from '../assets/logo.png';  // یا .svg بسته به فایلت
import { useState, useEffect } from 'react';
import SplashScreen from './SplashScreen';

const T = {
    bg: '#0B0F14',
    surface: '#151B23',
    surface2: '#1C2530',
    border: '#293442',
    primary: '#2563EB',
    primaryHover: '#3B82F6',
    accent: '#06B6D4',
    accentSoft: '#164E63',
    textPrimary: '#F8FAFC',
    textSecondary: '#94A3B8',
    textMuted: '#64748B',
    success: '#22C55E',
    warning: '#F59E0B',
};

const steps = [
    {
        num: '۰۱',
        title: 'مقصدت رو بگو',
        desc: 'مبدأ و مقصدت رو روی نقشه مشخص کن یا آدرس بنویس.',
        icon: (
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/>
                <circle cx="12" cy="10" r="3"/>
            </svg>
        ),
    },
    {
        num: '۰۲',
        title: 'پیشنهادها رو ببین',
        desc: 'راننده‌های هم‌مسیر پیشنهاد قیمت میدن. تو انتخاب می‌کنی.',
        icon: (
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <rect x="2" y="3" width="20" height="14" rx="2"/>
                <path d="M8 21h8"/>
                <path d="M12 17v4"/>
            </svg>
        ),
    },
    {
        num: '۰۳',
        title: 'سوار شو و برس',
        desc: 'راننده میاد، سوار شو، از مسیر لذت ببر. هزینه شفاف.',
        icon: (
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <path d="M5 17h14"/>
                <path d="M5 17a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2h1l2-3h8l2 3h1a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2"/>
                <circle cx="7.5" cy="17" r="2"/>
                <circle cx="16.5" cy="17" r="2"/>
            </svg>
        ),
    },
];

const features = [
    {
        title: 'تقسیم هزینه هوشمند',
        desc: 'هزینه سفر بین هم‌مسیرها تقسیم میشه. کمتر بده، همون‌جا برو.',
        icon: (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <line x1="12" y1="1" x2="12" y2="23"/>
                <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>
            </svg>
        ),
    },
    {
        title: 'مچینگ لحظه‌ای',
        desc: 'الگوریتم هوشمند همسو، سریع‌ترین راننده هم‌مسیر رو پیدا می‌کنه.',
        icon: (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
            </svg>
        ),
    },
    {
        title: 'امنیت سفر',
        desc: 'راننده‌ها احراز هویت شدن. سفر شما قابل پیگیری و اشتراک‌گذاریه.',
        icon: (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
        ),
    },
    {
        title: 'شفافیت قیمت',
        desc: 'قبل از سوار شدن قیمت رو می‌بینی. بدون هزینه پنهان.',
        icon: (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                <circle cx="12" cy="12" r="3"/>
            </svg>
        ),
    },
];

export default function LandingPage() {

     // ۱. استیت لودینگ
    const [isLoading, setIsLoading] = useState(true);

    // ۲. تایمر برای مخفی کردن لودینگ بعد از ۳ ثانیه
    useEffect(() => {
        const timer = setTimeout(() => {
            setIsLoading(false);
        }, 3000);
        return () => clearTimeout(timer);
    }, []);


    const {access, role} = useAuthStore();
    const home = access && homePath(role);

     // ۴. شرط نمایش اسپلش اسکرین
    if (isLoading) {
        return <SplashScreen />;
    }

    return (
        <div
            dir="rtl"
            style={{
                minHeight: '100vh',
                background: T.bg,
                color: T.textPrimary,
                fontFamily: "'Vazirmatn', system-ui, sans-serif",
                overflowX: 'hidden',
            }}
        >
            <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800;900&display=swap');
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
        html { scroll-behavior: smooth; }

        @keyframes h-float {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-12px); }
        }
        @keyframes h-pulse-dot {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.4; transform: scale(1.5); }
        }
        @keyframes h-ping {
          0% { transform: scale(1); opacity: 0.6; }
          100% { transform: scale(3); opacity: 0; }
        }
        @keyframes h-route-dash {
          to { stroke-dashoffset: -20; }
        }
        @keyframes h-fade-up {
          from { opacity: 0; transform: translateY(30px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes h-glow-pulse {
          0%, 100% { opacity: 0.4; }
          50% { opacity: 0.7; }
        }

        .h-nav-link {
          color: ${T.textSecondary};
          text-decoration: none;
          font-size: 14px;
          font-weight: 500;
          transition: color 0.2s;
          padding: 8px 4px;
        }
        .h-nav-link:hover { color: ${T.textPrimary}; }

        .h-btn-primary {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          padding: 14px 32px;
          background: ${T.primary};
          color: #fff;
          border: none;
          border-radius: 12px;
          font-size: 15px;
          font-weight: 600;
          text-decoration: none;
          cursor: pointer;
          font-family: inherit;
          transition: background 0.2s, transform 0.15s, box-shadow 0.2s;
          box-shadow: 0 8px 32px -8px ${T.primary}90;
        }
        .h-btn-primary:hover {
          background: ${T.primaryHover};
          transform: translateY(-1px);
          box-shadow: 0 12px 40px -8px ${T.primary}b0;
        }

        .h-btn-secondary {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          padding: 14px 32px;
          background: ${T.surface};
          color: ${T.textPrimary};
          border: 1px solid ${T.border};
          border-radius: 12px;
          font-size: 15px;
          font-weight: 600;
          text-decoration: none;
          cursor: pointer;
          font-family: inherit;
          transition: background 0.2s, border-color 0.2s, transform 0.15s;
        }
        .h-btn-secondary:hover {
          background: ${T.surface2};
          border-color: ${T.textMuted};
          transform: translateY(-1px);
        }

        .h-step-card {
          padding: 32px 24px;
          background: ${T.surface};
          border: 1px solid ${T.border};
          border-radius: 16px;
          transition: border-color 0.3s, transform 0.3s;
          position: relative;
        }
        .h-step-card:hover {
          border-color: ${T.primary}60;
          transform: translateY(-4px);
        }

        .h-feature-card {
          padding: 28px 24px;
          background: ${T.surface};
          border: 1px solid ${T.border};
          border-radius: 14px;
          transition: border-color 0.3s, transform 0.3s;
        }
        .h-feature-card:hover {
          border-color: ${T.accent}50;
          transform: translateY(-3px);
        }

        .h-phone { animation: h-float 6s ease-in-out infinite; }

        .h-section {
          animation: h-fade-up 0.8s ease both;
        }

        @media (max-width: 768px) {
          .h-hero-grid {
            flex-direction: column !important;
            text-align: center !important;
          }
          .h-hero-text { align-items: center !important; }
          .h-hero-ctas { justify-content: center !important; }
          .h-steps-grid { grid-template-columns: 1fr !important; }
          .h-features-grid { grid-template-columns: 1fr !important; }
          .h-nav-links { display: none !important; }
          .h-phone-wrap { margin-top: 40px !important; }
        }
      `}</style>

            {/* ─── Background Effects ─── */}
            <div
                style={{
                    position: 'fixed',
                    inset: 0,
                    backgroundImage: `
            linear-gradient(${T.border}15 1px, transparent 1px),
            linear-gradient(90deg, ${T.border}15 1px, transparent 1px)
          `,
                    backgroundSize: '64px 64px',
                    maskImage: 'radial-gradient(ellipse 80% 60% at 50% 30%, black 10%, transparent 70%)',
                    WebkitMaskImage: 'radial-gradient(ellipse 80% 60% at 50% 30%, black 10%, transparent 70%)',
                    pointerEvents: 'none',
                    zIndex: 0,
                }}
            />
            <div
                style={{
                    position: 'fixed',
                    top: '-20%',
                    left: '50%',
                    transform: 'translateX(-50%)',
                    width: 900,
                    height: 900,
                    background: `radial-gradient(circle, ${T.primary}12 0%, ${T.accent}06 35%, transparent 65%)`,
                    filter: 'blur(80px)',
                    pointerEvents: 'none',
                    zIndex: 0,
                    animation: 'h-glow-pulse 8s ease-in-out infinite',
                }}
            />

            {/* ─── Navbar ─── */}
            <nav
                style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    zIndex: 100,
                    padding: '12px 24px',
                    background: `${T.bg}cc`,
                    backdropFilter: 'blur(16px)',
                    WebkitBackdropFilter: 'blur(16px)',
                    borderBottom: `1px solid ${T.border}60`,
                }}
            >
                <div
                    style={{
                        maxWidth: 1120,
                        margin: '0 auto',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                    }}
                >
                    <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
                        <img
                            src={logo}
                            alt="همسو"
                            style={{
                                width: 40,
                                height: 40,
                                borderRadius: 10,
                                objectFit: 'contain',
                            }}
                        />
                        <span style={{fontWeight: 700, fontSize: 18, letterSpacing: '-0.02em'}}>
                            HAMSUO
                        </span>
                    </div>

                    <div className="h-nav-links" style={{display: 'flex', gap: 32, alignItems: 'center'}}>
                        <a href="#how" className="h-nav-link">چطور کار می‌کنه</a>
                        <a href="#features" className="h-nav-link">ویژگی‌ها</a>
                    </div>

                    {home ? (
                        <Link to={home} className="h-btn-primary" style={{padding: '10px 24px', fontSize: 13}}>
                            داشبورد
                        </Link>
                    ) : (
                        <Link to="/login" className="h-btn-primary" style={{padding: '10px 24px', fontSize: 13}}>
                            ورود / ثبت‌نام
                        </Link>
                    )}
                </div>
            </nav>

            {/* ─── Hero ─── */}
            <section
                className="h-section"
                style={{
                    position: 'relative',
                    zIndex: 1,
                    minHeight: '100vh',
                    display: 'flex',
                    alignItems: 'center',
                    padding: '120px 24px 80px',
                }}
            >
                <div
                    className="h-hero-grid"
                    style={{
                        maxWidth: 1120,
                        margin: '0 auto',
                        width: '100%',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: 64,
                    }}
                >
                    {/* Hero Text */}
                    <div
                        className="h-hero-text"
                        style={{
                            flex: 1,
                            display: 'flex',
                            flexDirection: 'column',
                            alignItems: 'flex-start',
                            gap: 24,
                        }}
                    >
                        <div
                            style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: 8,
                                padding: '6px 16px',
                                background: `${T.primary}12`,
                                border: `1px solid ${T.primary}30`,
                                borderRadius: 999,
                                fontSize: 13,
                                color: T.textSecondary,
                                fontWeight: 500,
                            }}
                        >
              <span
                  style={{
                      width: 6,
                      height: 6,
                      borderRadius: '50%',
                      background: T.success,
                      boxShadow: `0 0 8px ${T.success}80`,
                      animation: 'h-pulse-dot 2s infinite',
                  }}
              />
                            پلتفرم هوشمند حمل‌ونقل
                        </div>

                        <h1
                            style={{
                                fontSize: 'clamp(36px, 5.5vw, 60px)',
                                fontWeight: 900,
                                lineHeight: 1.2,
                                letterSpacing: '-0.03em',
                                margin: 0,
                            }}
                        >
                            هم‌مسیر شو
                            <br/>
                            <span
                                style={{
                                    background: `linear-gradient(135deg, ${T.primary} 20%, ${T.accent} 80%)`,
                                    WebkitBackgroundClip: 'text',
                                    WebkitTextFillColor: 'transparent',
                                    backgroundClip: 'text',
                                }}
                            >
                هوشمندانه سفر کن
              </span>
                        </h1>

                        <p
                            style={{
                                fontSize: 17,
                                lineHeight: 1.9,
                                color: T.textSecondary,
                                maxWidth: 480,
                                margin: 0,
                            }}
                        >
                            همسو راننده‌های هم‌مسیر رو پیدا می‌کنه تا هزینه سفرت تقسیم بشه.
                            سریع، شفاف و مطمئن.
                        </p>

                        <div
                            className="h-hero-ctas"
                            style={{display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 8}}
                        >
                            {home ? (
                                <Link to={home} className="h-btn-primary">
                                    ورود به داشبورد
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                         strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                        <path d="M19 12H5"/>
                                        <path d="m12 19-7-7 7-7"/>
                                    </svg>
                                </Link>
                            ) : (
                                <>
                                    <Link to="/login" className="h-btn-primary">
                                        شروع سفر
                                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none"
                                             stroke="currentColor" strokeWidth="2" strokeLinecap="round"
                                             strokeLinejoin="round">
                                            <path d="M19 12H5"/>
                                            <path d="m12 19-7-7 7-7"/>
                                        </svg>
                                    </Link>
                                    <Link to="/login" className="h-btn-secondary">
                                        راننده شو
                                    </Link>
                                </>
                            )}
                        </div>
                    </div>

                    {/* Phone Mockup */}
                    <div className="h-phone-wrap" style={{flexShrink: 0}}>
                        <div
                            className="h-phone"
                            style={{
                                width: 280,
                                background: T.surface,
                                borderRadius: 36,
                                border: `2px solid ${T.border}`,
                                padding: 10,
                                boxShadow: `
                  0 40px 80px -20px rgba(0,0,0,0.6),
                  0 0 0 1px ${T.border}40,
                  inset 0 1px 0 ${T.border}60
                `,
                            }}
                        >
                            {/* Notch */}
                            <div
                                style={{
                                    width: 90,
                                    height: 22,
                                    background: T.bg,
                                    borderRadius: 11,
                                    margin: '0 auto 10px',
                                }}
                            />

                            {/* Map Screen */}
                            <div
                                style={{
                                    height: 320,
                                    background: '#080c10',
                                    borderRadius: 20,
                                    position: 'relative',
                                    overflow: 'hidden',
                                }}
                            >
                                {/* Map Grid */}
                                <div
                                    style={{
                                        position: 'absolute',
                                        inset: 0,
                                        backgroundImage: `
                      linear-gradient(${T.border}25 1px, transparent 1px),
                      linear-gradient(90deg, ${T.border}25 1px, transparent 1px)
                    `,
                                        backgroundSize: '32px 32px',
                                    }}
                                />

                                {/* Roads */}
                                <svg
                                    style={{position: 'absolute', inset: 0}}
                                    width="100%"
                                    height="100%"
                                    viewBox="0 0 260 320"
                                >
                                    {/* Main roads */}
                                    <line x1="0" y1="160" x2="260" y2="160" stroke={T.border} strokeWidth="3"/>
                                    <line x1="130" y1="0" x2="130" y2="320" stroke={T.border} strokeWidth="3"/>
                                    <line x1="0" y1="80" x2="260" y2="80" stroke={T.border} strokeWidth="1.5"
                                          opacity="0.5"/>
                                    <line x1="0" y1="240" x2="260" y2="240" stroke={T.border} strokeWidth="1.5"
                                          opacity="0.5"/>
                                    <line x1="65" y1="0" x2="65" y2="320" stroke={T.border} strokeWidth="1.5"
                                          opacity="0.5"/>
                                    <line x1="195" y1="0" x2="195" y2="320" stroke={T.border} strokeWidth="1.5"
                                          opacity="0.5"/>

                                    {/* Route */}
                                    <path
                                        d="M 70 260 L 70 160 L 130 160 L 130 80 L 195 80"
                                        fill="none"
                                        stroke={T.primary}
                                        strokeWidth="3"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        strokeDasharray="8 6"
                                        style={{animation: 'h-route-dash 1.5s linear infinite'}}
                                    />
                                </svg>

                                {/* Origin Pin */}
                                <div style={{position: 'absolute', bottom: 52, right: 55}}>
                                    <div
                                        style={{
                                            width: 12,
                                            height: 12,
                                            borderRadius: '50%',
                                            background: T.accent,
                                            boxShadow: `0 0 12px ${T.accent}80`,
                                            position: 'relative',
                                        }}
                                    >
                                        <div
                                            style={{
                                                position: 'absolute',
                                                inset: -4,
                                                borderRadius: '50%',
                                                border: `2px solid ${T.accent}40`,
                                                animation: 'h-ping 2s cubic-bezier(0,0,0.2,1) infinite',
                                            }}
                                        />
                                    </div>
                                </div>

                                {/* Destination Pin */}
                                <div style={{position: 'absolute', top: 68, left: 55}}>
                                    <div
                                        style={{
                                            width: 28,
                                            height: 28,
                                            borderRadius: '50% 50% 50% 0',
                                            background: T.primary,
                                            transform: 'rotate(-45deg)',
                                            display: 'grid',
                                            placeItems: 'center',
                                            boxShadow: `0 4px 16px ${T.primary}60`,
                                        }}
                                    >
                                        <div
                                            style={{
                                                width: 8,
                                                height: 8,
                                                borderRadius: '50%',
                                                background: '#fff',
                                                transform: 'rotate(45deg)',
                                            }}
                                        />
                                    </div>
                                </div>

                                {/* Driver Dots */}
                                {[
                                    {top: 140, left: 160, delay: '0s'},
                                    {top: 200, left: 100, delay: '0.7s'},
                                    {top: 100, left: 180, delay: '1.4s'},
                                ].map((d, i) => (
                                    <div
                                        key={i}
                                        style={{
                                            position: 'absolute',
                                            top: d.top,
                                            left: d.left,
                                            width: 8,
                                            height: 8,
                                            borderRadius: '50%',
                                            background: T.primary,
                                            boxShadow: `0 0 8px ${T.primary}60`,
                                            animation: `h-pulse-dot 2.5s ${d.delay} infinite`,
                                        }}
                                    />
                                ))}

                                {/* Top bar on map */}
                                <div
                                    style={{
                                        position: 'absolute',
                                        top: 10,
                                        left: 10,
                                        right: 10,
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                    }}
                                >
                                    <div
                                        style={{
                                            width: 32,
                                            height: 32,
                                            borderRadius: 10,
                                            background: `${T.surface}dd`,
                                            backdropFilter: 'blur(8px)',
                                            display: 'grid',
                                            placeItems: 'center',
                                        }}
                                    >
                                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
                                             stroke={T.textPrimary} strokeWidth="2" strokeLinecap="round">
                                            <path d="M3 12h18M3 6h18M3 18h18"/>
                                        </svg>
                                    </div>
                                    <div
                                        style={{
                                            padding: '6px 12px',
                                            background: `${T.surface}dd`,
                                            backdropFilter: 'blur(8px)',
                                            borderRadius: 10,
                                            fontSize: 11,
                                            color: T.textSecondary,
                                            fontWeight: 500,
                                        }}
                                    >
                                        نقشه همسو
                                    </div>
                                </div>
                            </div>

                            {/* Bottom Sheet inside phone */}
                            <div
                                style={{
                                    marginTop: 8,
                                    padding: 16,
                                    background: T.surface2,
                                    borderRadius: 16,
                                }}
                            >
                                {/* Route info */}
                                <div style={{display: 'flex', alignItems: 'center', gap: 10, marginBottom: 14}}>
                                    <div style={{
                                        display: 'flex',
                                        flexDirection: 'column',
                                        alignItems: 'center',
                                        gap: 3
                                    }}>
                                        <div style={{width: 8, height: 8, borderRadius: '50%', background: T.accent}}/>
                                        <div style={{width: 1.5, height: 16, background: T.border}}/>
                                        <div style={{width: 8, height: 8, borderRadius: 2, background: T.primary}}/>
                                    </div>
                                    <div style={{display: 'flex', flexDirection: 'column', gap: 10, flex: 1}}>
                                        <div style={{fontSize: 11, color: T.textMuted}}>مبدأ</div>
                                        <div style={{fontSize: 11, color: T.textMuted}}>مقصد</div>
                                    </div>
                                </div>

                                {/* CTA inside phone */}
                                <div
                                    style={{
                                        padding: 10,
                                        background: T.primary,
                                        borderRadius: 10,
                                        textAlign: 'center',
                                        fontSize: 13,
                                        fontWeight: 600,
                                        color: '#fff',
                                    }}
                                >
                                    درخواست سفر
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* ─── How it Works ─── */}
            <section
                id="how"
                className="h-section"
                style={{
                    position: 'relative',
                    zIndex: 1,
                    padding: '80px 24px 100px',
                }}
            >
                <div style={{maxWidth: 1120, margin: '0 auto'}}>
                    <div style={{textAlign: 'center', marginBottom: 56}}>
                        <div
                            style={{
                                display: 'inline-block',
                                padding: '5px 14px',
                                background: `${T.accent}12`,
                                border: `1px solid ${T.accent}25`,
                                borderRadius: 999,
                                fontSize: 12,
                                color: T.accent,
                                fontWeight: 600,
                                marginBottom: 16,
                                letterSpacing: '0.02em',
                            }}
                        >
                            چطور کار می‌کنه
                        </div>
                        <h2
                            style={{
                                fontSize: 'clamp(28px, 4vw, 40px)',
                                fontWeight: 800,
                                letterSpacing: '-0.02em',
                                margin: 0,
                            }}
                        >
                            سه قدم تا مقصد
                        </h2>
                    </div>

                    <div
                        className="h-steps-grid"
                        style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(3, 1fr)',
                            gap: 20,
                        }}
                    >
                        {steps.map((s, i) => (
                            <div key={i} className="h-step-card">
                                <div
                                    style={{
                                        fontSize: 48,
                                        fontWeight: 900,
                                        color: `${T.primary}15`,
                                        position: 'absolute',
                                        top: 16,
                                        left: 20,
                                        lineHeight: 1,
                                        letterSpacing: '-0.04em',
                                    }}
                                >
                                    {s.num}
                                </div>
                                <div
                                    style={{
                                        width: 48,
                                        height: 48,
                                        borderRadius: 12,
                                        background: `${T.accent}12`,
                                        border: `1px solid ${T.accent}20`,
                                        display: 'grid',
                                        placeItems: 'center',
                                        marginBottom: 20,
                                    }}
                                >
                                    {s.icon}
                                </div>
                                <h3
                                    style={{
                                        fontSize: 17,
                                        fontWeight: 700,
                                        marginBottom: 8,
                                        color: T.textPrimary,
                                    }}
                                >
                                    {s.title}
                                </h3>
                                <p
                                    style={{
                                        fontSize: 14,
                                        color: T.textSecondary,
                                        lineHeight: 1.8,
                                        margin: 0,
                                    }}
                                >
                                    {s.desc}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* ─── Features ─── */}
            <section
                id="features"
                className="h-section"
                style={{
                    position: 'relative',
                    zIndex: 1,
                    padding: '40px 24px 100px',
                }}
            >
                <div style={{maxWidth: 1120, margin: '0 auto'}}>
                    <div style={{textAlign: 'center', marginBottom: 56}}>
                        <div
                            style={{
                                display: 'inline-block',
                                padding: '5px 14px',
                                background: `${T.primary}12`,
                                border: `1px solid ${T.primary}25`,
                                borderRadius: 999,
                                fontSize: 12,
                                color: T.primary,
                                fontWeight: 600,
                                marginBottom: 16,
                            }}
                        >
                            ویژگی‌ها
                        </div>
                        <h2
                            style={{
                                fontSize: 'clamp(28px, 4vw, 40px)',
                                fontWeight: 800,
                                letterSpacing: '-0.02em',
                                margin: 0,
                            }}
                        >
                            چرا همسو؟
                        </h2>
                    </div>

                    <div
                        className="h-features-grid"
                        style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(2, 1fr)',
                            gap: 16,
                        }}
                    >
                        {features.map((f, i) => (
                            <div key={i} className="h-feature-card">
                                <div
                                    style={{
                                        width: 44,
                                        height: 44,
                                        borderRadius: 12,
                                        background: `${T.accent}10`,
                                        border: `1px solid ${T.accent}18`,
                                        display: 'grid',
                                        placeItems: 'center',
                                        marginBottom: 16,
                                    }}
                                >
                                    {f.icon}
                                </div>
                                <h3
                                    style={{
                                        fontSize: 16,
                                        fontWeight: 700,
                                        marginBottom: 8,
                                        color: T.textPrimary,
                                    }}
                                >
                                    {f.title}
                                </h3>
                                <p
                                    style={{
                                        fontSize: 14,
                                        color: T.textSecondary,
                                        lineHeight: 1.8,
                                        margin: 0,
                                    }}
                                >
                                    {f.desc}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* ─── Final CTA ─── */}
            <section
                className="h-section"
                style={{
                    position: 'relative',
                    zIndex: 1,
                    padding: '60px 24px 100px',
                }}
            >
                <div
                    style={{
                        maxWidth: 720,
                        margin: '0 auto',
                        textAlign: 'center',
                        padding: '64px 40px',
                        background: T.surface,
                        border: `1px solid ${T.border}`,
                        borderRadius: 20,
                        position: 'relative',
                        overflow: 'hidden',
                    }}
                >
                    <div
                        style={{
                            position: 'absolute',
                            top: '-50%',
                            left: '50%',
                            transform: 'translateX(-50%)',
                            width: 500,
                            height: 500,
                            background: `radial-gradient(circle, ${T.primary}15 0%, transparent 60%)`,
                            pointerEvents: 'none',
                        }}
                    />
                    <h2
                        style={{
                            fontSize: 'clamp(24px, 3.5vw, 36px)',
                            fontWeight: 800,
                            marginBottom: 16,
                            position: 'relative',
                            letterSpacing: '-0.02em',
                        }}
                    >
                        آماده‌ای هم‌مسیر بشی؟
                    </h2>
                    <p
                        style={{
                            fontSize: 16,
                            color: T.textSecondary,
                            lineHeight: 1.8,
                            marginBottom: 32,
                            position: 'relative',
                            maxWidth: 440,
                            margin: '0 auto 32px',
                        }}
                    >
                        همین الان ثبت‌نام کن و اولین سفرت رو با همسو تجربه کن.
                    </p>
                    <div style={{
                        display: 'flex',
                        gap: 12,
                        justifyContent: 'center',
                        flexWrap: 'wrap',
                        position: 'relative'
                    }}>
                        {home ? (
                            <Link to={home} className="h-btn-primary">
                                ورود به داشبورد
                            </Link>
                        ) : (
                            <>
                                <Link to="/login" className="h-btn-primary">
                                    ثبت‌نام رایگان
                                </Link>
                                <Link to="/admin/login" className="h-btn-secondary">
                                    ورود مدیر
                                </Link>
                            </>
                        )}
                    </div>
                </div>
            </section>

            {/* ─── Footer ─── */}
            <footer
                style={{
                    position: 'relative',
                    zIndex: 1,
                    borderTop: `1px solid ${T.border}`,
                    padding: '32px 24px',
                }}
            >
                <div
                    style={{
                        maxWidth: 1120,
                        margin: '0 auto',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        flexWrap: 'wrap',
                        gap: 16,
                    }}
                >
                    <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
                        <img
                            src={logo}
                            alt="همسو"
                            style={{
                                width: 40,
                                height: 40,
                                borderRadius: 10,
                                objectFit: 'contain',
                            }}
                        />
                        <span style={{fontWeight: 700, fontSize: 18, letterSpacing: '-0.02em'}}>
                            همسو
                        </span>
                    </div>
                    <span style={{fontSize: 12, color: T.textMuted}}>
            © ۱۴۰۵ همسو — پلتفرم هوشمند حمل‌ونقل
          </span>
                </div>
            </footer>
        </div>
    );
}