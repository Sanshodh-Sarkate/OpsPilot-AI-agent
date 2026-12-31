import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

// Blocks unauthenticated users and enforces role-based route access
export default function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth();

  if (loading) return <div style={{ padding: "2rem" }}>Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/chat" replace />;
  }

  return children;
}
