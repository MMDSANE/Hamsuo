import React, { useEffect, useMemo, useState } from 'react';
import { Save, CheckCircle2, AlertCircle, Loader2, KeyRound } from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { listSettings, saveSetting } from '../../services/admin/policyApi';
import { getErrorMessage } from '../../services/api/client';
import { T, FONT } from '../common/ui';
import { Badge, Notice, inputStyle, miniBtn } from './AdminUI';
import { Check, cardStyle } from './FormBits';

const CSS = `
@keyframes setting-ok-pop {
  0% { transform: scale(0.8); opacity: 0; }
  50% { transform: scale(1.1); }
  100% { transform: scale(1); opacity: 1; }
}
.setting-ok-anim {
  animation: setting-ok-pop 0.25s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
}

.setting-card {
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}
.setting-card:hover {
  border-color: ${T.borderHover || `${T.primary}40`} !important;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
}

.input-focus-ring:focus {
  border-color: ${T.primary} !important;
  box-shadow: 0 0 0 3px ${T.primary}18 !important;
  outline: none;
}
`;

// فقط برچسب فارسی و گام ورودی؛ محدوده‌ها و اعتبارسنجی را Backend اعمال می‌کند
const META = [
  { key: 'min_driver_rating', label: 'حداقل امتیاز راننده', step: '0.1' },
  { key: 'daily_auction_quota', label: 'سهمیه‌ی روزانه‌ی حراج هر راننده', step: '1' },
  { key: 'default_auction_duration_minutes', label: 'مدت پیش‌فرض اعتبار حراج (دقیقه)', step: '1' },
  { key: 'min_trip_distance_meters', label: 'حداقل مسافت سفر (متر)', step: '1' },
  { key: 'max_origin_distance_meters', label: 'تطبیق: بیشترین فاصله‌ی مبدأ مسافر از مسیر راننده (متر)', step: '1' },
  { key: 'max_destination_distance_meters', label: 'تطبیق: بیشترین فاصله‌ی مقصد مسافر از مقصد راننده (متر)', step: '1' },
  { key: 'min_acceptable_score', label: 'تطبیق: حداقل امتیاز سازگاری', step: '0.01' },
  { key: 'origin_score_weight', label: 'تطبیق: وزن مبدأ در امتیاز', step: '0.01' },
  { key: 'destination_score_weight', label: 'تطبیق: وزن مقصد در امتیاز', step: '0.01' },
  { key: 'fare_per_km', label: 'کرایه‌ی پایه به ازای هر کیلومتر (تومان)', step: '1' },
  { key: 'dropoff_zone_radius_meters', label: 'شعاع دایره‌ی محدوده‌ی پیاده شدن روی نقشه‌ی مسافر (متر)', step: '10' },
];

// حراج چندمسافره: مقدارها فقط برای حراج‌های «بعدی» اعمال می‌شوند؛ ظرفیت و تایمر
// هر حراج در لحظه‌ی اولین پذیرش ثبت (Snapshot) می‌شود و سفرهای جاری تغییر نمی‌کنند.
const MULTI_META = [
  { key: 'multi_passenger_enabled', label: 'فعال بودن حراج چندمسافره', kind: 'switch' },
  { key: 'max_passengers_per_trip', label: 'حداکثر تعداد مسافران در هر سفر', step: '1' },
  {
    key: 'additional_passenger_window_seconds',
    label: 'مدت انتظار برای ورود مسافر بعدی (ثانیه)',
    step: '1',
    minutesHint: true,
  },
];

