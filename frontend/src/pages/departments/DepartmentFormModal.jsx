import React, { useState, useEffect } from 'react';
import { X, Save, Building2, Users, UserMinus } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';

const DepartmentFormModal = ({ isOpen, onClose, department, onSave }) => {
  const [activeTab, setActiveTab] = useState('info');
  const [formData, setFormData] = useState({
    name: '',
    description: '',
  });
  const [members, setMembers] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isLoadingMembers, setIsLoadingMembers] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setActiveTab('info');
      if (department) {
        setFormData({
          name: department.name || '',
          description: department.description || '',
        });
        fetchMembers();
      } else {
        setFormData({
          name: '',
          description: '',
        });
        setMembers([]);
      }
    }
  }, [isOpen, department]);

  const fetchMembers = async () => {
    if (!department) return;
    setIsLoadingMembers(true);
    try {
      const response = await api.get('/api/employees', { params: { department_id: department.id } });
      setMembers(response.data.employees || []);
    } catch (error) {
      console.error('Failed to fetch members', error);
    } finally {
      setIsLoadingMembers(false);
    }
  };

  const handleRemoveMember = async (employeeId) => {
    if (!window.confirm('Are you sure you want to remove this employee from the department?')) return;
    try {
      await api.put(`/api/employees/${employeeId}`, { department_id: null });
      toast.success('Member removed successfully');
      fetchMembers();
    } catch (error) {
      toast.error('Failed to remove member');
    }
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      if (department) {
        await api.put(`/api/departments/${department.id}`, formData);
        toast.success('Department updated successfully');
      } else {
        await api.post('/api/departments', formData);
        toast.success('Department created successfully');
      }
      onSave();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save department');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <>
      <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/60 backdrop-blur-sm animate-fade-in" onClick={onClose}></div>
      <div className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-lg">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden animate-scale-in flex flex-col max-h-[85vh]">
          <div className="p-4 border-b border-slate-200 dark:border-white/10 flex justify-between items-center bg-slate-50 dark:bg-white/5">
            <h2 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Building2 className="text-brand-500" size={20} />
              {department ? 'Department Details' : 'Add New Department'}
            </h2>
            <button onClick={onClose} className="p-2 text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors rounded-lg hover:bg-slate-200 dark:hover:bg-white/10">
              <X size={20} />
            </button>
          </div>

          {department && (
            <div className="flex border-b border-slate-200 dark:border-white/10 px-4 bg-slate-50/50 dark:bg-white/[0.02]">
              <button 
                onClick={() => setActiveTab('info')}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${activeTab === 'info' ? 'border-brand-500 text-brand-600 dark:text-brand-400' : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'}`}
              >
                Information
              </button>
              <button 
                onClick={() => setActiveTab('members')}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${activeTab === 'members' ? 'border-brand-500 text-brand-600 dark:text-brand-400' : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'}`}
              >
                Members <span className="bg-slate-200 dark:bg-white/10 px-1.5 py-0.5 rounded-full text-[10px]">{members.length}</span>
              </button>
            </div>
          )}
          
          <div className="p-6 overflow-y-auto">
            {activeTab === 'info' ? (
              <form id="dept-form" onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Department Name</label>
                  <input required type="text" name="name" value={formData.name} onChange={handleChange} className="glass-input" placeholder="e.g. Engineering" />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Description</label>
                  <textarea name="description" value={formData.description} onChange={handleChange} className="glass-input resize-none h-32" placeholder="Brief description of this department's functions..." />
                </div>
              </form>
            ) : (
              <div className="space-y-4">
                {isLoadingMembers ? (
                  <div className="py-12 flex justify-center"><div className="w-8 h-8 border-2 border-brand-500/20 border-t-brand-500 rounded-full animate-spin"></div></div>
                ) : members.length === 0 ? (
                  <div className="py-12 text-center text-slate-500">
                    <Users size={40} className="mx-auto mb-3 opacity-20" />
                    <p>No members assigned to this department.</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {members.map(member => (
                      <div key={member.id} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-white/5 border border-slate-200 dark:border-white/5 group">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-full bg-brand-500/10 flex items-center justify-center text-brand-600 font-bold">
                            {member.first_name?.[0]}{member.last_name?.[0]}
                          </div>
                          <div>
                            <p className="text-sm font-bold text-slate-900 dark:text-white">{member.full_name}</p>
                            <p className="text-xs text-slate-500">{member.position}</p>
                          </div>
                        </div>
                        <button 
                          onClick={() => handleRemoveMember(member.id)}
                          className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-500/10 rounded-lg transition-all opacity-0 group-hover:opacity-100"
                          title="Remove from department"
                        >
                          <UserMinus size={18} />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="p-4 border-t border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 flex justify-end gap-3">
            <button type="button" onClick={onClose} className="btn-secondary">Close</button>
            {activeTab === 'info' && (
              <button type="submit" form="dept-form" disabled={isSubmitting} className="btn-primary flex items-center gap-2">
                {isSubmitting ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div> : <Save size={16} />}
                {department ? 'Update' : 'Save'}
              </button>
            )}
          </div>
        </div>
      </div>
    </>
  );
};

export default DepartmentFormModal;
