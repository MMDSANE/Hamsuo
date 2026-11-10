import { useEffect, useState } from 'react';
import { useRealtimeEvent } from '../../hooks/useRealtime';
import { T, FONT, num, toman } from '../common/ui';

/**
 * اعلان پرداخت موفق برای راننده (رویداد payment.paid از Backend).
 * فقط بعد از تأیید قطعی پرداخت در سرور می‌آید؛ کلیک مسافر روی «پرداخت»
 * یا پرداخت لغوشده هیچ اعلانی تولید نمی‌کند.
 */
export default function PaymentToast() {
  const [items, setItems] = useState([]);

  useRealtimeEvent('payment.paid', (p) => {
    const id = `${p.passenger_id}-${p.paid_at || Date.now()}`;

    setItems((prev) => (prev.some((i) => i.id === id) ? prev : [...prev, { id, ...p }]));
    window.dispatchEvent(new Event('hamsuo:refresh-trip'));
  });

  useEffect(() => {
    if (!items.length) return undefined;
    const t = setTimeout(() => setItems((prev) => prev.slice(1)), 12000);
    return () => clearTimeout(t);
  }, [items]);

  if (!items.length) return null;

  return (
    <div
      dir="rtl"
      aria-live="assertive"
      role="status"
      style={{
        position: 'fixed',
        top: 'calc(10px + env(safe-area-inset-top, 0px))',
        insetInline: 10,
        zIndex: 10000,
        display: 'grid',
        gap: 8,
        justifyItems: 'center',
        pointerEvents: 'none',
        fontFamily: FONT,
      }}
    >
      {items.map((n) => (
        <div
          key={n.id}
          style={{
            pointerEvents: 'auto',
            width: '100%',
            maxWidth: 440,
            boxSizing: 'border-box',
            background: '#052e1a',
            border: `1px solid ${T.success}88`,
            color: '#D1FAE5',
            borderRadius: 14,
            padding: '12px 14px',
            display: 'flex',
            gap: 10,
            alignItems: 'flex-start',
            boxShadow: '0 10px 30px rgba(0,0,0,.45)',
          }}
        >
          <span style={{ fontSize: 20, lineHeight: 1 }}>✓</span>

          <div style={{ display: 'grid', gap: 4, flex: 1, minWidth: 0 }}>
            <b style={{ fontSize: 14 }}>پرداخت آنلاین انجام شد</b>
            <span style={{ fontSize: 13, lineHeight: 1.8 }}>{n.message}</span>
            {n.amount != null && (
              <span style={{ fontSize: 12.5, opacity: 0.85 }}>
                مبلغ پرداخت‌شده: {toman(n.amount)}
              </span>
            )}
          </div>

          <button
            type="button"
            aria-label="بستن اعلان"
            onClick={() => setItems((prev) => prev.filter((i) => i.id !== n.id))}
            style={{
              background: 'transparent',
              border: 0,
              color: '#D1FAE5',
              cursor: 'pointer',
              fontSize: 18,
              lineHeight: 1,
              padding: 2,
            }}
          >
            ×
          </button>
        </div>
      ))}

      {items.length > 1 && (
        <span style={{ fontSize: 11, color: T.textSecondary }}>
          {num(items.length)} اعلان
        </span>
      )}
    </div>
  );
}
