import { useEffect, useState } from 'react';
import MapShell from '../common/MapShell';
import RoutePreviewMap from '../map/RoutePreviewMap';
import { Tile, Alert, Spinner, CancelConfirm, dangerSoft } from '../common/Blocks';
import { getRoute } from '../../services/map/geo';
import { cancelTrip } from '../../services/passenger/passengerApi';
import { getErrorMessage } from '../../services/api/client';
import { usePassengerStore } from '../../services/passenger/passengerStore';
import { T, btn, num, toman } from '../common/ui';

export default function AcceptedStep({ menu }) {
  const { origin, destination, accepted, reset } = usePassengerStore();
  const [route, setRoute] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    getRoute(origin, destination, ctrl.signal).then(setRoute).catch(() => {});
    return () => ctrl.abort();
  }, [origin, destination]);

  async function cancel() {
    setBusy(true); setError('');
    try { await cancelTrip(); reset(); }
    catch (e) { setError(getErrorMessage(e)); setBusy(false); }
  }

  const price = toman(Math.round(Number(accepted.final_price)));
  const discount = Number(accepted.discount_percent);

  return (
      <MapShell
        menu={menu}
        map={
          <RoutePreviewMap
            origin={origin}
            destination={destination}
            driverDestinations={accepted?.destination ? [accepted.destination] : []}
            positions={route?.positions}
            height="100%"
          />
        }
      >
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <span className="hm-live" />
        <div style={{ display: 'grid', gap: 2, flex: 1 }}>
          <b style={{ fontSize: 17, color: T.text }}>پیشنهاد پذیرفته شد</b>
          <span style={{ fontSize: 13, color: T.textSecondary, lineHeight: 1.7 }}>
            در انتظار تأیید نهایی راننده...
          </span>
        </div>
        <div
          style={{
            width: 40,
            height: 40,
            borderRadius: '50%',
            background: 'rgba(34,197,94,.14)',
            color: '#4ADE80',
            display: 'grid',
            placeItems: 'center',
            flex: 'none',
          }}
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
            strokeLinecap="round" strokeLinejoin="round">
            <polyline points="20 6 9 17 4 12" />
          </svg>
        </div>
      </div>

      <div className="hm-indet" role="progressbar" aria-label="در انتظار تأیید راننده" />

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
        <div style={{ gridColumn: discount > 0 ? 'auto' : '1 / -1' }}>
          <Tile label="مبلغ قابل پرداخت شما">
            <b style={{ fontSize: 20, color: T.text }}>{price}</b>
          </Tile>
        </div>
        {discount > 0 && (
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
              {num(discount)}٪
            </b>
          </Tile>
        )}
      </div>

      <div
        style={{
          display: 'flex',
          alignItems: 'flex-start',
          gap: 12,
          background: 'rgba(6,182,212,.08)',
          border: `1px solid ${T.accent}44`,
          borderRadius: 14,
          padding: '12px 14px',
        }}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke={T.accent} strokeWidth="2"
          strokeLinecap="round" strokeLinejoin="round" style={{ flex: 'none', marginTop: 2 }}>
          <circle cx="12" cy="12" r="10" />
          <polyline points="12 6 12 12 16 14" />
        </svg>
        <span style={{ color: T.textSecondary, fontSize: 13, lineHeight: 1.8 }}>
          منتظر شروع سفر توسط راننده باش. جزئیات کامل وضعیت سفر و مشخصات راننده به‌زودی در این صفحه نمایش داده می‌شود.
        </span>
      </div>

      {error && <Alert>{error}</Alert>}

      {!confirming ? (
        <div style={{ display: 'grid', gap: 10 }}>
          <button onClick={() => setConfirming(true)} disabled={busy} style={dangerSoft(busy)}>
            {busy ? (
              <>
                <Spinner />
                در حال لغو...
              </>
            ) : (
              'لغو سفر'
            )}
          </button>
          {/*<button onClick={reset} disabled={busy} style={btn(T.surface2, T.textSecondary, busy)}>*/}
          {/*  بستن این صفحه (فقط روی این دستگاه)*/}
          {/*</button>*/}
        </div>
      ) : (
        <CancelConfirm
          question="مطمئنی می‌خوای سفر لغو بشه؟"
          busy={busy}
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