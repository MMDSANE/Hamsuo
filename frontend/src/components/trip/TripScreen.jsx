import {useEffect, useState} from 'react';
import MapShell from '../common/MapShell';
import TripMap from './TripMap';
import {getRoute, reverseGeocode} from '../../services/map/geo';
import {
    startTrip,
    completeTrip,
    cancelTrip,
    getNavigationUrl,
    tripErrorText
} from '../../services/trip/tripApi';
import {useAuthStore} from '../../services/auth/authStore';
import {parsePoint} from '../../utils/geo';
import {isDriverRole} from '../../utils/roles';
import {T, btn, card, num, toman} from '../common/ui';
import {Alert, Spinner, CancelConfirm, dangerSoft} from '../common/Blocks';

const STATUS_LABEL = {
    pending: 'در انتظار شروع',
    ongoing: 'در حال انجام'
};

const addressCache = new Map();

const openNavigation = async (provider, destination) => {
    if (!destination) return;

    // پنجره را قبل از درخواست API باز می‌کنیم
    // تا Popup Blocker مرورگر آن را مسدود نکند.
    const navigationWindow = window.open(
        '',
        '_blank'
    );

    try {
        const data = await getNavigationUrl(
            provider,
            destination
        );

        if (navigationWindow) {
            navigationWindow.location.href = data.url;
        } else {
            window.open(
                data.url,
                '_blank',
                'noopener,noreferrer'
            );
        }
    } catch (e) {
        if (navigationWindow) {
            navigationWindow.close();
        }

        console.error(e);
    }
};

async function lookup(point, signal) {
    if (!point) return '';

    const key = `${point.latitude.toFixed(5)},${point.longitude.toFixed(5)}`;

    if (addressCache.has(key)) {
        return addressCache.get(key);
    }

    const label = await reverseGeocode(
        point,
        signal
    );

    addressCache.set(key, label);

    return label;
}

const shortAddress = (s) =>
    s
        ? s
            .split(/[,،]\s*/)
            .slice(0, 3)
            .join('، ')
        : '';

const safe = (v) => {
    try {
        return v ? parsePoint(v) : null;
    } catch {
        return null;
    }
};

const firstPoint = (...vals) => {
    for (const v of vals) {
        const p = safe(v);

        if (p) {
            return p;
        }
    }

    return null;
};

const pickupOf = (p) =>
    firstPoint(
        p?.pickup_point,
        p?.pickup,
        p?.origin,
        p?.passenger_request?.origin,
        p?.request?.origin
    );

const dropoffOf = (p) =>
    firstPoint(
        p?.dropoff_point,
        p?.dropoff,
        p?.destination,
        p?.passenger_request?.destination,
        p?.request?.destination
    );

const passengerPhone = (p) =>
    p?.phone_number ||
    p?.passenger_phone ||
    p?.passenger_phone_number ||
    p?.phone ||
    p?.passenger?.phone_number ||
    p?.user?.phone_number ||
    '';

function useElapsed(startedAt) {
    const [now, setNow] = useState(Date.now());

    useEffect(() => {
        if (!startedAt) return;

        const id = setInterval(
            () => setNow(Date.now()),
            1000
        );

        return () => clearInterval(id);
    }, [startedAt]);

    if (!startedAt) return null;

    const s = Math.max(
        0,
        Math.floor(
            (now - new Date(startedAt).getTime()) / 1000
        )
    );

    const two = {
        minimumIntegerDigits: 2
    };

    return `${num(Math.floor(s / 60), two)}:${num(
        s % 60,
        two
    )}`;
}

function Legend({markers}) {
    const uniqueLabels = [];
    const seen = new Set();

    for (const m of markers) {
        if (!seen.has(m.label)) {
            seen.add(m.label);

            uniqueLabels.push({
                c: m.color,
                t: m.label
            });
        }
    }

    return (
        <div
            style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: 14,
                alignItems: 'center'
            }}
        >
            {uniqueLabels.map((i) => (
                <span
                    key={i.t}
                    style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 6,
                        fontSize: 12,
                        color: T.textSecondary
                    }}
                >
                    <span
                        style={{
                            width: 10,
                            height: 10,
                            borderRadius: '50%',
                            background: i.c
                        }}
                    />

                    {i.t}
                </span>
            ))}
        </div>
    );
}

