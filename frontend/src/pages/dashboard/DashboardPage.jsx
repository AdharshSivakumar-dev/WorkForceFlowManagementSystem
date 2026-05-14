import React, { useState, useEffect } from 'react';
import useAuthStore from '../../store/authStore';
import useThemeStore from '../../store/themeStore';
import { Users, Building2, CalendarOff, Activity } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import StatCard from '../../components/dashboard/StatCard';
import ChartCard from '../../components/dashboard/ChartCard';

const COLORS = ['#818cf8', '#2dd4bf', '#fbbf24', '#f87171', '#a78bfa'];

const DashboardPage = () => {
  const { user } = useAuthStore();
  const { isDarkMode } = useThemeStore();
  const [dashboardData, setDashboardData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await api.get('/api/dashboard/stats');
        setDashboardData(response.data);
      } catch (error) {
        toast.error('Failed to load dashboard data');
      } finally {
        setIsLoading(false);
      }
    };
    fetchDashboard();
  }, []);

  const defaultData = {
    total_employees: 0,
    total_departments: 0,
    employees_on_leave: 0,
    present_today: 0,
    recent_activities: []
  };

  const data = dashboardData || defaultData;

  // Mock data for charts if API doesn't provide enough yet
  const departmentData = [
    { name: 'Engineering', count: 12 },
    { name: 'HR', count: 3 },
    { name: 'Sales', count: 5 },
    { name: 'Marketing', count: 4 },
  ];

  const attendanceTrend = [
    { name: 'Mon', present: 22 },
    { name: 'Tue', present: 24 },
    { name: 'Wed', present: 23 },
    { name: 'Thu', present: 20 },
    { name: 'Fri', present: 24 },
  ];

  if (isLoading) {
    return <div className="flex justify-center items-center h-64"><div className="w-8 h-8 border-4 border-brand-500 border-t-transparent rounded-full animate-spin"></div></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 animate-slide-up">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
            Welcome back, {user?.first_name}!
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1 font-bold">
            Here's what's happening with your workforce today.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total Employees"
          value={data.total_employees}
          icon={Users}
          colorTheme="brand"
        />
        <StatCard
          title="Active Departments"
          value={data.total_departments}
          icon={Building2}
          colorTheme="accent"
        />
        <StatCard
          title="On Leave Today"
          value={data.employees_on_leave}
          icon={CalendarOff}
          colorTheme="amber"
        />
        <StatCard
          title="Present Today"
          value={data.present_today}
          icon={Activity}
          colorTheme="emerald"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 animate-slide-up" style={{ animationDelay: '0.1s' }}>
        <ChartCard title="Attendance Trend (This Week)">
          <div className="h-64 w-full mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={attendanceTrend}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ccc" opacity={0.1} />
                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{fill: '#94a3b8', fontSize: 12, fontWeight: 'bold'}} />
                <YAxis axisLine={false} tickLine={false} tick={{fill: '#94a3b8', fontSize: 12, fontWeight: 'bold'}} />
                <Tooltip
                  cursor={{fill: 'rgba(129, 140, 248, 0.1)'}}
                  contentStyle={{ 
                    backgroundColor: isDarkMode ? 'rgba(15, 23, 42, 0.9)' : 'rgba(255, 255, 255, 0.95)', 
                    borderRadius: '16px', 
                    border: isDarkMode ? '1px solid rgba(255,255,255,0.1)' : '1px solid #fff', 
                    boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
                    backdropFilter: 'blur(12px)'
                  }}
                  itemStyle={{ color: isDarkMode ? '#fff' : '#1e1b4b', fontWeight: 'bold' }}
                />
                <Bar dataKey="present" fill="url(#barGradient)" radius={[10, 10, 0, 0]} />
                <defs>
                  <linearGradient id="barGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#818cf8" />
                    <stop offset="100%" stopColor="#6366f1" />
                  </linearGradient>
                </defs>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Employees by Department">
          <div className="h-64 w-full mt-4 flex items-center justify-center relative">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={departmentData}
                  cx="50%"
                  cy="50%"
                  innerRadius={65}
                  outerRadius={85}
                  paddingAngle={8}
                  dataKey="count"
                  stroke="none"
                >
                  {departmentData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ 
                    backgroundColor: isDarkMode ? 'rgba(15, 23, 42, 0.9)' : 'rgba(255, 255, 255, 0.95)', 
                    borderRadius: '16px', 
                    border: 'none',
                    boxShadow: '0 10px 15px -3px rgba(0,0,0,0.1)' 
                  }}
                  itemStyle={{ color: isDarkMode ? '#fff' : '#1e1b4b', fontWeight: 'bold' }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute flex flex-col items-center">
              <span className="text-3xl font-bold text-slate-900 dark:text-white leading-none tracking-tight">{data.total_employees}</span>
              <span className="text-[10px] uppercase tracking-[0.2em] text-slate-500 font-bold mt-1">Total Staff</span>
            </div>
          </div>
        </ChartCard>
      </div>

      {/* Recent Activity Section */}
      <div className="animate-slide-up" style={{ animationDelay: '0.2s' }}>
        <ChartCard title="Recent Workforce Activity">
          <div className="mt-6 space-y-4">
            {data.recent_activities && data.recent_activities.length > 0 ? (
              data.recent_activities.map((activity, i) => (
                <div key={i} className="flex items-center gap-5 p-4 rounded-2xl hover:bg-white/40 dark:hover:bg-white/5 transition-all duration-300 border border-transparent hover:border-white dark:hover:border-white/5 group">
                  <div className="w-12 h-12 rounded-2xl bg-indigo-500/10 dark:bg-indigo-500/20 flex items-center justify-center text-indigo-600 dark:text-indigo-400 group-hover:scale-110 transition-transform">
                    <Activity size={22} />
                  </div>
                  <div className="flex-1">
                    <p className="text-base font-bold text-slate-900 dark:text-white">{activity.description}</p>
                    <p className="text-xs text-slate-500 font-medium mt-1">{new Date(activity.created_at).toLocaleString()}</p>
                  </div>
                </div>
              ))
            ) : (
              <div className="py-12 text-center text-slate-400 font-bold">No recent activity found.</div>
            )}
          </div>
        </ChartCard>
      </div>
    </div>
  );
};

export default DashboardPage;
