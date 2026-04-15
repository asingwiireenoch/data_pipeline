import { NavLink } from "react-router-dom";

const linkClass = ({ isActive }) =>
  `block rounded-md px-3 py-2 text-sm ${
    isActive
      ? "bg-brand-600 text-white"
      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
  }`;

export default function Sidebar() {
  return (
    <aside className="hidden w-52 shrink-0 border-r border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/40 md:block">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-500">Navigate</p>
      <nav className="space-y-1">
        <NavLink to="/dashboard" className={linkClass}>
          Dashboard
        </NavLink>
        <NavLink to="/upload" className={linkClass}>
          Upload
        </NavLink>
        <NavLink to="/pipeline" className={linkClass}>
          Pipeline
        </NavLink>
        <NavLink to="/results" className={linkClass}>
          Results
        </NavLink>
        <NavLink to="/health" className={linkClass}>
          System health
        </NavLink>
      </nav>
    </aside>
  );
}
