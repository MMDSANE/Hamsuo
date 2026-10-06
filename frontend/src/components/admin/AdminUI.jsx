import { useState } from 'react';
import {
  AlertCircle, Inbox, RefreshCw, Loader2,
  ChevronRight, ChevronLeft, Check, X, Info
} from 'lucide-react';
import { T, FONT } from '../common/ui';

const CSS = `
@keyframes ad-badge-in {
  from { opacity: 0; transform: scale(0.85); }
  to { opacity: 1; transform: scale(1); }
}
@keyframes ad-spin {
  to { transform: rotate(360deg); }
}
@keyframes ad-fade-in {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
.ad-badge-anim { animation: ad-badge-in 0.25s cubic-bezier(0.34, 1.56, 0.64, 1) both; }
.ad-spin { animation: ad-spin 0.8s linear infinite; }
.ad-fade-in { animation: ad-fade-in 0.3s ease both; }

.ad-tbl-row { transition: background 0.15s ease; }
.ad-tbl-row:hover { background: ${`${T.text}06`}; }

.ad-input:focus {
  border-color: ${T.primary} !important;
  box-shadow: 0 0 0 3px ${`${T.primary}20`} !important;
  outline: none;
}
.ad-input.has-error {
  border-color: ${T.danger} !important;
}
.ad-input.has-error:focus {
  box-shadow: 0 0 0 3px ${`${T.danger}20`} !important;
}

@media (prefers-reduced-motion: reduce) {
  .ad-badge-anim, .ad-spin, .ad-fade-in { animation: none; }
}
`;

export const fmtDate = (v) => {
  if (!v) return '—';
  try {
    return new Date(v).toLocaleString('fa-IR', { dateStyle: 'medium', timeStyle: 'short' });
  } catch {
    return String(v);
  }
};

const TONES = {
  success: T.success,
  danger: T.danger,
  warning: T.warning,
  info: T.accent,
  neutral: T.textSecondary,
};

export function Badge({ tone = 'neutral', children, icon: Icon, dot = false }) {
  const c = TONES[tone] || TONES.neutral;
  return (
    <>
      <style>{CSS}</style>
      <span
        className="ad-badge-anim"
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 5,
          padding: '3px 10px',
          borderRadius: 8,
          fontSize: 11.5,
          fontWeight: 700,
          whiteSpace: 'nowrap',
          background: `${c}18`,
          color: c,
          border: `1px solid ${c}40`,
          letterSpacing: 0.2,
        }}
      >
        {dot && (
          <span style={{
            width: 6, height: 6, borderRadius: '50%',
            background: c,
            boxShadow: `0 0 6px ${c}`,
          }} />
        )}
        {Icon && <Icon size={12} strokeWidth={2.5} />}
        {children}
      </span>
    </>
  );
}

export const miniBtn = (bg = T.primary, color = '#fff', disabled = false, variant = 'solid') => {
  const base = {
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    padding: '8px 14px',
    borderRadius: 9,
    border: 0,
    fontSize: 12.5,
    fontWeight: 600,
    fontFamily: FONT,
    cursor: disabled ? 'not-allowed' : 'pointer',
    opacity: disabled ? 0.5 : 1,
    transition: 'all 0.15s ease',
    whiteSpace: 'nowrap',
  };

  if (variant === 'ghost') {
    return {
      ...base,
      background: 'transparent',
      color: bg === T.primary ? T.primary : bg,
      border: 'none',
    };
  }
  if (variant === 'outline') {
    const c = bg === T.primary ? T.primary : bg;
    return {
      ...base,
      background: 'transparent',
      color: c,
      border: `1px solid ${c}50`,
    };
  }
  return {
    ...base,
    background: bg,
    color,
  };
};

export const inputStyle = {
  padding: '9px 13px',
  borderRadius: 10,
  border: `1px solid ${T.border}`,
  background: T.surface,
  color: T.text,
  fontFamily: FONT,
  fontSize: 13,
  transition: 'all 0.15s ease',
  width: '100%',
};

export function Input({ label, error, icon: Icon, rightElement, ...props }) {
  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 6 }}>
        {label && (
          <label style={{ fontSize: 12, fontWeight: 600, color: T.textSecondary }}>
            {label}
          </label>
        )}
        <div style={{ position: 'relative' }}>
          {Icon && (
            <Icon
              size={15}
              style={{
                position: 'absolute', right: 12, top: '50%',
                transform: 'translateY(-50%)', color: T.textSecondary,
                pointerEvents: 'none',
              }}
            />
          )}
          <input
            {...props}
            className={`ad-input ${error ? 'has-error' : ''}`}
            style={{
              ...inputStyle,
              paddingRight: Icon ? 38 : 13,
              ...(props.style || {}),
            }}
          />
          {rightElement && (
            <div style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)' }}>
              {rightElement}
            </div>
          )}
        </div>
        {error && (
          <span style={{ fontSize: 11.5, color: T.danger, display: 'flex', alignItems: 'center', gap: 4 }}>
            <AlertCircle size={12} />
            {error}
          </span>
        )}
      </div>
    </>
  );
}

