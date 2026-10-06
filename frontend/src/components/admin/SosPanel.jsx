import React, { useState } from 'react';
import {
  Siren,
  CheckCircle2,
  Phone,
  User,
  Car,
  Clock,
  Navigation2,
  FileText,
  AlertTriangle,
  Loader2,
  ShieldCheck,
  PhoneCall,
  ChevronDown,
  ChevronUp,
  MapPin,
  Fingerprint,
  Info,
  Copy,
  Check
} from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { useRealtimeEvent } from '../../hooks/useRealtime';
import { listSos, resolveSos } from '../../services/admin/adminApi';
import { getErrorMessage } from '../../services/api/client';
import { T, FONT } from '../common/ui';
import { Notice, Pager, StatusBadge, SOS_STATUS, fmtDate } from './AdminUI';

const PAGE_SIZE = 20;

const CSS = `
@keyframes pulseDanger {
  0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.4); }
  70% { box-shadow: 0 0 0 10px rgba(239, 68, 68, 0); }
  100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
}

@keyframes fadeInCard {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.sos-card-anim {
  animation: fadeInCard 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.sos-card-active {
  border: 1px solid rgba(239, 68, 68, 0.4) !important;
  background: linear-gradient(135deg, ${T.surface || '#ffffff'} 0%, rgba(239, 68, 68, 0.03) 100%) !important;
  animation: pulseDanger 2.5s infinite;
}

.sos-card-resolved {
  border: 1px solid ${T.border || 'rgba(0, 0, 0, 0.08)'} !important;
  background: ${T.surface || '#ffffff'} !important;
  opacity: 0.9;
}

.person-box {
  background: ${T.bg || '#f8fafc'};
  border: 1px solid ${T.border || '#e2e8f0'};
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  transition: all 0.2s ease;
}

.btn-sos-action {
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  cursor: pointer;
  outline: none;
  border: none;
}
.btn-sos-action:hover:not(:disabled) {
  transform: translateY(-1px);
  filter: brightness(1.05);
}

.details-panel {
  background: ${T.bg || '#f8fafc'};
  border: 1px solid ${T.border || '#e2e8f0'};
  border-radius: 12px;
  padding: 16px;
  display: grid;
  gap: 12px;
  margin-top: 8px;
}
`;

// کامپوننت کپی ID
function CopyableId({ label, value }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    if (!value) return;
    navigator.clipboard.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, fontSize: 12 }}>
      <span style={{ color: T.textSecondary }}>{label}:</span>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <code dir="ltr" style={{ background: `${T.border}40`, padding: '2px 6px', borderRadius: 6, fontSize: 11, fontFamily: 'monospace', color: T.text }}>
          {value || '—'}
        </code>
        {value && (
          <button
            onClick={handleCopy}
            title="کپی شناسه"
            style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: copied ? T.success : T.textSecondary, padding: 2, display: 'flex' }}
          >
            {copied ? <Check size={14} /> : <Copy size={14} />}
          </button>
        )}
      </div>
    </div>
  );
}

function PersonCard({ role, title, name, phone, icon: Icon, isTriggerer }) {
  return (
    <div className="person-box" style={{ position: 'relative', borderColor: isTriggerer ? T.danger : undefined }}>
      {isTriggerer && (
        <span style={{
          position: 'absolute',
          top: -10,
          right: 12,
          background: T.danger,
          color: '#fff',
          fontSize: 10,
          fontWeight: 700,
          padding: '2px 8px',
          borderRadius: 6
        }}>
          ارسال کننده هشدار
        </span>
      )}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <div style={{
          width: 36,
          height: 36,
          borderRadius: 10,
          background: role === 'passenger' ? `${T.primary}12` : `${T.accent || '#3b82f6'}12`,
          color: role === 'passenger' ? T.primary : (T.accent || '#3b82f6'),
          display: 'grid',
          placeItems: 'center',
          flexShrink: 0
        }}>
          <Icon size={18} />
        </div>
        <div style={{ display: 'grid', gap: 2 }}>
          <span style={{ color: T.textSecondary, fontSize: 11, fontWeight: 500 }}>{title}</span>
          <b style={{ color: T.text, fontSize: 13.5, fontFamily: FONT }}>{name || 'بدون نام'}</b>
        </div>
      </div>

      {phone ? (
        <a
          href={`tel:${phone}`}
          dir="ltr"
          title={`تماس با ${title}`}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
            padding: '6px 12px',
            borderRadius: 8,
            background: T.surface,
            border: `1px solid ${T.border}`,
            color: T.accent || '#3b82f6',
            fontSize: 12,
            fontWeight: 600,
            textDecoration: 'none',
            boxShadow: '0 2px 6px rgba(0,0,0,0.02)'
          }}
        >
          <PhoneCall size={13} />
          <span>{phone}</span>
        </a>
      ) : (
        <span style={{ color: T.textSecondary, fontSize: 12 }}>—</span>
      )}
    </div>
  );
}

