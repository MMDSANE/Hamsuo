import {useEffect, useState, useMemo} from 'react';
import {useNavigate} from 'react-router-dom';
import {
    LayoutDashboard, AlertTriangle, UserPlus, Users, MapPin, Scale,
    Bell, Search, ChevronLeft, ChevronRight, LogOut, Settings,
    Command, Sparkles, TrendingUp, Activity, Shield, Menu, X, CheckCircle2
} from 'lucide-react';
import {useAuthStore} from '../../services/auth/authStore';
import {useRealtimeEvent} from '../../hooks/useRealtime';
import {T, FONT} from '../../components/common/ui';

// ایمپورت کامپوننت واقعی داشبورد شما
import DashboardOverview from '../../components/admin/DashboardOverview';

import SosPanel from '../../components/admin/SosPanel';
import DriverApplicationsPanel from '../../components/admin/DriverApplicationsPanel';
import UsersPanel from '../../components/admin/UsersPanel';
import TripsPanel from '../../components/admin/TripsPanel';
import PolicyPanel from '../../components/admin/PolicyPanel';
import logo from '../../assets/logo.png';

const CSS = `
@keyframes ad-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.4); }
  50% { box-shadow: 0 0 0 12px rgba(239, 68, 68, 0); }
}
@keyframes ad-fade-up {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes ad-badge-pop {
  0% { transform: scale(0.6); opacity: 0; }
  60% { transform: scale(1.15); }
  100% { transform: scale(1); opacity: 1; }
}
@keyframes ad-glow {
  0%, 100% { opacity: 0.5; filter: drop-shadow(0 0 2px ${T.accent}); }
  50% { opacity: 1; filter: drop-shadow(0 0 8px ${T.accent}); }
}

.ad-pulse { animation: ad-pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite; }
.ad-fade-up { animation: ad-fade-up 0.35s cubic-bezier(0.16, 1, 0.3, 1) both; }
.ad-badge-pop { animation: ad-badge-pop 0.35s cubic-bezier(0.34, 1.56, 0.64, 1) both; }
.ad-glow { animation: ad-glow 2.5s ease-in-out infinite; }

.ad-scroll::-webkit-scrollbar { width: 5px; height: 5px; }
.ad-scroll::-webkit-scrollbar-track { background: transparent; }
.ad-scroll::-webkit-scrollbar-thumb { background: ${T.border}; border-radius: 99px; }
.ad-scroll::-webkit-scrollbar-thumb:hover { background: ${T.textSecondary}80; }

.ad-sidebar::-webkit-scrollbar { width: 4px; }
.ad-sidebar::-webkit-scrollbar-thumb { background: ${T.border}; border-radius: 99px; }

.ad-search-input::placeholder { color: ${T.textSecondary}80; }
.ad-search-input:focus::placeholder { color: ${T.textSecondary}40; }

.ad-nav-btn {
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}
.ad-nav-btn:hover {
  background: ${T.text}08 !important;
  transform: translateX(-2px);
}

@media (prefers-reduced-motion: reduce) {
  .ad-pulse, .ad-fade-up, .ad-badge-pop, .ad-glow { animation: none; }
}

@media (max-width: 1024px) {
  .ad-sidebar-desktop { display: none !important; }
  .ad-mobile-menu-btn { display: flex !important; }
}
@media (min-width: 1025px) {
  .ad-mobile-menu-btn { display: none !important; }
  .ad-sidebar-overlay { display: none !important; }
}
`;

const NAV_GROUPS = [
    {
        title: 'نمای کلی',
        items: [
            {id: 'dashboard', label: 'داشبورد اصلی', icon: LayoutDashboard},
        ],
    },
    {
        title: 'مدیریت و عملیات',
        items: [
            {id: 'sos', label: 'فوریت‌ها و SOS', icon: AlertTriangle, badge: 'sos'},
            {id: 'trips', label: 'سفرهای فعال', icon: MapPin},
            {id: 'users', label: 'مدیریت کاربران', icon: Users},
            {id: 'applications', label: 'درخواست‌های راننده', icon: UserPlus, badge: 'apps'},
        ],
    },
    {
        title: 'تنظیمات و موتور قوانین',
        items: [
            {id: 'policy', label: 'قوانین و تعرفه‌ها', icon: Scale},
        ],
    },
];

