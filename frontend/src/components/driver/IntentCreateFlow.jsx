import { useEffect, useState } from 'react';
import FixedCenterMapPicker, { TEHRAN } from '../map/FixedCenterMapPicker';
import AddressSearch from '../map/AddressSearch';
import RoutePreviewMap from '../map/RoutePreviewMap';
import { getRoute } from '../../services/map/geo';
import { farePreview, createIntent } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import { T, btn, field, sheet, grabber, toman, num } from '../common/ui';

function Progress({ step }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
      {[1, 2, 3].map((i) => (
        <span
          key={i}
          style={{
            flex: 1,
            height: 4,
            borderRadius: 2,
            background: i < step ? T.primary : i === step ? T.accent : T.border,
            transition: 'background .25s',
          }}
        />
      ))}
      <span style={{ fontSize: 12, color: T.textSecondary, marginInlineStart: 6, whiteSpace: 'nowrap' }}>
        {num(step)} از {num(3)}
      </span>
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div
      style={{
        background: T.surface2,
        border: `1px solid ${T.border}`,
        borderRadius: 12,
        padding: '10px 12px',
        display: 'grid',
        gap: 2,
      }}
    >
      <span style={{ fontSize: 12, color: T.textSecondary }}>{label}</span>
      <b style={{ fontSize: 15, color: T.text }}>{value}</b>
    </div>
  );
}

