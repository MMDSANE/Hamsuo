import React, { useState } from 'react';
import {
  Plus,
  MapPin,
  Edit3,
  Power,
  Undo2,
  Trash2,
  AlertCircle,
  Info,
  Layers,
  Clock,
  Percent,
  CheckCircle2,
  Loader2,
  X,
  Compass
} from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { createRegion, listRegions, updateRegion } from '../../services/admin/policyApi';
import { getErrorMessage } from '../../services/api/client';
import AddressSearch from '../map/AddressSearch';
import { T, FONT } from '../common/ui';
import { Badge, Notice, inputStyle, miniBtn } from './AdminUI';
import { Check, Field, cardStyle } from './FormBits';
import RegionDrawMap from './RegionDrawMap';

const CSS = `
@keyframes fadeInScale {
  from { opacity: 0; transform: scale(0.98) translateY(-6px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}

@keyframes pulseGlow {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.2); }
}

.region-anim-entry {
  animation: fadeInScale 0.22s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.minimal-card {
  background: ${T.surface || '#ffffff'};
  border: 1px solid ${T.border || 'rgba(0, 0, 0, 0.08)'};
  border-radius: 16px;
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
}

.minimal-card:hover {
  border-color: ${T.primary ? `${T.primary}40` : 'rgba(0, 0, 0, 0.15)'};
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.05);
  transform: translateY(-2px);
}

.btn-minimal {
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  cursor: pointer;
  outline: none;
  border: none;
}
.btn-minimal:hover:not(:disabled) {
  transform: translateY(-1px);
  filter: brightness(1.04);
}
.btn-minimal:active:not(:disabled) {
  transform: translateY(0);
}

.stat-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 10px;
  background: ${T.bg || '#f8fafc'};
  border: 1px solid ${T.border || '#e2e8f0'};
  font-size: 12px;
  font-weight: 500;
  color: ${T.textSecondary || '#64748b'};
}

.select-minimal {
  appearance: none;
  background-image: url("data:image/svg+xml;charset=UTF-8,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3e%3cpolyline points='6 9 12 15 18 9'%3e%3c/polyline%3e%3c/svg%3e");
  background-repeat: no-repeat;
  background-position: left 12px center;
  background-size: 14px;
  padding-left: 34px !important;
}

.glow-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}
`;

const STATUS = {
  free: { tone: 'success', label: 'آزاد', color: '#10b981' },
  limited: { tone: 'warning', label: 'محدود', color: '#f59e0b' },
  blocked: { tone: 'danger', label: 'ممنوع', color: '#ef4444' },
};

// GeoJSON [lng,lat] → حلقه‌ها به شکل [lat,lng] (بدون نقطه‌ی بسته‌کننده)
function ringsFromBoundary(b) {
  try {
    if (!b) return [];
    const toRing = (ring) => {
      const pts = ring.map(([lng, lat]) => [lat, lng]);
      const f = pts[0];
      const l = pts[pts.length - 1];
      if (pts.length > 1 && f[0] === l[0] && f[1] === l[1]) pts.pop();
      return pts;
    };
    if (b.type === 'Polygon') return [toRing(b.coordinates[0])];
    if (b.type === 'MultiPolygon') return b.coordinates.map((poly) => toRing(poly[0]));
  } catch {
    /* مرز نامعتبر */
  }
  return [];
}

function boundaryFromPoints(points) {
  const ring = points.map(([lat, lng]) => [lng, lat]);
  ring.push(ring[0]);
  return { type: 'Polygon', coordinates: [ring] };
}

function regionToForm(r) {
  const rings = ringsFromBoundary(r.boundary);
  const multi = r.boundary?.type === 'MultiPolygon';
  return {
    id: r.id,
    name: r.name,
    status: r.status,
    max: r.max_discount_percent == null ? '' : String(Number(r.max_discount_percent)),
    active: r.is_active,
    points: multi ? [] : rings[0] || [],
    multiRings: multi ? rings : null,
  };
}

const EMPTY = { id: null, name: '', status: 'free', max: '', active: true, points: [], multiRings: null };

