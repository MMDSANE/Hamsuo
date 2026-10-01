import { useEffect, useState } from 'react';
import FixedCenterMapPicker, { TEHRAN } from '../map/FixedCenterMapPicker';
import AddressSearch from '../map/AddressSearch';
import RoutePreviewMap from '../map/RoutePreviewMap';
import { getRoute } from '../../services/map/geo';
import { farePreview, createIntent } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import { btn, card, field, toman } from '../common/ui';

export default function IntentCreateFlow({ onCreated }) {
  const [step, setStep] = useState('origin'); // origin | destination | details
  const [current, setCurrent] = useState(null);
  const [target, setTarget] = useState(null);
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);

  const [preview, setPreview] = useState(null);
  const [route, setRoute] = useState(null);
  const [discount, setDiscount] = useState(10);
  const [duration, setDuration] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (step !== 'details') return;
    let cancelled = false;
    const ctrl = new AbortController();
    setPreview(null);
    setRoute(null);
    setError('');

    farePreview(origin, destination)
      .then((p) => {
        if (cancelled) return;
        setPreview(p);
        const maxD = Math.floor(Number(p.max_discount_percent));
        setDiscount(Math.max(1, Math.min(10, maxD)));
      })
      .catch((e) => !cancelled && setError(getErrorMessage(e)));

    getRoute(origin, destination, ctrl.signal).then(setRoute).catch(() => {});

    return () => {
      cancelled = true;
      ctrl.abort();
    };
  }, [step, origin, destination]);

  const confirm = () => {
    if (step === 'origin') {
      setOrigin(current);
      setStep('destination');
    } else {
      setDestination(current);
      setStep('details');
    }
  };

  const submit = async () => {
    setSubmitting(true);
    setError('');
    try {
      const body = { origin, destination, discount_percent: discount };
      const m = Number(duration);
      if (m > 0) body.duration_minutes = Math.floor(m);
      onCreated(await createIntent(body));
    } catch (e) {
      setError(getErrorMessage(e));
      setSubmitting(false);
    }
  };

  if (step !== 'details') {
    const isOrigin = step === 'origin';
    return (
      <div style={{ display: 'grid', gap: 12 }}>
        <b>{isOrigin ? 'مبدأ را روی نقشه انتخاب کن' : 'مقصد را روی نقشه انتخاب کن'}</b>
        <AddressSearch onSelect={(r) => setTarget({ latitude: r.latitude, longitude: r.longitude })} />
        <FixedCenterMapPicker
          key={step}
          initialCenter={isOrigin ? origin || TEHRAN : origin}
          target={target}
          onChange={setCurrent}
          label={isOrigin ? 'مبدأ' : 'مقصد'}
          color={isOrigin ? '#16a34a' : '#dc2626'}
        />
        <button
          onClick={confirm}
          disabled={!current}
          style={btn(isOrigin ? '#16a34a' : '#dc2626', '#fff', !current)}
        >
          {isOrigin ? 'تأیید مبدأ' : 'تأیید مقصد'}
        </button>
        {!isOrigin && (
          <button onClick={() => setStep('origin')} style={btn('#e2e8f0', '#111')}>بازگشت</button>
        )}
      </div>
    );
  }

  const maxD = preview ? Math.floor(Number(preview.max_discount_percent)) : 0;
  const base = preview ? Number(preview.base_fare) : 0;
  const estimate = Math.round(base * (1 - discount / 100));

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <RoutePreviewMap origin={origin} destination={destination} positions={route?.positions} height={240} />

      <div style={card}>
        {!preview && !error && <span>در حال محاسبه‌ی قیمت...</span>}
        {preview && (
          <>
            <div>مسافت: <b>{Number(preview.distance_km).toFixed(2)} کیلومتر</b></div>
            <div>کرایه‌ی پایه: <b>{toman(preview.base_fare)}</b></div>

            {maxD >= 1 ? (
              <>
                <label>
                  تخفیف برای مسافر: <b>{discount}٪</b> (حداکثر {maxD}٪)
                  <input
                    type="range"
                    min={1}
                    max={maxD}
                    step={1}
                    value={discount}
                    onChange={(e) => setDiscount(Number(e.target.value))}
                    style={{ width: '100%' }}
                  />
                </label>
                <div>قیمت تقریبی برای مسافر: <b>{toman(estimate)}</b></div>
                <input
                  dir="ltr"
                  inputMode="numeric"
                  placeholder="مدت اعتبار (دقیقه) — اختیاری"
                  value={duration}
                  onChange={(e) => setDuration(e.target.value.replace(/\D/g, ''))}
                  style={field}
                />
              </>
            ) : (
              <span style={{ color: 'crimson' }}>در این مسیر/زمان تخفیف مجاز نیست.</span>
            )}
          </>
        )}
        {error && <span role="alert" style={{ color: 'crimson' }}>{error}</span>}
      </div>

      <button
        onClick={submit}
        disabled={!preview || maxD < 1 || submitting}
        style={btn('#16a34a', '#fff', !preview || maxD < 1 || submitting)}
      >
        {submitting ? '...' : 'ثبت مسیر'}
      </button>
      <button onClick={() => setStep('destination')} style={btn('#e2e8f0', '#111')}>بازگشت</button>
    </div>
  );
}