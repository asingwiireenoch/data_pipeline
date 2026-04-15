import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import * as authService from "../services/authService.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const bootstrap = useCallback(async () => {
    const token = localStorage.getItem("token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await authService.fetchMe();
      setUser(me);
    } catch {
      localStorage.removeItem("token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    bootstrap();
  }, [bootstrap]);

  const login = async (email, password) => {
    const { access_token } = await authService.login(email, password);
    localStorage.setItem("token", access_token);
    const me = await authService.fetchMe();
    setUser(me);
    return me;
  };

  const register = async (email, password) => {
    await authService.register(email, password);
    return login(email, password);
  };

  const logout = async () => {
    // Best-effort server notification (enables future token blacklisting).
    try {
      await authService.logout();
    } catch {
      // ignore — local logout must always succeed
    }
    localStorage.removeItem("token");
    setUser(null);
  };


  const value = useMemo(
    () => ({ user, loading, login, register, logout, refresh: bootstrap }),
    [user, loading, bootstrap]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
