import {useEffect, useState} from 'react';
import {T, btn, num, toman} from '../common/ui';
import {Spinner} from '../common/Blocks';
import {CompanionLine, useJoinState} from '../common/JoinWindow';
import AuctionTimer from '../common/AuctionTimer';

const pct = (s) => {
    const n = Number(s);
    return Math.round(n <= 1 ? n * 100 : n);
};

function Tag({children, color = T.accent}) {
    return (
        <span
            style={{
                color,
                background: `${color}22`,
                border: `1px solid ${color}44`,
                borderRadius: 8,
                padding: '2px 10px',
                fontSize: 12,
                fontWeight: 700,
            }}
        >
      {children}
    </span>
    );
}

function useReverseGeocode(destination) {
    const [address, setAddress] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (!destination) return;

        const {latitude, longitude} = destination;
        const cacheKey = `${latitude.toFixed(4)},${longitude.toFixed(4)}`;

        // چک کردن cache
        const cached = sessionStorage.getItem(`geo_${cacheKey}`);
        if (cached) {
            setAddress(cached);
            return;
        }

        setLoading(true);

        // استفاده از Nominatim (OpenStreetMap)
        fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${latitude}&lon=${longitude}&accept-language=fa`)
            .then(res => res.json())
            .then(data => {
                if (data && data.display_name) {
                    // خلاصه‌سازی آدرس (فقط بخش‌های مهم)
                    const parts = data.display_name.split(',').slice(0, 3).join(',');
                    setAddress(parts);
                    sessionStorage.setItem(`geo_${cacheKey}`, parts);
                }
            })
            .catch(() => {
                // اگر خطا بود، مختصات را نمایش بده
                setAddress(`${Number(latitude).toFixed(4)}, ${Number(longitude).toFixed(4)}`);
            })
            .finally(() => setLoading(false));
    }, [destination]);

    return {address, loading};
}

export default function OfferCard({match, best, cheapest, busy, locked, onAccept, onReject}) {
    const price = toman(Math.round(Number(match.final_price)));
    const discount = Number(match.discount_percent);
    const compatibility = num(pct(match.compatibility_score));
    const join = useJoinState(match);
    const joinClosed = join.multi && !join.open;
    const disabled = locked || busy || joinClosed;

    const {address, loading} = useReverseGeocode(match.destination);

    return (
        <div
            style={{
                background: T.surface2,
                border: `1px solid ${best ? `${T.primary}99` : T.border}`,
                borderRadius: 14,
                padding: 14,
                display: 'grid',
                gap: 12,
            }}
        >
            {/* نام راننده و وضعیت همسفرها */}
            <div style={{display: 'grid', gap: 6}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 8}}>
                    <span
                        aria-hidden="true"
                        style={{
                            width: 30, height: 30, borderRadius: '50%',
                            background: 'rgba(103,232,249,.14)', color: T.accent,
                            display: 'grid', placeItems: 'center', flex: 'none',
                        }}
                    >
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
                             strokeLinecap="round" strokeLinejoin="round">
                            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                            <circle cx="12" cy="7" r="4"/>
                        </svg>
                    </span>
                    <b style={{fontSize: 14, color: T.text}}>{match.driver_name || 'راننده'}</b>
                </div>
                <CompanionLine join={join}/>
            </div>

            {/* قیمت و تخفیف */}
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <div style={{display: 'grid', gap: 2}}>
                    <span style={{fontSize: 12, color: T.textSecondary}}>قیمت پیشنهادی</span>
                    <b style={{fontSize: 22, color: T.text}}>{price}</b>
                </div>
                {discount > 0 && (
                    <b
                        style={{
                            background: T.accentSoft,
                            color: '#67E8F9',
                            borderRadius: 10,
                            padding: '4px 12px',
                            fontSize: 17,
                        }}
                    >
                        {num(discount)}٪
                    </b>
                )}
            </div>

            {(join.eligible || join.count > 0) && (
                <span style={{fontSize: 12, color: T.textSecondary, lineHeight: 1.7}}>
                    این مبلغ سهم هر مسافر است؛ هر مسافر هزینه‌ی خودش را جداگانه می‌پردازد.
                </span>
            )}

            {joinClosed && (
                <span style={{fontSize: 12, color: T.warning}}>مهلت پیوستن به این سفر تمام شد.</span>
            )}

            {/* تایمر انقضای حراج (غیر از تایمر انتظار همسفر) */}
            <AuctionTimer
                expiresAt={match.expires_at}
                serverTime={match.server_time}
                companions={join.count}
            />

            {/* مقصد راننده */}
            {match.destination && (
                <div style={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 10,
                    padding: '10px 12px',
                    background: T.surface,
                    borderRadius: 10,
                    border: `1px solid ${T.border}`,
                }}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke={T.primary} strokeWidth="2"
                         strokeLinecap="round" strokeLinejoin="round" style={{marginTop: 2, flexShrink: 0}}>
                        <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/>
                        <circle cx="12" cy="10" r="3"/>
                    </svg>
                    <div style={{display: 'grid', gap: 2, minWidth: 0}}>
                        <span style={{fontSize: 11, color: T.textMuted, fontWeight: 500}}>مقصد راننده</span>
                        <span style={{
                            fontSize: 13,
                            color: T.text,
                            fontWeight: 600,
                            lineHeight: 1.4,
                            wordBreak: 'break-word'
                        }}>
              {loading ? (
                  <span style={{display: 'inline-flex', alignItems: 'center', gap: 6}}>
                  <Spinner/>
                  در حال دریافت آدرس...
                </span>
              ) : (
                  address || `${Number(match.destination.latitude).toFixed(4)}, ${Number(match.destination.longitude).toFixed(4)}`
              )}
            </span>
                    </div>
                </div>
            )}

            {/* هم‌مسیری و تگ‌ها */}
            <div style={{display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8}}>
        <span style={{color: T.textSecondary, fontSize: 13, display: 'inline-flex', alignItems: 'center', gap: 6}}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="2"
               strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          </svg>
          هم‌مسیری {compatibility}٪
        </span>
                {best && <Tag color={T.primary}>بهترین هم‌مسیری</Tag>}
                {cheapest && <Tag color={T.success}>ارزان‌ترین</Tag>}
            </div>

            {/* دکمه‌ها */}
            <div style={{display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 10}}>
                <button onClick={onAccept} disabled={disabled} style={btn(T.primary, '#fff', disabled)}>
                    {busy ? (
                        <>
                            <Spinner/>
                            در حال بررسی...
                        </>
                    ) : (
                        'قبول می‌کنم'
                    )}
                </button>
                <button onClick={onReject} disabled={disabled} style={btn(T.surface2, T.text, disabled)}>
                    رد
                </button>
            </div>
        </div>
    );
}