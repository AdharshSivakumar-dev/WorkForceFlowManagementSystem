import React from 'react';
import { Sun, Moon, Bell, Search, Compass } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import useThemeStore from '../../store/themeStore';
import useAuthStore from '../../store/authStore';
import NotificationDropdown from '../notifications/NotificationDropdown';

const Navbar = () => {
  const { isDarkMode, toggleTheme } = useThemeStore();
  const { user } = useAuthStore();
  const location = useLocation();

  const getPageTitle = () => {
    const path = location.pathname;
    if (path === '/dashboard') return 'System Overview';
    if (path === '/employees') return 'Workforce Directory';
    if (path === '/departments') return 'Departmental Structure';
    if (path === '/attendance') return 'Time & Attendance';
    if (path === '/leaves') return 'Leave Management';
    if (path === '/chat') return 'Internal Communications';
    if (path === '/activity') return 'System Audit Logs';
    if (path === '/documents') return 'Document Repository';
    if (path === '/reports') return 'Business Intelligence';
    if (path === '/attrition') return 'Attrition Intelligence';
    if (path === '/attrition/datasets') return 'Machine Learning Datasets';
    if (path === '/attrition/alerts') return 'Predictive Risk Alerts';
    return 'WorkforceFlow Management';
  };

  return (
    <header className="h-20 border-b border-white/40 dark:border-white/10 bg-white/40 dark:bg-black/40 backdrop-blur-3xl flex items-center justify-between px-8 z-30 sticky top-0 transition-all duration-300">
      {/* Dynamic Page Title - Premium Look */}
      <div className="hidden md:flex items-center gap-3">
        <div className="w-10 h-10 rounded-2xl bg-slate-100 dark:bg-white/5 flex items-center justify-center text-indigo-500 border border-slate-200 dark:border-white/5 shadow-sm">
          <Compass size={20} />
        </div>
        <div>
          <h2 className="text-lg font-black text-slate-900 dark:text-white tracking-tight leading-none mb-1 capitalize">
            {getPageTitle()}
          </h2>
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest leading-none">
              Live Environment
            </span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-6">
        <NotificationDropdown />

        <button 
          onClick={toggleTheme}
          className="p-2.5 rounded-xl text-slate-500 hover:bg-white/60 dark:text-slate-400 dark:hover:bg-white/10 transition-all duration-300 border border-transparent hover:border-slate-200 dark:hover:border-white/10"
          aria-label="Toggle theme"
        >
          {isDarkMode ? <Sun size={20} strokeWidth={2.5} /> : <Moon size={20} strokeWidth={2.5} />}
        </button>

        <div className="flex items-center gap-4 pl-6 border-l border-slate-200 dark:border-white/10">
          <div className="hidden md:block text-right">
            <div className="text-sm font-black text-slate-900 dark:text-white leading-none mb-1.5 tracking-tight">
              {user?.first_name} {user?.last_name}
            </div>
            <div className="text-[10px] font-bold text-indigo-500 dark:text-indigo-400 uppercase tracking-widest leading-none">
              {user?.role} Access
            </div>
          </div>
          
          <div className="relative">
            {user?.avatar_url ? (
              <img 
                src={user.avatar_url} 
                alt="Avatar" 
                className="w-10 h-10 rounded-2xl border-2 border-brand-500 p-0.5 object-cover shadow-lg shadow-brand-500/20"
              />
            ) : (
              <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-brand-500 to-indigo-600 flex items-center justify-center text-white font-black text-xs border-2 border-white dark:border-slate-800 shadow-xl">
                {user?.first_name?.charAt(0)}{user?.last_name?.charAt(0)}
              </div>
            )}
            <div className="absolute -bottom-1 -right-1 w-4 h-4 rounded-full bg-emerald-500 border-2 border-white dark:border-slate-800"></div>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
