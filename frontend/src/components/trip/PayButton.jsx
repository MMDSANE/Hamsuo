import { useState } from 'react';
import { startPayment } from '../../services/settlement/paymentApi';
import { getErrorMessage } from '../../services/api/client';
import { T, btn } from '../common/ui';

export default function PayButton({ tripId }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function pay() {
    setBusy(true);
    setError('');
    try {
      const { payment_url } = await startPayment(tripId);
      try { sessionStorage.setItem('hamsuo:payTrip', tripId); } catch { /* ignore */ }
      window.location.assign(payment_url); // انتقال به درگاه زرین‌پال
    } catch (e) {
      setError(getErrorMessage(e));
      setBusy(false);
    }
  }

  return (
    <div style={{ display: 'grid', gap: 8 }}>
      <button onClick={pay} disabled={busy} style={{ ...btn(T.success ?? '#22c55e', '#fff', busy), width: '100%' }}>
        {busy ? 'در حال انتقال به درگاه...' : 'پرداخت آنلاین'}
      </button>
      {error && <span style={{ color: T.danger, fontSize: 13 }}>{error}</span>}
    </div>
  );
}