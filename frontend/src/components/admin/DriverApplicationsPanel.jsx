import React, { useState, Fragment } from 'react';
import {
  User, Car, FileText, CheckCircle, XCircle,
  AlertCircle, Clock, ShieldCheck, CreditCard, Sparkles
} from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { listDriverApplications, reviewDriverApplication } from '../../services/admin/adminApi';
import { getErrorMessage } from '../../services/api/client';
import { T, FONT } from '../common/ui';
import { Notice, Pager, StatusBadge, APP_STATUS, fmtDate, Input, miniBtn, tbl } from './AdminUI';

const CSS = `
@keyframes expand-row {
  from { opacity: 0; transform: translateY(-6px); }
  to { opacity: 1; transform: translateY(0); }
}
.expand-anim { animation: expand-row 0.25s cubic-bezier(0.16, 1, 0.3, 1) both; }

.table-row-hover {
  transition: background-color 0.15s ease, transform 0.15s ease;
}
.table-row-hover:hover {
  background-color: rgba(255, 255, 255, 0.03) !important;
}

.tab-btn {
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}
.tab-btn:hover:not(.active) {
  background-color: rgba(255, 255, 255, 0.05);
  color: ${T.text};
}
`;

const PAGE_SIZE = 20;
const FILTERS = [
  { id: 'all', label: 'همه درخواست‌ها', icon: FileText },
  { id: 'pending', label: 'در انتظار بررسی', icon: Clock },
  { id: 'approved', label: 'تأیید شده', icon: CheckCircle },
  { id: 'rejected', label: 'رد شده', icon: XCircle },
];

// کامپوننت اختصاصی پلاک ایران (تمیز، مینیمال و واضع)
function IranianPlate({ value }) {
  if (!value) return <span style={{ color: T.textSecondary, fontSize: 12 }}>—</span>;

  const cleanValue = String(value).replace(/\s+/g, '').trim();
  const plateRegex = /^(\d{2})([\u0600-\u06FFa-zA-Z]+)(\d{3})(\d{2})$/;
  const match = cleanValue.match(plateRegex);

  let part1 = '', letter = '', part2 = '', cityCode = '';

  if (match) {
    part1 = match[1];
    letter = match[2];
    part2 = match[3];
    cityCode = match[4];
  } else {
    part1 = cleanValue;
  }

  return (
    <div style={{
      display: 'inline-flex',
      alignItems: 'stretch',
      borderRadius: 7,
      border: '1.5px solid #0f172a',
      background: '#ffffff',
      overflow: 'hidden',
      boxShadow: '0 2px 5px rgba(0,0,0,0.08)',
      direction: 'ltr',
      fontFamily: FONT,
      height: 36,
      userSelect: 'none',
      flexShrink: 0,
    }}>
      {/* پرچم و IRAN */}
      <div style={{
        background: '#1d4ed8',
        color: '#fff',
        padding: '0 6px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'space-between',
        paddingTop: 3,
        paddingBottom: 3,
        borderRight: '1px solid #0f172a',
      }}>
        <div style={{ width: 13, height: 7, display: 'flex', flexDirection: 'column', border: '0.5px solid rgba(255,255,255,0.4)', borderRadius: 1 }}>
          <div style={{ flex: 1, background: '#22c55e' }} />
          <div style={{ flex: 1, background: '#ffffff' }} />
          <div style={{ flex: 1, background: '#ef4444' }} />
        </div>
        <span style={{ fontSize: 6.5, fontWeight: 900, letterSpacing: '0.4px', opacity: 0.95, fontFamily: 'sans-serif' }}>I.R.IRAN</span>
      </div>

      {/* اعداد اصلی و حرف */}
      <div style={{
        padding: '0 10px',
        display: 'flex',
        alignItems: 'center',
        gap: 5,
        fontWeight: 800,
        fontSize: 15,
        color: '#0f172a',
      }}>
        {match ? (
          <>
            <span style={{ letterSpacing: '1px' }}>{part1}</span>
            <span style={{ fontSize: 14, fontWeight: 900, padding: '0 2px', color: '#1e293b' }}>{letter}</span>
            <span style={{ letterSpacing: '1px' }}>{part2}</span>
          </>
        ) : (
          <span>{part1}</span>
        )}
      </div>

      {/* کد شهر */}
      <div style={{
        borderLeft: '1px solid #0f172a',
        padding: '0 7px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        background: '#f8fafc',
        minWidth: 32,
      }}>
        <span style={{ fontSize: 6.5, color: '#64748b', fontWeight: 800, marginBottom: -1 }}>ایران</span>
        <span style={{ fontSize: 12.5, fontWeight: 900, color: '#0f172a' }}>{cityCode || '—'}</span>
      </div>
    </div>
  );
}

