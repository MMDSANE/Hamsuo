import { T, num, toman } from '../common/ui';
import PayButton from './PayButton';

const dateText = (iso) => {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleString('fa-IR', { dateStyle: 'medium', timeStyle: 'short' });
  } catch {
    return '';
  }
};

const METHOD = { card: 'آنلاین (کارت)', wallet: 'کیف پول', cash: 'نقدی' };

export const methodLabel = (m) => METHOD[m] || 'آنلاین';

function Shell({ tone, children }) {
  return (
    <div
      style={{
        background: `${tone}12`,
        border: `1px solid ${tone}44`,
        borderRadius: 14,
        padding: '12px 14px',
        display: 'grid',
        gap: 8,
      }}
    >
      {children}
    </div>
  );
}

/**
 * وضعیت پرداخت «خودِ مسافر» در صفحه‌ی سفر فعال.
 * وضعیت (paid/unpaid/pending) و مبلغ فقط از Backend می‌آید؛ مخفی کردن دکمه
 * در فرانت تکیه‌گاه امنیتی نیست و Backend پرداخت تکراری را رد می‌کند.
 */
export default function PaymentPanel({ trip }) {
  const payment = trip.payment;
  if (!payment) return null;

  const amount = toman(payment.amount);

  if (payment.is_paid) {
    return (
      <Shell tone={T.success}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
          <b style={{ color: T.success, fontSize: 14 }}>✓ هزینه‌ی سفر پرداخت شد</b>
          <b style={{ color: T.text, fontSize: 15 }}>{toman(payment.paid_amount)}</b>
        </div>
        <span style={{ fontSize: 12, color: T.textSecondary, lineHeight: 1.7 }}>
          {methodLabel(payment.method)}
          {payment.paid_at ? ` · ${dateText(payment.paid_at)}` : ''}
          {payment.ref_id ? ` · کد پیگیری ${num(payment.ref_id, { useGrouping: false })}` : ''}
          <br />
          راننده از پرداخت شما مطلع شده است؛ نیازی به پرداخت دوباره نیست.
        </span>
      </Shell>
    );
  }

  const canPay = trip.status === 'ongoing' || trip.status === 'completed';

  return (
    <Shell tone={T.warning}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
        <span style={{ fontSize: 13, color: T.textSecondary }}>سهم شما از هزینه‌ی سفر</span>
        <b style={{ fontSize: 18, color: T.text }}>{amount}</b>
      </div>

      {payment.status === 'pending' && (
        <span style={{ fontSize: 12, color: T.warning, lineHeight: 1.7 }}>
          پرداخت قبلی هنوز تأیید نشده است. اگر مبلغ از حسابت کسر شده، چند لحظه صبر کن؛ در غیر این صورت می‌توانی دوباره پرداخت کنی.
        </span>
      )}

      {canPay ? (
        <PayButton tripId={trip.id} />
      ) : (
        <span style={{ fontSize: 12.5, color: T.textSecondary, lineHeight: 1.7 }}>
          پرداخت آنلاین از لحظه‌ی شروع سفر امکان‌پذیر است؛ نیازی نیست تا پایان مسیر صبر کنی.
        </span>
      )}
    </Shell>
  );
}
