import { T, num, toman } from '../common/ui';
import { methodLabel } from './PaymentPanel';

const STATUS = {
  paid: { label: 'پرداخت‌شده', color: T.success },
  pending: { label: 'در انتظار تأیید', color: T.warning },
  unpaid: { label: 'پرداخت‌نشده', color: T.danger },
};

const timeText = (iso) => {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleTimeString('fa-IR', { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
};

function Tile({ label, value, tone }) {
  return (
    <div
      style={{
        background: T.surface2,
        border: `1px solid ${T.border}`,
        borderRadius: 12,
        padding: '8px 10px',
        display: 'grid',
        gap: 2,
        minWidth: 0,
      }}
    >
      <span style={{ fontSize: 11.5, color: T.textSecondary }}>{label}</span>
      <b style={{ fontSize: 14, color: tone || T.text, overflowWrap: 'anywhere' }}>{value}</b>
    </div>
  );
}

/**
 * وضعیت مالی همه‌ی مسافران برای راننده (از Backend؛ بدون نیاز به رفرش با
 * رویداد payment.paid به‌روز می‌شود). مبلغ هر مسافر مستقل است و تقسیم نمی‌شود.
 */
export default function DriverFinance({ finance }) {
  if (!finance || !finance.passengers?.length) return null;

  const rows = finance.passengers;

  return (
    <section
      aria-label="وضعیت مالی سفر"
      style={{
        background: T.surface2,
        border: `1px solid ${T.border}`,
        borderRadius: 14,
        padding: 12,
        display: 'grid',
        gap: 10,
      }}
    >
      <b style={{ fontSize: 14, color: T.text }}>وضعیت مالی سفر</b>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 8 }}>
        <Tile label="مبلغ کل سفر" value={toman(finance.total)} />
        <Tile label="مجموع پرداخت‌شده" value={toman(finance.paid_total)} tone={T.success} />
        <Tile
          label="مجموع پرداخت‌نشده"
          value={toman(finance.unpaid_total)}
          tone={Number(finance.unpaid_total) > 0 ? T.warning : T.text}
        />
        <Tile
          label="پرداخت‌کننده / نکرده"
          value={`${num(finance.paid_count)} / ${num(finance.unpaid_count)} نفر`}
        />
      </div>

      <div style={{ display: 'grid', gap: 8 }}>
        {rows.map((r, i) => {
          const st = STATUS[r.status] || STATUS.unpaid;

          return (
            <div
              key={r.passenger_id}
              style={{
                background: T.surface,
                border: `1px solid ${r.is_paid ? `${T.success}44` : T.border}`,
                borderRadius: 12,
                padding: '10px 12px',
                display: 'grid',
                gap: 6,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                <b style={{ fontSize: 14, color: T.text, minWidth: 0, overflowWrap: 'anywhere' }}>
                  {r.name || `مسافر ${num(i + 1)}`}
                </b>
                <span
                  style={{
                    background: `${st.color}1f`,
                    color: st.color,
                    borderRadius: 999,
                    padding: '2px 10px',
                    fontSize: 12,
                    fontWeight: 700,
                    whiteSpace: 'nowrap',
                  }}
                >
                  {st.label}
                </span>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 6, fontSize: 12 }}>
                <span style={{ color: T.textSecondary }}>
                  مبلغ سفر
                  <br />
                  <b style={{ color: T.text }}>{toman(r.amount)}</b>
                </span>
                <span style={{ color: T.textSecondary }}>
                  پرداخت‌شده
                  <br />
                  <b style={{ color: T.text }}>{toman(r.paid_amount)}</b>
                </span>
                <span style={{ color: T.textSecondary }}>
                  باقی‌مانده
                  <br />
                  <b style={{ color: Number(r.remaining) > 0 ? T.warning : T.text }}>{toman(r.remaining)}</b>
                </span>
              </div>

              {r.is_paid ? (
                <span style={{ fontSize: 12, color: T.success, lineHeight: 1.7 }}>
                  {methodLabel(r.method)}
                  {r.paid_at ? ` · ${timeText(r.paid_at)}` : ''} — از این مسافر مبلغی دریافت نکنید.
                </span>
              ) : (
                <span style={{ fontSize: 12, color: T.textSecondary, lineHeight: 1.7 }}>
                  بدهی این مسافر: <b style={{ color: T.warning }}>{toman(r.remaining)}</b>
                </span>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
