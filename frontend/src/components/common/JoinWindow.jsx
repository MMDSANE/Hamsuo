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

  return { multi, count, capacity, left, open };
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