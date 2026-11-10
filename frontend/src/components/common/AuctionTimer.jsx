import { T, num } from './ui';
import { formatClock, useJoinCountdown } from './JoinWindow';

const CSS = `
@keyframes at-pulse{0%,100%{box-shadow:0 0 0 0 rgba(245,158,11,.35)}50%{box-shadow:0 0 0 6px rgba(245,158,11,0)}}
@keyframes at-pulse-red{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.4)}50%{box-shadow:0 0 0 6px rgba(239,68,68,0)}}
.at-urgent{animation:at-pulse 1.8s ease-in-out infinite}
.at-critical{animation:at-pulse-red 1.1s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){.at-urgent,.at-critical{animation:none}}
`;

const CRITICAL_SECONDS = 60;

/**
 * تایمر «انقضای حراج عادی» — کاملاً جدا از تایمر «انتظار برای همسفر».
 * زمان از expires_at ثبت‌شده در Backend و ساعت سرور (server_time) محاسبه
 * می‌شود؛ پس برای راننده و مسافر یکسان است و با رفرش ریست نمی‌شود.
 *
 * companions > 0 → حالت فوری: رنگ هشدار و پیام «فرصت انتخاب رو به پایان است».
 * compact → نسخه‌ی کم‌حجم (برای راننده / کارت‌های کوچک).
 */
export default function AuctionTimer({
  expiresAt,
  serverTime,
  companions = 0,
  label = 'زمان باقی‌مانده تا پایان حراج',
  compact = false,
  onEnd,
}) {
  const left = useJoinCountdown(expiresAt ?? null, serverTime ?? null, onEnd);

  if (left === null) return null;

  const urgent = companions > 0 && left > 0;
  const critical = left > 0 && left <= CRITICAL_SECONDS && (urgent || left <= 30);

  const tone = critical ? T.danger : urgent ? T.warning : T.accent;
  const bg = critical
    ? 'rgba(239,68,68,.12)'
    : urgent
      ? 'rgba(245,158,11,.12)'
      : 'rgba(6,182,212,.07)';

  return (
    <div
      role="timer"
      aria-live="off"
      className={critical ? 'at-critical' : urgent ? 'at-urgent' : undefined}
      style={{
        background: bg,
        border: `1px solid ${tone}55`,
        borderRadius: 12,
        padding: compact ? '8px 10px' : '10px 12px',
        display: 'grid',
        gap: 4,
      }}
    >
      <style>{CSS}</style>

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 10,
        }}
      >
        <span style={{ fontSize: 12.5, color: T.textSecondary }}>{label}</span>

        <b
          dir="ltr"
          aria-label={`${num(left)} ثانیه`}
          style={{
            fontSize: urgent ? 20 : 17,
            color: left === 0 ? T.textMuted : tone,
            fontVariantNumeric: 'tabular-nums',
          }}
        >
          {left === 0 ? '۰۰:۰۰' : formatClock(left)}
        </b>
      </div>

      {urgent && (
        <span style={{ fontSize: 12.5, color: tone, lineHeight: 1.7 }}>
          {left === 0
            ? 'مهلت این حراج تمام شد.'
            : 'فرصت انتخاب این راننده رو به پایان است.'}
        </span>
      )}
    </div>
  );
}