export const tbl = {
  wrap: {
    overflowX: 'auto',
    border: `1px solid ${T.border}`,
    borderRadius: 14,
    background: T.surface,
  },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: 13, minWidth: 680 },
  th: {
    textAlign: 'right',
    padding: '12px 14px',
    color: T.textSecondary,
    fontWeight: 600,
    fontSize: 11.5,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    borderBottom: `1px solid ${T.border}`,
    background: `${T.bg}60`,
    whiteSpace: 'nowrap',
    position: 'sticky',
    top: 0,
    zIndex: 1,
  },
  td: {
    padding: '12px 14px',
    borderBottom: `1px solid ${T.border}`,
    verticalAlign: 'middle',
  },
  row: { className: 'ad-tbl-row' },
};

export const APP_STATUS = {
  pending: { tone: 'warning', label: 'در انتظار بررسی' },
  approved: { tone: 'success', label: 'تأیید شده' },
  rejected: { tone: 'danger', label: 'رد شده' },
};

export const SOS_STATUS = {
  active: { tone: 'danger', label: 'فعال', dot: true },
  acknowledged: { tone: 'warning', label: 'دیده شده' },
  resolved: { tone: 'success', label: 'بسته شد' },
  false_alarm: { tone: 'neutral', label: 'هشدار اشتباه' },
};

export const ROLE_LABEL = {
  passenger: { tone: 'info', label: 'مسافر' },
  driver: { tone: 'success', label: 'راننده' },
  admin: { tone: 'warning', label: 'مدیر' },
};

export const TRIP_STATUS = {
  pending: { tone: 'warning', label: 'در انتظار شروع' },
  ongoing: { tone: 'info', label: 'در حال انجام', dot: true },
  completed: { tone: 'success', label: 'تمام‌شده' },
  cancelled: { tone: 'danger', label: 'لغو شده' },
};

export function StatusBadge({ map, value }) {
  const s = map[value] || { tone: 'neutral', label: value || '—' };
  return <Badge tone={s.tone} dot={s.dot}>{s.label}</Badge>;
}

export function Notice({ loading, error, empty, onRetry, emptyText = 'موردی یافت نشد.' }) {
  const box = {
    padding: 32,
    textAlign: 'center',
    color: T.textSecondary,
    fontSize: 13.5,
    border: `1px dashed ${T.border}`,
    borderRadius: 14,
    display: 'grid',
    gap: 12,
    justifyItems: 'center',
  };

  if (loading) {
    return (
      <>
        <style>{CSS}</style>
        <div style={box}>
          <Loader2 size={28} className="ad-spin" style={{ color: T.primary }} />
          <span>در حال بارگذاری اطلاعات...</span>
        </div>
      </>
    );
  }
  if (error) {
    return (
      <div style={{ ...box, color: T.danger, borderColor: `${T.danger}40`, background: `${T.danger}08` }}>
        <AlertCircle size={28} />
        <div style={{ display: 'grid', gap: 4 }}>
          <b style={{ fontSize: 14 }}>خطا در دریافت اطلاعات</b>
          <span style={{ fontSize: 12.5, color: T.textSecondary }}>{error}</span>
        </div>
        {onRetry && (
          <button onClick={onRetry} style={miniBtn(T.surface2, T.text)}>
            <RefreshCw size={13} />
            تلاش مجدد
          </button>
        )}
      </div>
    );
  }
  if (empty) {
    return (
      <div style={box}>
        <Inbox size={32} style={{ color: T.textSecondary, opacity: 0.5 }} />
        <span>{emptyText}</span>
      </div>
    );
  }
  return null;
}

