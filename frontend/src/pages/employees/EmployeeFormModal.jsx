import React, { useState, useEffect } from 'react';
import { X, Save, User as UserIcon, BadgeInfo } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';

const EmployeeFormModal = ({ isOpen, onClose, employee, onSave }) => {
  const [formData, setFormData] = useState({
    user_id: '',
    department_id: '',
    employee_id: '',
    position: '',
    phone: '',
    join_date: '',
    status: 'active',
    salary: '',
    role: 'employee'
  });
  const [departments, setDepartments] = useState([]);
  const [users, setUsers] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (isOpen) {
      fetchDropdownData();
      if (employee) {
        setFormData({
          ...employee,
          role: employee.role || 'employee',
          join_date: employee.join_date ? new Date(employee.join_date).toISOString().split('T')[0] : ''
        });
      } else {
        setFormData({
          user_id: '',
          department_id: '',
          employee_id: '',
          position: '',
          phone: '',
          join_date: new Date().toISOString().split('T')[0],
          status: 'active',
          salary: '',
          role: 'employee'
        });
      }
    }
  }, [isOpen, employee]);

  const fetchDropdownData = async () => {
    try {
      const endpoint = employee ? '/api/auth/users' : '/api/auth/users/unemployed';
      const [deptRes, usersRes] = await Promise.all([
        api.get('/api/departments'),
        api.get(endpoint)
      ]);
      
      const deptData = deptRes.data;
      setDepartments(Array.isArray(deptData) ? deptData : (deptData?.departments || []));
      setUsers(usersRes.data || []);
    } catch (error) {
      console.error('Failed to load dropdown data', error);
      toast.error('Failed to load required data');
    }
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const payload = { ...formData };
      if (!payload.employee_id) delete payload.employee_id;
      
      // Clean up empty strings for UUID and Decimal fields to avoid 422 errors
      if (payload.department_id === '') payload.department_id = null;
      if (payload.salary === '') payload.salary = null;
      if (payload.phone === '') payload.phone = null;
      if (payload.address === '') payload.address = null;

      if (employee) {
        await api.put(`/api/employees/${employee.id}`, payload);
        toast.success('Employee updated successfully');
      } else {
        await api.post('/api/employees', payload);
        toast.success('Employee created successfully');
      }
      onSave();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save employee');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Overlay */}
      <div 
        className="absolute inset-0 bg-slate-900/40 dark:bg-black/60 backdrop-blur-sm animate-fade-in" 
        onClick={onClose}
      ></div>
      
      {/* Modal Card */}
      <div className="relative w-full max-w-lg glass-card bg-white/95 dark:bg-slate-900/95 rounded-3xl shadow-2xl overflow-hidden animate-scale-in flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="p-6 border-b border-slate-200 dark:border-white/10 flex justify-between items-center bg-white/50 dark:bg-white/5">
          <h2 className="text-2xl font-black text-slate-900 dark:text-white flex items-center gap-3 tracking-tight">
            <div className="w-10 h-10 rounded-xl bg-indigo-500/10 flex items-center justify-center">
              <UserIcon className="text-indigo-500" size={24} />
            </div>
            {employee ? 'Edit Profile' : 'Appoint Employee'}
          </h2>
          <button 
            onClick={onClose} 
            className="p-2 text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors rounded-xl hover:bg-slate-200 dark:hover:bg-white/10"
          >
            <X size={20} />
          </button>
        </div>
        
        {/* Body */}
        <div className="p-8 overflow-y-auto">
          <form id="employee-form" onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Select Registered User</label>
              <select 
                required 
                name="user_id" 
                value={formData.user_id} 
                onChange={handleChange} 
                className="glass-input appearance-none cursor-pointer"
                disabled={!!employee}
              >
                <option value="">{employee ? 'Loading...' : 'Choose an unemployed user...'}</option>
                {users.map(u => (
                  <option key={u.id} value={u.id} className="dark:bg-slate-800 py-2">
                    {u.first_name} {u.last_name} ({u.email})
                  </option>
                ))}
              </select>
              {!employee && (
                <p className="text-[10px] text-slate-400 mt-2 flex items-center gap-1">
                  <BadgeInfo size={12}/> Only showing users without an existing employee profile.
                </p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-6">
              <div>
                <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Employee ID</label>
                <input 
                  type="text" 
                  name="employee_id" 
                  value={formData.employee_id} 
                  onChange={handleChange} 
                  className="glass-input bg-slate-50/50 dark:bg-black/20" 
                  placeholder="Auto-generated" 
                  disabled={!employee}
                />
                {!employee && <p className="text-[10px] text-indigo-500 mt-2 font-medium">Will be generated by system</p>}
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Join Date</label>
                <input required type="date" name="join_date" value={formData.join_date} onChange={handleChange} className="glass-input" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Position / Title</label>
              <input required type="text" name="position" value={formData.position} onChange={handleChange} className="glass-input" placeholder="e.g. Senior Software Engineer" />
            </div>

            <div className="grid grid-cols-2 gap-6">
              <div>
                <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Department</label>
                <select name="department_id" value={formData.department_id} onChange={handleChange} className="glass-input appearance-none cursor-pointer">
                  <option value="">Select Department</option>
                  {departments.map(dept => (
                    <option key={dept.id} value={dept.id} className="dark:bg-slate-800">{dept.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Access Role</label>
                <select name="role" value={formData.role} onChange={handleChange} className="glass-input appearance-none cursor-pointer">
                  <option value="employee" className="dark:bg-slate-800">Employee</option>
                  <option value="hr" className="dark:bg-slate-800">HR / Manager</option>
                  <option value="admin" className="dark:bg-slate-800">Administrator</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-6">
              <div>
                <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Status</label>
                <select name="status" value={formData.status} onChange={handleChange} className="glass-input appearance-none cursor-pointer">
                  <option value="active" className="dark:bg-slate-800">Active</option>
                  <option value="inactive" className="dark:bg-slate-800">Inactive</option>
                  <option value="on_leave" className="dark:bg-slate-800">On Leave</option>
                  <option value="terminated" className="dark:bg-slate-800">Terminated</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-2">Salary (Annual)</label>
                <div className="relative">
                  <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400">$</span>
                  <input type="number" name="salary" value={formData.salary} onChange={handleChange} className="glass-input pl-8" placeholder="60000" />
                </div>
              </div>
            </div>
          </form>
        </div>

        {/* Footer */}
        <div className="p-6 border-t border-slate-200 dark:border-white/10 bg-white/50 dark:bg-white/5 flex justify-end gap-3">
          <button 
            type="button" 
            onClick={onClose} 
            className="px-6 py-2.5 rounded-xl font-bold text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-white/5 transition-all"
          >
            Cancel
          </button>
          <button 
            type="submit" 
            form="employee-form" 
            disabled={isSubmitting} 
            className="btn-primary flex items-center gap-2"
          >
            {isSubmitting ? (
              <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
            ) : (
              <Save size={18} strokeWidth={2.5} />
            )}
            <span>{employee ? 'Update Profile' : 'Confirm Appointment'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export default EmployeeFormModal;
