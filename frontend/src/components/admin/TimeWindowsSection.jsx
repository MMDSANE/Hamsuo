import React, { useState } from 'react';
import {
  Clock,
  Plus,
  Edit3,
  Power,
  Calendar,
  MapPin,
  AlertCircle,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Loader2,
  Info,
  ShieldAlert,
  ShieldCheck
} from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { createTimeWindow, listRegions, listTimeWindows, updateTimeWindow } from '../../services/admin/policyApi';
import { getErrorMessage } from '../../services/api/client';
import { T, FONT } from '../common/ui';
import { Badge, Notice, inputStyle, tbl } from './AdminUI';
import { Check, Field } from './FormBits';

// ترتیب هفته‌ی ایرانی؛ عدد = weekday پایتون (0=دوشنبه ... 6=یکشنبه)
const DAYS = [
  [5, 'شنبه'], [6, 'یکشنبه'], [0, 'دوشنبه'], [1, 'سه‌شنبه'],
  [2, 'چهارشنبه'], [3, 'پنجشنبه'], [4, 'جمعه'],
];

const EMPTY = { id: null, name: '', rule_type: 'blocked', start: '07:00', end: '09:00', days: [], region: '', active: true };
const hm = (t) => String(t || '').slice(0, 5);

const CSS = `
@keyframes fadeInForm {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}

.tw-form-container {
  animation: fadeInForm 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.day-chip {
  transition: all 0.15s cubic-bezier(0.16, 1, 0.3, 1);
  user-select: none;
}
.day-chip:hover {
  transform: translateY(-1px);
}
.day-chip:active {
  transform: translateY(0);
}

.action-btn-ui {
  transition: all 0.15s ease;
  outline: none;
  border: none;
  cursor: pointer;
}
.action-btn-ui:hover:not(:disabled) {
  transform: translateY(-1px);
  filter: brightness(1.06);
}
.action-btn-ui:active:not(:disabled) {
  transform: translateY(0);
}

.tw-table-row {
  transition: background-color 0.15s ease;
}
.tw-table-row:hover {
  background-color: ${T.surface2 || 'rgba(255,255,255,0.03)'} !important;
}
`;

