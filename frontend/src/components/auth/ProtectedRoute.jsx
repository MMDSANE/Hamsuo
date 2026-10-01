import { Navigate, Outlet } from 'react-router-dom';
import { useAuthStore } from '../../services/auth/authStore';
import { homePath } from '../../utils/roles';

export default function ProtectedRoute({ roles, loginPath = '/login' }) {
  const { access, role } = useAuthStore();

  if (!access) return <Navigate to={loginPath} replace />;

  if (roles && !roles.includes(role)) {
    const home = homePath(role);
    return <Navigate to={home || loginPath} replace />;
  }
  return <Outlet />;
}