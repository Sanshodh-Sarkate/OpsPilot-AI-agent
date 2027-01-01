import { createContext, useContext, useEffect, useState } from "react";
import { getMeApi, loginApi, registerCompanyApi } from "../api/authApi";

const AuthContext = createContext(null);

// Provides auth state (user, token, login, registerCompany, logout) across the app
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem("opspilot_token"));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadUser() {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await getMeApi();
        setUser(me);
      } catch {
        localStorage.removeItem("opspilot_token");
        setToken(null);
        setUser(null);
      } finally {
        setLoading(false);
      }
    }
    loadUser();
  }, [token]);

  const login = async (email, password) => {
    const res = await loginApi({ email, password });
    localStorage.setItem("opspilot_token", res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    return res;
  };

  const registerCompany = async (payload) => {
    const res = await registerCompanyApi(payload);
    localStorage.setItem("opspilot_token", res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    return res;
  };

  const logout = () => {
    localStorage.removeItem("opspilot_token");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, registerCompany, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
