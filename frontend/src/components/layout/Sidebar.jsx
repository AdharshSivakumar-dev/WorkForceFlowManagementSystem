import React, { useState } from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  Building2,
  CalendarClock,
  CalendarOff,
  MessageSquare,
  Files,
  Activity as ActivityIcon,
  PieChart,
  BrainCircuit,
  LogOut,
  ChevronRight,
  Database,
  BellRing
} from 'lucide-react';
import useAuthStore from '../../store/authStore';

const Sidebar = () => {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();
  const [isHovered, setIsHovered] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard, roles: ['admin', 'hr', 'employee'] },
    { name: 'Employees', path: '/employees', icon: Users, roles: ['admin', 'hr'] },
    { name: 'Departments', path: '/departments', icon: Building2, roles: ['admin', 'hr'] },
    { name: 'Attendance', path: '/attendance', icon: CalendarClock, roles: ['admin', 'hr', 'employee'] },
    { name: 'Leave Requests', path: '/leaves', icon: CalendarOff, roles: ['admin', 'hr', 'employee'] },
    { name: 'Messages', path: '/chat', icon: MessageSquare, roles: ['admin', 'hr', 'employee'] },
    { name: 'Activity', path: '/activity', icon: ActivityIcon, roles: ['admin', 'hr'] },
    { name: 'Documents', path: '/documents', icon: Files, roles: ['admin', 'hr', 'employee'] },
    { name: 'Reports', path: '/reports', icon: PieChart, roles: ['admin', 'hr'] },
    { name: 'AI Prediction', path: '/attrition', icon: BrainCircuit, roles: ['admin', 'hr'] },
    { name: 'Dataset Mgmt', path: '/attrition/datasets', icon: Database, roles: ['admin', 'hr'] },
    { name: 'Risk Alerts', path: '/attrition/alerts', icon: BellRing, roles: ['admin', 'hr'] },
  ];

  return (
    <aside
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className={`sidebar-transition h-full flex flex-col z-40 fixed left-0 top-0 border-r border-white/40 dark:border-white/10 bg-white/70 dark:bg-black/40 backdrop-blur-3xl overflow-hidden shadow-2xl ${isHovered ? 'w-64' : 'w-24'}`}
    >
      {/* Brand Logo Section */}
      <div className="h-16 flex items-center px-5 border-b border-white/40 dark:border-white/10 flex-shrink-0">
        <div className="flex items-center gap-4">
          <div className="w-10 h-10 rounded-2xl bg-indigo-500 shadow-lg shadow-indigo-500/30 flex items-center justify-center text-white flex-shrink-0 transition-transform duration-500 group-hover:rotate-12">
            <img src="/logo.png" alt="Logo" className="w-7 h-7 object-contain" />
          </div>
          <span className={`font-bold text-xl tracking-tight text-slate-900 dark:text-white whitespace-nowrap transition-all duration-300 ${isHovered ? 'opacity-100 translate-x-0' : 'opacity-0 -translate-x-4 pointer-events-none'}`}>
            Workforce<span className="text-indigo-500">Flow</span>
          </span>
        </div>
      </div>

      {/* Navigation Items */}
      <div className="flex-1 overflow-y-auto py-6 px-3 space-y-2 custom-scrollbar">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          const hasAccess = item.roles.includes(user?.role);

          if (!hasAccess) return null;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) => `
                flex items-center gap-4 px-3 py-3 rounded-2xl transition-all duration-300 group relative
                ${isActive
                  ? 'bg-indigo-500 text-white shadow-lg shadow-indigo-500/20'
                  : 'text-slate-700 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-white/5 hover:text-indigo-600 dark:hover:text-white'
                }
              `}
            >
              <item.icon size={22} strokeWidth={isActive ? 2.5 : 2} className={`flex-shrink-0 transition-transform duration-300 ${isActive ? '' : 'group-hover:scale-110'}`} />
              <span className={`font-bold tracking-tight whitespace-nowrap transition-all duration-300 ${isHovered ? 'opacity-100 translate-x-0' : 'opacity-0 -translate-x-4 pointer-events-none'}`}>
                {item.name}
              </span>

              {!isHovered && isActive && (
                <div className="absolute right-1 top-1/2 -translate-y-1/2 w-1.5 h-1.5 rounded-full bg-white shadow-sm"></div>
              )}
            </NavLink>
          );
        })}
      </div>

      {/* Bottom Profile/Logout Section */}
      <div className="p-4 border-t border-white/40 dark:border-white/10 mt-auto bg-white/20 dark:bg-white/5">
        <button
          onClick={handleLogout}
          className="flex items-center gap-4 px-4 py-3.5 w-full rounded-2xl font-bold text-red-500 hover:bg-red-50 dark:hover:bg-red-500/10 transition-all duration-300 overflow-hidden"
        >
          <LogOut size={22} strokeWidth={2.5} className="flex-shrink-0" />
          <span className={`whitespace-nowrap transition-all duration-300 ${isHovered ? 'opacity-100 translate-x-0' : 'opacity-0 -translate-x-4 pointer-events-none'}`}>
            Sign Out
          </span>
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
