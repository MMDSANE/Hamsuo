import { useEffect } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { connect, disconnect } from '../../services/realtime/socket';

// بعد از لاگین وصل می‌شود، بعد از خروج قطع؛ با تغییر نقش (مثلاً مسافر ← راننده) دوباره وصل می‌شود
export default function RealtimeBridge() {
  const access = useAuthStore((s) => s.access);
  const role = useAuthStore((s) => s.role);

  useEffect(() => {
    if (access) connect(access, role || '');
    else disconnect();
  }, [access, role]);

  return null;
}