import React, { useEffect, useState } from 'react';
import {
  Users,
  Car,
  Navigation,
  DollarSign,
  TrendingUp,
  Clock,
  ArrowUpRight,
  ArrowDownRight,
  Zap,
  Activity,
  Layers,
  ChevronLeft,
  CheckCircle2,
  AlertCircle,
  BarChart3,
  RefreshCw
} from 'lucide-react';
import { listTrips, listUsers } from '../../services/admin/adminApi';
import { T, FONT } from '../common/ui';
import { StatusBadge, TRIP_STATUS, ROLE_LABEL, fmtDate } from './AdminUI';

const CSS = `
@keyframes pulseGlow {
  0% { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.4); }
  70% { box-shadow: 0 0 0 10px rgba(59, 130, 246, 0); }
  100% { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0); }
}

.kpi-main-card {
  background: ${T.surface || '#ffffff'};
  border: 1px solid ${T.border || '#e2e8f0'};
  border-radius: 18px;
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
  position: relative;
  overflow: hidden;
  box-shadow: 0 2px 10px rgba(0,0,0,0.02);
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}
.kpi-main-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 12px 24px rgba(0,0,0,0.06);
}

.kpi-icon-wrapper {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.quick-action-card {
  background: ${T.surface};
  border: 1px solid ${T.border};
  border-radius: 14px;
  padding: 14px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  transition: all 0.2s ease;
}
.quick-action-card:hover {
  background: ${T.surface2 || T.bg};
  border-color: ${T.accent};
  transform: translateY(-1px);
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
`;

function StatCard({ title, value, subtext, icon: Icon, color = '#3b82f6', isUp = true }) {
  return (
    <div className="kpi-main-card">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span style={{ color: T.textSecondary, fontSize: 13, fontWeight: 500 }}>{title}</span>
        <div className="kpi-icon-wrapper" style={{ background: `${color}14`, color: color }}>
          <Icon size={22} />
        </div>
      </div>
      <div>
        <div style={{ fontSize: 24, fontWeight: 800, color: T.text, fontFamily: FONT, letterSpacing: '-0.5px' }}>
          {value}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginTop: 6, fontSize: 11.5, color: isUp ? '#10b981' : T.textSecondary }}>
          {isUp ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
          <span>{subtext}</span>
        </div>
      </div>
    </div>
  );
}