const ALL_TABS = NAV_GROUPS.flatMap(g => g.items);

export default function AdminPage() {
    const navigate = useNavigate();
    const logout = useAuthStore((s) => s.logout);
    const user = useAuthStore((s) => s.user);

    // فعال‌سازی صفحه داشبورد اصلی به عنوان تب اولیه
    const [tab, setTab] = useState('dashboard');
    const [collapsed, setCollapsed] = useState(false);
    const [mobileOpen, setMobileOpen] = useState(false);
    const [sosNew, setSosNew] = useState(0);
    const [searchQuery, setSearchQuery] = useState('');
    const [searchFocused, setSearchFocused] = useState(false);

    useRealtimeEvent('sos.activated', () => setSosNew((n) => n + 1));

    useEffect(() => {
        if (tab === 'sos' && sosNew) setSosNew(0);
    }, [tab, sosNew]);

    // کلیدهای میانبر جستجو (Ctrl/Cmd + K)
    useEffect(() => {
        const handler = (e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
                e.preventDefault();
                document.getElementById('ad-global-search')?.focus();
            }
            if (e.key === 'Escape') {
                document.getElementById('ad-global-search')?.blur();
                setMobileOpen(false);
            }
        };
        window.addEventListener('keydown', handler);
        return () => window.removeEventListener('keydown', handler);
    }, []);

    const handleLogout = () => {
        logout();
        navigate('/admin/login', {replace: true});
    };

    const currentTab = useMemo(() => ALL_TABS.find(t => t.id === tab), [tab]);

    const sidebarWidth = collapsed ? 80 : 270;

    return (
        <div dir="rtl" style={{minHeight: '100vh', background: T.bg, color: T.text, fontFamily: FONT, display: 'flex'}}>
            <style>{CSS}</style>

            {/* ================= سایدبار دسکتاپ ================= */}
            <aside
                className="ad-sidebar-desktop"
                style={{
                    width: sidebarWidth,
                    flexShrink: 0,
                    background: T.surface,
                    borderLeft: `1px solid ${T.border}80`,
                    display: 'flex',
                    flexDirection: 'column',
                    height: '100vh',
                    position: 'sticky',
                    top: 0,
                    transition: 'width 0.3s cubic-bezier(0.16, 1, 0.3, 1)',
                    overflow: 'hidden',
                    boxShadow: '4px 0 24px rgba(0,0,0,0.02)',
                }}
            >
                {/* هدر سایدبار */}
                <div style={{
                    padding: collapsed ? '20px 14px' : '20px 18px',
                    borderBottom: `1px solid ${T.border}60`,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    minHeight: 74,
                }}>
                    <div style={{
                        width: 42,
                        height: 42,
                        borderRadius: 12,
                        overflow: 'hidden',
                        flexShrink: 0,
                    }}>
                        <img
                            src={logo}
                            alt="همسو"
                            style={{
                                width: '100%',
                                height: '100%',
                                objectFit: 'contain',
                                display: 'block',
                            }}
                        />
                    </div>
                    {!collapsed && (
                        <div style={{overflow: 'hidden'}}>
                            <b style={{
                                fontSize: 16,
                                display: 'block',
                                lineHeight: 1.2,
                                fontWeight: 800,
                                whiteSpace: 'nowrap'
                            }}>همسو | کنترل‌پنل</b>
                            <span style={{fontSize: 11, color: T.textSecondary, opacity: 0.85}}>پنل مدیریت سیستم</span>
                        </div>
                    )}
                </div>

                {/* منوی ناوبری */}
                <nav className="ad-sidebar ad-scroll"
                     style={{flex: 1, padding: collapsed ? '16px 8px' : '20px 12px', overflowY: 'auto'}}>
                    {NAV_GROUPS.map((group, gi) => (
                        <div key={gi} style={{marginBottom: 22}}>
                            {!collapsed && (
                                <div style={{
                                    fontSize: 10.5,
                                    fontWeight: 800,
                                    color: T.textSecondary,
                                    textTransform: 'uppercase',
                                    letterSpacing: 1.1,
                                    padding: '0 10px 8px',
                                    opacity: 0.7,
                                }}>
                                    {group.title}
                                </div>
                            )}
                            <div style={{display: 'flex', flexDirection: 'column', gap: 4}}>
                                {group.items.map((t) => {
                                    const active = tab === t.id;
                                    const Icon = t.icon;
                                    const hasBadge = t.badge === 'sos' && sosNew > 0;
                                    return (
                                        <button
                                            key={t.id}
                                            onClick={() => setTab(t.id)}
                                            title={collapsed ? t.label : undefined}
                                            className="ad-nav-btn"
                                            style={{
                                                display: 'flex',
                                                alignItems: 'center',
                                                gap: 12,
                                                padding: collapsed ? '12px 0' : '10px 12px',
                                                justifyContent: collapsed ? 'center' : 'flex-start',
                                                fontSize: 13.5,
                                                fontWeight: active ? 700 : 500,
                                                borderRadius: 12,
                                                border: 'none',
                                                background: active ? `linear-gradient(135deg, ${T.primary}18, ${T.primary}08)` : 'transparent',
                                                color: active ? T.primary : T.textSecondary,
                                                cursor: 'pointer',
                                                position: 'relative',
                                                textAlign: 'right',
                                                fontFamily: FONT,
                                                boxShadow: active ? `inset 0 0 0 1px ${T.primary}25` : 'none',
                                            }}
                                        >
                                            {active && (
                                                <span style={{
                                                    position: 'absolute',
                                                    right: collapsed ? '50%' : 0,
                                                    top: collapsed ? 'auto' : '50%',
                                                    bottom: collapsed ? -2 : 'auto',
                                                    transform: collapsed ? 'translateX(50%)' : 'translateY(-50%)',
                                                    width: collapsed ? 18 : 4,
                                                    height: collapsed ? 4 : 22,
                                                    borderRadius: 4,
                                                    background: `linear-gradient(180deg, ${T.primary}, ${T.accent})`,
                                                    boxShadow: `0 0 10px ${T.primary}90`,
                                                }}/>
                                            )}
                                            <div style={{position: 'relative', flexShrink: 0}}>
                                                <Icon size={19} strokeWidth={active ? 2.3 : 1.8}/>
                                                {hasBadge && (
                                                    <span className="ad-badge-pop" style={{
                                                        position: 'absolute',
                                                        top: -4,
                                                        right: -6,
                                                        minWidth: 16,
                                                        height: 16,
                                                        padding: '0 4px',
                                                        background: T.danger,
                                                        color: '#fff',
                                                        borderRadius: 99,
                                                        fontSize: 9,
                                                        fontWeight: 800,
                                                        display: 'grid',
                                                        placeItems: 'center',
                                                        border: `2px solid ${T.surface}`,
                                                        boxShadow: `0 2px 6px ${T.danger}60`,
                                                    }}>
                            {sosNew > 9 ? '9+' : sosNew.toLocaleString('fa-IR')}
                          </span>
                                                )}
                                            </div>
                                            {!collapsed &&
                                                <span style={{flex: 1, whiteSpace: 'nowrap'}}>{t.label}</span>}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    ))}
                </nav>

                {/* فوتر سایدبار */}
                <div style={{padding: collapsed ? '12px 8px' : '14px 12px', borderTop: `1px solid ${T.border}60`}}>
                    <button
                        onClick={() => setCollapsed(!collapsed)}
                        title={collapsed ? 'باز کردن منو' : 'بستن منو'}
                        style={{
                            width: '100%',
                            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                            padding: '9px',
                            fontSize: 12,
                            fontWeight: 600,
                            color: T.textSecondary,
                            background: 'transparent',
                            border: `1px solid ${T.border}`,
                            borderRadius: 10,
                            cursor: 'pointer',
                            transition: 'all 0.2s',
                            fontFamily: FONT,
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = `${T.text}08`;
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'transparent';
                        }}
                    >
                        {collapsed ? <ChevronRight size={16}/> : <><ChevronLeft size={15}/><span>جمع کردن منو</span></>}
                    </button>
                </div>
            </aside>

            {/* ================= سایدبار موبایل ================= */}
            {mobileOpen && (
                <>
                    <div
                        className="ad-sidebar-overlay"
                        onClick={() => setMobileOpen(false)}
                        style={{
                            position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.45)', zIndex: 90,
                            backdropFilter: 'blur(6px)',
                        }}
                    />
                    <aside style={{
                        position: 'fixed', top: 0, right: 0, bottom: 0,
                        width: 280, background: T.surface, zIndex: 100,
                        borderLeft: `1px solid ${T.border}`,
                        display: 'flex', flexDirection: 'column',
                        boxShadow: '-8px 0 32px rgba(0,0,0,0.15)',
                    }}>
                        <div style={{
                            padding: '18px 20px',
                            borderBottom: `1px solid ${T.border}60`,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between'
                        }}>
                            <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
                                <div style={{
                                    display: 'grid', placeItems: 'center', width: 38, height: 38, borderRadius: 10,
                                    background: `linear-gradient(135deg, ${T.primary}, ${T.accent})`
                                }}>
                                    <Sparkles size={18} color="#fff" strokeWidth={2.2}/>
                                </div>
                                <b style={{fontSize: 16}}>همسو ادمین</b>
                            </div>
                            <button onClick={() => setMobileOpen(false)} style={{
                                background: 'transparent',
                                border: 'none',
                                color: T.textSecondary,
                                cursor: 'pointer',
                                padding: 6,
                                borderRadius: 8
                            }}>
                                <X size={20}/>
                            </button>
                        </div>
                        <nav className="ad-scroll" style={{flex: 1, padding: '16px 14px', overflowY: 'auto'}}>
                            {NAV_GROUPS.map((group, gi) => (
                                <div key={gi} style={{marginBottom: 20}}>
                                    <div style={{
                                        fontSize: 10.5,
                                        fontWeight: 800,
                                        color: T.textSecondary,
                                        letterSpacing: 1.1,
                                        padding: '0 10px 8px',
                                        opacity: 0.7
                                    }}>
                                        {group.title}
                                    </div>
                                    <div style={{display: 'flex', flexDirection: 'column', gap: 4}}>
                                        {group.items.map((t) => {
                                            const active = tab === t.id;
                                            const Icon = t.icon;
                                            return (
                                                <button
                                                    key={t.id}
                                                    onClick={() => {
                                                        setTab(t.id);
                                                        setMobileOpen(false);
                                                    }}
                                                    style={{
                                                        display: 'flex',
                                                        alignItems: 'center',
                                                        gap: 12,
                                                        padding: '10px 12px',
                                                        fontSize: 13.5,
                                                        fontWeight: active ? 700 : 500,
                                                        borderRadius: 10,
                                                        border: 'none',
                                                        background: active ? `${T.primary}15` : 'transparent',
                                                        color: active ? T.primary : T.textSecondary,
                                                        cursor: 'pointer',
                                                        textAlign: 'right',
                                                        fontFamily: FONT,
                                                    }}
                                                >
                                                    <Icon size={18}/>
                                                    <span style={{flex: 1}}>{t.label}</span>
                                                    {t.badge === 'sos' && sosNew > 0 && (
                                                        <span style={{
                                                            minWidth: 20,
                                                            height: 20,
                                                            background: T.danger,
                                                            color: '#fff',
                                                            borderRadius: 99,
                                                            fontSize: 10,
                                                            fontWeight: 800,
                                                            display: 'grid',
                                                            placeItems: 'center'
                                                        }}>
                              {sosNew.toLocaleString('fa-IR')}
                            </span>
                                                    )}
                                                </button>
                                            );
                                        })}
                                    </div>
                                </div>
                            ))}
                        </nav>
                    </aside>
                </>
            )}

            {/* ================= محتوای اصلی ================= */}
            <div style={{flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0}}>

                {/* تاپ‌بار شیشه‌ای */}
                <header style={{
                    padding: '12px 28px',
                    borderBottom: `1px solid ${T.border}60`,
                    background: `${T.surface}D0`,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 16,
                    position: 'sticky',
                    top: 0,
                    zIndex: 40,
                    backdropFilter: 'blur(16px)',
                }}>
                    <button
                        className="ad-mobile-menu-btn"
                        onClick={() => setMobileOpen(true)}
                        style={{
                            display: 'none', alignItems: 'center', justifyContent: 'center',
                            width: 38, height: 38, borderRadius: 10,
                            background: 'transparent', border: `1px solid ${T.border}`,
                            color: T.text, cursor: 'pointer',
                        }}
                    >
                        <Menu size={18}/>
                    </button>

                    {/* جستجوی سراسری */}
                    <div style={{position: 'relative', flex: 1, maxWidth: 440}}>
                        <Search size={16} style={{
                            position: 'absolute',
                            right: 14,
                            top: '50%',
                            transform: 'translateY(-50%)',
                            color: T.textSecondary,
                            pointerEvents: 'none'
                        }}/>
                        <input
                            id="ad-global-search"
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            onFocus={() => setSearchFocused(true)}
                            onBlur={() => setSearchFocused(false)}
                            placeholder="جستجو در کاربران، سفرها، رانندگان..."
                            className="ad-search-input"
                            style={{
                                width: '100%',
                                padding: '9px 40px 9px 70px',
                                fontSize: 13,
                                background: T.bg,
                                border: `1px solid ${searchFocused ? T.primary : T.border}`,
                                borderRadius: 11,
                                color: T.text,
                                outline: 'none',
                                transition: 'all 0.25s',
                                fontFamily: FONT,
                                boxShadow: searchFocused ? `0 0 0 3px ${T.primary}20` : 'none',
                            }}
                        />
                        <div style={{
                            position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)',
                            display: 'flex', alignItems: 'center', gap: 2,
                            padding: '2px 6px',
                            background: `${T.text}08`,
                            border: `1px solid ${T.border}`,
                            borderRadius: 6,
                            fontSize: 10,
                            fontWeight: 700,
                            color: T.textSecondary,
                        }}>
                            <Command size={10}/>
                            <span>K</span>
                        </div>
                    </div>

                    <div style={{flex: 1}}/>

                    {/* دکمه هشدارهای SOS */}
                    {sosNew > 0 && tab !== 'sos' && (
                        <button
                            onClick={() => setTab('sos')}
                            className="ad-pulse"
                            style={{
                                display: 'flex', alignItems: 'center', gap: 8,
                                padding: '8px 14px',
                                background: `linear-gradient(135deg, ${T.danger}, #dc2626)`,
                                color: '#fff',
                                fontWeight: 700,
                                fontSize: 12,
                                borderRadius: 10,
                                border: 'none',
                                cursor: 'pointer',
                                fontFamily: FONT,
                                boxShadow: `0 4px 12px ${T.danger}40`,
                            }}
                        >
                            <AlertTriangle size={15} fill="#fff"/>
                            <span>{sosNew.toLocaleString('fa-IR')} مورد فوریت</span>
                        </button>
                    )}

                    {/* اعلانات */}
                    <button
                        style={{
                            position: 'relative',
                            width: 38, height: 38, borderRadius: 10,
                            background: 'transparent', border: `1px solid ${T.border}`,
                            color: T.textSecondary, cursor: 'pointer',
                            display: 'grid', placeItems: 'center',
                            transition: 'all 0.2s',
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = `${T.text}08`;
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'transparent';
                        }}
                    >
                        <Bell size={17}/>
                        <span className="ad-glow" style={{
                            position: 'absolute', top: 7, left: 7,
                            width: 7, height: 7, borderRadius: '50%',
                            background: T.accent,
                            border: `2px solid ${T.surface}`,
                        }}/>
                    </button>

                    {/* اطلاعات کاربر مدیر */}
                    <div style={{
                        display: 'flex', alignItems: 'center', gap: 10,
                        padding: '5px 12px 5px 6px',
                        background: T.bg,
                        border: `1px solid ${T.border}`,
                        borderRadius: 12,
                    }}>
                        <div style={{
                            width: 30, height: 30, borderRadius: 8,
                            background: `linear-gradient(135deg, ${T.primary}, ${T.accent})`,
                            display: 'grid', placeItems: 'center',
                        }}>
                            <Shield size={15} color="#fff" strokeWidth={2.2}/>
                        </div>
                        <div style={{lineHeight: 1.2}}>
                            <div style={{fontSize: 12.5, fontWeight: 700}}>مدیر سیستم</div>
                            {user?.phone_number && <div dir="ltr" style={{
                                fontSize: 10,
                                color: T.textSecondary,
                                opacity: 0.8
                            }}>{user.phone_number}</div>}
                        </div>
                    </div>

                    {/* خروج */}
                    <button
                        onClick={handleLogout}
                        title="خروج از حساب"
                        style={{
                            width: 38, height: 38, borderRadius: 10,
                            background: 'transparent', border: `1px solid ${T.border}`,
                            color: T.textSecondary, cursor: 'pointer',
                            display: 'grid', placeItems: 'center',
                            transition: 'all 0.2s',
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = `${T.danger}12`;
                            e.currentTarget.style.color = T.danger;
                            e.currentTarget.style.borderColor = `${T.danger}30`;
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'transparent';
                            e.currentTarget.style.color = T.textSecondary;
                            e.currentTarget.style.borderColor = T.border;
                        }}
                    >
                        <LogOut size={16}/>
                    </button>
                </header>

                {/* ناحیه اصلی محتوا */}
                <div className="ad-scroll" style={{flex: 1, overflowY: 'auto', padding: '28px 36px'}}>
                    <div style={{maxWidth: 1440, margin: '0 auto'}}>

                        {/* عنوان و ناوبری بالای بخش */}
                        <div key={`header-${tab}`} className="ad-fade-up" style={{
                            marginBottom: 28,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            gap: 16,
                            flexWrap: 'wrap'
                        }}>
                            <div>
                                <div style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: 6,
                                    fontSize: 12,
                                    color: T.textSecondary,
                                    marginBottom: 8,
                                    fontWeight: 500
                                }}>
                                    <LayoutDashboard size={13}/>
                                    <span>پنل ادمین</span>
                                    <ChevronLeft size={12}/>
                                    <span style={{color: T.primary, fontWeight: 600}}>{currentTab?.label}</span>
                                </div>
                                <h1 style={{
                                    fontSize: 24,
                                    fontWeight: 800,
                                    margin: 0,
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: 12,
                                    letterSpacing: '-0.3px'
                                }}>
                                    {currentTab?.label}
                                    {tab === 'sos' && sosNew > 0 && (
                                        <span className="ad-badge-pop" style={{
                                            display: 'inline-flex', alignItems: 'center', gap: 5,
                                            padding: '4px 10px',
                                            background: `${T.danger}15`,
                                            color: T.danger,
                                            borderRadius: 8,
                                            fontSize: 12,
                                            fontWeight: 700,
                                            border: `1px solid ${T.danger}30`,
                                        }}>
                      <span className="ad-glow"
                            style={{width: 6, height: 6, borderRadius: '50%', background: T.danger}}/>
                                            {sosNew.toLocaleString('fa-IR')} مورد جدید
                    </span>
                                    )}
                                </h1>
                            </div>
                        </div>

                        {/* نمایش کامپوننت تب انتخاب‌شده */}
                        <div key={tab} className="ad-fade-up" style={{animationDelay: '0.04s'}}>
                            {tab === 'dashboard' && <DashboardOverview onNavigate={(targetTab) => setTab(targetTab)}/>}
                            {tab === 'sos' && <SosPanel/>}
                            {tab === 'applications' && <DriverApplicationsPanel/>}
                            {tab === 'users' && <UsersPanel/>}
                            {tab === 'trips' && <TripsPanel/>}
                            {tab === 'policy' && <PolicyPanel/>}
                        </div>

                    </div>
                </div>
            </div>
        </div>
    );
}