import {useEffect, useMemo, useState} from 'react';
import {getMyIntent, cancelIntent} from '../../services/driver/driverApi';
import {getErrorMessage} from '../../services/api/client';
import {getRoute} from '../../services/map/geo';
import RoutePreviewMap from '../map/RoutePreviewMap';
import {T, btn, sheet, grabber, toman, num} from '../common/ui';
import {useRealtimeEvent} from '../../hooks/useRealtime';
import {formatClock, useJoinCountdown} from '../common/JoinWindow';

const WAIT_CSS = `
.hm-radar-bg{position:absolute;inset:0;
  background-color:${T.bg};
  background-image:
    linear-gradient(${T.border}55 1px, transparent 1px),
    linear-gradient(90deg, ${T.border}55 1px, transparent 1px);
  background-size:44px 44px}
.hm-radar{position:absolute;inset:0;display:grid;place-items:center;pointer-events:none}
.hm-radar i{position:absolute;width:280px;height:280px;border-radius:50%;
  border:2px solid ${T.accent};background:rgba(6,182,212,.08);opacity:0;animation:hm-ring 3s ease-out infinite}
.hm-radar i:nth-child(2){animation-delay:1s}
.hm-radar i:nth-child(3){animation-delay:2s}
.hm-radar b{position:relative;width:18px;height:18px;border-radius:50%;
  background:${T.primary};border:4px solid #fff;box-shadow:0 0 0 7px rgba(37,99,235,.28)}
@keyframes hm-ring{0%{transform:scale(.15);opacity:.75}100%{transform:scale(1);opacity:0}}

.hm-indet{position:relative;height:4px;border-radius:2px;background:${T.border};overflow:hidden}
.hm-indet::after{content:'';position:absolute;top:0;bottom:0;width:35%;border-radius:2px;
  background:${T.accent};animation:hm-slide 1.4s ease-in-out infinite}
@keyframes hm-slide{0%{inset-inline-start:-35%}100%{inset-inline-start:100%}}

.hm-live{width:10px;height:10px;border-radius:50%;background:${T.accent};position:relative;flex:none}
.hm-live::after{content:'';position:absolute;inset:0;border-radius:50%;background:${T.accent};animation:hm-live 1.6s ease-out infinite}
@keyframes hm-live{0%{transform:scale(1);opacity:.6}100%{transform:scale(2.8);opacity:0}}
`;

const hasPoint = (p) =>
    p && p.latitude != null && p.longitude != null &&
    Number.isFinite(Number(p.latitude)) && Number.isFinite(Number(p.longitude));

function statusStyle(status) {
    const v = String(status || '').toUpperCase();
    if (v === 'COMPLETED') return {bg: 'rgba(34,197,94,.14)', fg: '#4ADE80'};
    if (['CANCELLED', 'EXPIRED', 'FAILED'].includes(v)) return {bg: 'rgba(239,68,68,.14)', fg: '#FCA5A5'};
    if (v === 'PENDING') return {bg: 'rgba(245,158,11,.14)', fg: '#FCD34D'};
    return {bg: 'rgba(37,99,235,.18)', fg: '#60A5FA'};
}

function Tile({label, children}) {
    return (
        <div
            style={{
                background: T.surface2,
                border: `1px solid ${T.border}`,
                borderRadius: 12,
                padding: '10px 12px',
                display: 'grid',
                gap: 4,
                alignContent: 'start',
            }}
        >
            <span style={{fontSize: 12, color: T.textSecondary}}>{label}</span>
            {children}
        </div>
    );
}

