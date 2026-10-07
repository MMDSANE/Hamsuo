import React, { useEffect, useState } from 'react';
import {
  User, Clock, MapPin, Tag, DollarSign, TrendingUp, FileCode,
  ChevronDown, ChevronUp, Layers, Award, ExternalLink, Zap, Phone,
  Calendar, Hash,
  ArrowUp, ArrowDown, ChevronsUpDown, Download,
} from 'lucide-react';
import { listTrips, exportTrips } from '../../services/admin/adminApi';
import { getErrorMessage } from '../../services/api/client';
import TripFilters, {
  EMPTY_FILTERS,
  buildFilterBody,
  countActiveFilters,
} from './TripFilters';
import { T, FONT } from '../common/ui';
import { Notice, Pager, StatusBadge, TRIP_STATUS, fmtDate, tbl } from './AdminUI';
import useAdminList from '../../hooks/useAdminList';

const PAGE_SIZE = 20;

const money = (v) => (v == null ? '—' : `${Math.round(Number(v)).toLocaleString('fa-IR')} تومان`);
const percent = (v) => (v == null ? '—' : `${Number(v).toLocaleString('fa-IR')}٪`);

const CSS = `
@keyframes fadeInDetail {
  from { opacity: 0; transform: translateY(-8px); }
  to { opacity: 1; transform: translateY(0); }
}

.trip-detail-card {
  animation: fadeInDetail 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.kpi-card {
  background: ${T.surface || '#ffffff'};
  border: 1px solid ${T.border || '#e2e8f0'};
  border-radius: 14px;
  padding: 14px 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.02);
  transition: all 0.2s ease;
}
.kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(0,0,0,0.04);
}

.icon-box {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.id-tag {
  font-family: monospace;
  font-size: 11px;
  background: ${T.surface2 || '#f1f5f9'};
  border: 1px solid ${T.border || '#cbd5e1'};
  padding: 3px 8px;
  border-radius: 6px;
  color: ${T.textSecondary || '#64748b'};
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.modern-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}
.modern-table th {
  background: ${T.bg || '#f8fafc'};
  color: ${T.textSecondary || '#64748b'};
  font-size: 12px;
  font-weight: 600;
  padding: 12px 16px;
  border-bottom: 1px solid ${T.border || '#e2e8f0'};
}
.modern-table td {
  padding: 12px 16px;
  border-bottom: 1px solid ${T.border || '#f1f5f9'};
  font-size: 13px;
}
.modern-table tr:hover td {
  background: ${T.surface2 || '#f8fafc'}50;
}

.action-btn-ui {
  transition: all 0.15s ease;
  outline: none;
  cursor: pointer;
}
.action-btn-ui:hover {
  transform: translateY(-1px);
  filter: brightness(1.05);
}
.action-btn-ui:active {
  transform: translateY(0);
}
`;

function KPICard({ label, value, icon: Icon, color = '#3b82f6', bg }) {
  return (
    <div className="kpi-card">
      <div className="icon-box" style={{ background: bg || `${color}12`, color: color }}>
        {Icon && <Icon size={20} />}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <span style={{ color: T.textSecondary, fontSize: 11.5, fontWeight: 500 }}>{label}</span>
        <span style={{ fontSize: 14, fontWeight: 700, color: T.text, fontFamily: FONT }}>
          {value ?? '—'}
        </span>
      </div>
    </div>
  );
}

