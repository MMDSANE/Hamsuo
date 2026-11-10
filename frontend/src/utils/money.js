// تنها نقطه‌ی قالب‌بندی مبلغ در کل فرانت‌اند.
//
// واحد پول داخلی Hamsuo «تومان» است و API هم تومان می‌دهد؛ فرانت‌اند هیچ‌وقت
// ریال↔تومان تبدیل نمی‌کند (تنها تبدیل ×۱۰ سمت Backend و فقط هنگام ارتباط با
// درگاه انجام می‌شود). خروجی نمونه: «۲۰۰٬۰۰۰ تومان»
export function formatToman(value) {
  if (value === null || value === undefined || value === '') return '—';
  const n = Number(value);
  if (!Number.isFinite(n)) return '—';
  return `${Math.round(n).toLocaleString('fa-IR')} تومان`;
}
