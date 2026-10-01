import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/auth/LoginPage';
import AdminLoginPage from './pages/auth/AdminLoginPage';
import ProtectedRoute from './components/auth/ProtectedRoute';
import { useAuthStore } from './services/auth/authStore';
import MapTestPage from './pages/maptest/MapTestPage';

function Placeholder({ title }) {
  const { role, user, logout } = useAuthStore();
  return (
    <div dir="rtl" style={{ padding: 24 }}>
      <h2>{title}</h2>
      <pre dir="ltr">{JSON.stringify({ role, user }, null, 2)}</pre>
      <button onClick={logout}>خروج</button>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/admin/login" element={<AdminLoginPage />} />

        <Route element={<ProtectedRoute roles={['passenger']} />}>
          <Route path="/passenger" element={<Placeholder title="مسافر" />} />
        </Route>
        <Route element={<ProtectedRoute roles={['driver']} />}>
          <Route path="/driver" element={<Placeholder title="راننده" />} />
        </Route>
        <Route element={<ProtectedRoute roles={['admin']} loginPath="/admin/login" />}>
          <Route path="/admin" element={<Placeholder title="مدیر" />} />

          <Route path="/map-test" element={<MapTestPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}