function TimeWindowForm({ initial, regions, onDone, onCancel }) {
  const [f, setF] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (patch) => setF((s) => ({ ...s, ...patch }));

  const toggleDay = (n) =>
    set({ days: f.days.includes(n) ? f.days.filter((d) => d !== n) : [...f.days, n] });

  async function submit() {
    setBusy(true);
    setError('');
    const body = {
      name: f.name.trim(),
      rule_type: f.rule_type,
      start_time: f.start,
      end_time: f.end,
      days_of_week: [...f.days].sort((a, b) => a - b),
      region_rule: f.region ? Number(f.region) : null,
      is_active: f.active,
    };
    try {
      if (f.id) await updateTimeWindow({ id: f.id, ...body });
      else await createTimeWindow(body);
      await onDone();
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const isBlocked = f.rule_type === 'blocked';

  return (
    <div
      className="tw-form-container"
      style={{
        background: T.surface,
        border: `1px solid ${T.border}`,
        borderRadius: 20,
        padding: '22px 24px',
        display: 'grid',
        gap: 18,
        boxShadow: '0 8px 30px rgba(0, 0, 0, 0.05)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{
            width: 38,
            height: 38,
            borderRadius: 12,
            background: `${T.primary}15`,
            color: T.primary,
            display: 'grid',
            placeItems: 'center'
          }}>
            <Clock size={20} />
          </div>
          <div>
            <b style={{ fontSize: 16, color: T.text, fontFamily: FONT }}>
              {f.id ? 'ویرایش بازه‌ی زمانی' : 'تعریف بازه‌ی زمانی جدید'}
            </b>
            <span style={{ display: 'block', fontSize: 12, color: T.textSecondary }}>
              تنظیم دقیق ساعت و روزهای محدودیت یا مجاز بودن فعالیت
            </span>
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 14 }}>
        <Field label="نام بازه">
          <input
            placeholder="مثلاً: ساعات اوج ترافیک صبح"
            value={f.name}
            onChange={(e) => set({ name: e.target.value })}
            style={{ ...inputStyle, width: '100%' }}
          />
        </Field>

        <Field label="نوع قانون">
          <select
            value={f.rule_type}
            onChange={(e) => set({ rule_type: e.target.value })}
            style={{
              ...inputStyle,
              width: '100%',
              borderColor: isBlocked ? `${T.danger}50` : `${T.success}50`,
              color: isBlocked ? T.danger : T.success,
              fontWeight: 600
            }}
          >
            <option value="blocked">⛔ فعالیت ممنوع</option>
            <option value="allowed">✅ فعالیت مجاز</option>
          </select>
        </Field>

        <Field label="از ساعت">
          <input
            dir="ltr"
            type="time"
            value={f.start}
            onChange={(e) => set({ start: e.target.value })}
            style={{ ...inputStyle, width: '100%', fontFamily: 'monospace', fontWeight: 600 }}
          />
        </Field>

        <Field label="تا ساعت">
          <input
            dir="ltr"
            type="time"
            value={f.end}
            onChange={(e) => set({ end: e.target.value })}
            style={{ ...inputStyle, width: '100%', fontFamily: 'monospace', fontWeight: 600 }}
          />
        </Field>

        <Field label="محدوده منطقه">
          <select
            value={f.region}
            onChange={(e) => set({ region: e.target.value })}
            style={{ ...inputStyle, width: '100%' }}
          >
            <option value="">🌐 سراسری (کل مناطق)</option>
            {regions.map((r) => (
              <option key={r.id} value={r.id}>📍 {r.name}</option>
            ))}
          </select>
        </Field>
      </div>

      {/* انتخاب روزهای هفته */}
      <div style={{ display: 'grid', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: T.textSecondary, fontSize: 12.5, fontWeight: 500 }}>
          <Calendar size={14} />
          <span>روزهای اعمال قانون:</span>
          <span style={{ fontSize: 11, color: T.textSecondary, opacity: 0.8 }}>(انتخاب نشدن هیچ روزی = اعمال در تمام روزهای هفته)</span>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {DAYS.map(([n, label]) => {
            const on = f.days.includes(n);
            return (
              <button
                key={n}
                type="button"
                onClick={() => toggleDay(n)}
                className="day-chip"
                style={{
                  padding: '7px 14px',
                  borderRadius: 10,
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: 'pointer',
                  border: `1px solid ${on ? T.primary : T.border}`,
                  background: on ? T.primary : T.bg,
                  color: on ? '#ffffff' : T.text,
                  boxShadow: on ? `0 4px 12px ${T.primary}35` : 'none',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 4
                }}
              >
                {on && <CheckCircle2 size={13} />}
                <span>{label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* وضعیت فعال بودن */}
      <div style={{ background: T.bg, padding: '10px 14px', borderRadius: 12, border: `1px solid ${T.border}` }}>
        <Check checked={f.active} onChange={(v) => set({ active: v })}>
          <span style={{ fontWeight: 600, fontSize: 13, color: T.text }}>این قانون بلافاصله فعال باشد</span>
        </Check>
      </div>

      {/* راهنمای قوانین */}
      <div style={{
        background: `${T.accent || '#3b82f6'}08`,
        border: `1px solid ${T.accent || '#3b82f6'}20`,
        borderRadius: 12,
        padding: '12px 14px',
        fontSize: 12,
        lineHeight: 1.8,
        color: T.text,
        display: 'flex',
        gap: 10,
        alignItems: 'flex-start'
      }}>
        <Info size={16} style={{ color: T.accent || '#3b82f6', marginTop: 2, flexShrink: 0 }} />
        <div>
          <b>راهنمای اولویت قوانین:</b> قوانین «ممنوع» همواره بر «مجاز» ارجحیت دارند. در صورت وجود حداقل یک قانون «مجاز»، فعالیت‌ها منحصر به همان بازه‌ها خواهد شد. بازه‌هایی که ساعت پایان آن‌ها کوچک‌تر از شروع باشد، عبور از نیمه‌شب محاسبه می‌شوند.
        </div>
      </div>

      {error && (
        <div style={{ color: T.danger, fontSize: 12.5, display: 'flex', alignItems: 'center', gap: 6 }}>
          <AlertCircle size={15} />
          <span>{error}</span>
        </div>
      )}

      {/* دکمه‌ها */}
      <div style={{ display: 'flex', gap: 10, borderTop: `1px solid ${T.border}`, paddingTop: 14 }}>
        <button
          onClick={submit}
          disabled={busy || !f.name.trim()}
          className="action-btn-ui"
          style={{
            background: T.primary,
            color: '#ffffff',
            padding: '9px 20px',
            borderRadius: 10,
            fontSize: 13,
            fontWeight: 700,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            opacity: busy || !f.name.trim() ? 0.6 : 1,
            boxShadow: `0 4px 14px ${T.primary}30`
          }}
        >
          {busy ? (
            <>
              <Loader2 size={16} className="spin" />
              <span>در حال ذخیره...</span>
            </>
          ) : (
            <>
              <CheckCircle2 size={16} />
              <span>{f.id ? 'بروزرسانی بازه' : 'ایجاد بازه'}</span>
            </>
          )}
        </button>
        <button
          onClick={onCancel}
          className="action-btn-ui"
          style={{
            background: T.bg,
            border: `1px solid ${T.border}`,
            color: T.text,
            padding: '9px 18px',
            borderRadius: 10,
            fontSize: 13,
            fontWeight: 600,
          }}
        >
          انصراف
        </button>
      </div>
    </div>
  );
}

export default function TimeWindowsSection() {
  const wins = useAdminList(listTimeWindows, {});
  const regs = useAdminList(listRegions, {});
  const [editing, setEditing] = useState(null); // null | 'new' | window
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState('');

  const regions = regs.data || [];
  const regionName = (id) => (id == null ? 'سراسری' : regions.find((r) => r.id === id)?.name || `منطقه ${id}`);
  const rows = wins.data || [];

  async function toggle(w) {
    setBusyId(w.id);
    setActionError('');
    try {
      await updateTimeWindow({ id: w.id, is_active: !w.is_active });
      await wins.reload();
    } catch (e) {
      setActionError(getErrorMessage(e));
    } finally {
      setBusyId(null);
    }
  }

  const toForm = (w) => ({
    id: w.id,
    name: w.name,
    rule_type: w.rule_type,
    start: hm(w.start_time),
    end: hm(w.end_time),
    days: w.days_of_week || [],
    region: w.region_rule == null ? '' : String(w.region_rule),
    active: w.is_active,
  });

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 18 }}>

        {/* هدر اکشن بالا */}
        {!editing && (
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div style={{
                width: 40,
                height: 40,
                borderRadius: 12,
                background: `${T.primary}12`,
                color: T.primary,
                display: 'grid',
                placeItems: 'center'
              }}>
                <Clock size={20} />
              </div>
              <div>
                <h3 style={{ margin: 0, fontSize: 17, fontWeight: 800, color: T.text, fontFamily: FONT }}>
                  بازه‌های زمانی و محدودیت‌ها
                </h3>
                <span style={{ fontSize: 12, color: T.textSecondary }}>
                  تعریف ساعات مجاز یا ممنوع برای درخواست‌ها و سرویس‌دهی
                </span>
              </div>
            </div>

            <button
              onClick={() => setEditing('new')}
              className="action-btn-ui"
              style={{
                background: T.primary,
                color: '#ffffff',
                padding: '9px 18px',
                borderRadius: 10,
                fontSize: 13,
                fontWeight: 700,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                boxShadow: `0 4px 14px ${T.primary}30`
              }}
            >
              <Plus size={16} />
              <span>بازه‌ی جدید</span>
            </button>
          </div>
        )}

        {/* فرم ثبت / ویرایش */}
        {editing && (
          <TimeWindowForm
            key={editing === 'new' ? 'new' : editing.id}
            initial={editing === 'new' ? EMPTY : toForm(editing)}
            regions={regions}
            onCancel={() => setEditing(null)}
            onDone={async () => { setEditing(null); await wins.reload(); }}
          />
        )}

        {actionError && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            color: T.danger,
            background: `${T.danger}10`,
            padding: '12px 16px',
            borderRadius: 12,
            fontSize: 13,
            border: `1px solid ${T.danger}20`
          }}>
            <AlertCircle size={16} />
            <span>{actionError}</span>
          </div>
        )}

        <Notice
          loading={wins.loading && !wins.data}
          error={wins.error}
          empty={!wins.loading && !wins.error && rows.length === 0}
          emptyText="هیچ بازه‌ی زمانی تعریف نشده است."
          onRetry={wins.reload}
        />

        {/* جدول بازه‌ها */}
        {rows.length > 0 && (
          <div style={{
            background: T.surface,
            border: `1px solid ${T.border}`,
            borderRadius: 18,
            overflow: 'hidden',
            boxShadow: '0 4px 20px rgba(0, 0, 0, 0.02)'
          }}>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ ...tbl.table, width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: T.bg, borderBottom: `1px solid ${T.border}` }}>
                    {['نام بازه', 'نوع قانون', 'ساعت فعالیت', 'روزهای هفته', 'محدوده جغرافیایی', 'وضعیت', 'عملیات'].map((h) => (
                      <th key={h} style={{ ...tbl.th, padding: '14px 16px', color: T.textSecondary, fontSize: 12, fontWeight: 700 }}>
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((w) => {
                    const isBlocked = w.rule_type === 'blocked';
                    return (
                      <tr key={w.id} className="tw-table-row" style={{ borderBottom: `1px solid ${T.border}` }}>
                        <td style={{ ...tbl.td, padding: '14px 16px', fontWeight: 700, color: T.text }}>
                          {w.name}
                        </td>
                        <td style={{ ...tbl.td, padding: '14px 16px' }}>
                          <span style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: 5,
                            padding: '4px 10px',
                            borderRadius: 8,
                            fontSize: 12,
                            fontWeight: 700,
                            background: isBlocked ? `${T.danger}12` : `${T.success}12`,
                            color: isBlocked ? T.danger : T.success,
                            border: `1px solid ${isBlocked ? `${T.danger}25` : `${T.success}25`}`
                          }}>
                            {isBlocked ? <ShieldAlert size={14} /> : <ShieldCheck size={14} />}
                            <span>{isBlocked ? 'ممنوع' : 'مجاز'}</span>
                          </span>
                        </td>
                        <td style={{ ...tbl.td, padding: '14px 16px' }} dir="ltr">
                          <span style={{
                            fontFamily: 'monospace',
                            fontWeight: 700,
                            fontSize: 13,
                            background: T.bg,
                            padding: '4px 8px',
                            borderRadius: 6,
                            border: `1px solid ${T.border}`
                          }}>
                            {hm(w.start_time)} – {hm(w.end_time)}
                          </span>
                        </td>
                        <td style={{ ...tbl.td, padding: '14px 16px', fontSize: 12.5, color: T.textSecondary }}>
                          {(w.days_of_week || []).length === 0 ? (
                            <span style={{ color: T.text, fontWeight: 600 }}>همه‌ی روزها</span>
                          ) : (
                            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                              {DAYS.filter(([n]) => w.days_of_week.includes(n)).map(([, l]) => (
                                <span key={l} style={{
                                  background: T.bg,
                                  border: `1px solid ${T.border}`,
                                  padding: '2px 6px',
                                  borderRadius: 5,
                                  fontSize: 11,
                                  color: T.text
                                }}>
                                  {l}
                                </span>
                              ))}
                            </div>
                          )}
                        </td>
                        <td style={{ ...tbl.td, padding: '14px 16px' }}>
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 12.5, color: T.text }}>
                            <MapPin size={13} style={{ color: T.textSecondary }} />
                            <span>{regionName(w.region_rule)}</span>
                          </span>
                        </td>
                        <td style={{ ...tbl.td, padding: '14px 16px' }}>
                          <Badge tone={w.is_active ? 'success' : 'neutral'}>
                            {w.is_active ? 'فعال' : 'غیرفعال'}
                          </Badge>
                        </td>
                        <td style={{ ...tbl.td, padding: '14px 16px' }}>
                          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                            <button
                              onClick={() => setEditing(w)}
                              className="action-btn-ui"
                              title="ویرایش بازه"
                              style={{
                                background: T.bg,
                                border: `1px solid ${T.border}`,
                                color: T.text,
                                padding: '6px 12px',
                                borderRadius: 8,
                                fontSize: 12,
                                fontWeight: 600,
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: 4
                              }}
                            >
                              <Edit3 size={13} />
                              <span>ویرایش</span>
                            </button>

                            <button
                              onClick={() => toggle(w)}
                              disabled={busyId === w.id}
                              className="action-btn-ui"
                              title={w.is_active ? 'غیرفعال‌سازی' : 'فعال‌سازی'}
                              style={{
                                background: w.is_active ? `${T.danger}12` : `${T.success}12`,
                                border: `1px solid ${w.is_active ? `${T.danger}30` : `${T.success}30`}`,
                                color: w.is_active ? T.danger : T.success,
                                padding: '6px 12px',
                                borderRadius: 8,
                                fontSize: 12,
                                fontWeight: 700,
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: 4,
                                opacity: busyId === w.id ? 0.6 : 1
                              }}
                            >
                              {busyId === w.id ? (
                                <Loader2 size={13} className="spin" />
                              ) : (
                                <Power size={13} />
                              )}
                              <span>{w.is_active ? 'غیرفعال' : 'فعال'}</span>
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </>
  );
}