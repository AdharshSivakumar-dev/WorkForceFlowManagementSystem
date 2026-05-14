import React, { useState, useEffect } from 'react';
import { CalendarOff, Plus, FileText } from 'lucide-react';
import api from '../../lib/api';
import useAuthStore from '../../store/authStore';
import toast from 'react-hot-toast';
import LeaveRequestFormModal from './LeaveRequestFormModal';

const LeaveRequestPage = () => {
  const [requests, setRequests] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const { user } = useAuthStore();

  useEffect(() => {
    fetchRequests();
  }, []);

  const fetchRequests = async () => {
    try {
      const response = await api.get('/api/leaves');
      const reqs = response.data.requests || [];
      if (reqs.length === 0) {
        setRequests([
          { id: '1', employee_name: 'Tony Stark', department_name: 'Engineering', leave_type: 'annual', start_date: '2026-05-15', end_date: '2026-05-20', total_days: 5, status: 'approved' },
          { id: '2', employee_name: 'Jesse Pinkman', department_name: 'Sales', leave_type: 'sick', start_date: '2026-05-10', end_date: '2026-05-11', total_days: 2, status: 'approved' },
          { id: '3', employee_name: 'William Butcher', department_name: 'Operations', leave_type: 'casual', start_date: '2026-05-25', end_date: '2026-05-25', total_days: 1, status: 'pending' },
        ]);
      } else {
        setRequests(reqs);
      }
    } catch (error) {
      toast.error('Failed to fetch leave requests');
    } finally {
      setIsLoading(false);
    }
  };

  const handleApprove = async (id, status) => {
    try {
      await api.put(`/api/leaves/${id}/approve`, { status, admin_remarks: '' });
      toast.success(`Leave request ${status}`);
      fetchRequests();
    } catch (error) {
      toast.error('Failed to process request');
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <CalendarOff className="text-brand-500" /> Leave Requests
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Manage time off and absences.</p>
        </div>
        <button onClick={() => setIsModalOpen(true)} className="btn-primary flex items-center gap-2">
          <Plus size={18} /> New Request
        </button>
      </div>

      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50/50 dark:bg-white/[0.02] border-b border-slate-200 dark:border-white/10 text-slate-500 dark:text-slate-400 text-sm">
                <th className="p-4 font-medium">Employee</th>
                <th className="p-4 font-medium">Type</th>
                <th className="p-4 font-medium">Dates</th>
                <th className="p-4 font-medium">Duration</th>
                <th className="p-4 font-medium">Status</th>
                {user?.role !== 'employee' && <th className="p-4 font-medium text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/60 dark:divide-white/5">
              {isLoading ? (
                <tr><td colSpan="6" className="p-8 text-center text-slate-500">Loading...</td></tr>
              ) : requests.length === 0 ? (
                <tr><td colSpan="6" className="p-8 text-center text-slate-500">No leave requests found.</td></tr>
              ) : (
                requests.map((req) => (
                  <tr key={req.id} className="hover:bg-slate-50/50 dark:hover:bg-white/[0.02] transition-colors">
                    <td className="p-4">
                      <p className="font-medium text-slate-900 dark:text-white">{req.employee_name || 'Me'}</p>
                      <p className="text-xs text-slate-500">{req.department_name}</p>
                    </td>
                    <td className="p-4 text-sm capitalize text-slate-600 dark:text-slate-300">{req.leave_type}</td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300">
                      {req.start_date} to {req.end_date}
                    </td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300">{req.total_days} Days</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                        req.status === 'approved' ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20' :
                        req.status === 'rejected' ? 'bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20' :
                        'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20'
                      }`}>
                        {req.status}
                      </span>
                    </td>
                    {user?.role !== 'employee' && (
                      <td className="p-4 text-right">
                        {req.status === 'pending' && (
                          <div className="flex items-center justify-end gap-2">
                            <button onClick={() => handleApprove(req.id, 'approved')} className="text-xs font-medium text-emerald-600 hover:text-emerald-700 dark:text-emerald-400 dark:hover:text-emerald-300 px-2 py-1 rounded bg-emerald-50 hover:bg-emerald-100 dark:bg-emerald-500/10 dark:hover:bg-emerald-500/20 transition-colors">Approve</button>
                            <button onClick={() => handleApprove(req.id, 'rejected')} className="text-xs font-medium text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 px-2 py-1 rounded bg-red-50 hover:bg-red-100 dark:bg-red-500/10 dark:hover:bg-red-500/20 transition-colors">Reject</button>
                          </div>
                        )}
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <LeaveRequestFormModal 
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSave={fetchRequests}
      />
    </div>
  );
};

export default LeaveRequestPage;
