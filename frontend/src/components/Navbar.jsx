import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

export default function Navbar() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  return (
    <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/80 backdrop-blur dark:border-slate-800 dark:bg-slate-950/80">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <Link to="/" className="text-lg font-semibold tracking-tight text-slate-900 dark:text-white">
          AutoStream
        </Link>
        <nav className="flex items-center gap-4 text-sm text-slate-600 dark:text-slate-300">
          <Link className="hover:text-slate-900 dark:hover:text-white" to="/dashboard">
            Dashboard
          </Link>
          <Link className="hover:text-slate-900 dark:hover:text-white" to="/upload">
            Upload
          </Link>
          <Link className="hover:text-slate-900 dark:hover:text-white" to="/pipeline">
            Pipeline
          </Link>
          <Link className="hover:text-slate-900 dark:hover:text-white" to="/results">
            Results
          </Link>
          <Link className="hover:text-slate-900 dark:hover:text-white" to="/health">
            Health
          </Link>
          <button
            type="button"
            className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-white dark:hover:bg-slate-700"
            onClick={toggleTheme}
          >
            {theme === "dark" ? "Light mode" : "Dark mode"}
          </button>
          {user && (
            <span className="hidden sm:inline text-slate-500 dark:text-slate-500">{user.email}</span>
          )}
          <button
            type="button"
            className="rounded-md bg-slate-200 px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-300 dark:bg-slate-800 dark:text-white dark:hover:bg-slate-700"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Log out
          </button>
        </nav>
      </div>
    </header>
  );
}
