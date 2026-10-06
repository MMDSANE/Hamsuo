import { useState } from 'react';
import {
  Plus, Pencil, Check, X, Percent, Shield,
  AlertTriangle, TrendingDown, Sparkles
} from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { createDiscountCap, listDiscountCaps, updateDiscountCap } from '../../services/admin/policyApi';
import { getErrorMessage } from '../../services/api/client';
import { T, FONT } from '../common/ui';
import {
  Badge, Notice, Input, miniBtn, tbl, StatCard
} from './AdminUI';

const CSS = `
@keyframes dc-row-in {
  from { opacity: 0; transform: translateX(-8px); }
  to { opacity: 1; transform: translateX(0); }
}
.dc-row-anim { animation: dc-row-in 0.3s cubic-bezier(0.16, 1, 0.3, 1) both; }

@media (prefers-reduced-motion: reduce) {
  .dc-row-anim { animation: none; }
}
`;

function CapRow({ cap, isLowest, index, onSaved }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(cap.name);
  const [percent, setPercent] = useState(String(Number(cap.max_percent)));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function run(body) {
    setBusy(true);
    setError('');
    try {
      await updateDiscountCap({ id: cap.id, ...body });
      setEditing(false);
      await onSaved();
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <tr
      {...tbl.row}
      className="dc-row-anim"
      style={{ animationDelay: `${index * 30}ms` }}
    >
      <td style={tbl.td}>
        {editing ? (
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="نام سقف"
            style={{ minWidth: 180 }}
          />
        ) : (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <b style={{ fontSize: 13.5, fontWeight: 600 }}>{cap.name}</b>
            {isLowest && (
              <Badge tone="info" icon={Sparkles}>
                سقف اعمال‌شده
              </Badge>
            )}
          </div>
        )}
      </td>
      <td style={tbl.td}>
        {editing ? (
          <Input
            dir="ltr"
            type="number"
            step="0.5"
            value={percent}
            onChange={(e) => setPercent(e.target.value)}
            icon={Percent}
            style={{ width: 130 }}
          />
        ) : (
          <span style={{
            fontSize: 14, fontWeight: 700,
            fontVariantNumeric: 'tabular-nums',
            color: isLowest ? T.primary : T.text,
          }}>
            {Number(cap.max_percent).toLocaleString('fa-IR')}
            <span style={{ fontSize: 11, color: T.textSecondary, marginRight: 2 }}>٪</span>
          </span>
        )}
      </td>
      <td style={tbl.td}>
        <Badge
          tone={cap.is_active ? 'success' : 'neutral'}
          dot={cap.is_active}
        >
          {cap.is_active ? 'فعال' : 'غیرفعال'}
        </Badge>
      </td>
      <td style={tbl.td}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
          {editing ? (
            <>
              <button
                onClick={() => run({ name: name.trim(), max_percent: percent })}
                disabled={busy || !name.trim() || !percent}
                style={miniBtn(T.primary, '#fff', busy || !name.trim() || !percent)}
              >
                <Check size={13} strokeWidth={2.5} />
                {busy ? 'ذخیره...' : 'ذخیره'}
              </button>
              <button
                onClick={() => { setEditing(false); setName(cap.name); setPercent(String(Number(cap.max_percent))); }}
                style={miniBtn(T.primary, '#fff', false)}
              >
                <X size={13} />
                انصراف
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => setEditing(true)}
                style={miniBtn(T.primary, '#fff', false)}
              >
                <Pencil size={12} />
                ویرایش
              </button>
              <button
                onClick={() => run({ is_active: !cap.is_active })}
                disabled={busy}
                style={miniBtn(
                  cap.is_active ? T.danger : T.success,
                  '#fff',
                  busy,
                  'outline'
                )}
              >
                {cap.is_active ? 'غیرفعال کردن' : 'فعال کردن'}
              </button>
            </>
          )}
        </div>
        {error && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 4,
            color: T.danger, fontSize: 11.5, marginTop: 6,
            padding: '4px 8px',
            background: `${T.danger}10`,
            borderRadius: 6,
            border: `1px solid ${T.danger}30`,
          }}>
            <AlertTriangle size={11} />
            {error}
          </div>
        )}
      </td>
    </tr>
  );
}

