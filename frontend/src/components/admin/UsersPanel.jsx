import React, { useEffect, useState } from 'react';
import {
  Search,
  Filter,
  User,
  Phone,
  Calendar,
  CheckCircle2,
  XCircle,
  Car,
  ShieldCheck,
  CreditCard,
  X,
  Loader2,
  UserCheck,
  Tag,
  Hash
} from 'lucide-react';
import useAdminList from '../../hooks/useAdminList';
import { listUsers, getUserDetail } from '../../services/admin/adminApi';
import { getErrorMessage } from '../../services/api/client';
import { T, FONT } from '../common/ui';
import { Badge, Notice, Pager, StatusBadge, ROLE_LABEL, fmtDate, inputStyle, tbl } from './AdminUI';

const PAGE_SIZE = 20;

const CSS = `
@keyframes modalZoomIn {
  from { opacity: 0; transform: scale(0.95) translateY(10px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}

.user-modal-card {
  animation: modalZoomIn 0.22s cubic-bezier(0.16, 1, 0.3, 1) forwards;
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

.field-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  font-size: 12.5px;
  padding: 8px 12px;
  background: ${T.bg || '#f8fafc'};
  border-radius: 8px;
  border: 1px solid ${T.border || '#e2e8f0'};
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

function Field({ label, children, icon: Icon }) {
  return (
    <div className="field-row">
      <span style={{ color: T.textSecondary, display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
        {Icon && <Icon size={14} style={{ opacity: 0.7 }} />}
        {label}
      </span>
      <b style={{ color: T.text, fontSize: 12.5, fontFamily: FONT }}>{children ?? '—'}</b>
    </div>
  );
}

function UserModal({ userId, onClose }) {
  const [user, setUser] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let alive = true;
    getUserDetail(userId)
      .then((u) => alive && setUser(u))
      .catch((e) => alive && setError(getErrorMessage(e)));
    return () => { alive = false; };
  }, [userId]);

  const dp = user?.driver_profile;
  const fullName = [user?.first_name, user?.last_name].filter(Boolean).join(' ');

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 3000,
        background: 'rgba(15, 23, 42, 0.65)',
        backdropFilter: 'blur(4px)',
        display: 'grid',
        placeItems: 'center',
        padding: 16
      }}
    >
      <div
        dir="rtl"
        onClick={(e) => e.stopPropagation()}
        className="user-modal-card"
        style={{
          width: '100%',
          maxWidth: 480,
          maxHeight: '88vh',
          overflowY: 'auto',
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 20,
          padding: 22,
          color: T.text,
          boxShadow: '0 20px 40px rgba(0,0,0,0.15)'
        }}
      >
        {/* هدر مودال */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16, paddingBottom: 12, borderBottom: `1px solid ${T.border}` }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{ width: 36, height: 36, borderRadius: 10, background: `${T.accent}15`, color: T.accent, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <User size={18} />
            </div>
            <div>
              <b style={{ fontSize: 15, display: 'block' }}>جزئیات پروفایل کاربر</b>
              <span style={{ fontSize: 11, color: T.textSecondary }}>شناسه کاربر: #{userId.slice(0, 8)}</span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="action-btn-ui"
            style={{ background: T.bg, border: `1px solid ${T.border}`, color: T.textSecondary, borderRadius: 8, padding: 6 }}
          >
            <X size={16} />
          </button>
        </div>

        {error && (
          <div style={{ color: T.danger, background: `${T.danger}10`, padding: 12, borderRadius: 10, fontSize: 13, textAlign: 'center' }}>
            {error}
          </div>
        )}

        {!user && !error && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8, color: T.textSecondary, padding: '30px 0', fontSize: 13 }}>
            <Loader2 size={18} className="animate-spin" />
            <span>در حال دریافت اطلاعات کاربر...</span>
          </div>
        )}

        {user && (
          <div style={{ display: 'grid', gap: 14 }}>

            {/* اطلاعات پایه کاربر */}
            <div style={{ display: 'grid', gap: 6 }}>
              <Field label="شماره همراه" icon={Phone}>
                <a href={`tel:${user.phone_number}`} dir="ltr" style={{ color: T.accent, textDecoration: 'none' }}>
                  {user.phone_number}
                </a>
              </Field>
              <Field label="نام و نام خانوادگی" icon={User}>{fullName || '—'}</Field>
              <Field label="نقش کاربری" icon={Tag}><StatusBadge map={ROLE_LABEL} value={user.role} /></Field>
              <Field label="تاریخ تولد" icon={Calendar}>{user.birth_date || '—'}</Field>
              <Field label="جنسیت" icon={User}>{user.gender || '—'}</Field>
              <Field label="تأیید شماره تلفن" icon={CheckCircle2}>
                {user.is_phone_verified ? (
                  <span style={{ color: T.success || '#10b981', display: 'flex', alignItems: 'center', gap: 4 }}>
                    <CheckCircle2 size={14} /> تأیید شده
                  </span>
                ) : (
                  <span style={{ color: T.danger || '#ef4444', display: 'flex', alignItems: 'center', gap: 4 }}>
                    <XCircle size={14} /> نا معتبر
                  </span>
                )}
              </Field>
              <Field label="وضعیت حساب" icon={UserCheck}>
                {user.is_active ? <Badge tone="success">فعال</Badge> : <Badge tone="danger">غیرفعال</Badge>}
              </Field>
              <Field label="تاریخ عضویت" icon={Calendar}>{fmtDate(user.created_at)}</Field>
            </div>

            {/* پروفایل راننده در صورت وجود */}
            {dp && (
              <div style={{
                background: `${T.accent}06`,
                border: `1px solid ${T.accent}25`,
                borderRadius: 14,
                padding: 14,
                display: 'grid',
                gap: 8,
                marginTop: 6
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, fontWeight: 700, color: T.accent, marginBottom: 4 }}>
                  <Car size={16} />
                  <span>اطلاعات پروفایل راننده</span>
                </div>

                <Field label="کد ملی" icon={CreditCard}><span dir="ltr">{dp.national_id || '—'}</span></Field>
                <Field label="شماره گواهینامه" icon={ShieldCheck}><span dir="ltr">{dp.license_number || '—'}</span></Field>
                <Field label="پلاک خودرو" icon={Car}>{dp.vehicle_plate || '—'}</Field>
                <Field label="مشخصات خودرو" icon={Car}>
                  {[dp.vehicle_model, dp.vehicle_color].filter(Boolean).join(' · ') || '—'}
                </Field>
                <Field label="تأیید مداری مدارک" icon={CheckCircle2}>
                  {dp.is_verified ? <Badge tone="success">تأیید شده</Badge> : <Badge tone="warning">در انتظار تأیید</Badge>}
                </Field>
                <Field label="وضعیت رانندگی" icon={UserCheck}>
                  {dp.is_active_driver ? <Badge tone="success">راننده فعال</Badge> : <Badge tone="danger">غیرفعال</Badge>}
                </Field>
              </div>
            )}

          </div>
        )}
      </div>
    </div>
  );
}

export default function UsersPanel() {
  const [page, setPage] = useState(1);
  const [role, setRole] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [openId, setOpenId] = useState(null);

  useEffect(() => {
    const t = setTimeout(() => { setSearch(searchInput.trim()); setPage(1); }, 400);
    return () => clearTimeout(t);
  }, [searchInput]);

  const { data, loading, error, reload } = useAdminList(listUsers, { role, search, page, page_size: PAGE_SIZE });
  const rows = data?.results || [];

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 16 }}>

        {/* بخش جستجو و فیلترها */}
        <div style={{
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 14,
          padding: 12,
          display: 'flex',
          gap: 10,
          flexWrap: 'wrap',
          alignItems: 'center'
        }}>
          <div style={{ position: 'relative', flex: 1, minWidth: 220 }}>
            <Search size={16} style={{ position: 'absolute', right: 12, top: '50%', transform: 'translateY(-50%)', color: T.textSecondary }} />
            <input
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="جستجو بر اساس شماره همراه یا نام..."
              style={{
                ...inputStyle,
                width: '100%',
                boxSizing: 'border-box',
                paddingRight: 36,
                background: T.bg,
                border: `1px solid ${T.border}`,
                borderRadius: 10,
                fontSize: 12.5
              }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 6, position: 'relative' }}>
            <Filter size={15} style={{ color: T.textSecondary, position: 'absolute', right: 10, pointerEvents: 'none' }} />
            <select
              value={role}
              onChange={(e) => { setRole(e.target.value); setPage(1); }}
              style={{
                ...inputStyle,
                paddingRight: 32,
                background: T.bg,
                border: `1px solid ${T.border}`,
                borderRadius: 10,
                fontSize: 12.5,
                cursor: 'pointer'
              }}
            >
              <option value="">همه‌ی نقش‌ها</option>
              <option value="passenger">مسافر</option>
              <option value="driver">راننده</option>
              <option value="admin">مدیر سیستم</option>
            </select>
          </div>
        </div>

        {/* وضعیت بارگذاری / خطا / خالی بودن */}
        <Notice
          loading={loading && !data}
          error={error}
          empty={!loading && !error && rows.length === 0}
          emptyText="کاربری با این مشخصات یافت نشد."
          onRetry={reload}
        />

        {/* جدول کاربران */}
        {rows.length > 0 && (
          <div style={{
            background: T.surface,
            border: `1px solid ${T.border}`,
            borderRadius: 16,
            overflow: 'hidden',
            boxShadow: '0 4px 20px rgba(0,0,0,0.02)'
          }}>
            <div style={{ overflowX: 'auto' }}>
              <table className="modern-table">
                <thead>
                  <tr>
                    {['شماره همراه', 'نام و نام خانوادگی', 'نقش', 'تأیید شماره', 'وضعیت', 'تاریخ عضویت', 'عملیات'].map((h, i) => (
                      <th key={i}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((u) => {
                    const fullName = [u.first_name, u.last_name].filter(Boolean).join(' ');
                    return (
                      <tr key={u.id}>
                        <td dir="ltr" style={{ fontWeight: 600 }}>
                          <a href={`tel:${u.phone_number}`} style={{ color: T.accent, textDecoration: 'none' }}>
                            {u.phone_number}
                          </a>
                        </td>
                        <td style={{ fontWeight: 600, color: T.text }}>{fullName || '—'}</td>
                        <td><StatusBadge map={ROLE_LABEL} value={u.role} /></td>
                        <td>
                          {u.is_phone_verified ? (
                            <span style={{ color: T.success || '#10b981', display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 12 }}>
                              <CheckCircle2 size={15} /> تأیید شده
                            </span>
                          ) : (
                            <span style={{ color: T.textSecondary, fontSize: 12 }}>—</span>
                          )}
                        </td>
                        <td>
                          {u.is_active ? <Badge tone="success">فعال</Badge> : <Badge tone="danger">غیرفعال</Badge>}
                        </td>
                        <td style={{ fontSize: 12, color: T.textSecondary }}>{fmtDate(u.created_at)}</td>
                        <td>
                          <button
                            onClick={() => setOpenId(u.id)}
                            className="action-btn-ui"
                            style={{
                              background: T.bg,
                              color: T.text,
                              border: `1px solid ${T.border}`,
                              padding: '5px 12px',
                              borderRadius: 8,
                              fontSize: 12,
                              fontWeight: 600
                            }}
                          >
                            جزئیات
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* صفحه‌بندی */}
        {data && <Pager page={page} pageSize={PAGE_SIZE} total={data.count} onPage={setPage} />}

        {/* مودال مشاهده جزئیات کاربر */}
        {openId && <UserModal userId={openId} onClose={() => setOpenId(null)} />}
      </div>
    </>
  );
}