export default function DriverApplicationsPanel() {
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState('all');
  const { data, loading, error, reload } = useAdminList(listDriverApplications, { page, page_size: PAGE_SIZE });
  const [busyId, setBusyId] = useState(null);
  const [rejectingId, setRejectingId] = useState(null);
  const [reason, setReason] = useState('');
  const [actionError, setActionError] = useState('');

  async function review(id, status, rejection_reason) {
    setBusyId(id);
    setActionError('');
    try {
      await reviewDriverApplication({ application_id: id, status, rejection_reason });
      setRejectingId(null);
      setReason('');
      await reload();
    } catch (e) {
      setActionError(getErrorMessage(e));
    } finally {
      setBusyId(null);
    }
  }

  const all = data?.results || [];
  const rows = filter === 'all' ? all : all.filter((a) => a.status === filter);
  const totalCount = data?.count || 0;

  // محاسبه آمار سریع
  const stats = {
    all: totalCount,
    pending: all.filter(a => a.status === 'pending').length,
    approved: all.filter(a => a.status === 'approved').length,
    rejected: all.filter(a => a.status === 'rejected').length,
  };

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 24 }}>

        {/* هدر اصلی */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 16,
          background: T.surface,
          padding: '18px 22px',
          borderRadius: 16,
          border: `1px solid ${T.border}`,
          boxShadow: '0 4px 20px rgba(0,0,0,0.03)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <div style={{
              width: 44,
              height: 44,
              padding: 10,
              background: `linear-gradient(135deg, ${T.primary}25, ${T.primary}10)`,
              borderRadius: 12,
              color: T.primary,
              display: 'grid',
              placeItems: 'center',
              border: `1px solid ${T.primary}30`
            }}>
              <ShieldCheck size={22} />
            </div>
            <div>
              <h1 style={{ fontSize: 17, fontWeight: 700, margin: 0, color: T.text }}>درخواست‌های راننده</h1>
              <span style={{ fontSize: 12.5, color: T.textSecondary, marginTop: 3, display: 'block' }}>
                بررسی مدارک، پلاک و تأیید هویت رانندگان جدید
              </span>
            </div>
          </div>

          {/* تب‌های فیلتر */}
          <div style={{
            display: 'flex',
            gap: 4,
            flexWrap: 'wrap',
            background: T.bg,
            padding: 4,
            borderRadius: 12,
            border: `1px solid ${T.border}`
          }}>
            {FILTERS.map((f) => {
              const Icon = f.icon;
              const isActive = filter === f.id;
              return (
                <button
                  key={f.id}
                  onClick={() => { setFilter(f.id); setPage(1); }}
                  className={`tab-btn ${isActive ? 'active' : ''}`}
                  style={{
                    display: 'flex', alignItems: 'center', gap: 7,
                    padding: '8px 14px',
                    borderRadius: 9,
                    fontSize: 12.5,
                    fontWeight: isActive ? 700 : 500,
                    fontFamily: FONT,
                    border: 'none',
                    background: isActive ? T.primary : 'transparent',
                    color: isActive ? '#fff' : T.textSecondary,
                    cursor: 'pointer',
                    boxShadow: isActive ? `0 2px 10px ${T.primary}40` : 'none',
                  }}
                >
                  <Icon size={14} strokeWidth={isActive ? 2.5 : 2} />
                  {f.label}
                  {stats[f.id] > 0 && (
                    <span style={{
                      fontSize: 11,
                      padding: '1px 6px',
                      borderRadius: 10,
                      background: isActive ? 'rgba(255,255,255,0.25)' : `${T.surface2}`,
                      color: isActive ? '#fff' : T.textSecondary
                    }}>
                      {stats[f.id]}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* نمایش پیام خطا */}
        {actionError && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 10,
            padding: '14px 18px',
            background: `${T.danger}12`,
            border: `1px solid ${T.danger}35`,
            borderRadius: 12,
            color: T.danger,
            fontSize: 13,
            fontWeight: 500,
          }}>
            <AlertCircle size={18} />
            {actionError}
          </div>
        )}

        <Notice
          loading={loading && !data}
          error={error}
          empty={!loading && !error && rows.length === 0}
          emptyText={filter === 'all' ? 'هیچ درخواستی ثبت نشده است.' : `درخواستی با وضعیت «${FILTERS.find(f => f.id === filter)?.label}» یافت نشد.`}
          onRetry={reload}
        />

        {rows.length > 0 && (
          <div style={{ display: 'grid', gap: 16 }}>
            <div style={{ ...tbl.wrap, borderRadius: 14, overflow: 'hidden', border: `1px solid ${T.border}` }}>
              <table style={tbl.table}>
                <thead>
                  <tr style={{ background: T.surface }}>
                    <th style={{ ...tbl.th, width: 220, padding: '14px 16px' }}>متقاضی</th>
                    <th style={tbl.th}>کد ملی</th>
                    <th style={tbl.th}>گواهینامه</th>
                    <th style={tbl.th}>خودرو و پلاک</th>
                    <th style={tbl.th}>وضعیت</th>
                    <th style={tbl.th}>تاریخ ثبت</th>
                    <th style={{ ...tbl.th, textAlign: 'center', width: 140 }}>عملیات</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((a) => {
                    const pending = a.status === 'pending';
                    const isRejecting = rejectingId === a.id;
                    const isBusy = busyId === a.id;

                    return (
                      <Fragment key={a.id}>
                        <tr {...tbl.row} className="table-row-hover">
                          <td style={{ ...tbl.td, padding: '14px 16px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                              <div style={{
                                width: 40, height: 40, borderRadius: 12,
                                background: `linear-gradient(135deg, ${T.accent}20, ${T.accent}08)`,
                                color: T.accent,
                                display: 'grid', placeItems: 'center', flexShrink: 0,
                                border: `1px solid ${T.accent}25`
                              }}>
                                <User size={19} />
                              </div>
                              <div style={{ display: 'grid', gap: 3 }}>
                                <b style={{ fontSize: 13.5, fontWeight: 600, color: T.text }}>{a.full_name || 'بدون نام'}</b>
                                {a.phone_number && (
                                  <span dir="ltr" style={{ fontSize: 11.5, color: T.textSecondary, fontFamily: 'monospace' }}>
                                    {a.phone_number}
                                  </span>
                                )}
                              </div>
                            </div>
                          </td>
                          <td style={tbl.td}>
                            {a.national_id ? (
                              <span dir="ltr" style={{
                                fontFamily: 'monospace', fontSize: 12.5, fontWeight: 500,
                                background: T.bg, padding: '5px 9px', borderRadius: 7,
                                border: `1px solid ${T.border}`, color: T.text
                              }}>
                                {a.national_id}
                              </span>
                            ) : <span style={{ color: T.textSecondary }}>—</span>}
                          </td>
                          <td style={tbl.td}>
                            {a.license_number ? (
                              <span dir="ltr" style={{ fontSize: 12.5, color: T.text, fontFamily: 'monospace', fontWeight: 500 }}>
                                {a.license_number}
                              </span>
                            ) : <span style={{ color: T.textSecondary }}>—</span>}
                          </td>
                          <td style={tbl.td}>
                            <div style={{ display: 'grid', gap: 8 }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12.5, fontWeight: 500, color: T.textSecondary }}>
                                <Car size={14} style={{ color: T.primary }} />
                                {a.vehicle_model || 'نامشخص'} {a.vehicle_color ? `(${a.vehicle_color})` : ''}
                              </div>
                              <IranianPlate value={a.vehicle_plate} />
                            </div>
                          </td>
                          <td style={tbl.td}>
                            <StatusBadge map={APP_STATUS} value={a.status} />
                            {a.status === 'rejected' && a.rejection_reason && (
                              <div style={{
                                marginTop: 8, fontSize: 11.5, color: T.danger,
                                background: `${T.danger}10`, padding: '6px 10px', borderRadius: 8,
                                borderRight: `3px solid ${T.danger}`, maxWidth: 220, lineHeight: 1.4
                              }}>
                                {a.rejection_reason}
                              </div>
                            )}
                          </td>
                          <td style={tbl.td}>
                            <span style={{ fontSize: 12, color: T.textSecondary, fontWeight: 500 }}>
                              {fmtDate(a.created_at)}
                            </span>
                          </td>
                          <td style={{ ...tbl.td, textAlign: 'center' }}>
                            {pending ? (
                              <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                                <button
                                  onClick={() => review(a.id, 'approved')}
                                  disabled={isBusy}
                                  style={{
                                    ...miniBtn(T.success, '#fff', isBusy),
                                    padding: '7px 12px',
                                    borderRadius: 8,
                                    fontSize: 12,
                                    fontWeight: 600
                                  }}
                                  title="تأیید درخواست"
                                >
                                  <CheckCircle size={13} strokeWidth={2.5} />
                                  تأیید
                                </button>
                                <button
                                  onClick={() => { setRejectingId(isRejecting ? null : a.id); setReason(''); }}
                                  disabled={isBusy}
                                  style={{
                                    ...miniBtn(T.danger, '#fff', isBusy, 'outline'),
                                    padding: '7px 12px',
                                    borderRadius: 8,
                                    fontSize: 12,
                                    fontWeight: 600
                                  }}
                                  title="رد درخواست"
                                >
                                  <XCircle size={13} />
                                  رد
                                </button>
                              </div>
                            ) : (
                              <span style={{ color: T.textSecondary, fontSize: 12 }}>—</span>
                            )}
                          </td>
                        </tr>

                        {/* فرم بازشونده دلیل رد */}
                        {isRejecting && (
                          <tr className="expand-anim">
                            <td colSpan={7} style={{
                              ...tbl.td,
                              background: `${T.danger}06`,
                              borderTop: `1px dashed ${T.danger}30`,
                              borderBottom: `1px dashed ${T.danger}30`,
                              padding: '18px 24px'
                            }}>
                              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14, flexWrap: 'wrap' }}>
                                <div style={{ flex: 1, minWidth: 280, display: 'grid', gap: 8 }}>
                                  <label style={{ fontSize: 12.5, fontWeight: 600, color: T.danger, display: 'flex', alignItems: 'center', gap: 5 }}>
                                    <AlertCircle size={14} />
                                    علت رد درخواست (ضروری)
                                  </label>
                                  <Input
                                    value={reason}
                                    onChange={(e) => setReason(e.target.value)}
                                    placeholder="مثلاً: عدم تطابق عکس مدارک با مشخصات فردی..."
                                    autoFocus
                                    style={{ borderColor: `${T.danger}40`, borderRadius: 8, padding: '9px 12px' }}
                                  />
                                </div>
                                <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end', paddingTop: 26 }}>
                                  <button
                                    onClick={() => review(a.id, 'rejected', reason.trim())}
                                    disabled={!reason.trim() || isBusy}
                                    style={{
                                      ...miniBtn(T.danger, '#fff', !reason.trim() || isBusy),
                                      padding: '8px 16px',
                                      borderRadius: 8,
                                      fontWeight: 600
                                    }}
                                  >
                                    {isBusy ? 'در حال ثبت...' : 'ثبت نهایی رد'}
                                  </button>
                                  <button
                                    onClick={() => { setRejectingId(null); setReason(''); }}
                                    style={{
                                      ...miniBtn(T.surface2, T.text, false, 'outline'),
                                      padding: '8px 16px',
                                      borderRadius: 8
                                    }}
                                  >
                                    انصراف
                                  </button>
                                </div>
                              </div>
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <Pager page={page} pageSize={PAGE_SIZE} total={totalCount} onPage={setPage} />
          </div>
        )}
      </div>
    </>
  );
}