function TripDetails({ t, showJson, onToggleJson }) {
  const originCoords = t.intent_origin?.coordinates; // [lng, lat]
  const destCoords = t.intent_destination?.coordinates; // [lng, lat]

  return (
    <div className="trip-detail-card" style={{ display: 'grid', gap: 20, padding: '18px 8px' }}>

      {/* ۱. کارت‌های شاخص مالی و وضعیت‌ها */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: 12 }}>
        <KPICard
          label="قیمت / کرایه نهایی"
          value={money(t.final_fare)}
          icon={DollarSign}
          color="#10b981"
        />
        <KPICard
          label="تخفیف اعمال‌شده"
          value={percent(t.discount_percent)}
          icon={Tag}
          color="#8b5cf6"
        />
        <KPICard
          label="پیشنهادها (قبول/رد/کل)"
          value={`${t.accepted_offer_count ?? 0} / ${t.rejected_offer_count ?? 0} / ${t.offer_count ?? 0}`}
          icon={TrendingUp}
          color="#3b82f6"
        />
        <KPICard
          label="وضعیت حراج (Auction)"
          value={<span style={{ textTransform: 'capitalize' }}>{t.auction_status || '—'}</span>}
          icon={Zap}
          color="#f59e0b"
        />
        <KPICard
          label="وضعیت مقصد (Intent)"
          value={<span style={{ textTransform: 'capitalize' }}>{t.intent_status || '—'}</span>}
          icon={Layers}
          color="#06b6d4"
        />
      </div>

      {/* ۲. کارت جغرافیایی (مبدا و مقصد) */}
      {(originCoords || destCoords) && (
        <div style={{
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 16,
          padding: 16,
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
          gap: 16,
          boxShadow: '0 2px 8px rgba(0,0,0,0.01)'
        }}>
          {originCoords && (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: T.bg, padding: '12px 14px', borderRadius: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ background: '#10b98118', color: '#10b981', padding: 8, borderRadius: 8 }}>
                  <MapPin size={18} />
                </div>
                <div>
                  <span style={{ fontSize: 11, color: T.textSecondary, display: 'block' }}>موقعیت مبدا</span>
                  <b dir="ltr" style={{ fontSize: 12.5, fontFamily: 'monospace' }}>
                    {originCoords[1]?.toFixed(5)}, {originCoords[0]?.toFixed(5)}
                  </b>
                </div>
              </div>
              <a
                href={`https://maps.google.com/?q=${originCoords[1]},${originCoords[0]}`}
                target="_blank"
                rel="noreferrer"
                style={{
                  background: T.surface,
                  border: `1px solid ${T.border}`,
                  color: T.accent,
                  padding: '6px 10px',
                  borderRadius: 8,
                  textDecoration: 'none',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4,
                  fontSize: 11.5,
                  fontWeight: 600
                }}
              >
                <span>نقشه</span>
                <ExternalLink size={12} />
              </a>
            </div>
          )}

          {destCoords && (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: T.bg, padding: '12px 14px', borderRadius: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ background: '#ef444418', color: '#ef4444', padding: 8, borderRadius: 8 }}>
                  <MapPin size={18} />
                </div>
                <div>
                  <span style={{ fontSize: 11, color: T.textSecondary, display: 'block' }}>موقعیت مقصد</span>
                  <b dir="ltr" style={{ fontSize: 12.5, fontFamily: 'monospace' }}>
                    {destCoords[1]?.toFixed(5)}, {destCoords[0]?.toFixed(5)}
                  </b>
                </div>
              </div>
              <a
                href={`https://maps.google.com/?q=${destCoords[1]},${destCoords[0]}`}
                target="_blank"
                rel="noreferrer"
                style={{
                  background: T.surface,
                  border: `1px solid ${T.border}`,
                  color: T.accent,
                  padding: '6px 10px',
                  borderRadius: 8,
                  textDecoration: 'none',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4,
                  fontSize: 11.5,
                  fontWeight: 600
                }}
              >
                <span>نقشه</span>
                <ExternalLink size={12} />
              </a>
            </div>
          )}
        </div>
      )}

      {/* ۳. مسافران رزرو شده */}
      <div style={{ display: 'grid', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, fontWeight: 700, color: T.text }}>
          <User size={16} style={{ color: T.accent }} />
          <span>مسافران اختصاص داده شده ({t.passengers?.length || 0})</span>
        </div>

        {(t.passengers || []).length === 0 ? (
          <span style={{ color: T.textSecondary, fontSize: 12.5 }}>هیچ مسافری یافت نشد.</span>
        ) : (
          <div style={{ display: 'grid', gap: 8 }}>
            {t.passengers.map((p) => {
              const score = p.offer_compatibility_score ? Math.round(Number(p.offer_compatibility_score) * 100) : null;
              return (
                <div
                  key={p.passenger_id}
                  style={{
                    background: T.surface,
                    border: `1px solid ${T.border}`,
                    borderRadius: 14,
                    padding: '12px 16px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    flexWrap: 'wrap',
                    gap: 12
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <a
                      href={`tel:${p.passenger_phone}`}
                      dir="ltr"
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 6,
                        color: T.accent,
                        fontWeight: 700,
                        fontSize: 13,
                        textDecoration: 'none',
                        background: `${T.accent}10`,
                        padding: '4px 10px',
                        borderRadius: 8
                      }}
                    >
                      <Phone size={13} />
                      <span>{p.passenger_phone || 'بدون شماره'}</span>
                    </a>
                    <span style={{ fontSize: 11.5, background: T.bg, border: `1px solid ${T.border}`, padding: '3px 8px', borderRadius: 6 }}>
                      وضعیت: <b>{p.status}</b>
                    </span>
                    <span style={{ fontSize: 11.5, background: T.bg, border: `1px solid ${T.border}`, padding: '3px 8px', borderRadius: 6 }}>
                      پیشنهاد: <b>{p.offer_status || '—'}</b>
                    </span>
                  </div>

                  {score !== null && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 2 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                          <Award size={14} style={{ color: '#f59e0b' }} />
                          <span style={{ fontSize: 12, fontWeight: 700 }}>{score}٪</span>
                        </div>
                        <span style={{ fontSize: 10.5, color: T.textSecondary }}>سازگاری</span>
                      </div>
                      <div style={{ width: 48, height: 6, background: T.border, borderRadius: 10, overflow: 'hidden' }}>
                        <div style={{ width: `${score}%`, height: '100%', background: '#10b981', borderRadius: 10 }} />
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* ۴. درخواست‌های حراج مسافر */}
      {(t.passenger_requests || []).length > 0 && (
        <div style={{ display: 'grid', gap: 10 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, fontWeight: 700, color: T.text }}>
            <Layers size={16} style={{ color: '#8b5cf6' }} />
            <span>درخواست‌های ارسال‌شده برای حراج ({t.passenger_requests.length})</span>
          </div>
          <div style={{ display: 'grid', gap: 8 }}>
            {t.passenger_requests.map((r) => (
              <div
                key={r.id}
                style={{
                  background: T.bg,
                  border: `1px solid ${T.border}`,
                  borderRadius: 12,
                  padding: '10px 14px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 10,
                  fontSize: 12.5
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <span dir="ltr" style={{ fontWeight: 700, fontFamily: 'monospace' }}>{r.passenger_phone}</span>
                  <span style={{ color: T.textSecondary }}>وضعیت درخواست: <b style={{ color: T.text }}>{r.status}</b></span>
                  <span style={{ color: T.textSecondary }}>پیشنهاد: <b style={{ color: T.text }}>{r.offer_status}</b></span>
                </div>
                <span style={{ color: T.textSecondary, fontSize: 11.5, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <Calendar size={12} />
                  {fmtDate(r.created_at)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ۵. زمان‌بندی کامل رویدادها */}
      <div style={{
        background: T.surface,
        border: `1px solid ${T.border}`,
        borderRadius: 16,
        padding: 16,
        display: 'grid',
        gap: 12
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12.5, fontWeight: 700, color: T.textSecondary }}>
          <Clock size={15} />
          <span>تایم‌لاین زمان‌بندی رویدادها:</span>
        </div>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 12,
          fontSize: 12
        }}>
          <div>ایجاد سفر: <b style={{ display: 'block', marginTop: 2 }}>{fmtDate(t.created_at)}</b></div>
          <div>شروع سفر: <b style={{ display: 'block', marginTop: 2 }}>{fmtDate(t.started_at)}</b></div>
          <div>پایان سفر: <b style={{ display: 'block', marginTop: 2 }}>{fmtDate(t.ended_at)}</b></div>
          <div>فعالسازی حراج: <b style={{ display: 'block', marginTop: 2 }}>{fmtDate(t.auction_activated_at)}</b></div>
          <div>انقضای حراج: <b style={{ display: 'block', marginTop: 2 }}>{fmtDate(t.auction_expires_at)}</b></div>
          <div>قفل Intent: <b style={{ display: 'block', marginTop: 2 }}>{fmtDate(t.intent_locked_at)}</b></div>
        </div>
      </div>

      {/* ۶. شناسه های سیستم */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, fontSize: 11 }}>
        <span className="id-tag"><Hash size={11} /> Driver: {t.driver_id || '—'}</span>
        <span className="id-tag"><Hash size={11} /> Intent: {t.intent_id || '—'}</span>
        <span className="id-tag"><Hash size={11} /> Auction: {t.auction_id || '—'}</span>
      </div>

      {/* ۷. دکمه نمایش بادی JSON مینیاتوری */}
      <div style={{ borderTop: `1px solid ${T.border}`, paddingTop: 12, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 10 }}>
        <button
          onClick={onToggleJson}
          className="action-btn-ui"
          style={{
            background: T.bg,
            border: `1px solid ${T.border}`,
            color: T.textSecondary,
            padding: '5px 12px',
            borderRadius: 8,
            fontSize: 11.5,
            fontWeight: 600,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6
          }}
        >
          <FileCode size={13} />
          <span>{showJson ? 'پنهان‌‌سازی JSON خام' : 'مشاهده JSON خام'}</span>
        </button>

        {showJson && (
          <pre dir="ltr" style={{
            width: '100%',
            boxSizing: 'border-box',
            margin: 0,
            padding: 14,
            background: '#0f172a',
            color: '#38bdf8',
            borderRadius: 12,
            fontSize: 11.5,
            fontFamily: 'monospace',
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-all',
            maxHeight: 280,
            overflowY: 'auto',
            border: '1px solid #1e293b'
          }}>
            {JSON.stringify(t, null, 2)}
          </pre>
        )}
      </div>

    </div>
  );
}

function TripRow({ t, open, onToggle }) {
  const [showJson, setShowJson] = useState(false);
  const passengers = t.passengers || [];
  const phones = passengers.map((p) => p.passenger_phone).filter(Boolean);

  return (
    <>
      <tr style={{ background: open ? `${T.accent}08` : 'transparent', transition: 'background 0.2s ease' }}>
        <td dir="ltr">
          <span style={{ fontFamily: 'monospace', fontWeight: 700, fontSize: 12.5, color: T.accent }}>
            #{String(t.id || '').slice(0, 8)}
          </span>
        </td>
        <td><StatusBadge map={TRIP_STATUS} value={t.status} /></td>
        <td dir="ltr">
          {t.driver_phone ? (
            <a href={`tel:${t.driver_phone}`} style={{ color: T.text, textDecoration: 'none', fontWeight: 600 }}>
              {t.driver_phone}
            </a>
          ) : '—'}
        </td>
        <td>
          <div style={{ display: 'grid', gap: 2 }}>
            <span style={{ fontWeight: 600 }}>{(t.passenger_count ?? passengers.length).toLocaleString('fa-IR')} نفر</span>
            {phones[0] && (
              <span dir="ltr" style={{ color: T.textSecondary, fontSize: 11, textAlign: 'right' }}>
                {phones[0]}{phones.length > 1 ? ` (+${phones.length - 1})` : ''}
              </span>
            )}
          </div>
        </td>
        <td>{percent(t.discount_percent)}</td>
        <td style={{ fontWeight: 700, color: T.text }}>{money(t.final_fare)}</td>
        <td style={{ fontSize: 12, color: T.textSecondary }}>{fmtDate(t.created_at)}</td>
        <td>
          <button
            onClick={onToggle}
            className="action-btn-ui"
            style={{
              background: open ? T.accent : T.surface2 || T.bg,
              color: open ? '#ffffff' : T.text,
              border: `1px solid ${open ? T.accent : T.border}`,
              padding: '6px 14px',
              borderRadius: 8,
              fontSize: 12,
              fontWeight: 600,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 5
            }}
          >
            <span>{open ? 'بستن' : 'جزئیات'}</span>
            {open ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </td>
      </tr>

      {open && (
        <tr>
          <td colSpan={8} style={{ padding: 0, borderBottom: `1px solid ${T.border}`, background: T.bg }}>
            <div style={{ padding: '8px 16px' }}>
              <TripDetails t={t} showJson={showJson} onToggleJson={() => setShowJson((v) => !v)} />
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

const DEFAULT_ORDERING = '-created_at';

const COLS = [
  { label: 'شناسه' },
  { label: 'وضعیت', sort: 'status' },
  { label: 'راننده', sort: 'driver_phone' },
  { label: 'مسافران', sort: 'passenger_count' },
  { label: 'تخفیف', sort: 'discount_percent' },
  { label: 'کرایه نهایی', sort: 'final_fare' },
  { label: 'تاریخ ثبت', sort: 'created_at' },
  { label: 'عملیات' },
];

function useDebouncedValue(value, ms) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms);
    return () => clearTimeout(id);
  }, [value, ms]);
  return v;
}

function downloadBlob(blob) {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  const name = `hamsuo-trips-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(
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

export default function TripsPanel() {
  const [draft, setDraft] = useState(EMPTY_FILTERS);
  const filters = useDebouncedValue(draft, 450); // فیلتر اعمال‌شده (بعد از مکث تایپ)
  const [ordering, setOrdering] = useState(DEFAULT_ORDERING);
  const [openId, setOpenId] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState('');

  // بدنه‌ی فیلتر؛ هم برای لیست هم برای CSV (دقیقاً یکی)
  const body = { ...buildFilterBody(filters), ordering };
  const bodyKey = JSON.stringify(body);

  // صفحه با تغییر فیلتر/مرتب‌سازی خودکار به ۱ برمی‌گردد (بدون درخواست اضافه)
  const [pg, setPg] = useState({ key: '', page: 1 });
  const page = pg.key === bodyKey ? pg.page : 1;
  const setPage = (p) => setPg({ key: bodyKey, page: p });

  const { data, loading, error, reload } = useAdminList(listTrips, {
    ...body,
    page,
    page_size: PAGE_SIZE,
  });
  const rows = data?.results || [];
  const activeCount = countActiveFilters(draft);

  const toggleSort = (key) =>
    setOrdering((cur) => {
      if (cur === `-${key}`) return key; // نزولی → صعودی
      if (cur === key) return DEFAULT_ORDERING; // صعودی → پیش‌فرض
      return `-${key}`; // اول: نزولی
    });

  const handleExport = async () => {
    setExporting(true);
    setExportError('');
    try {
      downloadBlob(await exportTrips(body));
    } catch (e) {
      setExportError(getErrorMessage(e));
    } finally {
      setExporting(false);
    }
  };

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 16 }}>
        <TripFilters
          value={draft}
          onChange={setDraft}
          onReset={() => setDraft(EMPTY_FILTERS)}
          activeCount={activeCount}
        />

        {/* نوار نتیجه + خروجی */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 10,
          }}
        >
          <span style={{ fontSize: 12.5, color: T.textSecondary }}>
            {data ? `${Number(data.count).toLocaleString('fa-IR')} سفر یافت شد` : '…'}
          </span>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {exportError && (
              <span style={{ fontSize: 12, color: '#ef4444' }}>{exportError}</span>
            )}
            <button
              type="button"
              onClick={handleExport}
              disabled={exporting || !data || data.count === 0}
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
                opacity: exporting || !data || data.count === 0 ? 0.55 : 1,
                cursor: exporting ? 'wait' : 'pointer',
              }}
            >
              <Download size={15} />
              <span>{exporting ? 'در حال آماده‌سازی…' : 'خروجی CSV'}</span>
            </button>
          </div>
        </div>

        <Notice
          loading={loading && !data}
          error={error}
          empty={!loading && !error && rows.length === 0}
          emptyText={activeCount ? 'سفری با این فیلترها پیدا نشد.' : 'سفری ثبت نشده است.'}
          onRetry={reload}
        />

        {rows.length > 0 && (
          <div
            style={{
              background: T.surface,
              border: `1px solid ${T.border}`,
              borderRadius: 16,
              overflow: 'hidden',
              boxShadow: '0 4px 20px rgba(0,0,0,0.02)',
              opacity: loading ? 0.6 : 1,
              transition: 'opacity .15s ease',
            }}
          >
            <div style={{ overflowX: 'auto' }}>
              <table className="modern-table">
                <thead>
                  <tr>
                    {COLS.map((c) => {
                      if (!c.sort) return <th key={c.label}>{c.label}</th>;
                      const active = ordering.replace('-', '') === c.sort;
                      const desc = ordering.startsWith('-');
                      const Icon = !active ? ChevronsUpDown : desc ? ArrowDown : ArrowUp;
                      return (
                        <th
                          key={c.label}
                          onClick={() => toggleSort(c.sort)}
                          aria-sort={!active ? 'none' : desc ? 'descending' : 'ascending'}
                          style={{
                            cursor: 'pointer',
                            userSelect: 'none',
                            color: active ? T.accent : undefined,
                          }}
                        >
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                            {c.label}
                            <Icon size={13} style={{ opacity: active ? 1 : 0.4 }} />
                          </span>
                        </th>
                      );
                    })}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((t) => (
                    <TripRow
                      key={t.id}
                      t={t}
                      open={openId === t.id}
                      onToggle={() => setOpenId(openId === t.id ? null : t.id)}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {data && <Pager page={page} pageSize={PAGE_SIZE} total={data.count} onPage={setPage} />}
      </div>
    </>
  );
}