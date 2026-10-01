import { useCallback, useEffect, useState } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { getMyIntent } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import IntentCreateFlow from '../../components/driver/IntentCreateFlow';
import IntentWaiting from '../../components/driver/IntentWaiting';
import { btn, page } from '../../components/common/ui';

export default function DriverHome() {
  const logout = useAuthStore((s) => s.logout);
  const [loading, setLoading] = useState(true);
  const [intent, setIntent] = useState(null);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setIntent(await getMyIntent());
    } catch (e) {
      if (e.response?.status === 404) setIntent(null);
      else setError(getErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div dir="rtl" style={page}>
      <h2 style={{ margin: 0 }}>پنل راننده</h2>

      {notice && <div style={{ background: '#fef3c7', color: '#92400e', padding: 10, borderRadius: 10 }}>{notice}</div>}
      {error && (
        <div role="alert" style={{ color: 'crimson' }}>
          {error} <button onClick={load}>تلاش دوباره</button>
        </div>
      )}

      {loading ? (
        <p>در حال بارگذاری...</p>
      ) : intent ? (
        <IntentWaiting
          intent={intent}
          onUpdate={setIntent}
          onGone={(msg) => {
            setNotice(msg);
            setIntent(null);
          }}
        />
      ) : (
        <IntentCreateFlow
          onCreated={(created) => {
            setNotice('');
            setIntent(created);
          }}
        />
      )}

      <button onClick={logout} style={btn('#e2e8f0', '#111')}>خروج</button>
    </div>
  );
}