export default function IntentWaiting({intent, onUpdate, onGone}) {
    const [busy, setBusy] = useState(false);
    const [successMsg, setSuccessMsg] = useState('');
    const [error, setError] = useState('');
    const [confirming, setConfirming] = useState(false);
    const [route, setRoute] = useState(null);

    // شنیدن رویداد انقضای مسیر از سوکت
    useRealtimeEvent('auction.expired', () => onGone('مهلت مسیر تمام شد؛ مسیر منقضی شد.'));

    // تایمر انقضای حراج: از expires_at ثبت‌شده در Backend و ساعت سرور
    // (همان منبعی که مسافر هم می‌بیند؛ با رفرش ریست نمی‌شود)
    const remainingSeconds = useJoinCountdown(
        intent?.expires_at ?? null,
        intent?.server_time ?? null,
        () => onGone('مهلت مسیر تمام شد؛ مسیر منقضی شد.')
    ) ?? 0;

    const capacity = Number(intent?.passenger_capacity ?? 1);
    const joined = Number(intent?.passenger_count ?? 0);

    // اگر بک مختصات مبدأ/مقصد را در intent برگرداند، مسیر روی نقشه نشان داده می‌شود
    const o = intent?.origin;
    const d = intent?.destination;
    const hasMap = hasPoint(o) && hasPoint(d);
    const oLat = hasMap ? Number(o.latitude) : null;
    const oLng = hasMap ? Number(o.longitude) : null;
    const dLat = hasMap ? Number(d.latitude) : null;
    const dLng = hasMap ? Number(d.longitude) : null;

    const originPt = useMemo(
        () => (hasMap ? {latitude: oLat, longitude: oLng} : null),
        [hasMap, oLat, oLng]
    );
    const destPt = useMemo(
        () => (hasMap ? {latitude: dLat, longitude: dLng} : null),
        [hasMap, dLat, dLng]
    );

    useEffect(() => {
        if (!hasMap) return;
        const ctrl = new AbortController();
        getRoute(originPt, destPt, ctrl.signal).then(setRoute).catch(() => {
        });
        return () => ctrl.abort();
    }, [hasMap, originPt, destPt]);

    async function refresh() {
        setBusy(true);
        setError('');
        try {
            onUpdate(await getMyIntent());
        } catch (e) {
            if (e.response?.status === 404) {
                onGone('این مسیر دیگر فعال نیست (منقضی، قبول‌شده یا لغو شده).');
            } else {
                setError(getErrorMessage(e));
            }
        } finally {
            setBusy(false);
        }
    }

    async function cancel() {
        setBusy(true);
        setError('');
        setSuccessMsg('');
        try {
            await cancelIntent();
            setSuccessMsg('مسیر با موفقیت لغو شد.');
            setTimeout(() => onGone('مسیر لغو شد.'), 2000); // بعد از ۲ ثانیه صفحه رو عوض می‌کنه
        } catch (e) {
            setError(getErrorMessage(e));
            setBusy(false);
        }
    }

    const st = statusStyle(intent.status);

    return (
        <div className="hm-flow">
            <style>{WAIT_CSS}</style>

            {/* نقشه / رادار */}
            <div className="hm-map">
                {hasMap ? (
                    <div className="hm-map-fill">
                        <RoutePreviewMap
                            origin={originPt}
                            destination={destPt}
                            positions={route?.positions}
                            height="100%"
                        />
                    </div>
                ) : (
                    <>
                        <div className="hm-radar-bg"/>
                        <div className="hm-radar">
                            <i/><i/><i/>
                            <b/>
                        </div>
                    </>
                )}
            </div>

            {/* Sheet */}
            <div className="hm-sheet" style={sheet}>
                <div className="hm-grabber" style={grabber}/>

                <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
                    <span className="hm-live"/>
                    <div style={{display: 'grid', gap: 2, flex: 1}}>
                        <b style={{fontSize: 17, color: T.text}}>در انتظار مسافر...</b>
                        <span style={{fontSize: 13, color: T.textSecondary, lineHeight: 1.7}}>
              مسیر شما فعال است و برای مسافران هم‌مسیر نمایش داده می‌شود.
            </span>
                    </div>
                </div>

                <div className="hm-indet" role="progressbar" aria-label="در حال جستجوی مسافر"/>

                <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10}}>
                    {intent.discount_percent != null && (
                        <Tile label="تخفیف">
                            <b
                                style={{
                                    justifySelf: 'start',
                                    background: T.accentSoft,
                                    color: '#67E8F9',
                                    borderRadius: 8,
                                    padding: '2px 10px',
                                    fontSize: 16,
                                }}
                            >
                                {num(Number(intent.discount_percent))}٪
                            </b>
                        </Tile>
                    )}

                    <Tile label="وضعیت">
            <span
                dir="ltr"
                style={{
                    justifySelf: 'start',
                    background: st.bg,
                    color: st.fg,
                    borderRadius: 8,
                    padding: '3px 10px',
                    fontSize: 13,
                    fontWeight: 700,
                    letterSpacing: 0.3,
                }}
            >
              {intent.status}
            </span>
                    </Tile>

                    <Tile label="مسافران">
                        <b style={{fontSize: 18, color: T.text}} aria-live="polite">
                            {num(joined)} از {num(capacity)} مسافر
                        </b>
                        {intent?.multi_eligible && joined === 0 && (
                            <span style={{fontSize: 11.5, color: T.textMuted, lineHeight: 1.6}}>
                                امکان پذیرش همسفر فعال است
                            </span>
                        )}
                    </Tile>

                    <Tile label="زمان باقی‌مانده تا پایان حراج">
                        <b dir="ltr" style={{
                            fontSize: 20,
                            justifySelf: 'start',
                            color: remainingSeconds <= 60 ? '#FCA5A5' : T.text,
                            fontVariantNumeric: 'tabular-nums'
                        }}>
                            {formatClock(remainingSeconds)}
                        </b>
                    </Tile>

                    {intent.final_price != null && (
                        <div style={{gridColumn: '1 / -1'}}>
                            <Tile label="قیمت نهایی برای مسافر">
                                <b style={{fontSize: 22, color: T.text}}>{toman(intent.final_price)}</b>
                            </Tile>
                        </div>
                    )}
                </div>

                {error && (
                    <div
                        role="alert"
                        style={{
                            background: 'rgba(220, 38, 38, 0.25)', // پس‌زمینه قرمز تیره‌تر و مشخص‌تر
                            border: '1px solid rgba(248, 113, 113, 0.7)', // حاشیه قرمز روشن و واضح
                            color: '#FEE2E2', // رنگ متن بسیار روشن برای کنتراست عالی در پس‌زمینه تیره
                            borderRadius: 12,
                            padding: '12px 14px', // فضای داخلی کمی بیشتر
                            fontSize: 14, // فونت کمی درشت‌تر
                            fontWeight: 600, // ضخامت بیشتر برای جلب توجه
                            lineHeight: 1.6,
                            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.3)', // سایه ملایم برای جدا شدن کامل از پس‌زمینه
                        }}
                    >
                        {error}
                    </div>
                )}

                {successMsg && (
                    <div
                        role="status"
                        style={{
                            background: 'rgba(16, 185, 129, 0.25)',
                            border: '1px solid rgba(52, 211, 153, 0.7)',
                            color: '#D1FAE5',
                            borderRadius: 12,
                            padding: '12px 14px',
                            fontSize: 14,
                            fontWeight: 600,
                            lineHeight: 1.6,
                            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.3)',
                        }}
                    >
                        ✓ {successMsg}
                    </div>
                )}

                {!confirming ? (
                    <div style={{display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 10}}>
                        <button onClick={refresh} disabled={busy} style={btn(T.primary, '#fff', busy)}>
                            {busy ? 'در حال بروزرسانی...' : 'بروزرسانی وضعیت'}
                        </button>
                        <button
                            onClick={() => setConfirming(true)}
                            disabled={busy}
                            style={{
                                ...btn(T.surface2, '#FCA5A5', busy),
                                background: 'rgba(239,68,68,.1)',
                                border: `1px solid ${T.danger}55`,
                            }}
                        >
                            لغو مسیر
                        </button>
                    </div>
                ) : (
                    <div style={{display: 'grid', gap: 10}}>
            <span style={{fontSize: 14, color: T.text, textAlign: 'center'}}>
              مطمئنی می‌خوای این مسیر لغو بشه؟
            </span>
                        <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10}}>
                            <button onClick={cancel} disabled={busy} style={btn(T.danger, '#fff', busy)}>
                                {busy ? '...' : 'بله، لغو شود'}
                            </button>
                            <button
                                onClick={() => setConfirming(false)}
                                disabled={busy}
                                style={btn(T.surface2, T.text, busy)}
                            >
                                انصراف
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}