function Alert({ children, tone = 'danger' }) {
  const c = tone === 'danger' ? T.danger : T.warning;
  return (
    <div
      role={tone === 'danger' ? 'alert' : undefined}
      style={{
        background: tone === 'danger' ? 'rgba(239,68,68,.1)' : 'rgba(245,158,11,.1)',
        border: `1px solid ${c}55`,
        color: tone === 'danger' ? '#FCA5A5' : '#FCD34D',
        borderRadius: 12,
        padding: '10px 12px',
        fontSize: 13,
        lineHeight: 1.7,
      }}
    >
      {children}
    </div>
  );
}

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
  // همسفر: null = هنوز نپرسیده‌ایم/پاسخ نداده، false = نمی‌خواهم، true = می‌خواهم
  const [wantShared, setWantShared] = useState(null);
  const [seats, setSeats] = useState(2);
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
        setWantShared(null);
        setSeats(2);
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
      // فقط وقتی سؤال همسفر پرسیده شده؛ ۱ = همسفر نمی‌خواهم
      if (askShared) body.max_passengers = wantShared ? seats : 1;
      onCreated(await createIntent(body));
    } catch (e) {
      setError(getErrorMessage(e));
      setSubmitting(false);
    }
  };

  /* ───────────── مرحله‌ی انتخاب مبدأ / مقصد ───────────── */
  if (step !== 'details') {
    const isOrigin = step === 'origin';
    return (
      <div className="hm-flow">
        <div className="hm-map">
          <div className="hm-map-fill">
            <FixedCenterMapPicker
              key={step}
              height="100%"
              initialCenter={isOrigin ? origin || TEHRAN : origin}
              origin={isOrigin ? null : origin}
              target={target}
              onChange={setCurrent}
              label={isOrigin ? 'مبدأ' : 'مقصد'}
              color={isOrigin ? T.accent : T.primary}
            />
          </div>

          <div className="hm-search">
            <AddressSearch
              onSelect={(r) => setTarget({ latitude: r.latitude, longitude: r.longitude })}
            />
          </div>
        </div>

        <div className="hm-sheet" style={sheet}>
          <div className="hm-grabber" style={grabber} />
          <Progress step={isOrigin ? 1 : 2} />

          <div style={{ display: 'grid', gap: 2 }}>
            <b style={{ fontSize: 17, color: T.text }}>
              {isOrigin ? 'مبدأ را روی نقشه انتخاب کن' : 'مقصد را روی نقشه انتخاب کن'}
            </b>
            <span style={{ fontSize: 13, color: T.textSecondary }}>
              نقشه را حرکت بده تا سنجاق روی نقطه‌ی دقیق قرار بگیرد
            </span>
          </div>

          <div
            style={{
              display: 'grid',
              gap: 10,
              gridTemplateColumns: isOrigin ? '1fr' : '2fr 1fr',
            }}
          >
            <button
              onClick={confirm}
              disabled={!current}
              style={btn(T.primary, '#fff', !current)}
            >
              {isOrigin ? 'تأیید مبدأ' : 'تأیید مقصد'}
            </button>
            {!isOrigin && (
              <button onClick={() => setStep('origin')} style={btn(T.surface2, T.text)}>
                بازگشت
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  /* ───────────── مرحله‌ی جزئیات ───────────── */
  const maxD = preview ? Math.floor(Number(preview.max_discount_percent)) : 0;
  const base = preview ? Number(preview.base_fare) : 0;
  const estimate = Math.round(base * (1 - discount / 100));
  const pct = maxD > 1 ? ((discount - 1) / (maxD - 1)) * 100 : 100;
  // سؤال «همسفر؟» فقط وقتی راننده روی حداکثر تخفیف مجاز ایستاده و ادمین
  // ظرفیت ≥ ۲ تعریف کرده؛ سقف تعداد از تنظیمات ادمین (Backend) می‌آید.
  const sharedMax = preview ? Number(preview.multi_passenger_max || 1) : 1;
  const askShared = Boolean(preview) && maxD >= 1 && discount === maxD && sharedMax >= 2;
  const blocked = !preview || maxD < 1 || submitting || (askShared && wantShared === null);

  return (
    <div className="hm-flow">
      <div className="hm-map">
        <div className="hm-map-fill">
          <RoutePreviewMap
            origin={origin}
            destination={destination}
            positions={route?.positions}
            height="100%"
          />
        </div>
      </div>

      <div className="hm-sheet" style={sheet}>
        <div className="hm-grabber" style={grabber} />
        <Progress step={3} />

        {!preview && !error && (
          <div style={{ display: 'grid', gap: 10 }} aria-busy="true">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              <div className="hm-skel" style={{ height: 58 }} />
              <div className="hm-skel" style={{ height: 58 }} />
            </div>
            <div className="hm-skel" style={{ height: 120 }} />
            <span style={{ fontSize: 12, color: T.textSecondary, textAlign: 'center' }}>
              در حال محاسبه‌ی قیمت...
            </span>
          </div>
        )}

        {preview && (
          <>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              <Stat
                label="مسافت"
                value={`${num(preview.distance_km, { maximumFractionDigits: 2 })} کیلومتر`}
              />
              <Stat label="کرایه‌ی پایه" value={toman(preview.base_fare)} />
            </div>

            {maxD >= 1 ? (
              <div
                style={{
                  background: T.surface2,
                  border: `1px solid ${T.border}`,
                  borderRadius: 14,
                  padding: 14,
                  display: 'grid',
                  gap: 6,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ display: 'grid' }}>
                    <span style={{ fontSize: 14, fontWeight: 700, color: T.text }}>تخفیف برای مسافر</span>
                    <span style={{ fontSize: 12, color: T.textMuted }}>حداکثر {num(maxD)}٪</span>
                  </div>
                  <b
                    style={{
                      background: T.accentSoft,
                      color: '#67E8F9',
                      borderRadius: 10,
                      padding: '4px 12px',
                      fontSize: 18,
                    }}
                  >
                    {num(discount)}٪
                  </b>
                </div>

                <input
                  className="hm-range"
                  type="range"
                  min={1}
                  max={maxD}
                  step={1}
                  value={discount}
                  onChange={(e) => setDiscount(Number(e.target.value))}
                  style={{
                    background: `linear-gradient(to left, ${T.accent} ${pct}%, ${T.border} ${pct}%)`,
                  }}
                />

                <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between' }}>
                  <span style={{ fontSize: 13, color: T.textSecondary }}>قیمت تقریبی برای مسافر</span>
                  <span style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
                    <s style={{ fontSize: 12, color: T.textMuted }}>{toman(base)}</s>
                    <b style={{ fontSize: 20, color: T.text }}>{toman(estimate)}</b>
                  </span>
                </div>

                {askShared && (
                  <div
                    role="group"
                    aria-label="سفر چندمسافره"
                    style={{
                      background: 'rgba(6,182,212,.08)',
                      border: `1px solid ${T.accent}44`,
                      borderRadius: 12,
                      padding: '12px 14px',
                      display: 'grid',
                      gap: 10,
                    }}
                  >
                    <b style={{ fontSize: 14, color: T.text }}>می‌خواهی سیستم هم‌سفری فعال شود؟</b>
                    <span style={{ fontSize: 12.5, color: T.textSecondary, lineHeight: 1.8 }}>
                      با حداکثر تخفیف می‌توانی چند مسافر را هم‌زمان سوار کنی. هر مسافر مبلغ خودش را جداگانه می‌پردازد.
                    </span>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                      <button
                        type="button"
                        aria-pressed={wantShared === true}
                        onClick={() => setWantShared(true)}
                        style={btn(wantShared === true ? T.primary : T.surface2, wantShared === true ? '#fff' : T.text)}
                      >
                        بله، فعال شود
                      </button>
                      <button
                        type="button"
                        aria-pressed={wantShared === false}
                        onClick={() => setWantShared(false)}
                        style={btn(wantShared === false ? T.primary : T.surface2, wantShared === false ? '#fff' : T.text)}
                      >
                        نه، تک‌مسافره
                      </button>
                    </div>

                    {wantShared === true && (
                      <div style={{ display: 'grid', gap: 8 }}>
                        <span style={{ fontSize: 13, color: T.text }}>
                          شما تا {num(sharedMax)} نفر می‌توانید سوار کنید؛ چند نفر؟
                        </span>
                        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                          {Array.from({ length: sharedMax - 1 }, (_, i) => i + 2).map((n) => (
                            <button
                              key={n}
                              type="button"
                              aria-pressed={seats === n}
                              onClick={() => setSeats(n)}
                              style={{
                                ...btn(seats === n ? T.accent : T.surface2, seats === n ? '#042f3a' : T.text),
                                minWidth: 56,
                                padding: '0 14px',
                              }}
                            >
                              {num(n)} نفر
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                <input
                  dir="ltr"
                  inputMode="numeric"
                  placeholder="مدت اعتبار (دقیقه) — اختیاری"
                  value={duration}
                  onChange={(e) => setDuration(e.target.value.replace(/\D/g, ''))}
                  style={{ ...field, background: T.surface, textAlign: 'right', marginTop: 4 }}
                />
              </div>
            ) : (
              <Alert tone="warning">در این مسیر/زمان تخفیف مجاز نیست.</Alert>
            )}
          </>
        )}

        {error && <Alert>{error}</Alert>}

        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 10 }}>
          <button onClick={submit} disabled={blocked} style={btn(T.primary, '#fff', blocked)}>
            {submitting ? 'در حال ثبت...' : 'ثبت مسیر'}
          </button>
          <button onClick={() => setStep('destination')} style={btn(T.surface2, T.text)}>
            بازگشت
          </button>
        </div>
      </div>
    </div>
  );
}