export default function DiscountCapsSection() {
  const { data, loading, error, reload } = useAdminList(listDiscountCaps, {});
  const [name, setName] = useState('');
  const [percent, setPercent] = useState('');
  const [active, setActive] = useState(true);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');

  const rows = data || [];
  const activeCaps = rows.filter((c) => c.is_active);
  const lowest = activeCaps.reduce(
    (m, c) => (m == null || Number(c.max_percent) < m ? Number(c.max_percent) : m),
    null
  );

  async function add() {
    if (!name.trim() || !percent) return;
    setBusy(true);
    setFormError('');
    try {
      await createDiscountCap({
        name: name.trim(),
        max_percent: percent,
        is_active: active
      });
      setName('');
      setPercent('');
      setActive(true);
      await reload();
    } catch (e) {
      setFormError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const canSubmit = name.trim() && percent && !busy;

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 20 }}>

        {/* توضیح و آمار */}
        <div style={{ display: 'grid', gap: 16 }}>
          <div style={{
            padding: '14px 18px',
            background: `${T.accent}08`,
            border: `1px solid ${T.accent}25`,
            borderRadius: 12,
            display: 'flex',
            alignItems: 'flex-start',
            gap: 12,
            color: T.textSecondary,
            fontSize: 13,
            lineHeight: 1.9,
          }}>
            <Shield size={18} style={{ color: T.accent, flexShrink: 0, marginTop: 3 }} />
            <span>
              اگر چند سقف فعال باشد، <b style={{ color: T.text }}>کمترین مقدار</b> اعمال می‌شود.
              سقف منطقه‌ای (در بخش «مناطق») هم با این مقدار مقایسه می‌شود و کمترینِ آن دو نهایی است.
            </span>
          </div>

          {/* کارت‌های آماری */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: 12
          }}>
            <StatCard
              label="سقف‌های فعال"
              value={activeCaps.length}
              icon={Check}
              tone="success"
              subtitle={`از مجموع ${rows.length.toLocaleString('fa-IR')} سقف`}
            />
            <StatCard
              label="کمترین سقف فعال"
              value={lowest != null ? `${lowest.toLocaleString('fa-IR')}٪` : '—'}
              icon={TrendingDown}
              tone={lowest != null ? 'info' : 'warning'}
              subtitle={lowest != null ? 'سقف اعمال‌شده روی حراج‌ها' : 'هیچ سقف فعالی وجود ندارد'}
            />
          </div>

          {lowest == null && !loading && (
            <div style={{
              padding: '12px 16px',
              background: `${T.danger}10`,
              border: `1px solid ${T.danger}30`,
              borderRadius: 10,
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              color: T.danger,
              fontSize: 13,
              fontWeight: 600,
            }}>
              <AlertTriangle size={16} />
              هیچ سقف فعالی وجود ندارد؛ بدون آن ثبت حراج با خطا روبه‌رو می‌شود.
            </div>
          )}
        </div>

        {/* فرم افزودن */}
        <div style={{
          padding: 20,
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 14,
          display: 'grid',
          gap: 16,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: 32, height: 32, borderRadius: 9,
              background: `${T.primary}15`,
              display: 'grid', placeItems: 'center',
              color: T.primary,
            }}>
              <Plus size={16} strokeWidth={2.5} />
            </div>
            <b style={{ fontSize: 14.5 }}>ثبت سقف تخفیف جدید</b>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
            gap: 12,
            alignItems: 'end'
          }}>
            <Input
              label="نام سقف"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="مثلاً: سقف ویژه نوروز"
            />
            <Input
              label="حداکثر تخفیف"
              dir="ltr"
              type="number"
              step="0.5"
              value={percent}
              onChange={(e) => setPercent(e.target.value)}
              icon={Percent}
              placeholder="0.0"
            />
            <div style={{ display: 'grid', gap: 6 }}>
              <label style={{ fontSize: 12, fontWeight: 600, color: T.textSecondary }}>
                وضعیت
              </label>
              <button
                type="button"
                onClick={() => setActive(!active)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  padding: '9px 14px',
                  borderRadius: 10,
                  border: `1px solid ${active ? T.success + '50' : T.border}`,
                  background: active ? `${T.success}12` : T.bg,
                  color: active ? T.success : T.textSecondary,
                  cursor: 'pointer',
                  fontFamily: FONT,
                  fontSize: 13,
                  fontWeight: 600,
                  transition: 'all 0.15s ease',
                  width: '100%',
                  justifyContent: 'flex-start',
                }}
              >
                <span style={{
                  width: 34, height: 20, borderRadius: 10,
                  background: active ? T.success : T.border,
                  position: 'relative',
                  transition: 'all 0.2s ease',
                  flexShrink: 0,
                }}>
                  <span style={{
                    position: 'absolute',
                    top: 2,
                    right: active ? 2 : 14,
                    width: 16, height: 16, borderRadius: '50%',
                    background: '#fff',
                    transition: 'all 0.2s ease',
                    boxShadow: '0 1px 3px rgba(0,0,0,0.2)',
                  }} />
                </span>
                {active ? 'فعال' : 'غیرفعال'}
              </button>
            </div>
            <button
              onClick={add}
              disabled={!canSubmit}
              style={miniBtn(T.primary, '#fff', !canSubmit)}
            >
              <Plus size={14} strokeWidth={2.5} />
              {busy ? 'در حال ثبت...' : 'افزودن سقف'}
            </button>
          </div>

          {formError && (
            <div style={{
              display: 'flex', alignItems: 'center', gap: 6,
              padding: '8px 12px',
              background: `${T.danger}10`,
              border: `1px solid ${T.danger}30`,
              borderRadius: 8,
              color: T.danger,
              fontSize: 12.5,
            }}>
              <AlertTriangle size={13} />
              {formError}
            </div>
          )}
        </div>

        {/* جدول */}
        <Notice
          loading={loading && !data}
          error={error}
          empty={!loading && !error && rows.length === 0}
          emptyText="هنوز سقفی تعریف نشده است."
          onRetry={reload}
        />

        {rows.length > 0 && (
          <div style={{ display: 'grid', gap: 12 }}>
            <div style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between'
            }}>
              <b style={{ fontSize: 14 }}>لیست سقف‌های تخفیف</b>
              <Badge tone="neutral">
                {rows.length.toLocaleString('fa-IR')} مورد
              </Badge>
            </div>
            <div style={tbl.wrap}>
              <table style={tbl.table}>
                <thead>
                  <tr>
                    {['نام سقف', 'حداکثر تخفیف', 'وضعیت', 'عملیات'].map((h) => (
                      <th key={h} style={tbl.th}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((c, i) => (
                    <CapRow
                      key={`${c.id}-${c.updated_at}`}
                      cap={c}
                      index={i}
                      isLowest={lowest != null && Number(c.max_percent) === lowest}
                      onSaved={reload}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </>
  );
}