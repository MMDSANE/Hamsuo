import {useEffect, useMemo, useState} from 'react';
import {useNavigate, useSearchParams} from 'react-router-dom';
import {useAuthStore} from '../../services/auth/authStore';
import {homePath} from '../../utils/roles';
import {T, FONT, btn, toman} from '../../components/common/ui';
// ایمپورت کامپوننت PayButton (مسیر را بر اساس ساختار پوشه‌های خود در صورت نیاز اصلاح کنید)
import PayButton from '../../components/trip/PayButton';

const CSS = `
@keyframes pr-pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes pr-ring{0%{transform:scale(1);opacity:.5}100%{transform:scale(1.9);opacity:0}}
@keyframes pr-fade{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes pr-draw{from{stroke-dashoffset:40}to{stroke-dashoffset:0}}
.pr-badge{animation:pr-pop .5s cubic-bezier(.34,1.56,.64,1) both}
.pr-ring{position:absolute;inset:0;border-radius:50%;animation:pr-ring 1.8s ease-out infinite}
.pr-ring.r2{animation-delay:.9s}
.pr-draw{stroke-dasharray:40;animation:pr-draw .5s ease .35s both}
.pr-rise{animation:pr-fade .45s ease both}
.pr-d1{animation-delay:.15s}.pr-d2{animation-delay:.25s}.pr-d3{animation-delay:.35s}
.pr-root button:not(:disabled):active{transform:scale(.98)}
@media (prefers-reduced-motion:reduce){.pr-badge,.pr-ring,.pr-rise,.pr-draw{animation:none}}
`;

function Row({label, children}) {
    return (
        <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, minHeight: 28}}>
            <span style={{color: T.textSecondary, fontSize: 13}}>{label}</span>
            {children}
        </div>
    );
}