function DriverCall({phone}) {
    const tel = String(phone).replace(
        /[^\d+]/g,
        ''
    );

    return (
        <div
            style={{
                background: T.surface2,
                border: `1px solid ${T.border}`,
                borderRadius: 14,
                padding: 12,
                display: 'flex',
                alignItems: 'center',
                gap: 12
            }}
        >
            <div
                style={{
                    width: 44,
                    height: 44,
                    borderRadius: '50%',
                    background: 'rgba(103,232,249,.14)',
                    color: T.accent,
                    display: 'grid',
                    placeItems: 'center',
                    flex: 'none'
                }}
            >
                <svg
                    width="22"
                    height="22"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                >
                    <path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.1.9l.4 1.7c.1.5.5.9 1 .9h.5c.6 0 1 .4 1 1v5c0 .6.4 1 1 1h1c.6 0 1-1 1-1v-1h8v1c0 .6.4 1 1 1z" />
                    <circle cx="7" cy="17" r="2" />
                    <circle cx="17" cy="17" r="2" />
                </svg>
            </div>

            <div
                style={{
                    display: 'grid',
                    gap: 2,
                    flex: 1,
                    minWidth: 0
                }}
            >
                <span
                    style={{
                        fontSize: 12,
                        color: T.textSecondary
                    }}
                >
                    راننده
                </span>

                <b
                    dir="ltr"
                    style={{
                        fontSize: 16,
                        color: T.text,
                        textAlign: 'right'
                    }}
                >
                    {phone}
                </b>
            </div>

            <a
                href={`tel:${tel}`}
                style={{
                    ...btn(T.primary, '#fff'),
                    minHeight: 44,
                    textDecoration: 'none',
                    flex: 'none'
                }}
            >
                <svg
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                >
                    <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z" />
                </svg>

                تماس
            </a>
        </div>
    );
}

function PassengerCall({p, index, total}) {
    const phone = passengerPhone(p);

    const tel = String(phone).replace(
        /[^\d+]/g,
        ''
    );

    return (
        <div
            style={{
                background: T.surface2,
                border: `1px solid ${T.border}`,
                borderRadius: 14,
                padding: 12,
                display: 'flex',
                alignItems: 'center',
                gap: 12
            }}
        >
            <div
                style={{
                    width: 44,
                    height: 44,
                    borderRadius: '50%',
                    background: 'rgba(245,158,11,.14)',
                    color: T.warning,
                    display: 'grid',
                    placeItems: 'center',
                    flex: 'none'
                }}
            >
                <svg
                    width="22"
                    height="22"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                >
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                    <circle cx="12" cy="7" r="4" />
                </svg>
            </div>

            <div
                style={{
                    display: 'grid',
                    gap: 2,
                    flex: 1,
                    minWidth: 0
                }}
            >
                <span
                    style={{
                        fontSize: 12,
                        color: T.textSecondary
                    }}
                >
                    {total > 1
                        ? `مسافر ${num(index + 1)}`
                        : 'مسافر'}
                </span>

                {phone ? (
                    <b
                        dir="ltr"
                        style={{
                            fontSize: 16,
                            color: T.text,
                            textAlign: 'right'
                        }}
                    >
                        {phone}
                    </b>
                ) : (
                    <span
                        style={{
                            fontSize: 13,
                            color: T.textMuted
                        }}
                    >
                        شماره‌ی مسافر در دسترس نیست
                    </span>
                )}
            </div>

            {phone && (
                <a
                    href={`tel:${tel}`}
                    style={{
                        ...btn(T.primary, '#fff'),
                        minHeight: 44,
                        textDecoration: 'none',
                        flex: 'none'
                    }}
                >
                    <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                    >
                        <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z" />
                    </svg>

                    تماس
                </a>
            )}
        </div>
    );
}

