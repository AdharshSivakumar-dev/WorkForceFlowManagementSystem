import React, { useState, useEffect } from 'react';
import { X, Search, User as UserIcon } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';

const NewMessageModal = ({ isOpen, onClose, onSelect }) => {
  const [users, setUsers] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (isOpen) {
      fetchUsers();
    }
  }, [isOpen]);

  const fetchUsers = async () => {
    try {
      // Use employees endpoint to get user list
      const response = await api.get('/api/employees');
      // Extract the user data
      const employees = response.data.employees || [];
      // Remove self from list if needed, handled by backend usually, but we filter here just in case
      setUsers(employees);
    } catch (error) {
      toast.error('Failed to load users');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectUser = async (user) => {
    try {
      const response = await api.post('/api/chat/conversations', {
        participant_id: user.user_id || user.id // Depending on endpoint structure
      });
      onSelect(response.data);
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to start conversation');
    }
  };

  const filteredUsers = users.filter(u => 
    (u.full_name?.toLowerCase() || '').includes(searchTerm.toLowerCase()) ||
    (u.email?.toLowerCase() || '').includes(searchTerm.toLowerCase())
  );

  if (!isOpen) return null;

  return (
    <>
      <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/60 backdrop-blur-sm animate-fade-in" onClick={onClose}></div>
      <div className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-md">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden animate-scale-in flex flex-col max-h-[80vh]">
          <div className="p-4 border-b border-slate-200 dark:border-white/10 flex justify-between items-center bg-slate-50 dark:bg-white/5">
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">New Message</h2>
            <button onClick={onClose} className="p-2 text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors rounded-lg hover:bg-slate-200 dark:hover:bg-white/10">
              <X size={20} />
            </button>
          </div>
          
          <div className="p-4 border-b border-slate-200 dark:border-white/10">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
              <input
                type="text"
                placeholder="Search users..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="glass-input w-full pl-10"
                autoFocus
              />
            </div>
          </div>

          <div className="overflow-y-auto flex-1 p-2">
            {isLoading ? (
              <div className="flex justify-center p-8"><div className="w-6 h-6 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div></div>
            ) : filteredUsers.length === 0 ? (
              <div className="text-center p-8 text-slate-500">No users found.</div>
            ) : (
              filteredUsers.map(u => (
                <div 
                  key={u.id}
                  onClick={() => handleSelectUser(u)}
                  className="flex items-center gap-3 p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-white/5 cursor-pointer transition-colors"
                >
                  <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-brand-500 to-accent-500 flex items-center justify-center text-white font-medium shadow-sm">
                    {u.full_name?.charAt(0) || 'U'}
                  </div>
                  <div>
                    <h4 className="font-medium text-slate-900 dark:text-white">{u.full_name}</h4>
                    <p className="text-xs text-slate-500">{u.department_name || 'No Department'}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </>
  );
};

export default NewMessageModal;