export default function PaymentResultPage() {
    const [q] = useSearchParams();
    const navigate = useNavigate();
    const role = useAuthStore((s) => s.role);
    const [copied, setCopied] = useState(false);

    const ok = q.get('status') === 'success';
    const message = q.get('message') || (ok ? 'پرداخت با موفقیت انجام شد.' : 'پرداخت ناموفق بود.');
    const refId = q.get('ref_id');
    const amountRaw = q.get('amount');
    const tripId =
        q.get('trip_id') ||
        (() => {
            try {
                return sessionStorage.getItem('hamsuo:payTrip');
            } catch {
                return null;
            }
        })();

    // بعد از پرداخت موفق، شناسه‌ی سفر ذخیره‌شده دیگر لازم نیست
    useEffect(() => {
        if (!ok) return;
        try {
            sessionStorage.removeItem('hamsuo:payTrip');
        } catch { /* ignore */
        }
    }, [ok]);


    const amount = amountRaw && Number.isFinite(Number(amountRaw)) ? Number(amountRaw) : null;
    const tone = ok ? T.success : T.danger;
    const toneText = ok ? '#4ADE80' : '#FCA5A5';

    const when = useMemo(() => {
        try {
            return new Date().toLocaleString('fa-IR', {dateStyle: 'medium', timeStyle: 'short'});
        } catch {
            return '';
        }
    }, []);

    async function copyRef() {
        try {
            await navigator.clipboard.writeText(refId);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
        } catch {
            /* کلیپ‌بورد در دسترس نیست */
        }
    }

    const notch = (side) => ({
        position: 'absolute',
        top: -10,
        [side]: -10,
        width: 20,
        height: 20,
        borderRadius: '50%',
        background: T.bg,
        border: `1px solid ${T.border}`,
    });

    return (
        <div
            dir="rtl"
            className="pr-root"
            style={{
                minHeight: '100vh',
                display: 'grid',
                placeItems: 'center',
                padding: 16,
                boxSizing: 'border-box',
                background: `radial-gradient(520px circle at 50% 0%, ${tone}1F, transparent 70%), ${T.bg}`,
                color: T.text,
                fontFamily: FONT,
            }}
        >
            <style>{CSS}</style>

            <div style={{
                width: '100%',
                maxWidth: 420,
                display: 'grid',
                gap: 20,
                justifyItems: 'center',
                textAlign: 'center'
            }}>
                {/* برند */}
                <div
                    style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 8,
                        height: 36,
                        padding: '0 14px',
                        borderRadius: 12,
                        background: 'rgba(21,27,35,.92)',
                        border: `1px solid ${T.border}`,
                        fontSize: 13,
                        fontWeight: 700,
                    }}
                >
                    <span style={{width: 8, height: 8, borderRadius: '50%', background: T.accent}}/>
                    همسو
                </div>

                {/* نشان وضعیت */}
                <div style={{position: 'relative', width: 92, height: 92}}>
                    <span className="pr-ring" style={{background: `${tone}33`}}/>
                    <span className="pr-ring r2" style={{background: `${tone}22`}}/>
                    <div
                        className="pr-badge"
                        style={{
                            position: 'relative',
                            width: 92,
                            height: 92,
                            borderRadius: '50%',
                            background: `${tone}22`,
                            border: `2px solid ${tone}`,
                            color: tone,
                            display: 'grid',
                            placeItems: 'center',
                        }}
                    >
                        {ok ? (
                            <svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                 strokeWidth="2.5"
                                 strokeLinecap="round" strokeLinejoin="round">
                                <polyline className="pr-draw" points="20 6 9 17 4 12"/>
                            </svg>
                        ) : (
                            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                 strokeWidth="2.5"
                                 strokeLinecap="round" strokeLinejoin="round">
                                <line x1="18" y1="6" x2="6" y2="18"/>
                                <line x1="6" y1="6" x2="18" y2="18"/>
                            </svg>
                        )}
                    </div>
                </div>

                <div className="pr-rise pr-d1" style={{display: 'grid', gap: 6}}>
                    <b style={{fontSize: 24}}>{ok ? 'پرداخت موفق' : 'پرداخت ناموفق'}</b>
                    <span style={{fontSize: 14, color: T.textSecondary, lineHeight: 1.8}}>{message}</span>
                </div>

                {/* رسید */}
                <div
                    className="pr-rise pr-d2"
                    style={{
                        width: '100%',
                        boxSizing: 'border-box',
                        position: 'relative',
                        overflow: 'hidden',
                        background: T.surface,
                        border: `1px solid ${T.border}`,
                        borderRadius: 18,
                        textAlign: 'right',
                    }}
                >
                    {amount != null && (
                        <>
                            <div style={{padding: '18px 20px 16px', display: 'grid', gap: 4}}>
                                <span style={{color: T.textSecondary, fontSize: 13}}>مبلغ پرداختی</span>
                                <span style={{fontSize: 28, fontWeight: 800}}>{toman(Math.round(amount))}</span>
                            </div>
                            <div style={{position: 'relative', borderTop: `2px dashed ${T.border}`}}>
                                <span style={notch('left')}/>
                                <span style={notch('right')}/>
                            </div>
                        </>
                    )}

                    <div style={{padding: '14px 20px 16px', display: 'grid', gap: 10}}>
                        <Row label="وضعیت">
              <span
                  style={{
                      background: `${tone}22`,
                      color: toneText,
                      border: `1px solid ${tone}55`,
                      borderRadius: 8,
                      padding: '2px 12px',
                      fontSize: 13,
                      fontWeight: 700,
                  }}
              >
                {ok ? 'موفق' : 'ناموفق'}
              </span>
                        </Row>

                        {when && (
                            <Row label="تاریخ و ساعت">
                                <b style={{fontSize: 13}}>{when}</b>
                            </Row>
                        )}

                        {ok && refId && (
                            <Row label="کد پیگیری">
                <span style={{display: 'inline-flex', alignItems: 'center', gap: 8}}>
                  <span dir="ltr" style={{fontSize: 16, fontWeight: 800, letterSpacing: 0.5}}>{refId}</span>
                  <button
                      onClick={copyRef}
                      aria-label="کپی کد پیگیری"
                      style={{
                          background: copied ? 'rgba(34,197,94,.14)' : 'rgba(6,182,212,.1)',
                          border: `1px solid ${copied ? `${T.success}55` : `${T.accent}44`}`,
                          color: copied ? '#4ADE80' : T.accent,
                          borderRadius: 8,
                          padding: '4px 10px',
                          fontSize: 12,
                          fontFamily: FONT,
                          cursor: 'pointer',
                          transition: 'all .2s',
                      }}
                  >
                    {copied ? 'کپی شد ✓' : 'کپی'}
                  </button>
                </span>
                            </Row>
                        )}
                    </div>
                </div>

                {!ok && (
                    <div
                        className="pr-rise pr-d3"
                        style={{
                            width: '100%',
                            boxSizing: 'border-box',
                            display: 'flex',
                            alignItems: 'flex-start',
                            gap: 12,
                            background: 'rgba(6,182,212,.08)',
                            border: `1px solid ${T.accent}44`,
                            borderRadius: 14,
                            padding: '12px 14px',
                            color: T.textSecondary,
                            fontSize: 13,
                            lineHeight: 1.8,
                            textAlign: 'right',
                        }}
                    >
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="2"
                             strokeLinecap="round" strokeLinejoin="round" style={{flex: 'none', marginTop: 3}}>
                            <circle cx="12" cy="12" r="10"/>
                            <line x1="12" y1="16" x2="12" y2="12"/>
                            <line x1="12" y1="8" x2="12.01" y2="8"/>
                        </svg>
                        اگر مبلغی از حسابت کسر شده، معمولاً تا ۷۲ ساعت به حسابت برمی‌گردد.
                    </div>
                )}

                {/* دکمه‌ها */}
                <div className="pr-rise pr-d3" style={{width: '100%', display: 'grid', gap: 10}}>
                    {!ok && tripId && <PayButton tripId={tripId} label="تلاش مجدد برای پرداخت"/>}

                    <button
                        onClick={() => navigate(homePath(role) || '/', {replace: true})}
                        style={{
                            width: '100%',
                            background: ok ? T.primary : 'transparent',
                            color: ok ? '#fff' : T.textSecondary,
                            border: ok ? 'none' : `1px solid ${T.border}`,
                            borderRadius: 12,
                            padding: '10px 16px',
                            fontSize: 14,
                            fontWeight: 600,
                            cursor: 'pointer',
                            fontFamily: FONT,
                            transition: 'all .2s',
                        }}
                        onMouseEnter={(e) => {
                            if (!ok) e.currentTarget.style.background = T.surface || 'rgba(255,255,255,0.05)';
                        }}
                        onMouseLeave={(e) => {
                            if (!ok) e.currentTarget.style.background = 'transparent';
                        }}
                    >
                        {ok ? 'بازگشت به صفحه‌ی اصلی' : 'انصراف و بازگشت به خانه'}
                    </button>
                </div>

            </div>
        </div>
    );
}