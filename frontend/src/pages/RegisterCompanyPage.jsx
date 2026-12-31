import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

// Company onboarding page: creates Organization + initial Admin user
export default function RegisterCompanyPage() {
  const { registerCompany } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    company_name: "",
    company_details: "",
    admin_name: "",
    admin_email: "",
    admin_password: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await registerCompany(form);
      navigate("/admin");
    } catch (err) {
      setError(err.response?.data?.detail || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <div className="auth-card">
        <h1>Register Your Company</h1>
        <p className="subtitle">Create your organization workspace and Admin account</p>

        {error && <div className="alert-error">{error}</div>}

        <form onSubmit={handleSubmit} className="form-stack">
          <label>
            Company Name
            <input
              name="company_name"
              required
              minLength={2}
              value={form.company_name}
              onChange={handleChange}
              placeholder="Acme Retail Pvt Ltd"
            />
          </label>

          <label>
            Company Details (Optional)
            <input
              name="company_details"
              value={form.company_details}
              onChange={handleChange}
              placeholder="E-commerce operations"
            />
          </label>

          <label>
            Admin Full Name
            <input
              name="admin_name"
              required
              minLength={2}
              value={form.admin_name}
              onChange={handleChange}
              placeholder="Alex Admin"
            />
          </label>

          <label>
            Admin Email
            <input
              name="admin_email"
              type="email"
              required
              value={form.admin_email}
              onChange={handleChange}
              placeholder="admin@company.com"
            />
          </label>

          <label>
            Admin Password (min 8 chars)
            <input
              name="admin_password"
              type="password"
              required
              minLength={8}
              value={form.admin_password}
              onChange={handleChange}
              placeholder="••••••••"
            />
          </label>

          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? "Creating workspace..." : "Create Company Workspace"}
          </button>
        </form>

        <p className="auth-footer">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
