import {useEffect, useMemo, useState} from 'react';
import MapShell from '../common/MapShell';
import RoutePreviewMap from '../map/RoutePreviewMap';
import OfferCard from './OfferCard';
import {Progress, Alert, Spinner, CancelConfirm, dangerSoft} from '../common/Blocks';
import {getRoute} from '../../services/map/geo';
import {acceptOffer, rejectOffer, cancelRequest, requestRide} from '../../services/passenger/passengerApi';
import {getErrorMessage} from '../../services/api/client';
import {usePassengerStore} from '../../services/passenger/passengerStore';
import {T, btn, num} from '../common/ui';
import {useRealtimeEvent, useRealtimeStatus} from '../../hooks/useRealtime';
import {getActiveAuctionStates} from '../../services/passenger/joiningApi';


const JOIN_KEYS = ['passenger_count', 'passenger_capacity', 'joining_until', 'server_time', 'expires_at', 'multi_eligible'];
const pickJoining = (src) =>
    Object.fromEntries(JOIN_KEYS.filter((k) => src?.[k] !== undefined).map((k) => [k, src[k]]));

export default function OffersStep({menu}) {
    const {
        origin,
        destination,
        request,
        setRequest,
        removeMatchByAuction,
        setAccepted,
        reset,
        addMatch,
        removeMatch
    } = usePassengerStore();

    const [route, setRoute] = useState(null);
    const [busyId, setBusyId] = useState(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [cancelFailed, setCancelFailed] = useState(false);
    const [confirming, setConfirming] = useState(false);

    const wsStatus = useRealtimeStatus();
    // آخرین وضعیت پیوستن هر Auction (از رویداد زنده یا API)؛ تازه‌تر بر اساس server_time برنده است
    const [joining, setJoining] = useState({});

    function mergeJoining(auctionId, src) {
        const patch = pickJoining(src);
        if (!auctionId || !Object.keys(patch).length) return;

        setJoining((prev) => {
            const old = prev[auctionId];
            if (old?.server_time && patch.server_time &&
                Date.parse(patch.server_time) < Date.parse(old.server_time)) {
                return prev;
            }
            return {...prev, [auctionId]: {...old, ...patch}};
        });
    }

    useRealtimeEvent('auction.joining_updated', (p) => mergeJoining(p.auction_id, p));

    // پشتیبان بعد از قطع اتصال: با هر اتصال دوباره یک‌بار، و تا وقتی سوکت قطع است هر ۵ ثانیه
    useEffect(() => {
        let stop = false;

        const load = async () => {
            try {
                const list = await getActiveAuctionStates();
                if (!stop) list.forEach((a) => mergeJoining(a.id, a));
            } catch {
                // رویدادهای زنده کافی است
            }
        };

        load();

        if (wsStatus === 'open') return () => {
            stop = true;
        };

        const id = setInterval(load, 5000);
        return () => {
            stop = true;
            clearInterval(id);
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [wsStatus]);

    // اتصال به سوکت برای دریافت آپدیت‌های زنده پیشنهادها
    useRealtimeEvent('offer.new', (p) => {
        console.log('🔥 offer.new PAYLOAD:', p);
        addMatch(p);
    });// payload همان شکل match است
    useRealtimeEvent('offer.gone', (p) => {
        removeMatch(p.id);
        removeMatchByAuction(p.auction_id);
    });

    useEffect(() => {
        const ctrl = new AbortController();
        getRoute(origin, destination, ctrl.signal).then(setRoute).catch(() => {
        });
        return () => ctrl.abort();
    }, [origin, destination]);

    const matches = useMemo(() => [...(request?.matches ?? [])].sort((a, b) => Number(b.compatibility_score) - Number(a.compatibility_score)), [request]);
    const allDriverDestinations = useMemo(
        () => matches
            .filter((m) => m?.destination?.latitude != null && m?.destination?.longitude != null)
            .map((m) => ({
                id: m.id,
                latitude: m.destination.latitude,
                longitude: m.destination.longitude,
                price: m.final_price,
                discount: m.discount_percent,
            })),
        [matches]
    );
    const cheapestId = useMemo(() => matches.length > 1 ? matches.reduce((m, x) => (Number(x.final_price) < Number(m.final_price) ? x : m)).id : null, [matches]);
    const locked = busy || busyId !== null;

    async function accept(m) {
        setBusyId(m.auction_id);
        setError('');
        try {
            await acceptOffer(m.auction_id);
            window.dispatchEvent(new Event('hamsuo:refresh-trip'));
            setAccepted(m);
        } catch (e) {
            setError(getErrorMessage(e));
            setBusyId(null);
        }
    }

    async function reject(m) {
        setBusyId(m.auction_id);
        setError('');
        try {
            await rejectOffer(m.auction_id);
            removeMatchByAuction(m.auction_id);
        } catch (e) {
            setError(getErrorMessage(e));
        } finally {
            setBusyId(null);
        }
    }

    async function closeRequestQuietly() {
        try {
            await cancelRequest(request.id);
        } catch (e) {
            if (!e.response) throw e;
        }
    }

    async function retry() {
        setBusy(true);
        setError('');
        try {
            await closeRequestQuietly();
            setRequest(await requestRide(origin, destination));
        } catch (e) {
            setError(getErrorMessage(e));
        } finally {
            setBusy(false);
        }
    }

    async function editRoute() {
        setBusy(true);
        setError('');
        try {
            await closeRequestQuietly();
            reset();
        } catch (e) {
            setError(getErrorMessage(e));
            setBusy(false);
        }
    }

    async function cancel() {
        setBusy(true);
        setError('');
        setCancelFailed(false);
        try {
            await cancelRequest(request.id);
            reset();
        } catch (e) {
            setError(getErrorMessage(e));
            setCancelFailed(true);
            setBusy(false);
        }
    }

    return (
        <MapShell
            menu={menu}
            map={
                <RoutePreviewMap
                    origin={origin}
                    destination={destination}
                    driverDestinations={allDriverDestinations}
                    positions={route?.positions}
                    height="100%"
                />
            }
        >
            <Progress step={3}/>

            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10}}>
                <div style={{display: 'grid', gap: 2}}>
                    <b style={{fontSize: 17, color: T.text}}>
                        {matches.length ? 'پیشنهادهای حراج مسیر' : 'راننده‌ی هم‌مسیر پیدا نشد'}
                    </b>
                    {matches.length > 0 && (
                        <span style={{fontSize: 13, color: T.textSecondary}}>پیشنهاد مناسب خودت را انتخاب کن</span>
                    )}
                </div>
                {matches.length > 0 && (
                    <b
                        style={{
                            background: T.accentSoft,
                            color: '#67E8F9',
                            borderRadius: 10,
                            padding: '4px 12px',
                            fontSize: 15,
                            whiteSpace: 'nowrap',
                        }}
                    >
                        {num(matches.length)} پیشنهاد
                    </b>
                )}
            </div>

            {!matches.length && (
                <div
                    style={{
                        textAlign: 'center',
                        padding: '20px 16px',
                        background: T.surface2,
                        borderRadius: 14,
                        border: `1px dashed ${T.border}`,
                        display: 'grid',
                        justifyItems: 'center',
                        gap: 8,
                    }}
                >
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke={T.textMuted} strokeWidth="1.5"
                         strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="11" cy="11" r="8"/>
                        <line x1="21" y1="21" x2="16.65" y2="16.65"/>
                    </svg>
                    <span style={{color: T.textSecondary, fontSize: 13, lineHeight: 1.8}}>
            فعلاً راننده‌ای با مسیر نزدیک به تو فعال نیست.
            <br/>
            می‌توانی دوباره جستجو کنی یا مسیر را عوض کنی.
          </span>
                </div>
            )}

            {error && <Alert>{error}</Alert>}

            {matches.length > 0 && (
                <div style={{display: 'grid', gap: 10}}>
                    {matches.map((m, i) => (
                        <OfferCard
                            key={m.id}
                            match={joining[m.auction_id] ? {...m, ...joining[m.auction_id]} : m}
                            best={matches.length > 1 && i === 0}
                            cheapest={m.id === cheapestId}
                            busy={busyId === m.auction_id}
                            locked={locked}
                            onAccept={() => accept(m)}
                            onReject={() => reject(m)}
                        />
                    ))}
                </div>
            )}

            {!confirming ? (
                <div style={{display: 'grid', gap: 10}}>
                    <button
                        onClick={retry}
                        disabled={locked}
                        style={btn(matches.length ? T.surface2 : T.primary, matches.length ? T.text : '#fff', locked)}
                    >
                        {busy ? (
                            <>
                                <Spinner/>
                                در حال جستجو...
                            </>
                        ) : (
                            'جستجوی دوباره'
                        )}
                    </button>

                    <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10}}>
                        <button onClick={editRoute} disabled={locked} style={btn(T.surface2, T.text, locked)}>
                            تغییر مسیر
                        </button>
                        <button onClick={() => setConfirming(true)} disabled={locked} style={dangerSoft(locked)}>
                            لغو درخواست
                        </button>
                    </div>

                    {cancelFailed && (
                        <button onClick={reset} style={{
                            ...btn(T.surface2, T.textSecondary),
                            border: `1px dashed ${T.border}`,
                            fontSize: 13
                        }}>
                            پاک‌کردن این درخواست از روی این دستگاه
                        </button>
                    )}
                </div>
            ) : (
                <CancelConfirm
                    question="مطمئنی می‌خوای درخواست لغو بشه؟"
                    busy={locked}
                    onYes={() => {
                        setConfirming(false);
                        cancel();
                    }}
                    onNo={() => setConfirming(false)}
                />
            )}
        </MapShell>
    );
}