export function Pager({ page, pageSize, total, onPage }) {
  const pages = Math.max(1, Math.ceil((total || 0) / pageSize));

  // تولید شماره صفحات قابل نمایش
  const getVisiblePages = () => {
    const delta = 1;
    const range = [];
    const rangeWithDots = [];

    for (let i = 1; i <= pages; i++) {
      if (i === 1 || i === pages || (i >= page - delta && i <= page + delta)) {
        range.push(i);
      }
    }

    let prev = 0;
    for (const i of range) {
      if (prev) {
        if (i - prev === 2) {
          rangeWithDots.push(prev + 1);
        } else if (i - prev > 2) {
          rangeWithDots.push('...');
        }
      }
      rangeWithDots.push(i);
      prev = i;
    }
    return rangeWithDots;
  };

  const visiblePages = getVisiblePages();
  const from = Math.min((page - 1) * pageSize + 1, total || 0);
  const to = Math.min(page * pageSize, total || 0);

  const navBtn = (disabled, onClick, children) => (
    <button
      disabled={disabled}
      onClick={onClick}
      style={{
        ...miniBtn(T.surface2, T.text, disabled),
        padding: '6px 10px',
        minWidth: 34,
      }}
      onMouseEnter={(e) => { if (!disabled) e.currentTarget.style.background = `${T.primary}15`; }}
      onMouseLeave={(e) => { if (!disabled) e.currentTarget.style.background = T.surface2; }}
    >
      {children}
    </button>
  );

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 12,
        marginTop: 16,
        padding: '12px 16px',
        background: T.surface,
        border: `1px solid ${T.border}`,
        borderRadius: 12,
        fontSize: 13,
        flexWrap: 'wrap',
      }}
    >
      <span style={{ color: T.textSecondary, fontSize: 12.5 }}>
        نمایش <b style={{ color: T.text }}>{from.toLocaleString('fa-IR')}</b> تا <b style={{ color: T.text }}>{to.toLocaleString('fa-IR')}</b> از <b style={{ color: T.text }}>{Number(total || 0).toLocaleString('fa-IR')}</b> مورد
      </span>

      <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
        {navBtn(page <= 1, () => onPage(page - 1), <ChevronRight size={14} />)}

        {visiblePages.map((p, idx) => {
          if (p === '...') {
            return (
              <span key={`dots-${idx}`} style={{
                padding: '0 6px', color: T.textSecondary, fontSize: 12
              }}>
                ...
              </span>
            );
          }
          const active = p === page;
          return (
            <button
              key={p}
              onClick={() => onPage(p)}
              style={{
                minWidth: 34,
                height: 34,
                padding: '0 10px',
                borderRadius: 8,
                border: active ? `1px solid ${T.primary}` : `1px solid transparent`,
                background: active ? `${T.primary}18` : 'transparent',
                color: active ? T.primary : T.textSecondary,
                fontWeight: active ? 700 : 500,
                fontSize: 12.5,
                cursor: 'pointer',
                fontFamily: FONT,
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={(e) => { if (!active) e.currentTarget.style.background = `${T.text}08`; }}
              onMouseLeave={(e) => { if (!active) e.currentTarget.style.background = 'transparent'; }}
            >
              {p.toLocaleString('fa-IR')}
            </button>
          );
        })}

        {navBtn(page >= pages, () => onPage(page + 1), <ChevronLeft size={14} />)}
      </div>
    </div>
  );
}

// کامپوننت جدید: کارت آمار برای داشبورد
export function StatCard({ label, value, icon: Icon, tone = 'info', trend, subtitle }) {
  const c = TONES[tone] || TONES.info;
  return (
    <>
      <style>{CSS}</style>
      <div
        className="ad-fade-in"
        style={{
          padding: 20,
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 14,
          display: 'grid',
          gap: 12,
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        <div style={{
          position: 'absolute', top: -20, left: -20,
          width: 100, height: 100, borderRadius: '50%',
          background: `radial-gradient(circle, ${c}15, transparent 70%)`,
        }} />
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <span style={{ fontSize: 12, color: T.textSecondary, fontWeight: 500 }}>{label}</span>
          {Icon && (
            <div style={{
              width: 34, height: 34, borderRadius: 9,
              background: `${c}18`,
              display: 'grid', placeItems: 'center',
              color: c,
            }}>
              <Icon size={17} strokeWidth={2} />
            </div>
          )}
        </div>
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
          <b style={{ fontSize: 26, fontWeight: 800, letterSpacing: -0.5 }}>
            {typeof value === 'number' ? value.toLocaleString('fa-IR') : value}
          </b>
          {trend && (
            <span style={{
              fontSize: 11.5, fontWeight: 700,
              color: trend > 0 ? T.success : T.danger,
              display: 'inline-flex', alignItems: 'center', gap: 2,
            }}>
              {trend > 0 ? '↑' : '↓'} {Math.abs(trend).toLocaleString('fa-IR')}٪
            </span>
          )}
        </div>
        {subtitle && (
          <span style={{ fontSize: 11.5, color: T.textSecondary }}>{subtitle}</span>
        )}
      </div>
    </>
  );
}

// کامپوننت جدید: کارت اکشن سریع
export function ActionCard({ icon: Icon, title, description, onClick, tone = 'info' }) {
  const c = TONES[tone] || TONES.info;
  return (
    <button
      onClick={onClick}
      style={{
        padding: 18,
        background: T.surface,
        border: `1px solid ${T.border}`,
        borderRadius: 14,
        display: 'flex',
        alignItems: 'center',
        gap: 14,
        cursor: 'pointer',
        textAlign: 'right',
        transition: 'all 0.2s ease',
        fontFamily: FONT,
        color: T.text,
        width: '100%',
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.borderColor = `${c}60`;
        e.currentTarget.style.background = `${c}08`;
        e.currentTarget.style.transform = 'translateY(-2px)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.borderColor = T.border;
        e.currentTarget.style.background = T.surface;
        e.currentTarget.style.transform = 'translateY(0)';
      }}
    >
      <div style={{
        width: 44, height: 44, borderRadius: 11,
        background: `${c}18`,
        display: 'grid', placeItems: 'center',
        color: c,
        flexShrink: 0,
      }}>
        <Icon size={20} strokeWidth={2} />
      </div>
      <div style={{ flex: 1 }}>
        <b style={{ fontSize: 14, display: 'block', marginBottom: 2 }}>{title}</b>
        <span style={{ fontSize: 12, color: T.textSecondary, lineHeight: 1.6 }}>{description}</span>
      </div>
      <ChevronLeft size={16} color={T.textSecondary} />
    </button>
  );
}