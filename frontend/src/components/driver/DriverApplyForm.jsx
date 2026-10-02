import { useState } from 'react';
import { applyForDriver } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import { normalizePhone } from '../../utils/phone';
import PlateInput, { EMPTY_PLATE, isPlateComplete, plateToString } from '../common/PlateInput';
import { T, btn, card, field } from '../common/ui';

const COLORS = [
  { name: 'سفید', hex: '#F8FAFC' },
  { name: 'مشکی', hex: '#111827' },
  { name: 'نقره‌ای', hex: '#CBD5E1' },
  { name: 'خاکستری', hex: '#64748B' },
  { name: 'آبی', hex: '#2563EB' },
  { name: 'قرمز', hex: '#EF4444' },
];
const OTHER = 'سایر';

const FA = '۰۱۲۳۴۵۶۷۸۹';
const AR = '٠١٢٣٤٥٦٧٨٩';
const digits = (s) =>
  String(s)
    .replace(/[۰-۹]/g, (d) => FA.indexOf(d))
    .replace(/[٠-٩]/g, (d) => AR.indexOf(d))
    .replace(/\D/g, '');

const inputStyle = { ...field, background: T.surface2, textAlign: 'right' };

function Label({ children }) {
  return <span style={{ fontSize: 13, fontWeight: 700, color: T.text }}>{children}</span>;
}

export default function DriverApplyForm() {
  const [form, setForm] = useState({
    national_id: '',
    license_number: '',
    vehicle_model: '',
  });
  const [plate, setPlate] = useState(EMPTY_PLATE);
  const [colorChoice, setColorChoice] = useState('');
  const [colorOther, setColorOther] = useState('');
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));
  const color = colorChoice === OTHER ? colorOther.trim() : colorChoice;

  async function submit(e) {
    e.preventDefault();

    if (!isPlateComplete(plate)) {
      return setError('پلاک را کامل وارد کن.');
    }

    const body = {
      national_id: normalizePhone(form.national_id),
      license_number: normalizePhone(form.license_number),
      vehicle_plate: plateToString(plate),
      vehicle_model: form.vehicle_model,
      vehicle_color: color,
    };

    if (Object.values(body).some((v) => !String(v).trim())) {
      return setError('همه‌ی فیلدها الزامی است.');
    }
    if (!/^\d{10}$/.test(body.national_id)) {
      return setError('کد ملی باید دقیقاً ۱۰ رقم باشد.');
    }

    setError('');
    setLoading(true);
    try {
      await applyForDriver(body);
      setDone(true);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  if (done) {
    return (
      <div
        style={{
          ...card,
          background: 'rgba(34,197,94,.08)',
          border: `1px solid ${T.success}55`,
          justifyItems: 'center',
          textAlign: 'center',
          gap: 8,
          padding: 24,
        }}
      >
        <div
          style={{
            width: 48,
            height: 48,
            borderRadius: '50%',
            background: 'rgba(34,197,94,.18)',
            color: '#4ADE80',
            display: 'grid',
            placeItems: 'center',
          }}
        >
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor"
            strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="20 6 9 17 4 12" />
          </svg>
        </div>
        <b style={{ fontSize: 17 }}>درخواست شما ثبت شد.</b>
        <span style={{ fontSize: 13, color: T.textSecondary, lineHeight: 1.8 }}>
          بعد از بررسی و تأیید مدیر، پنل راننده برای شما فعال می‌شود.
        </span>
      </div>
    );
  }

  return (
    <form onSubmit={submit} style={{ ...card, gap: 16, padding: 18 }}>
      <div style={{ display: 'grid', gap: 2 }}>
        <b style={{ fontSize: 17 }}>می‌خواهی راننده شوی؟</b>
        <span style={{ fontSize: 13, color: T.textSecondary, lineHeight: 1.8 }}>
          مشخصات خودت و خودرو را وارد کن تا برای بررسی ارسال شود.
        </span>
      </div>

      <label style={{ display: 'grid', gap: 6 }}>
        <Label>کد ملی</Label>
        <input
          dir="ltr"
          inputMode="numeric"
          maxLength={10}
          placeholder="کد ملی"
          value={form.national_id}
          onChange={(e) => set('national_id', digits(e.target.value).slice(0, 10))}
          style={inputStyle}
        />
      </label>

      <label style={{ display: 'grid', gap: 6 }}>
        <Label>شماره گواهینامه</Label>
        <input
          dir="ltr"
          inputMode="numeric"
          placeholder="شماره گواهینامه"
          value={form.license_number}
          onChange={(e) => set('license_number', digits(e.target.value))}
          style={inputStyle}
        />
      </label>

      <div style={{ display: 'grid', gap: 8 }}>
        <Label>پلاک خودرو</Label>
        <div
          style={{
            background: T.surface2,
            border: `1px solid ${T.border}`,
            borderRadius: 14,
            padding: '16px 10px',
          }}
        >
          <PlateInput value={plate} onChange={setPlate} />
        </div>
      </div>

      <label style={{ display: 'grid', gap: 6 }}>
        <Label>مدل خودرو</Label>
        <input
          placeholder="مثلاً پژو ۲۰۷ پانوراما"
          value={form.vehicle_model}
          onChange={(e) => set('vehicle_model', e.target.value)}
          style={inputStyle}
        />
      </label>

      <div style={{ display: 'grid', gap: 8 }}>
        <Label>رنگ خودرو</Label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {[...COLORS, { name: OTHER }].map((c) => {
            const on = colorChoice === c.name;
            return (
              <button
                key={c.name}
                type="button"
                onClick={() => setColorChoice(c.name)}
                aria-pressed={on}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 8,
                  height: 40,
                  padding: '0 14px',
                  borderRadius: 12,
                  fontFamily: 'inherit',
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: 'pointer',
                  color: on ? '#fff' : T.textSecondary,
                  background: on ? T.primary : T.surface2,
                  border: `1px solid ${on ? T.primary : T.border}`,
                  transition: 'background .15s',
                }}
              >
                {c.hex && (
                  <span
                    style={{
                      width: 14,
                      height: 14,
                      borderRadius: '50%',
                      background: c.hex,
                      border: '1px solid rgba(255,255,255,.35)',
                    }}
                  />
                )}
                {c.name}
              </button>
            );
          })}
        </div>

        {colorChoice === OTHER && (
          <input
            placeholder="رنگ خودرو را بنویس"
            value={colorOther}
            onChange={(e) => setColorOther(e.target.value)}
            style={{ ...inputStyle, textAlign: 'right' }}
          />
        )}
      </div>

      {error && (
        <div
          role="alert"
          style={{
            background: 'rgba(239,68,68,.1)',
            border: `1px solid ${T.danger}55`,
            color: '#FCA5A5',
            borderRadius: 12,
            padding: '10px 12px',
            fontSize: 13,
            lineHeight: 1.7,
          }}
        >
          {error}
        </div>
      )}

      <button type="submit" disabled={loading} style={btn(T.primary, '#fff', loading)}>
        {loading ? 'در حال ارسال...' : 'ثبت درخواست راننده شدن'}
      </button>
    </form>
  );
}