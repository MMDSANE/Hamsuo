import { useState } from 'react';
import { Search, SlidersHorizontal, X } from 'lucide-react';
import { T, FONT } from '../common/ui';

export const EMPTY_USER_FILTERS = {
  search: '',
  role: [],
  is_active: '', // '' | 'yes' | 'no'
  is_phone_verified: '',
  driver_verified: '',
  driver_active: '',
  created_from: '',
  created_to: '',
};

const ROLES = [
  { v: 'passenger', label: 'مسافر', color: '#3b82f6' },
  { v: 'driver', label: 'راننده', color: '#10b981' },
  { v: 'admin', label: 'مدیر سیستم', color: '#8b5cf6' },
];

const BOOL_KEYS = ['is_active', 'is_phone_verified', 'driver_verified', 'driver_active'];

export function buildUserFilterBody(f) {
  const b = {};
  if (f.search.trim()) b.search = f.search.trim();
  if (f.role.length) b.role = f.role;
  BOOL_KEYS.forEach((k) => {
    if (f[k]) b[k] = f[k] === 'yes';
  });
  if (f.created_from) b.created_from = f.created_from;
  if (f.created_to) b.created_to = f.created_to;
  return b;
}

export function countActiveUserFilters(f) {
  let n = 0;
  if (f.search.trim()) n++;
  if (f.role.length) n++;
  BOOL_KEYS.forEach((k) => {
    if (f[k]) n++;
  });
  if (f.created_from) n++;
  if (f.created_to) n++;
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

function YesNo({ label, value, onChange, yes, no }) {
  return (
    <Labeled label={label}>
      <select value={value} onChange={(e) => onChange(e.target.value)} style={field}>
        <option value="">همه</option>
        <option value="yes">{yes}</option>
        <option value="no">{no}</option>
      </select>
    </Labeled>
  );
}

export default function UserFilters({ value, onChange, onReset, activeCount }) {
  const [open, setOpen] = useState(false);
  const set = (patch) => onChange({ ...value, ...patch });

  const toggleRole = (v) =>
    set({
      role: value.role.includes(v) ? value.role.filter((r) => r !== v) : [...value.role, v],
    });

  const advancedCount = countActiveUserFilters({ ...value, search: '', role: [] });

  const btn = {
    ...field,
    width: 'auto',
    display: 'inline-flex',
    alignItems: 'center',
    gap: 6,
    cursor: 'pointer',
  };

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
            placeholder="جستجو: شماره، نام، پلاک، کد ملی، شناسه…"
            style={{ ...field, paddingInlineStart: 36 }}
          />
        </div>

        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="action-btn-ui"
          style={{
            ...btn,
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
            style={{ ...btn, color: '#ef4444', borderColor: '#ef444455' }}
          >
            <X size={14} />
            <span>پاک‌کردن همه</span>
          </button>
        )}
      </div>

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {ROLES.map((r) => {
          const on = value.role.includes(r.v);
          return (
            <button
              key={r.v}
              type="button"
              onClick={() => toggleRole(r.v)}
              style={{
                fontFamily: FONT,
                fontSize: 12,
                fontWeight: 600,
                padding: '6px 12px',
                borderRadius: 999,
                cursor: 'pointer',
                border: `1px solid ${on ? r.color : T.border}`,
                background: on ? `${r.color}20` : 'transparent',
                color: on ? r.color : T.textSecondary,
                transition: 'all .15s ease',
              }}
            >
              {r.label}
            </button>
          );
        })}
      </div>

      {open && (
        <div
          className="user-modal-card"
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: 14,
            paddingTop: 12,
            borderTop: `1px solid ${T.border}`,
          }}
        >
          <YesNo
            label="وضعیت حساب"
            value={value.is_active}
            onChange={(v) => set({ is_active: v })}
            yes="فعال"
            no="غیرفعال"
          />
          <YesNo
            label="تأیید شماره"
            value={value.is_phone_verified}
            onChange={(v) => set({ is_phone_verified: v })}
            yes="تأیید شده"
            no="تأیید نشده"
          />
          <YesNo
            label="مدارک راننده"
            value={value.driver_verified}
            onChange={(v) => set({ driver_verified: v })}
            yes="تأیید شده"
            no="در انتظار تأیید"
          />
          <YesNo
            label="وضعیت رانندگی"
            value={value.driver_active}
            onChange={(v) => set({ driver_active: v })}
            yes="راننده فعال"
            no="غیرفعال"
          />
          <Labeled label="تاریخ عضویت: از">
            <input
              type="date"
              dir="ltr"
              value={value.created_from}
              onChange={(e) => set({ created_from: e.target.value })}
              style={field}
            />
          </Labeled>
          <Labeled label="تاریخ عضویت: تا">
            <input
              type="date"
              dir="ltr"
              value={value.created_to}
              onChange={(e) => set({ created_to: e.target.value })}
              style={field}
            />
          </Labeled>
        </div>
      )}
    </div>
  );
}