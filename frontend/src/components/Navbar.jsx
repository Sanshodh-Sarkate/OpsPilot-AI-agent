import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

// Top navigation bar with role-based links
export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  if (!user) return null;

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const isManagerOrAdmin = user.role === "Manager" || user.role === "Admin";
  const isAdmin = user.role === "Admin";

  const linkClass = (path) =>
    `nav-link ${location.pathname === path ? "nav-link-active" : ""}`;

  return (
    <header className="navbar">
      <div className="navbar-left">
        <span className="brand">OpsPilot AI</span>
        <nav className="nav-links">
          <Link to="/chat" className={linkClass("/chat")}>
            Chat
          </Link>
          {isManagerOrAdmin && (
            <Link to="/approvals" className={linkClass("/approvals")}>
              Approvals
            </Link>
          )}
          {isAdmin && (
            <Link to="/admin" className={linkClass("/admin")}>
              Admin
            </Link>
          )}
        </nav>
      </div>

      <div className="navbar-right">
        <span className="user-pill">
          {user.name} ({user.role})
        </span>
        <button type="button" className="btn-secondary" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </header>
  );
}
