import { useState } from 'react';
import { getMyIntent, cancelIntent } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import { btn, card, toman } from '../common/ui';

export default function IntentWaiting({ intent, onUpdate, onGone }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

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
    try {
      await cancelIntent();
      onGone('مسیر لغو شد.');
    } catch (e) {
      setError(getErrorMessage(e));
      setBusy(false);
    }
  }

  return (
    <div style={card}>
      <b>در انتظار مسافر...</b>
      <div>وضعیت: <span dir="ltr">{intent.status}</span></div>
      {intent.discount_percent != null && <div>تخفیف: {Number(intent.discount_percent)}٪</div>}
      {intent.final_price != null && <div>قیمت نهایی برای مسافر: {toman(intent.final_price)}</div>}
      {error && <span role="alert" style={{ color: 'crimson' }}>{error}</span>}
      <button onClick={refresh} disabled={busy} style={btn('#2563eb', '#fff', busy)}>بروزرسانی وضعیت</button>
      <button onClick={cancel} disabled={busy} style={btn('#dc2626', '#fff', busy)}>لغو مسیر</button>
    </div>
  );
}