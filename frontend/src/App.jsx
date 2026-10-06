import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/auth/LoginPage';
import AdminLoginPage from './pages/auth/AdminLoginPage';
import PassengerHome from './pages/passenger/PassengerHome';
import DriverHome from './pages/driver/DriverHome';
import MapTestPage from './pages/maptest/MapTestPage';
import ProtectedRoute from './components/auth/ProtectedRoute';
import { useAuthStore } from './services/auth/authStore';
import TripGate from './components/trip/TripGate';
import RealtimeBridge from './components/realtime/RealtimeBridge';
import PaymentResultPage from './pages/payment/PaymentResultPage';
import AdminPage from './pages/admin/AdminPage';


function AdminPlaceholder() {
  const { role, user, logout } = useAuthStore();
  return (
    <div dir="rtl" style={{ padding: 24 }}>
      <h2>مدیر</h2>
      <pre dir="ltr">{JSON.stringify({ role, user }, null, 2)}</pre>
      <button onClick={logout}>خروج</button>
    </div>
  );
}


export default function App() {
  return (
    <BrowserRouter>
      <RealtimeBridge />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/admin/login" element={<AdminLoginPage />} />
        <Route path="/map-test" element={<MapTestPage />} />
        <Route path="/payment/result" element={<PaymentResultPage />} />

        <Route element={<ProtectedRoute roles={['passenger']} />}>
          <Route path="/passenger" element={<TripGate><PassengerHome /></TripGate>} />
        </Route>
        <Route element={<ProtectedRoute roles={['driver']} />}>
          <Route path="/driver" element={<TripGate><DriverHome /></TripGate>} />
        </Route>
        <Route element={<ProtectedRoute roles={['admin']} loginPath="/admin/login" />}>
          <Route path="/admin" element={<AdminPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}