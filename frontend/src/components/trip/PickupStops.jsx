import { T, num } from '../common/ui';

const ORDINAL = ['اول', 'دوم', 'سوم', 'چهارم', 'پنجم', 'ششم', 'هفتم', 'هشتم'];

export const ordinal = (n) => ORDINAL[n - 1] || num(n);

/**
 * ترتیب سوار کردن مسافران (راننده). ترتیب و «توقف بعدی» را Backend تعیین
 * می‌کند؛ این‌جا فقط نمایش است. مقصد هیچ مسافری در این لیست نیست.
 */
export default function PickupStops({ stops, names = {} }) {
  if (!stops || stops.length < 2) return null;

  return (
    <section
      aria-label="ترتیب سوار کردن مسافران"
      style={{
        background: T.surface2,
        border: `1px solid ${T.border}`,
        borderRadius: 14,
        padding: 12,
        display: 'grid',
        gap: 8,
      }}
    >
      <b style={{ fontSize: 14, color: T.text }}>ترتیب سوار کردن مسافران</b>

      <ol style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: 6 }}>
        {stops.map((s) => {
          const done = s.status !== 'booked';
          const tone = done ? T.success : s.is_next ? T.warning : T.textMuted;

          return (
            <li
              key={s.passenger_id}
              aria-current={s.is_next ? 'step' : undefined}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                background: s.is_next ? 'rgba(245,158,11,.10)' : T.surface,
                border: `1px solid ${s.is_next ? `${T.warning}66` : T.border}`,
                borderRadius: 12,
                padding: '8px 10px',
              }}
            >
              <span
                style={{
                  width: 26,
                  height: 26,
                  borderRadius: '50%',
                  display: 'grid',
                  placeItems: 'center',
                  fontSize: 13,
                  fontWeight: 800,
                  flex: 'none',
                  color: '#fff',
                  background: tone,
                }}
              >
                {done ? '✓' : num(s.order)}
              </span>

              <span style={{ flex: 1, minWidth: 0, fontSize: 13.5, color: T.text }}>
                مسافر {ordinal(s.order)}
                {names[s.passenger_id] ? ` · ${names[s.passenger_id]}` : ''}
              </span>

              <span style={{ fontSize: 12, color: tone, whiteSpace: 'nowrap', fontWeight: 700 }}>
                {done
                  ? 'سوار شد'
                  : s.is_next
                    ? s.distance_m != null
                      ? `بعدی · ${num(Math.max(1, Math.round(s.distance_m / 100) / 10), { maximumFractionDigits: 1 })} کیلومتر`
                      : 'مقصد فعلی'
                    : 'در صف'}
              </span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