function RegionForm({ initial, onDone, onCancel }) {
  const [f, setF] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [flyTo, setFlyTo] = useState(null);
  const set = (patch) => setF((s) => ({ ...s, ...patch }));

  async function submit() {
    setError('');
    if (!f.name.trim()) return setError('نام منطقه را وارد کن.');
    if (!f.multiRings && f.points.length < 3) return setError('مرز منطقه را روی نقشه با حداقل ۳ نقطه بکش.');

    const body = {
      name: f.name.trim(),
      status: f.status,
      max_discount_percent: f.status === 'limited' ? f.max : null,
      is_active: f.active,
      ...(f.multiRings ? {} : { boundary: boundaryFromPoints(f.points) }),
    };

    setBusy(true);
    try {
      if (f.id) await updateRegion({ id: f.id, ...body });
      else await createRegion(body);
      await onDone();
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="region-anim-entry"
      style={{
        background: T.surface,
        border: `1px solid ${T.primary}30`,
        borderRadius: 20,
        padding: 24,
        display: 'grid',
        gap: 20,
        boxShadow: `0 20px 40px -15px ${T.primary}12, 0 4px 12px rgba(0,0,0,0.03)`,
      }}
    >
      {/* هدر فرم */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{
            width: 40,
            height: 40,
            borderRadius: 12,
            background: `${T.primary}12`,
            color: T.primary,
            display: 'grid',
            placeItems: 'center',
          }}>
            <Compass size={20} />
          </div>
          <div>
            <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700, color: T.text, fontFamily: FONT }}>
              {f.id ? 'ویرایش مشخصات منطقه' : 'ایجاد منطقه جغرافیایی جدید'}
            </h3>
            <p style={{ margin: '2px 0 0 0', fontSize: 12, color: T.textSecondary }}>
              محدوده سرویس‌دهی و قوانین تخفیف را تعیین کنید
            </p>
          </div>
        </div>

        <button
          onClick={onCancel}
          className="btn-minimal"
          style={{
            width: 32,
            height: 32,
            borderRadius: 10,
            background: T.bg,
            border: `1px solid ${T.border}`,
            color: T.textSecondary,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          <X size={16} />
        </button>
      </div>

      {/* ورودی‌های اصلی */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16, alignItems: 'end' }}>
        <Field label="نام منطقه">
          <input
            value={f.name}
            onChange={(e) => set({ name: e.target.value })}
            placeholder="مثلاً: محدوده مرکزی یا شمال شهر"
            style={{ ...inputStyle, borderRadius: 12, padding: '10px 14px', background: T.bg, border: `1px solid ${T.border}` }}
          />
        </Field>

        <Field label="وضعیت دسترسی">
          <select
            value={f.status}
            onChange={(e) => set({ status: e.target.value })}
            className="select-minimal"
            style={{ ...inputStyle, borderRadius: 12, padding: '10px 14px', background: T.bg, border: `1px solid ${T.border}`, cursor: 'pointer' }}
          >
            <option value="free">آزاد (بدون محدودیت)</option>
            <option value="limited">محدود (سقف تخفیف)</option>
            <option value="blocked">ممنوع (عدم سرویس‌دهی)</option>
          </select>
        </Field>

        {f.status === 'limited' && (
          <Field label="سقف تخفیف مجاز (درصد)">
            <input
              dir="ltr"
              type="number"
              step="0.5"
              value={f.max}
              onChange={(e) => set({ max: e.target.value })}
              placeholder="مثلاً ۲۰"
              style={{ ...inputStyle, borderRadius: 12, padding: '10px 14px', background: T.bg, border: `1px solid ${T.border}` }}
            />
          </Field>
        )}

        <div style={{ paddingBottom: 8 }}>
          <Check checked={f.active} onChange={(v) => set({ active: v })}>
            منطقه فعال و آماده سرویس باشد
          </Check>
        </div>
      </div>

      {/* بخش نقشه و راهنما */}
      <div style={{ display: 'grid', gap: 12 }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          background: `${T.primary}08`,
          padding: '12px 16px',
          borderRadius: 12,
          border: `1px solid ${T.primary}20`,
          fontSize: 12.5,
          color: T.text,
        }}>
          <Info size={17} style={{ color: T.primary, flexShrink: 0 }} />
          <span>
            {f.multiRings
              ? 'این منطقه شامل چند محدوده مجزاست (MultiPolygon) و ترسیم آن از طریق این ابزار غیرفعال است.'
              : 'روی نقشه کلیک کنید تا نقاط مرزی ثبت شوند. برای تشکیل یک منطقه حداقل ۳ نقطه لازم است.'}
          </span>
        </div>

        {!f.multiRings && (
          <AddressSearch onSelect={({ latitude, longitude }) => setFlyTo({ lat: latitude, lng: longitude, k: Date.now() })} />
        )}

        <RegionDrawMap
          points={f.points}
          onChange={(points) => set({ points })}
          rings={f.multiRings || []}
          readOnly={!!f.multiRings}
          flyTo={flyTo}
        />

        {!f.multiRings && (
          <div style={{ display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
            <div className="stat-chip">
              <Layers size={14} style={{ color: T.primary }} />
              <span>نقاط مرزی ثبت شده: <b>{f.points.length.toLocaleString('fa-IR')}</b></span>
            </div>

            <div style={{ display: 'flex', gap: 8 }}>
              <button
                type="button"
                onClick={() => set({ points: f.points.slice(0, -1) })}
                disabled={!f.points.length}
                className="btn-minimal"
                style={{
                  ...miniBtn(T.surface2, T.text, !f.points.length),
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                  borderRadius: 10,
                  padding: '8px 14px',
                  fontSize: 12,
                  fontWeight: 600
                }}
              >
                <Undo2 size={14} />
                حذف نقطه قبلی
              </button>
              <button
                type="button"
                onClick={() => set({ points: [] })}
                disabled={!f.points.length}
                className="btn-minimal"
                style={{
                  ...miniBtn(`${T.danger}12`, T.danger, !f.points.length),
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                  borderRadius: 10,
                  padding: '8px 14px',
                  fontSize: 12,
                  fontWeight: 600
                }}
              >
                <Trash2 size={14} />
                پاکسازی مرز
              </button>
            </div>
          </div>
        )}
      </div>

      {/* پیام خطا */}
      {error && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          color: T.danger,
          background: `${T.danger}10`,
          padding: '10px 14px',
          borderRadius: 10,
          fontSize: 13,
          fontWeight: 500
        }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* اکشن‌های ذخیره و انصراف */}
      <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end', paddingTop: 10, borderTop: `1px solid ${T.border}` }}>
        <button
          onClick={onCancel}
          className="btn-minimal"
          style={{
            background: T.bg,
            color: T.text,
            border: `1px solid ${T.border}`,
            padding: '10px 20px',
            borderRadius: 12,
            fontWeight: 600,
            fontSize: 13,
          }}
        >
          انصراف
        </button>

        <button
          onClick={submit}
          disabled={busy}
          className="btn-minimal"
          style={{
            background: T.primary,
            color: '#fff',
            padding: '10px 24px',
            borderRadius: 12,
            fontWeight: 600,
            fontSize: 13,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            boxShadow: !busy ? `0 8px 20px -4px ${T.primary}50` : 'none',
            opacity: busy ? 0.7 : 1
          }}
        >
          {busy ? (
            <>
              <Loader2 size={15} className="spin" />
              در حال ذخیره‌سازی...
            </>
          ) : (
            <>
              <CheckCircle2 size={16} />
              ثبت اطلاعات
            </>
          )}
        </button>
      </div>
    </div>
  );
}

