import React, { useState, useEffect } from 'react';
import { CalendarClock, CheckCircle, Clock, Search } from 'lucide-react';
import api from '../../lib/api';
import useAuthStore from '../../store/authStore';
import toast from 'react-hot-toast';

const AttendancePage = () => {
  const [records, setRecords] = useState([]);
  const [todayRecord, setTodayRecord] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [search, setSearch] = useState('');
  const { user } = useAuthStore();

  useEffect(() => {
    fetchAttendance();
    if (user?.role === 'employee' || user?.role === 'hr') {
      fetchTodayAttendance();
    }
  }, [user]);

  const fetchAttendance = async () => {
    try {
      const response = await api.get('/api/attendance', { params: { search } });
      setRecords(response.data.records || []);
    } catch (error) {
      toast.error('Failed to fetch attendance records');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchTodayAttendance = async () => {
    try {
      const response = await api.get('/api/attendance/today');
      setTodayRecord(response.data);
    } catch (error) {
      console.error('Failed to fetch today attendance', error);
    }
  };

  const handleCheckIn = async () => {
    try {
      await api.post('/api/attendance/check-in', {});
      toast.success('Checked in successfully!');
      fetchTodayAttendance();
      fetchAttendance();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to check in');
    }
  };

  const handleCheckOut = async () => {
    try {
      await api.post('/api/attendance/check-out', {});
      toast.success('Checked out successfully!');
      fetchTodayAttendance();
      fetchAttendance();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to check out');
    }
  };

  const isCheckedIn = !!todayRecord?.check_in;
  const isCheckedOut = !!todayRecord?.check_out;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <CalendarClock className="text-brand-500" /> Attendance Tracking
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Monitor daily presence and working hours.</p>
        </div>
        
        {(user?.role === 'employee' || user?.role === 'hr') && (
          <div className="flex gap-3">
            <button 
              onClick={handleCheckIn} 
              disabled={isCheckedIn}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all duration-200 ${
                isCheckedIn 
                ? 'bg-slate-100 dark:bg-white/5 text-slate-400 cursor-not-allowed opacity-60' 
                : 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-lg shadow-emerald-500/20'
              }`}
            >
              <CheckCircle size={18} /> 
              {isCheckedIn ? 'Checked In' : 'Check In'}
            </button>
            <button 
              onClick={handleCheckOut} 
              disabled={!isCheckedIn || isCheckedOut}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all duration-200 ${
                (!isCheckedIn || isCheckedOut)
                ? 'bg-slate-100 dark:bg-white/5 text-slate-400 cursor-not-allowed opacity-60' 
                : 'bg-brand-600 hover:bg-brand-700 text-white shadow-lg shadow-brand-500/20'
              }`}
            >
              <Clock size={18} /> 
              {isCheckedOut ? 'Checked Out' : 'Check Out'}
            </button>
          </div>
        )}
      </div>

      <div className="glass-card p-4">
        <div className="relative max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
          <input 
            type="text" 
            placeholder="Search by employee name or ID..." 
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && fetchAttendance()}
            className="glass-input pl-10 w-full"
          />
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50/50 dark:bg-white/[0.02] border-b border-slate-200 dark:border-white/10 text-slate-500 dark:text-slate-400 text-sm">
                <th className="p-4 font-medium">Date</th>
                <th className="p-4 font-medium">Employee</th>
                <th className="p-4 font-medium">Check In</th>
                <th className="p-4 font-medium">Check Out</th>
                <th className="p-4 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/60 dark:divide-white/5">
              {isLoading ? (
                <tr><td colSpan="5" className="p-8 text-center text-slate-500">
                  <div className="flex justify-center"><div className="w-6 h-6 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div></div>
                </td></tr>
              ) : records.length === 0 ? (
                <tr><td colSpan="5" className="p-8 text-center text-slate-500">No attendance records found.</td></tr>
              ) : (
                records.map((record) => (
                  <tr key={record.id} className="hover:bg-slate-50/50 dark:hover:bg-white/[0.02] transition-colors">
                    <td className="p-4 text-sm font-medium text-slate-900 dark:text-white">{record.date}</td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300">
                      <div className="flex flex-col">
                        <span className="font-medium text-slate-900 dark:text-white">{record.employee_name || 'System User'}</span>
                        <span className="text-xs text-slate-400">{record.employee_code}</span>
                      </div>
                    </td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300 font-mono">
                      {record.check_in ? record.check_in.substring(0, 5) : '--:--'}
                    </td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300 font-mono">
                      {record.check_out ? record.check_out.substring(0, 5) : '--:--'}
                    </td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border capitalize ${
                        record.status === 'present' ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20' :
                        record.status === 'absent' ? 'bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20' :
                        record.status === 'late' ? 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20' :
                        record.status === 'half_day' ? 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-500/10 dark:text-indigo-400 dark:border-indigo-500/20' :
                        'bg-slate-100 text-slate-700 border-slate-200 dark:bg-white/10 dark:text-slate-300 dark:border-white/10'
                      }`}>
                        {record.status.replace('_', ' ')}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default AttendancePage;