function SettingRow({ meta, saved, onSaved }) {
  // کلید چندمسافره بدون رکورد = روشن (رفتار پیش‌فرض Backend)
  const savedValue = saved ? String(Number(saved.value)) : (meta.kind === 'switch' ? '1' : '');
  const savedActive = saved ? saved.is_active : true;

  const isSwitch = meta.kind === 'switch';
  const [value, setValue] = useState(savedValue);
  const [active, setActive] = useState(savedActive);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [ok, setOk] = useState(false);

  useEffect(() => {
    setValue(savedValue);
    setActive(savedActive);
  }, [savedValue, savedActive]);

  const switchOn = value.trim() === '1';
  const dirty = value !== savedValue || active !== savedActive;
  const isDisabled = busy || !value.trim() || (!dirty && !!saved);

  async function save() {
    setBusy(true);
    setError('');
    setOk(false);
    try {
      await saveSetting({
        key: meta.key,
        value: value.trim(),
        is_active: isSwitch ? true : active,
      });
      await onSaved();
      setOk(true);
      setTimeout(() => setOk(false), 1500);
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="setting-card"
      style={{
        ...cardStyle,
        padding: '16px 18px',
        gap: 12,
        background: T.surface,
        borderColor: saved ? (dirty ? `${T.primary}50` : T.border) : `${T.danger}50`,
        boxShadow: dirty ? `0 0 12px ${T.primary}12` : '0 2px 8px rgba(0,0,0,0.02)',
      }}
    >
      {/* هدر ردیف: عنوان فارسی و باج وضعیت */}
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
        <b style={{ fontSize: 13.5, fontWeight: 600, color: T.text, fontFamily: FONT }}>{meta.label}</b>
        {saved ? (
          <Badge tone={saved.is_active ? 'success' : 'neutral'}>
            {saved.is_active ? 'فعال' : 'غیرفعال'}
          </Badge>
        ) : (
          <Badge tone="danger">تنظیم نشده</Badge>
        )}
      </div>

      {/*/!* کلید انگلیسی سیستم *!/*/}
      {/*<div style={{ display: 'flex', alignItems: 'center', gap: 4, direction: 'ltr' }}>*/}
      {/*  <KeyRound size={11} style={{ color: T.textSecondary, opacity: 0.7 }} />*/}
      {/*  <span style={{ color: T.textSecondary, fontSize: 11, fontFamily: 'monospace', opacity: 0.85 }}>*/}
      {/*    {meta.key}*/}
      {/*  </span>*/}
      {/*</div>*/}

      {/* بخش ورودی‌ها و اکشن‌ها */}
      <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap', marginTop: 2 }}>
        {isSwitch ? (
          <div style={{ padding: '0 4px' }}>
            <Check
              checked={switchOn}
              onChange={(on) => setValue(on ? '1' : '0')}
            >
              {switchOn ? 'فعال' : 'غیرفعال'}
            </Check>
          </div>
        ) : (
        <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
          <input
            dir="ltr"
            type="number"
            step={meta.step}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="مقدار"
            className="input-focus-ring"
            style={{
              ...inputStyle,
              width: 150,
              padding: '7px 12px',
              borderRadius: 9,
              fontFamily: 'monospace',
              fontWeight: 600,
              fontSize: 13.5,
              background: T.bg,
              borderColor: dirty ? `${T.primary}60` : T.border,
            }}
          />
        </div>
        )}

        {meta.minutesHint && Number(value) > 0 && (
          <span style={{ fontSize: 12, color: T.textSecondary }}>
            ≈ {(Number(value) / 60).toLocaleString('fa-IR', { maximumFractionDigits: 1 })} دقیقه
          </span>
        )}

        {!isSwitch && (
          <div style={{ padding: '0 4px' }}>
            <Check checked={active} onChange={setActive}>فعال</Check>
          </div>
        )}

        <button
          onClick={save}
          disabled={isDisabled}
          style={{
            ...miniBtn(dirty ? T.primary : T.surface2, dirty ? '#fff' : T.textSecondary, isDisabled),
            padding: '8px 16px',
            borderRadius: 9,
            fontWeight: 600,
            fontSize: 12.5,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
            transition: 'all 0.2s ease',
            boxShadow: dirty && !isDisabled ? `0 3px 12px ${T.primary}35` : 'none',
          }}
        >
          {busy ? (
            <>
              <Loader2 size={13} className="spin" />
              در حال ذخیره...
            </>
          ) : (
            <>
              <Save size={13} />
              {saved ? 'ذخیره' : 'تنظیم اولیه'}
            </>
          )}
        </button>

        {ok && (
          <div className="setting-ok-anim" style={{ display: 'inline-flex', alignItems: 'center', gap: 4, color: T.success, fontSize: 12, fontWeight: 600 }}>
            <CheckCircle2 size={15} />
            ثبت شد
          </div>
        )}
      </div>

      {/* پیام خطا */}
      {error && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: T.danger, fontSize: 12, marginTop: 2 }}>
          <AlertCircle size={13} />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}

export default function PolicySettingsSection() {
  const { data, loading, error, reload } = useAdminList(listSettings, {});
  const byKey = useMemo(() => Object.fromEntries((data || []).map((s) => [s.key, s])), [data]);

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 14 }}>
        <Notice loading={loading && !data} error={error} onRetry={reload} />
        {data && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(380px, 100%), 1fr))', gap: 12 }}>
            {META.map((m) => (
              <SettingRow key={m.key} meta={m} saved={byKey[m.key]} onSaved={reload} />
            ))}
          </div>
        )}

        {data && (
          <>
            <div style={{ display: 'grid', gap: 4, marginTop: 6 }}>
              <b style={{ fontSize: 15, color: T.text, fontFamily: FONT }}>حراج چندمسافره</b>
              <span style={{ fontSize: 12.5, color: T.textSecondary, lineHeight: 1.8 }}>
                تغییر این مقدارها فقط روی حراج‌های بعدی اثر دارد؛ ظرفیت و زمان انتظار سفرهای فعلی
                در لحظه‌ی اولین پذیرش ثبت شده و تغییر نمی‌کند. اعتبارسنجی نهایی در سرور انجام می‌شود.
              </span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(380px, 100%), 1fr))', gap: 12 }}>
              {MULTI_META.map((m) => (
                <SettingRow key={m.key} meta={m} saved={byKey[m.key]} onSaved={reload} />
              ))}
            </div>
          </>
        )}
      </div>
    </>
  );
}