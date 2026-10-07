import { useEffect, useState } from 'react';
import { ArrowUp, ArrowDown, ChevronsUpDown, Download } from 'lucide-react';
import { T, FONT } from '../common/ui';

export function useDebouncedValue(value, ms) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms);
    return () => clearTimeout(id);
  }, [value, ms]);
  return v;
}

// نزولی → صعودی → پیش‌فرض
export const cycleOrdering = (cur, key, def) => {
  if (cur === `-${key}`) return key;
  if (cur === key) return def;
  return `-${key}`;
};

export function downloadCsvBlob(blob, prefix) {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  const name = `${prefix}-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(
    d.getHours()
  )}${p(d.getMinutes())}.csv`;
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function SortableTh({ label, sortKey, ordering, onSort }) {
  if (!sortKey) return <th>{label}</th>;
  const active = ordering.replace('-', '') === sortKey;
  const desc = ordering.startsWith('-');
  const Icon = !active ? ChevronsUpDown : desc ? ArrowDown : ArrowUp;
  return (
    <th
      onClick={() => onSort(sortKey)}
      aria-sort={!active ? 'none' : desc ? 'descending' : 'ascending'}
      style={{ cursor: 'pointer', userSelect: 'none', color: active ? T.accent : undefined }}
    >
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
        {label}
        <Icon size={13} style={{ opacity: active ? 1 : 0.4 }} />
      </span>
    </th>
  );
}

export function ExportButton({ onClick, exporting, disabled }) {
  const off = exporting || disabled;
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={off}
      className="action-btn-ui"
      style={{
        background: T.accent,
        color: '#fff',
        border: 'none',
        borderRadius: 10,
        padding: '9px 16px',
        fontSize: 13,
        fontWeight: 700,
        fontFamily: FONT,
        display: 'inline-flex',
        alignItems: 'center',
        gap: 7,
        opacity: off ? 0.55 : 1,
        cursor: exporting ? 'wait' : 'pointer',
      }}
    >
      <Download size={15} />
      <span>{exporting ? 'در حال آماده‌سازی…' : 'خروجی CSV'}</span>
    </button>
  );
}