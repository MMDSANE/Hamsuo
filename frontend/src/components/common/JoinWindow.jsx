import { useEffect, useRef, useState } from 'react';
import { T, num } from './ui';

const two = { minimumIntegerDigits: 2 };

export const formatClock = (s) =>
  `${num(Math.floor(s / 60), two)}:${num(s % 60, two)}`;

// ثانیه‌های باقی‌مانده بر اساس ساعت سرور (نه ساعت دستگاه).
// null = تایمری وجود ندارد، 0 = تمام شد.
export function useJoinCountdown(joiningUntil, serverTime, onEnd) {
  const [left, setLeft] = useState(null);
  const endRef = useRef(onEnd);

  useEffect(() => {
    endRef.current = onEnd;
  });

  useEffect(() => {
    const until = joiningUntil ? Date.parse(joiningUntil) : NaN;

    if (Number.isNaN(until)) {
      setLeft(null);
      return undefined;
    }

    const offset = serverTime ? Date.parse(serverTime) - Date.now() : 0;
    const tick = () =>
      Math.max(0, Math.ceil((until - (Date.now() + offset)) / 1000));

    let s = tick();
    setLeft(s);

    if (s === 0) {
      endRef.current?.();
      return undefined;
    }

    const id = setInterval(() => {
      s = tick();
      setLeft(s);

      if (s === 0) {
        clearInterval(id);
        endRef.current?.();
      }
    }, 1000);

    return () => clearInterval(id);
  }, [joiningUntil, serverTime]);

  return left;
}

// src: هر آبجکتی که passenger_count / passenger_capacity /
// joining_until / server_time دارد (match، Trip یا payload رویداد).
export function useJoinState(src, onEnd) {
  const count = Number(src?.passenger_count ?? 0);
  const capacity = Number(src?.passenger_capacity ?? 1);
  const left = useJoinCountdown(
    src?.joining_until ?? null,
    src?.server_time ?? null,
    onEnd
  );

  // سفر تک‌مسافره یا هنوز بدون مسافر: هیچ شمارنده‌ای نشان داده نمی‌شود
  const multi = capacity > 1 && count > 0;
  const open = multi && left !== null && left > 0 && count < capacity;

  // راننده شرایط پذیرش همسفر را دارد (تعیین‌شده توسط Backend)، حتی اگر
  // هنوز مسافری انتخابش نکرده باشد
  const eligible = Boolean(src?.multi_eligible) && capacity > 1;

  return { multi, count, capacity, left, open, eligible };
}

const small = { fontSize: 12, color: T.textSecondary, lineHeight: 1.7 };

export default function JoinInfo({ join, hint, closedNote }) {
  if (!join?.multi) return null;

  const { count, capacity, left, open } = join;
  const urgent = open && left <= 10;

  return (
    <div
      style={{
        background: 'rgba(6,182,212,.08)',
        border: `1px solid ${T.accent}44`,
        borderRadius: 12,
        padding: '10px 12px',
        display: 'grid',
        gap: 6,
      }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 10,
        }}
      >
        <span aria-live="polite" style={{ fontSize: 13, color: T.text }}>
          مسافران:{' '}
          <b>
            {num(count)} از {num(capacity)} نفر
          </b>
        </span>

        {open && (
          <span
            style={{
              fontSize: 13,
              color: urgent ? T.warning : T.text,
            }}
          >
            فرصت پیوستن:{' '}
            <b dir="ltr" style={{ fontSize: 15 }}>
              {formatClock(left)}
            </b>
          </span>
        )}
      </div>

      {open && hint && <span style={small}>{hint}</span>}

      {!open && closedNote && (
        <span style={{ ...small, color: T.warning }}>{closedNote}</span>
      )}
    </div>
  );
}

/**
 * وضعیت همسفرها کنار هر راننده (کارت پیشنهاد مسافر):
 *   هنوز مسافری ندارد ولی ظرفیت دارد → «ممکن است مسافر دیگری هم به این سفر بپیوندد»
 *   یک نفر → «۱ همسفر»، دو نفر → «۲ همسفر» ...
 * تعداد همیشه از Backend (passenger_count) است، نه حدس فرانت.
 */
export function CompanionLine({ join }) {
  if (!join) return null;

  const { count, eligible, open, left, capacity } = join;

  if (count > 0) {
    return (
      <div style={{ display: 'grid', gap: 4 }}>
        <span
          aria-live="polite"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
            fontSize: 13,
            color: T.text,
            fontWeight: 700,
          }}
        >
          <UsersGlyph color={T.accent} />
          {num(count)} همسفر
          <span style={{ color: T.textMuted, fontWeight: 500 }}>
            (ظرفیت {num(capacity)} نفر)
          </span>
        </span>

        {open && (
          <span style={{ fontSize: 12, color: left <= 10 ? T.warning : T.textSecondary }}>
            فرصت پیوستن به این سفر:{' '}
            <b dir="ltr" style={{ fontVariantNumeric: 'tabular-nums' }}>
              {formatClock(left)}
            </b>
          </span>
        )}
      </div>
    );
  }

  if (eligible) {
    return (
      <span
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 6,
          fontSize: 12.5,
          color: T.textSecondary,
          lineHeight: 1.7,
        }}
      >
        <UsersGlyph color={T.textMuted} />
        ممکن است مسافر دیگری هم به این سفر بپیوندد
      </span>
    );
  }

  return null;
}

function UsersGlyph({ color }) {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke={color}
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
      <path d="M16 3.13a4 4 0 0 1 0 7.75" />
    </svg>
  );
}
