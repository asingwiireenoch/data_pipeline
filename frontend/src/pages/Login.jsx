import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import AlertBanner from "../components/AlertBanner.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

export default function Login() {
  const { user, login, register } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  if (user) return <Navigate to="/dashboard" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 via-white to-brand-50 px-4 dark:from-slate-950 dark:via-slate-900 dark:to-brand-900/30">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white/90 p-8 shadow-xl shadow-slate-300/40 dark:border-slate-800 dark:bg-slate-950/80 dark:shadow-brand-900/20">
        <div className="mb-3 flex justify-end">
          <button
            type="button"
            className="rounded-md border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
            onClick={toggleTheme}
          >
            {theme === "dark" ? "Light mode" : "Dark mode"}
          </button>
        </div>
        <h1 className="text-center text-2xl font-bold text-slate-900 dark:text-white">AutoStream</h1>
        <p className="mt-1 text-center text-sm text-slate-500 dark:text-slate-400">AutoStream — secure sign-in</p>
        <AlertBanner message={error} onClose={() => setError("")} />
        <div className="mb-4 flex rounded-lg bg-slate-100 p-1 text-sm dark:bg-slate-900">
          <button
            type="button"
            className={`flex-1 rounded-md py-2 ${mode === "login" ? "bg-brand-600 text-white" : "text-slate-500 dark:text-slate-400"}`}
            onClick={() => setMode("login")}
          >
            Login
          </button>
          <button
            type="button"
            className={`flex-1 rounded-md py-2 ${mode === "register" ? "bg-brand-600 text-white" : "text-slate-500 dark:text-slate-400"}`}
            onClick={() => setMode("register")}
          >
            Register
          </button>
        </div>
        <form className="space-y-4" onSubmit={submit}>
          <div>
            <label className="block text-xs font-medium text-slate-500 dark:text-slate-400">Email</label>
            <input
              type="email"
              required
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-brand-500 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 dark:text-slate-400">Password</label>
            <input
              type="password"
              required
              minLength={8}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-brand-500 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-md bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-500 disabled:opacity-50"
          >
            {loading ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
      </div>
    </div>
  );
}
