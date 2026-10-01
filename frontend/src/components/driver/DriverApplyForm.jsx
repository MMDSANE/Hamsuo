import { useState } from 'react';
import { applyForDriver } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import { normalizePhone } from '../../utils/phone';
import { btn, card, field } from '../common/ui';

const FIELDS = [
  { name: 'national_id', label: 'کد ملی', ltr: true },
  { name: 'license_number', label: 'شماره گواهینامه', ltr: true },
  { name: 'vehicle_plate', label: 'پلاک خودرو' },
  { name: 'vehicle_model', label: 'مدل خودرو' },
  { name: 'vehicle_color', label: 'رنگ خودرو' },
];

export default function DriverApplyForm() {
  const [form, setForm] = useState({
    national_id: '',
    license_number: '',
    vehicle_plate: '',
    vehicle_model: '',
    vehicle_color: '',
  });
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function submit(e) {
    e.preventDefault();
    const body = {
      ...form,
      national_id: normalizePhone(form.national_id),
      license_number: normalizePhone(form.license_number),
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
      <div style={card}>
        <b>درخواست شما ثبت شد.</b>
        <span>بعد از بررسی و تأیید مدیر، پنل راننده برای شما فعال می‌شود.</span>
      </div>
    );
  }

  return (
    <form onSubmit={submit} style={card}>
      <b>می‌خواهی راننده شوی؟</b>
      {FIELDS.map((f) => (
        <input
          key={f.name}
          dir={f.ltr ? 'ltr' : 'rtl'}
          placeholder={f.label}
          value={form[f.name]}
          onChange={(e) => set(f.name, e.target.value)}
          style={field}
        />
      ))}
      {error && <span role="alert" style={{ color: 'crimson' }}>{error}</span>}
      <button disabled={loading} style={btn('#2563eb', '#fff', loading)}>
        {loading ? '...' : 'ثبت درخواست راننده شدن'}
      </button>
    </form>
  );
}