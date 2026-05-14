import React, { useState, useEffect } from 'react';
import { Building2, Plus, Users } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';
import DepartmentFormModal from './DepartmentFormModal';

const DepartmentListPage = () => {
  const [departments, setDepartments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedDept, setSelectedDept] = useState(null);

  useEffect(() => {
    fetchDepartments();
  }, []);

  const fetchDepartments = async () => {
    try {
      const response = await api.get('/api/departments');
      // Handle both cases: response is array directly, or an object containing an array
      const data = response.data;
      const deptArray = Array.isArray(data) ? data : (data?.departments || []);
      setDepartments(deptArray);
    } catch (error) {
      toast.error('Failed to fetch departments');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Building2 className="text-brand-500" /> Departments
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Manage company structure and teams.</p>
        </div>
        <button onClick={() => { setSelectedDept(null); setIsModalOpen(true); }} className="btn-primary flex items-center gap-2">
          <Plus size={18} /> Add Department
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {isLoading ? (
          <div className="col-span-full flex justify-center p-8">
            <div className="w-8 h-8 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div>
          </div>
        ) : departments.length === 0 ? (
          <div className="col-span-full glass-card p-8 text-center text-slate-500">
            No departments found.
          </div>
        ) : (
          departments.map((dept) => (
            <div key={dept.id} className="glass-card p-6 flex flex-col group">
              <div className="flex justify-between items-start mb-4">
                <div className="p-3 rounded-lg bg-brand-50 text-brand-600 dark:bg-brand-500/10 dark:text-brand-400">
                  <Building2 size={24} />
                </div>
              </div>
              <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-1">{dept.name}</h3>
              <p className="text-slate-500 dark:text-slate-400 text-sm mb-6 line-clamp-2">{dept.description || 'No description provided.'}</p>
              
              <div className="mt-auto pt-4 border-t border-slate-200 dark:border-white/10 flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
                  <Users size={16} className="text-slate-400" />
                  <span>{dept.employee_count || 0} Members</span>
                </div>
                <button 
                  onClick={() => { setSelectedDept(dept); setIsModalOpen(true); }}
                  className="text-sm font-medium text-brand-600 dark:text-brand-400 hover:text-brand-700 dark:hover:text-brand-300 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  View Details
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      <DepartmentFormModal 
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        department={selectedDept}
        onSave={fetchDepartments}
      />
    </div>
  );
};

export default DepartmentListPage;