function Stop({color, title, address}) {
    return (
        <div
            style={{
                display: 'flex',
                gap: 10,
                alignItems: 'flex-start'
            }}
        >
            <span
                style={{
                    width: 12,
                    height: 12,
                    borderRadius: '50%',
                    background: color,
                    marginTop: 5,
                    flexShrink: 0
                }}
            />

            <div
                style={{
                    display: 'grid',
                    gap: 2
                }}
            >
                <span
                    style={{
                        color: T.textSecondary,
                        fontSize: 12
                    }}
                >
                    {title}
                </span>

                <span
                    style={{
                        fontSize: 14,
                        lineHeight: 1.6,
                        color: T.text
                    }}
                >
                    {address || '...'}
                </span>
            </div>
        </div>
    );
}

function Row({label, children}) {
    return (
        <div
            style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: 12
            }}
        >
            <span
                style={{
                    color: T.textSecondary,
                    fontSize: 13
                }}
            >
                {label}
            </span>

            <span
                style={{
                    fontSize: 14,
                    color: T.text
                }}
            >
                {children}
            </span>
        </div>
    );
}

const divider = (
    <div
        style={{
            height: 1,
            background: T.border,
            margin: '8px 0'
        }}
    />
);

export default function TripScreen({
    trip,
    onChange,
    onFinish
}) {
    const role = useAuthStore((s) => s.role);

    const isDriver = isDriverRole(role);

    const pending = trip.status === 'pending';
    const ongoing = trip.status === 'ongoing';

    const passengers = trip.passengers ?? [];
    const firstPassenger = passengers[0];

    const tripOriginPoint = safe(trip.origin);
    const tripDestPoint = safe(trip.destination);

    const passengerPickup = firstPassenger
        ? pickupOf(firstPassenger)
        : null;

    const passengerDropoff = firstPassenger
        ? dropoffOf(firstPassenger)
        : null;

    const [navigationOpen, setNavigationOpen] =
        useState(null);

    const chooseNavigation = (destination) => {
        if (!destination) return;

        setNavigationOpen({
            destination
        });
    };

    let routeFrom;
    let routeTo;

    let mapMarkers = [];

    let cardOriginPoint;
    let cardDestPoint;

    let cardOriginTitle;
    let cardDestTitle;

    if (isDriver) {
        const myStart =
            tripOriginPoint || passengerPickup;

        const finalDest = tripDestPoint;

        if (pending) {
            routeFrom = myStart;
            routeTo = passengerPickup;

            cardOriginPoint = myStart;
            cardDestPoint = passengerPickup;

            cardOriginTitle = 'موقعیت تو';
            cardDestTitle = 'محل سوار شدن مسافر';

            if (myStart) {
                mapMarkers.push({
                    point: myStart,
                    color: T.accent,
                    label: 'موقعیت تو'
                });
            }

            if (passengerPickup) {
                mapMarkers.push({
                    point: passengerPickup,
                    color: T.warning,
                    label: 'محل سوار شدن مسافر'
                });
            }

            if (finalDest) {
                mapMarkers.push({
                    point: finalDest,
                    color: T.primary,
                    label: 'مقصد نهایی'
                });
            }
        } else {
            routeFrom =
                passengerPickup || myStart;

            routeTo = finalDest;

            cardOriginPoint =
                passengerPickup || myStart;

            cardDestPoint = finalDest;

            cardOriginTitle = 'محل سوار شدن';
            cardDestTitle = 'مقصد نهایی';

            if (passengerPickup) {
                mapMarkers.push({
                    point: passengerPickup,
                    color: T.warning,
                    label: 'محل سوار شدن'
                });
            }

            if (finalDest) {
                mapMarkers.push({
                    point: finalDest,
                    color: T.primary,
                    label: 'مقصد نهایی'
                });
            }
        }
    } else {
        if (pending) {
            routeFrom = tripOriginPoint;
            routeTo = passengerPickup;

            cardOriginPoint = tripOriginPoint;
            cardDestPoint = passengerPickup;

            cardOriginTitle = 'موقعیت راننده';
            cardDestTitle = 'محل سوار شدن شما';

            if (tripOriginPoint) {
                mapMarkers.push({
                    point: tripOriginPoint,
                    color: T.accent,
                    label: 'موقعیت راننده'
                });
            }

            if (passengerPickup) {
                mapMarkers.push({
                    point: passengerPickup,
                    color: T.warning,
                    label: 'محل سوار شدن شما'
                });
            }
        } else {
            routeFrom =
                passengerPickup || tripOriginPoint;

            routeTo = tripDestPoint;

            cardOriginPoint =
                passengerPickup || tripOriginPoint;

            cardDestPoint =
                passengerDropoff || tripDestPoint;

            cardOriginTitle = 'محل سوار شدن';
            cardDestTitle = 'مقصد شما';

            if (cardOriginPoint) {
                mapMarkers.push({
                    point: cardOriginPoint,
                    color: T.accent,
                    label: 'محل سوار شدن'
                });
            }

            if (cardDestPoint) {
                mapMarkers.push({
                    point: cardDestPoint,
                    color: T.textMuted,
                    label: 'مقصد شما'
                });
            }

            if (tripDestPoint) {
                mapMarkers.push({
                    point: tripDestPoint,
                    color: T.success,
                    label: 'مقصد نهایی'
                });
            }
        }
    }

    const hasRoute =
        Boolean(routeFrom && routeTo);

    const [route, setRoute] = useState(null);
    const [originAddr, setOriginAddr] =
        useState('');
    const [destAddr, setDestAddr] =
        useState('');
    const [busy, setBusy] =
        useState(false);
    const [error, setError] =
        useState('');
    const [confirming, setConfirming] =
        useState(false);

    const elapsed = useElapsed(
        ongoing
            ? trip.started_at
            : null
    );

    const fKey = routeFrom
        ? `${routeFrom.latitude},${routeFrom.longitude}`
        : '';

    const tKey = routeTo
        ? `${routeTo.latitude},${routeTo.longitude}`
        : '';

    useEffect(() => {
        if (!hasRoute) {
            setRoute(null);
            return;
        }

        const ctrl =
            new AbortController();

        getRoute(
            routeFrom,
            routeTo,
            ctrl.signal
        )
            .then(setRoute)
            .catch(() => {});

        return () =>
            ctrl.abort();

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [fKey, tKey]);

    const addr1Key =
        cardOriginPoint
            ? `${cardOriginPoint.latitude},${cardOriginPoint.longitude}`
            : '';

    const addr2Key =
        cardDestPoint
            ? `${cardDestPoint.latitude},${cardDestPoint.longitude}`
            : '';

    useEffect(() => {
        if (
            !cardOriginPoint ||
            !cardDestPoint
        ) {
            return;
        }

        const ctrl =
            new AbortController();

        (async () => {
            try {
                setOriginAddr(
                    await lookup(
                        cardOriginPoint,
                        ctrl.signal
                    )
                );

                await new Promise(
                    (r) =>
                        setTimeout(r, 1100)
                );

                setDestAddr(
                    await lookup(
                        cardDestPoint,
                        ctrl.signal
                    )
                );
            } catch {
                // آدرس اختیاری است
            }
        })();

        return () =>
            ctrl.abort();

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [addr1Key, addr2Key]);

    async function run(
        action,
        finishKind
    ) {
        setBusy(true);
        setError('');

        try {
            const t =
                await action();

            if (finishKind) {
                onFinish(
                    finishKind,
                    t
                );
            } else {
                onChange(t);
            }
        } catch (e) {
            setError(
                tripErrorText(e)
            );
        } finally {
            setBusy(false);
        }
    }

    const title = isDriver
        ? pending
            ? 'مسافر منتظر توست'
            : 'سفر در حال انجام است'
        : pending
            ? 'راننده در راه است'
            : 'سفر در حال انجام است';

    const hint = isDriver
        ? pending
            ? 'مسیر رسیدن به مسافر روی نقشه مشخص است.'
            : 'بعد از رسیدن به مقصد نهایی، سفر را پایان بده.'
        : pending
            ? 'راننده در حال حرکت به سمت محل سوار شدن شماست.'
            : 'سفر خوبی تا مقصد داشته باشی.';

    const fare =
        trip.final_fare != null
            ? toman(
                Math.round(
                    Number(
                        trip.final_fare
                    )
                )
            )
            : '—';

    const discount =
        Number(
            trip.discount_percent || 0
        );

    const map = mapMarkers.length ? (
        <TripMap
            markers={mapMarkers}
            positions={route?.positions}
            height="100%"
        />
    ) : (
        <div
            style={{
                width: '100%',
                height: '100%',
                display: 'grid',
                placeContent: 'center',
                justifyItems: 'center',
                gap: 8,
                background: T.surface2,
                color: T.textMuted,
                fontSize: 13
            }}
        >
            <svg
                width="30"
                height="30"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
            >
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
                <circle
                    cx="12"
                    cy="10"
                    r="3"
                />
            </svg>

            مسیر برای نمایش در دسترس نیست
        </div>
    );

    return (
        <>
            <MapShell
                title={
                    isDriver
                        ? 'پنل راننده'
                        : 'پنل مسافر'
                }
                map={map}
            >
                <div
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 12
                    }}
                >
                    <span className="hm-live" />

                    <div
                        style={{
                            display: 'grid',
                            gap: 2,
                            flex: 1
                        }}
                    >
                        <b
                            style={{
                                fontSize: 17,
                                color: T.text
                            }}
                        >
                            {title}
                        </b>

                        <span
                            style={{
                                fontSize: 13,
                                color: T.textSecondary,
                                lineHeight: 1.7
                            }}
                        >
                            {hint}
                        </span>
                    </div>
                </div>

                {pending && (
                    <div
                        className="hm-indet"
                        role="progressbar"
                        aria-label="در انتظار شروع سفر"
                    />
                )}

                {mapMarkers.length > 0 && (
                    <Legend
                        markers={mapMarkers}
                    />
                )}

                {!isDriver &&
                    trip.driver_phone && (
                        <DriverCall
                            phone={
                                trip.driver_phone
                            }
                        />
                    )}

                {isDriver &&
                    passengers.length > 0 &&
                    !passengerPickup && (
                        <Alert tone="warning">
                            محل سوار شدن مسافر از سرور دریافت نشد.
                        </Alert>
                    )}

                {isDriver &&
                    passengers.length > 0 && (
                        <div
                            style={{
                                display: 'grid',
                                gap: 10
                            }}
                        >
                            {passengers.map(
                                (p, i) => (
                                    <PassengerCall
                                        key={
                                            p.id ??
                                            i
                                        }
                                        p={p}
                                        index={i}
                                        total={
                                            passengers.length
                                        }
                                    />
                                )
                            )}
                        </div>
                    )}

                <div
                    style={{
                        ...card,
                        background: T.surface2
                    }}
                >
                    {cardOriginPoint && (
                        <Stop
                            color={T.accent}
                            title={
                                cardOriginTitle
                            }
                            address={shortAddress(
                                originAddr
                            )}
                        />
                    )}

                    {cardDestPoint && (
                        <Stop
                            color={T.primary}
                            title={
                                cardDestTitle
                            }
                            address={shortAddress(
                                destAddr
                            )}
                        />
                    )}

                    {hasRoute &&
                        divider}

                    <div
                        style={{
                            display: 'flex',
                            justifyContent:
                                'space-between',
                            alignItems:
                                'center'
                        }}
                    >
                        <div
                            style={{
                                display: 'grid',
                                gap: 2
                            }}
                        >
                            <span
                                style={{
                                    color:
                                        T.textSecondary,
                                    fontSize: 12
                                }}
                            >
                                کرایه‌ی سفر
                            </span>

                            <span
                                style={{
                                    fontSize: 22,
                                    fontWeight: 800,
                                    color: T.text
                                }}
                            >
                                {fare}
                            </span>
                        </div>

                        {discount >
                            0 && (
                            <span
                                style={{
                                    background:
                                        'rgba(245,158,11,.14)',
                                    color:
                                        T.warning,
                                    padding:
                                        '4px 10px',
                                    borderRadius:
                                        999,
                                    fontSize: 13,
                                    fontWeight: 700
                                }}
                            >
                                {num(
                                    discount
                                )}٪ تخفیف
                            </span>
                        )}
                    </div>

                    {divider}

                    <Row label="وضعیت">
                        <span
                            style={{
                                background:
                                    ongoing
                                        ? 'rgba(103,232,249,.14)'
                                        : 'rgba(245,158,11,.14)',
                                color:
                                    ongoing
                                        ? '#67E8F9'
                                        : '#FCD34D',
                                borderRadius:
                                    999,
                                padding:
                                    '2px 12px',
                                fontSize: 13,
                                fontWeight: 700
                            }}
                        >
                            {STATUS_LABEL[
                                trip.status
                            ] ||
                                trip.status}
                        </span>
                    </Row>

                    {route && (
                        <Row label="مسافت">
                            {num(
                                route.distanceKm,
                                {
                                    maximumFractionDigits: 1
                                }
                            )}{' '}
                            کیلومتر
                        </Row>
                    )}

                    {ongoing &&
                        elapsed && (
                            <Row label="مدت سفر">
                                <b
                                    dir="ltr"
                                    style={{
                                        fontSize: 18,
                                        color: T.text
                                    }}
                                >
                                    {elapsed}
                                </b>
                            </Row>
                        )}

                    <Row label="تعداد مسافر">
                        {num(
                            passengers.length
                        )}
                    </Row>
                </div>

                {error && (
                    <Alert>
                        {error}
                    </Alert>
                )}

                {!confirming ? (
                    <div
                        style={{
                            display: 'grid',
                            gap: 10
                        }}
                    >
                        {/* راننده قبل از سوار شدن مسافر */}
                        {isDriver &&
                            pending &&
                            passengerPickup && (
                                <button
                                    type="button"
                                    onClick={() =>
                                        chooseNavigation(
                                            passengerPickup
                                        )
                                    }
                                    disabled={busy}
                                    style={{
                                        ...btn(
                                            T.surface2,
                                            T.accent,
                                            busy
                                        ),
                                        minHeight: 38,
                                        padding:
                                            '7px 12px',
                                        fontSize: 13,
                                        border:
                                            `1px solid ${T.border}`,
                                        width:
                                            'fit-content',
                                        alignSelf:
                                            'flex-start'
                                    }}
                                >
                                    <svg
                                        width="16"
                                        height="16"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="2"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                    >
                                        <path d="M12 19V5" />
                                        <path d="M5 12l7-7 7 7" />
                                    </svg>

                                    مسیریابی
                                </button>
                            )}

                        {/* راننده شروع سفر */}
                        {isDriver &&
                            pending && (
                                <button
                                    onClick={() =>
                                        run(
                                            startTrip
                                        )
                                    }
                                    disabled={busy}
                                    style={btn(
                                        T.primary,
                                        '#fff',
                                        busy
                                    )}
                                >
                                    {busy ? (
                                        <>
                                            <Spinner />
                                            در حال شروع...
                                        </>
                                    ) : (
                                        'شروع سفر'
                                    )}
                                </button>
                            )}

                        {/* راننده در حال انجام سفر */}
                        {isDriver &&
                            ongoing &&
                            (passengerDropoff ||
                                tripDestPoint) && (
                                <button
                                    type="button"
                                    onClick={() =>
                                        chooseNavigation(
                                            passengerDropoff ||
                                            tripDestPoint
                                        )
                                    }
                                    disabled={busy}
                                    style={{
                                        ...btn(
                                            T.surface2,
                                            T.accent,
                                            busy
                                        ),
                                        minHeight: 38,
                                        padding:
                                            '7px 12px',
                                        fontSize: 13,
                                        border:
                                            `1px solid ${T.border}`,
                                        width:
                                            'fit-content',
                                        alignSelf:
                                            'flex-start'
                                    }}
                                >
                                    <svg
                                        width="16"
                                        height="16"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="2"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                    >
                                        <path d="M12 19V5" />
                                        <path d="M5 12l7-7 7 7" />
                                    </svg>

                                    مسیریابی تا مقصد
                                </button>
                            )}

                        {/* راننده پایان سفر */}
                        {isDriver &&
                            ongoing && (
                                <button
                                    onClick={() =>
                                        run(
                                            completeTrip,
                                            'completed'
                                        )
                                    }
                                    disabled={busy}
                                    style={btn(
                                        T.success,
                                        '#fff',
                                        busy
                                    )}
                                >
                                    {busy ? (
                                        <>
                                            <Spinner />
                                            در حال پایان...
                                        </>
                                    ) : (
                                        'پایان سفر'
                                    )}
                                </button>
                            )}

                        {/* مسافر در حال انجام سفر */}
                        {!isDriver &&
                            ongoing &&
                            (passengerDropoff ||
                                tripDestPoint) && (
                                <button
                                    type="button"
                                    onClick={() =>
                                        chooseNavigation(
                                            passengerDropoff ||
                                            tripDestPoint
                                        )
                                    }
                                    disabled={busy}
                                    style={{
                                        ...btn(
                                            T.surface2,
                                            T.accent,
                                            busy
                                        ),
                                        minHeight: 38,
                                        padding:
                                            '7px 12px',
                                        fontSize: 13,
                                        border:
                                            `1px solid ${T.border}`,
                                        width:
                                            'fit-content',
                                        alignSelf:
                                            'flex-start'
                                    }}
                                >
                                    <svg
                                        width="16"
                                        height="16"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="2"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                    >
                                        <path d="M12 19V5" />
                                        <path d="M5 12l7-7 7 7" />
                                    </svg>

                                    مسیریابی تا مقصد
                                </button>
                            )}

                        {/* لغو سفر */}
                        {pending && (
                            <button
                                onClick={() =>
                                    setConfirming(
                                        true
                                    )
                                }
                                disabled={busy}
                                style={dangerSoft(
                                    busy
                                )}
                            >
                                لغو سفر
                            </button>
                        )}
                    </div>
                ) : (
                    <CancelConfirm
                        question="مطمئنی می‌خوای سفر لغو بشه؟"
                        busy={busy}
                        onYes={() => {
                            setConfirming(
                                false
                            );

                            run(
                                cancelTrip,
                                'cancelled'
                            );
                        }}
                        onNo={() =>
                            setConfirming(
                                false
                            )
                        }
                    />
                )}
            </MapShell>

            {/* Modal انتخاب مسیریاب */}
            {navigationOpen && (
                <div
                    style={{
                        position: 'fixed',
                        inset: 0,
                        zIndex: 9999,
                        background:
                            'rgba(0,0,0,.62)',
                        display: 'grid',
                        placeItems: 'center',
                        padding: 20,
                        backdropFilter:
                            'blur(4px)'
                    }}
                    onClick={() =>
                        setNavigationOpen(
                            null
                        )
                    }
                >
                    <div
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="navigation-modal-title"
                        style={{
                            width: '100%',
                            maxWidth: 360,
                            background:
                                T.surface,
                            border:
                                `1px solid ${T.border}`,
                            borderRadius: 20,
                            padding: 20,
                            boxShadow:
                                '0 20px 60px rgba(0,0,0,.35)'
                        }}
                        onClick={(e) =>
                            e.stopPropagation()
                        }
                    >
                        <div
                            style={{
                                display: 'flex',
                                alignItems:
                                    'center',
                                gap: 12,
                                marginBottom: 18
                            }}
                        >
                            <div
                                style={{
                                    width: 44,
                                    height: 44,
                                    borderRadius: 14,
                                    background:
                                        'rgba(103,232,249,.12)',
                                    color:
                                        T.accent,
                                    display: 'grid',
                                    placeItems:
                                        'center',
                                    flexShrink: 0
                                }}
                            >
                                <svg
                                    width="22"
                                    height="22"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="2"
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                >
                                    <path d="M12 19V5" />
                                    <path d="M5 12l7-7 7 7" />
                                    <path d="M5 19h14" />
                                </svg>
                            </div>

                            <div
                                style={{
                                    display: 'grid',
                                    gap: 3
                                }}
                            >
                                <b
                                    id="navigation-modal-title"
                                    style={{
                                        fontSize: 17,
                                        color: T.text
                                    }}
                                >
                                    انتخاب مسیریاب
                                </b>

                                <span
                                    style={{
                                        fontSize: 13,
                                        color:
                                            T.textSecondary,
                                        lineHeight:
                                            1.6
                                    }}
                                >
                                    لطفاً مسیریاب موردنظر خود را انتخاب کنید.
                                </span>
                            </div>
                        </div>

                        <div
                            style={{
                                display: 'grid',
                                gap: 10
                            }}
                        >
                            <button
                                type="button"
                                onClick={() => {
                                    const destination =
                                        navigationOpen.destination;

                                    setNavigationOpen(
                                        null
                                    );

                                    openNavigation(
                                        'google',
                                        destination
                                    );
                                }}
                                style={{
                                    ...btn(
                                        T.surface2,
                                        T.text
                                    ),
                                    border:
                                        `1px solid ${T.border}`,
                                    justifyContent:
                                        'flex-start',
                                    minHeight: 50
                                }}
                            >
                                <span
                                    style={{
                                        width: 32,
                                        height: 32,
                                        borderRadius: 10,
                                        background:
                                            'rgba(66,133,244,.12)',
                                        display: 'grid',
                                        placeItems:
                                            'center',
                                        flexShrink: 0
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
                                    >
                                        <circle
                                            cx="12"
                                            cy="12"
                                            r="9"
                                        />
                                        <path d="M15 9l-2 5-5 2 2-5 5-2z" />
                                    </svg>
                                </span>

                                Google Maps
                            </button>

                            <button
                                type="button"
                                onClick={() => {
                                    const destination =
                                        navigationOpen.destination;

                                    setNavigationOpen(
                                        null
                                    );

                                    openNavigation(
                                        'neshan',
                                        destination
                                    );
                                }}
                                style={{
                                    ...btn(
                                        T.surface2,
                                        T.text
                                    ),
                                    border:
                                        `1px solid ${T.border}`,
                                    justifyContent:
                                        'flex-start',
                                    minHeight: 50
                                }}
                            >
                                <span
                                    style={{
                                        width: 32,
                                        height: 32,
                                        borderRadius: 10,
                                        background:
                                            'rgba(34,197,94,.12)',
                                        display: 'grid',
                                        placeItems:
                                            'center',
                                        flexShrink: 0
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
                                    >
                                        <path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0z" />
                                        <circle
                                            cx="12"
                                            cy="10"
                                            r="2.5"
                                        />
                                    </svg>
                                </span>

                                نشان
                            </button>

                            <button
                                type="button"
                                onClick={() =>
                                    setNavigationOpen(
                                        null
                                    )
                                }
                                style={{
                                    ...btn(
                                        'transparent',
                                        T.textSecondary
                                    ),
                                    minHeight: 44
                                }}
                            >
                                انصراف
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
}