export default function RegionsSection() {
  const { data, loading, error, reload } = useAdminList(listRegions, {});
  const [editing, setEditing] = useState(null); // null | 'new' | region
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState('');
  const rows = data || [];

  async function toggle(r) {
    setBusyId(r.id);
    setActionError('');
    try {
      await updateRegion({ id: r.id, is_active: !r.is_active });
      await reload();
    } catch (e) {
      setActionError(getErrorMessage(e));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 20 }}>

        {/* نوار بالای صفحه / دکمه ایجاد */}
        {!editing && (
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: T.text, fontFamily: FONT }}>
                مدیریت مناطق جغرافیایی
              </h2>
              <span style={{ fontSize: 12.5, color: T.textSecondary }}>
                تعریف محدوده سرویس‌دهی، قوانین تخفیف و دسترسی
              </span>
            </div>

            <button
              onClick={() => setEditing('new')}
              className="btn-minimal"
              style={{
                background: T.primary,
                color: '#fff',
                padding: '10px 20px',
                borderRadius: 12,
                fontWeight: 600,
                fontSize: 13,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 8,
                boxShadow: `0 8px 20px -4px ${T.primary}40`
              }}
            >
              <Plus size={18} strokeWidth={2.5} />
              افزودن منطقه جدید
            </button>
          </div>
        )}

        {/* فرم ویرایش / ساخت */}
        {editing && (
          <RegionForm
            key={editing === 'new' ? 'new' : editing.id}
            initial={editing === 'new' ? EMPTY : regionToForm(editing)}
            onCancel={() => setEditing(null)}
            onDone={async () => { setEditing(null); await reload(); }}
          />
        )}

        {/* خطاهای عملیاتی */}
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
            fontWeight: 500
          }}>
            <AlertCircle size={17} />
            <span>{actionError}</span>
          </div>
        )}

        <Notice loading={loading && !data} error={error} empty={!loading && !error && rows.length === 0} emptyText="هنوز هیچ منطقه‌ای تعریف نشده است." onRetry={reload} />

        {/* کارت‌های مناطق */}
        <div style={{ display: 'grid', gap: 14 }}>
          {rows.map((r) => {
            const st = STATUS[r.status] || { tone: 'neutral', label: r.status, color: '#94a3b8' };
            const pts = ringsFromBoundary(r.boundary).reduce((n, ring) => n + ring.length, 0);

            return (
              <div key={r.id} className="minimal-card" style={{ padding: '18px 22px', display: 'grid', gap: 14 }}>

                {/* بخش بالا: نام و وضعیت */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{
                      width: 36,
                      height: 36,
                      borderRadius: 10,
                      background: r.is_active ? `${T.primary}12` : `${T.border}60`,
                      color: r.is_active ? T.primary : T.textSecondary,
                      display: 'grid',
                      placeItems: 'center',
                    }}>
                      <MapPin size={18} />
                    </div>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <b style={{ fontSize: 15, fontWeight: 700, color: T.text, fontFamily: FONT }}>{r.name}</b>
                        <span className="glow-dot" style={{ background: st.color, boxShadow: `0 0 8px ${st.color}80` }} />
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    <Badge tone={st.tone}>{st.label}</Badge>
                    <Badge tone={r.is_active ? 'success' : 'neutral'}>
                      {r.is_active ? 'فعال' : 'غیرفعال'}
                    </Badge>
                  </div>
                </div>

                {/* بخش وسط: آمار و خصوصیات */}
                <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
                  {r.status === 'limited' && (
                    <div className="stat-chip">
                      <Percent size={13} style={{ color: T.warning }} />
                      <span>سقف تخفیف: <b>{Number(r.max_discount_percent).toLocaleString('fa-IR')}٪</b></span>
                    </div>
                  )}

                  <div className="stat-chip">
                    <Layers size={13} />
                    <span>نقاط مرزی: <b>{pts.toLocaleString('fa-IR')}</b></span>
                  </div>

                  <div className="stat-chip">
                    <Clock size={13} />
                    <span>بازه‌های زمانی: <b>{(r.time_windows || []).length.toLocaleString('fa-IR')}</b></span>
                  </div>

                  {!r.boundary && (
                    <div className="stat-chip" style={{ background: `${T.danger}10`, color: T.danger, borderColor: `${T.danger}20` }}>
                      <AlertCircle size={13} />
                      <span>بدون مرز جغرافیایی</span>
                    </div>
                  )}
                </div>

                {/* بخش پایین: دکمه‌های اقدام */}
                <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end', borderTop: `1px solid ${T.border}`, paddingTop: 12 }}>
                  <button
                    onClick={() => setEditing(r)}
                    className="btn-minimal"
                    style={{
                      background: T.bg,
                      color: T.text,
                      border: `1px solid ${T.border}`,
                      padding: '7px 14px',
                      borderRadius: 10,
                      fontWeight: 600,
                      fontSize: 12,
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 6
                    }}
                  >
                    <Edit3 size={14} />
                    ویرایش
                  </button>

                  <button
                    onClick={() => toggle(r)}
                    disabled={busyId === r.id}
                    className="btn-minimal"
                    style={{
                      background: r.is_active ? `${T.danger}12` : `${T.success}12`,
                      color: r.is_active ? T.danger : T.success,
                      border: `1px solid ${r.is_active ? `${T.danger}25` : `${T.success}25`}`,
                      padding: '7px 14px',
                      borderRadius: 10,
                      fontWeight: 600,
                      fontSize: 12,
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 6
                    }}
                  >
                    {busyId === r.id ? (
                      <Loader2 size={14} className="spin" />
                    ) : (
                      <Power size={14} />
                    )}
                    {r.is_active ? 'غیرفعال‌سازی' : 'فعال‌سازی'}
                  </button>
                </div>

              </div>
            );
          })}
        </div>
      </div>
    </>
  );
}