export default function SosPanel() {
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useAdminList(listSos, { page, page_size: PAGE_SIZE });
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState('');

  // استیت نگهدارنده کارت‌های بازشده برای نمایش جزئیات
  const [expandedIds, setExpandedIds] = useState({});

  useRealtimeEvent('sos.activated', () => reload());
  useRealtimeEvent('sos.resolved', () => reload());

  const toggleDetails = (id) => {
    setExpandedIds(prev => ({ ...prev, [id]: !prev[id] }));
  };

  async function resolve(id) {
    if (!window.confirm('آیا از بررسی و بستن این هشدار SOS اطمینان دارید؟')) return;
    setBusyId(id);
    setActionError('');
    try {
      await resolveSos(id);
      await reload();
    } catch (e) {
      setActionError(getErrorMessage(e));
    } finally {
      setBusyId(null);
    }
  }

  const results = data?.results || [];

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 18 }}>

        {/* هدر بخش SOS */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{
              width: 42,
              height: 42,
              borderRadius: 12,
              background: `${T.danger}15`,
              color: T.danger,
              display: 'grid',
              placeItems: 'center',
              boxShadow: `0 4px 14px ${T.danger}25`
            }}>
              <Siren size={22} />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: T.text, fontFamily: FONT }}>
                درخواست‌های اضطراری (SOS)
              </h2>
              <span style={{ fontSize: 12.5, color: T.textSecondary }}>
                مجموع کارهای ثبت‌شده: {data?.total || 0} مورد
              </span>
            </div>
          </div>
        </div>

        {/* پیام خطای عملیاتی */}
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
            fontWeight: 500,
            border: `1px solid ${T.danger}20`
          }}>
            <AlertTriangle size={18} />
            <span>{actionError}</span>
          </div>
        )}

        <Notice
          loading={loading && !data}
          error={error}
          empty={!loading && !error && results.length === 0}
          emptyText="هیچ هشدار اضطراری (SOS) فعال یا ثبت‌شده‌ای وجود ندارد."
          onRetry={reload}
        />

        {/* لیست کارت‌های SOS */}
        <div style={{ display: 'grid', gap: 14 }}>
          {results.map((s) => {
            const open = s.status === 'active' || s.status === 'acknowledged';
            const isExpanded = expandedIds[s.id];

            return (
              <div
                key={s.id}
                className={`sos-card-anim ${open ? 'sos-card-active' : 'sos-card-resolved'}`}
                style={{
                  borderRadius: 18,
                  padding: '20px 22px',
                  display: 'grid',
                  gap: 16,
                  boxShadow: open ? '0 10px 30px -10px rgba(239, 68, 68, 0.15)' : '0 2px 10px rgba(0,0,0,0.02)',
                  position: 'relative',
                  overflow: 'hidden'
                }}
              >
                {/* نوار وضعیت جانبی برای کارت‌های فعال */}
                {open && (
                  <div style={{
                    position: 'absolute',
                    top: 0,
                    right: 0,
                    bottom: 0,
                    width: 5,
                    background: T.danger
                  }} />
                )}

                {/* هدر کارت */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <StatusBadge map={SOS_STATUS} value={s.status} />

                    <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: T.textSecondary, fontSize: 12.5 }}>
                      <Clock size={14} />
                      <span>زمان ثبت: <b>{fmtDate(s.created_at)}</b></span>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <div style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 6,
                      padding: '4px 10px',
                      borderRadius: 8,
                      background: T.bg,
                      border: `1px solid ${T.border}`,
                      color: T.textSecondary,
                      fontSize: 12,
                      fontFamily: 'monospace'
                    }} dir="ltr">
                      <Navigation2 size={13} style={{ opacity: 0.7 }} />
                      <span>Trip #{String(s.trip || '—').slice(0, 8)}</span>
                    </div>

                    <button
                      onClick={() => toggleDetails(s.id)}
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 4,
                        padding: '5px 10px',
                        borderRadius: 8,
                        background: 'transparent',
                        border: `1px solid ${T.border}`,
                        color: T.primary,
                        fontSize: 12,
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                    >
                      <Info size={14} />
                      <span>{isExpanded ? 'بستن جزئیات' : 'جزئیات کامل'}</span>
                      {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </button>
                  </div>
                </div>

                {/* متن یادداشت یا علت اضطرار */}
                {s.note ? (
                  <div style={{
                    fontSize: 13.5,
                    lineHeight: 1.7,
                    background: open ? `${T.danger}08` : T.bg,
                    border: `1px solid ${open ? `${T.danger}20` : T.border}`,
                    borderRadius: 12,
                    padding: '12px 16px',
                    color: T.text,
                    display: 'flex',
                    gap: 10,
                    alignItems: 'flex-start'
                  }}>
                    <FileText size={16} style={{ color: open ? T.danger : T.textSecondary, marginTop: 2, flexShrink: 0 }} />
                    <div>
                      <b style={{ display: 'block', fontSize: 12, color: open ? T.danger : T.textSecondary, marginBottom: 2 }}>
                        پیام اضطراری:
                      </b>
                      <span>{s.note}</span>
                    </div>
                  </div>
                ) : null}

                {/* اطلاعات طرفین سفر (مسافر و راننده) */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 12 }}>
                  <PersonCard
                    role="passenger"
                    title="مسافر"
                    name={s.passenger_name}
                    phone={s.passenger_phone}
                    icon={User}
                    isTriggerer={s.triggered_by_role === 'passenger'}
                  />
                  <PersonCard
                    role="driver"
                    title="راننده"
                    name={s.driver_name}
                    phone={s.driver_phone}
                    icon={Car}
                    isTriggerer={s.triggered_by_role === 'driver'}
                  />
                </div>

                {/* پنل کشویی جزئیات کامل فنی و دیتا */}
                {isExpanded && (
                  <div className="details-panel">
                    <b style={{ fontSize: 13, color: T.text, borderBottom: `1px solid ${T.border}`, paddingBottom: 6 }}>
                      اطلاعات کامل و شناسه‌های سیستم (Technical Payload)
                    </b>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 12 }}>
                      <CopyableId label="شناسه SOS (ID)" value={s.id} />
                      <CopyableId label="شناسه سفر (Trip ID)" value={s.trip} />
                      <CopyableId label="شناسه کاربر ایجادکننده" value={s.triggered_by_user} />

                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: 12 }}>
                        <span style={{ color: T.textSecondary }}>نقش ایجادکننده:</span>
                        <b style={{ color: T.text }}>{s.triggered_by_role === 'passenger' ? 'مسافر' : 'راننده'}</b>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: 12 }}>
                        <span style={{ color: T.textSecondary }}>موقعیت مکانی (Location):</span>
                        <b style={{ color: T.text }}>{s.location ? JSON.stringify(s.location) : 'ثبت نشده'}</b>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: 12 }}>
                        <span style={{ color: T.textSecondary }}>زمان حل/بستن:</span>
                        <b style={{ color: T.text }}>{s.resolved_at ? fmtDate(s.resolved_at) : 'بسته نشده'}</b>
                      </div>
                    </div>
                  </div>
                )}

                {/* فوتر کارت: وضعیت بسته شدن یا دکمه اکشن */}
                <div style={{
                  display: 'flex',
                  justify: 'space-between',
                  alignItems: 'center',
                  borderTop: `1px solid ${T.border}`,
                  paddingTop: 14,
                  marginTop: 2,
                  flexWrap: 'wrap',
                  gap: 10
                }}>
                  {s.resolved_at ? (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: T.success, fontSize: 12.5, fontWeight: 600 }}>
                      <ShieldCheck size={16} />
                      <span>این SOS در تاریخ <b>{fmtDate(s.resolved_at)}</b> بررسی و بسته شده است.</span>
                    </div>
                  ) : (
                    <span style={{ color: T.danger, fontSize: 12.5, fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6 }}>
                      <AlertTriangle size={15} />
                      نیازمند پیگیری فوری و تماس با طرفین سفر
                    </span>
                  )}

                  {open && (
                    <button
                      onClick={() => resolve(s.id)}
                      disabled={busyId === s.id}
                      className="btn-sos-action"
                      style={{
                        background: T.success,
                        color: '#ffffff',
                        padding: '9px 20px',
                        borderRadius: 10,
                        fontSize: 12.5,
                        fontWeight: 700,
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 8,
                        boxShadow: `0 4px 14px ${T.success}35`,
                        opacity: busyId === s.id ? 0.7 : 1
                      }}
                    >
                      {busyId === s.id ? (
                        <>
                          <Loader2 size={15} className="spin" />
                          <span>در حال بستن SOS...</span>
                        </>
                      ) : (
                        <>
                          <CheckCircle2 size={16} />
                          <span>تایید و بستن SOS</span>
                        </>
                      )}
                    </button>
                  )}
                </div>

              </div>
            );
          })}
        </div>

        {/* پیجینیشن */}
        {data && <Pager page={page} pageSize={PAGE_SIZE} total={data.total} onPage={setPage} />}
      </div>
    </>
  );
}