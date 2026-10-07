import { useState } from 'react';
import { Search, SlidersHorizontal, X } from 'lucide-react';
import { T, FONT } from '../common/ui';

export const EMPTY_FILTERS = {
  search: '',
  status: [],
  created_from: '',
  created_to: '',
  started_from: '',
  started_to: '',
  min_fare: '',
  max_fare: '',
  min_discount: '',
  max_discount: '',
  has_passengers: '', // '' | 'yes' | 'no'
};

const STATUSES = [
  { v: 'pending', label: 'در انتظار شروع', color: '#f59e0b' },
  { v: 'ongoing', label: 'در حال انجام', color: '#3b82f6' },
  { v: 'completed', label: 'تکمیل‌شده', color: '#10b981' },
  { v: 'cancelled', label: 'لغو شده', color: '#ef4444' },
];

const RANGE_KEYS = [
  'created_from', 'created_to', 'started_from', 'started_to',
  'min_fare', 'max_fare', 'min_discount', 'max_discount',
];

// فقط فیلدهای پر → بدنه‌ی درخواست بک‌اند
export function buildFilterBody(f) {
  const b = {};
  if (f.search.trim()) b.search = f.search.trim();
  if (f.status.length) b.status = f.status;
  ['created_from', 'created_to', 'started_from', 'started_to'].forEach((k) => {
    if (f[k]) b[k] = f[k];
  });
  ['min_fare', 'max_fare', 'min_discount', 'max_discount'].forEach((k) => {
    if (f[k] !== '' && !Number.isNaN(Number(f[k]))) b[k] = Number(f[k]);
  });
  if (f.has_passengers) b.has_passengers = f.has_passengers === 'yes';
  return b;
}

export function countActiveFilters(f) {
  let n = 0;
  if (f.search.trim()) n++;
  if (f.status.length) n++;
  if (f.has_passengers) n++;
  RANGE_KEYS.forEach((k) => {
    if (f[k] !== '') n++;
  });
  return n;
}

const field = {
  background: T.bg,
  color: T.text,
  border: `1px solid ${T.border}`,
  borderRadius: 10,
  padding: '9px 12px',
  fontSize: 13,
  fontFamily: FONT,
  outline: 'none',
  width: '100%',
  boxSizing: 'border-box',
};

function Labeled({ label, children }) {
  return (
    <label style={{ display: 'grid', gap: 5, fontSize: 11.5, color: T.textSecondary }}>
      <span>{label}</span>
      {children}
    </label>
  );
}

function Range({ label, a, b, onA, onB, type = 'number', ph = ['از', 'تا'] }) {
  return (
    <Labeled label={label}>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
        <input
          type={type}
          dir="ltr"
          min={type === 'number' ? 0 : undefined}
          placeholder={ph[0]}
          value={a}
          onChange={(e) => onA(e.target.value)}
          style={field}
        />
        <input
          type={type}
          dir="ltr"
          min={type === 'number' ? 0 : undefined}
          placeholder={ph[1]}
          value={b}
          onChange={(e) => onB(e.target.value)}
          style={field}
        />
      </div>
    </Labeled>
  );
}

export default function TripFilters({ value, onChange, onReset, activeCount }) {
  const [open, setOpen] = useState(false);
  const set = (patch) => onChange({ ...value, ...patch });

  const toggleStatus = (v) =>
    set({
      status: value.status.includes(v)
        ? value.status.filter((s) => s !== v)
        : [...value.status, v],
    });

  const advancedCount = countActiveFilters({ ...value, search: '', status: [] });

  return (
    <div
      style={{
        background: T.surface,
        border: `1px solid ${T.border}`,
        borderRadius: 16,
        padding: 14,
        display: 'grid',
        gap: 12,
      }}
    >
      {/* ردیف اول: جستجو + دکمه‌ها */}
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
        <div style={{ position: 'relative', flex: '1 1 260px', minWidth: 220 }}>
          <Search
            size={15}
            style={{
              position: 'absolute',
              insetInlineStart: 12,
              top: '50%',
              transform: 'translateY(-50%)',
              color: T.textSecondary,
              pointerEvents: 'none',
            }}
          />
          <input
            value={value.search}
            onChange={(e) => set({ search: e.target.value })}
            placeholder="جستجو: شماره، نام، پلاک، شناسه سفر/حراج…"
            style={{ ...field, paddingInlineStart: 36 }}
          />
        </div>

        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="action-btn-ui"
          style={{
            ...field,
            width: 'auto',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
            cursor: 'pointer',
            fontWeight: 600,
            borderColor: advancedCount ? T.accent : T.border,
            color: advancedCount ? T.accent : T.text,
          }}
        >
          <SlidersHorizontal size={14} />
          <span>فیلتر بیشتر{advancedCount ? ` (${advancedCount.toLocaleString('fa-IR')})` : ''}</span>
        </button>

        {activeCount > 0 && (
          <button
            type="button"
            onClick={onReset}
            className="action-btn-ui"
            style={{
              ...field,
              width: 'auto',
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              cursor: 'pointer',
              color: '#ef4444',
              borderColor: '#ef444455',
            }}
          >
            <X size={14} />
            <span>پاک‌کردن همه</span>
          </button>
        )}
      </div>

      {/* وضعیت‌ها (چندانتخابی) */}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {STATUSES.map((s) => {
          const on = value.status.includes(s.v);
          return (
            <button
              key={s.v}
              type="button"
              onClick={() => toggleStatus(s.v)}
              style={{
                fontFamily: FONT,
                fontSize: 12,
                fontWeight: 600,
                padding: '6px 12px',
                borderRadius: 999,
                cursor: 'pointer',
                border: `1px solid ${on ? s.color : T.border}`,
                background: on ? `${s.color}20` : 'transparent',
                color: on ? s.color : T.textSecondary,
                transition: 'all .15s ease',
              }}
            >
              {s.label}
            </button>
          );
        })}
      </div>

      {/* فیلترهای پیشرفته */}
      {open && (
        <div
          className="trip-detail-card"
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))',
            gap: 14,
            paddingTop: 12,
            borderTop: `1px solid ${T.border}`,
          }}
        >
          <Range
            label="تاریخ ثبت سفر"
            type="date"
            a={value.created_from}
            b={value.created_to}
            onA={(v) => set({ created_from: v })}
            onB={(v) => set({ created_to: v })}
          />
          <Range
            label="تاریخ شروع سفر"
            type="date"
            a={value.started_from}
            b={value.started_to}
            onA={(v) => set({ started_from: v })}
            onB={(v) => set({ started_to: v })}
          />
          <Range
            label="کرایه نهایی (تومان)"
            a={value.min_fare}
            b={value.max_fare}
            onA={(v) => set({ min_fare: v })}
            onB={(v) => set({ max_fare: v })}
          />
          <Range
            label="تخفیف (٪)"
            a={value.min_discount}
            b={value.max_discount}
            onA={(v) => set({ min_discount: v })}
            onB={(v) => set({ max_discount: v })}
          />
          <Labeled label="مسافر">
            <select
              value={value.has_passengers}
              onChange={(e) => set({ has_passengers: e.target.value })}
              style={field}
            >
              <option value="">همه</option>
              <option value="yes">دارای مسافر</option>
              <option value="no">بدون مسافر</option>
            </select>
          </Labeled>
        </div>
      )}
    </div>
  );
}