export default function DashboardOverview({ onNavigate }) {
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalDrivers: 0,
    totalTrips: 0,
    activeTrips: 0,
    totalRevenue: 0,
    recentTrips: []
  });
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      // لیست همزمان کاربران و سفرها از API واقعی
      const [usersRes, tripsRes] = await Promise.all([
        listUsers({ page: 1, page_size: 50 }).catch(() => ({ count: 0, results: [] })),
        listTrips({ page: 1, page_size: 10 }).catch(() => ({ count: 0, results: [] }))
      ]);

      const usersList = usersRes?.results || [];
      const tripsList = tripsRes?.results || [];

      // محاسبه‌ی مقادیر آماری واقعی
      const drivers = usersList.filter((u) => u.role === 'driver').length;
      const totalFare = tripsList.reduce((acc, curr) => acc + (Number(curr.final_fare) || 0), 0);
      const activeCount = tripsList.filter((t) => t.status === 'in_progress' || t.status === 'started').length;

      setStats({
        totalUsers: usersRes?.count || usersList.length,
        totalDrivers: drivers,
        totalTrips: tripsRes?.count || tripsList.length,
        activeTrips: activeCount,
        totalRevenue: totalFare,
        recentTrips: tripsList.slice(0, 5)
      });
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 20 }}>

        {/* هدر بالای داشبورد */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 12,
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 16,
          padding: '16px 20px'
        }}>
          <div>
            <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: T.text }}>داشبورد جامع مدیریت سیستم</h2>
            <span style={{ fontSize: 12, color: T.textSecondary, marginTop: 4, display: 'block' }}>
              خلاصه وضعیت لحظه‌ای سامانه، کاربران، رانندگان و سفرها
            </span>
          </div>
          <button
            onClick={fetchDashboardData}
            className="action-btn-ui"
            style={{
              background: T.bg,
              border: `1px solid ${T.border}`,
              color: T.text,
              padding: '8px 14px',
              borderRadius: 10,
              fontSize: 12.5,
              fontWeight: 600,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            <span>بروزرسانی آمار</span>
          </button>
        </div>

        {/* ۱. کارت‌های شاخص عملکرد (KPIs) */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 14 }}>
          <StatCard
            title="کل کاربران ثبت‌شده"
            value={stats.totalUsers.toLocaleString('fa-IR')}
            subtext="شامل مسافران و رانندگان"
            icon={Users}
            color="#3b82f6"
          />
          <StatCard
            title="رانندگان فعال"
            value={stats.totalDrivers.toLocaleString('fa-IR')}
            subtext="آماده دریافت درخواست"
            icon={Car}
            color="#10b981"
          />
          <StatCard
            title="کل سفرهای ثبت‌شده"
            value={stats.totalTrips.toLocaleString('fa-IR')}
            subtext={`${stats.activeTrips} سفر در حال انجام`}
            icon={Navigation}
            color="#8b5cf6"
          />
          <StatCard
            title="مجموع کرایه‌های اخیر"
            value={`${Math.round(stats.totalRevenue).toLocaleString('fa-IR')} تومان`}
            subtext="بر اساس سفرهای اخیر"
            icon={DollarSign}
            color="#f59e0b"
          />
        </div>

        {/* ۲. دسترسی‌های سریع به بخش‌ها */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
          <div className="quick-action-card" onClick={() => onNavigate?.('users')}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div style={{ padding: 8, background: '#3b82f615', color: '#3b82f6', borderRadius: 8 }}>
                <Users size={18} />
              </div>
              <span style={{ fontSize: 13, fontWeight: 700 }}>مدیریت کاربران</span>
            </div>
            <ChevronLeft size={16} style={{ color: T.textSecondary }} />
          </div>

          <div className="quick-action-card" onClick={() => onNavigate?.('trips')}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div style={{ padding: 8, background: '#8b5cf615', color: '#8b5cf6', borderRadius: 8 }}>
                <Navigation size={18} />
              </div>
              <span style={{ fontSize: 13, fontWeight: 700 }}>مدیریت سفرها</span>
            </div>
            <ChevronLeft size={16} style={{ color: T.textSecondary }} />
          </div>

          <div className="quick-action-card" onClick={() => onNavigate?.('applications')}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div style={{ padding: 8, background: '#10b98115', color: '#10b981', borderRadius: 8 }}>
                <Car size={18} />
              </div>
              <span style={{ fontSize: 13, fontWeight: 700 }}>پروفایل رانندگان</span>
            </div>
            <ChevronLeft size={16} style={{ color: T.textSecondary }} />
          </div>

          <div className="quick-action-card" onClick={() => onNavigate?.('policy')}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div style={{ padding: 8, background: '#f59e0b15', color: '#f59e0b', borderRadius: 8 }}>
                <Zap size={18} />
              </div>
              <span style={{ fontSize: 13, fontWeight: 700 }}>سیستم تعریف قوانین</span>
            </div>
            <ChevronLeft size={16} style={{ color: T.textSecondary }} />
          </div>
        </div>

        {/* ۳. جدول آخرین سفرهای ثبت‌شده */}
        <div style={{
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: 18,
          padding: 18,
          display: 'grid',
          gap: 14,
          boxShadow: '0 4px 20px rgba(0,0,0,0.02)'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Activity size={18} style={{ color: T.accent }} />
              <b style={{ fontSize: 14, color: T.text }}>آخرین سفرهای ثبت‌شده در سیستم</b>
            </div>
            <button
              onClick={() => onNavigate?.('trips')}
              className="action-btn-ui"
              style={{
                background: 'transparent',
                border: 'none',
                color: T.accent,
                fontSize: 12.5,
                fontWeight: 700,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 4
              }}
            >
              <span>مشاهده همه</span>
              <ChevronLeft size={14} />
            </button>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table className="modern-table">
              <thead>
                <tr>
                  <th>شناسه</th>
                  <th>وضعیت سفر</th>
                  <th>شماره راننده</th>
                  <th>تعداد مسافر</th>
                  <th>کرایه نهایی</th>
                  <th>زمان ثبت</th>
                </tr>
              </thead>
              <tbody>
                {stats.recentTrips.length === 0 ? (
                  <tr>
                    <td colSpan={6} style={{ textAlign: 'center', color: T.textSecondary, padding: '20px 0' }}>
                      سفری یافت نشد.
                    </td>
                  </tr>
                ) : (
                  stats.recentTrips.map((t) => (
                    <tr key={t.id}>
                      <td dir="ltr" style={{ fontWeight: 700, color: T.accent, fontFamily: 'monospace' }}>
                        #{String(t.id).slice(0, 8)}
                      </td>
                      <td><StatusBadge map={TRIP_STATUS} value={t.status} /></td>
                      <td dir="ltr">{t.driver_phone || '—'}</td>
                      <td>{(t.passenger_count || t.passengers?.length || 0).toLocaleString('fa-IR')} نفر</td>
                      <td style={{ fontWeight: 700 }}>
                        {t.final_fare ? `${Math.round(Number(t.final_fare)).toLocaleString('fa-IR')} تومان` : '—'}
                      </td>
                      <td style={{ color: T.textSecondary, fontSize: 12 }}>{fmtDate(t.created_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </>
  );
}