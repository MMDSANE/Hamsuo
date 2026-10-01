import { useEffect } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { getMe } from '../../services/auth/authApi';
import DriverApplyForm from '../../components/driver/DriverApplyForm';
import { btn, card, page } from '../../components/common/ui';

export default function PassengerHome() {
  const { user, setUser, setRole, logout } = useAuthStore();

  // اگر ادمین درخواست راننده را تأیید کرده باشد، نقش از /me عوض می‌شود
  // و ProtectedRoute خودکار کاربر را به /driver می‌برد
  useEffect(() => {
    getMe()
      .then((me) => {
        setUser(me);
        setRole(me.role);
      })
      .catch(() => {});
  }, [setUser, setRole]);

  return (
    <div dir="rtl" style={page}>
      <h2 style={{ margin: 0 }}>پنل مسافر</h2>
      <div style={card}>
        <span>شماره: <b dir="ltr">{user?.phone_number}</b></span>
        <span style={{ opacity: 0.7 }}>ثبت درخواست سفر در فاز ۴ اضافه می‌شود.</span>
      </div>
      <DriverApplyForm />
      <button onClick={logout} style={btn('#e2e8f0', '#111')}>خروج</button>
    </div>
  );
}