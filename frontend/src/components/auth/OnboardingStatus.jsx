import React from 'react';
import { Clock, ShieldAlert, LogOut } from 'lucide-react';
import useAuthStore from '../../store/authStore';
import { useNavigate } from 'react-router-dom';

const OnboardingStatus = () => {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6 relative overflow-hidden">
      <div className="mesh-gradient opacity-40"></div>
      
      <div className="glass-panel max-w-lg w-full p-10 text-center relative z-10 animate-scale-in">
        <div className="flex justify-center mb-8">
          <div className="w-20 h-20 rounded-3xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-500 animate-float">
            <Clock size={40} />
          </div>
        </div>
        
        <h1 className="text-3xl font-black text-slate-900 dark:text-white mb-4 tracking-tight">
          Onboarding in Progress
        </h1>
        
        <p className="text-slate-600 dark:text-slate-400 font-medium mb-8 leading-relaxed">
          Hello <span className="text-indigo-500 font-bold">{user?.first_name}</span>! Your account has been created successfully, but you haven't been assigned an employee profile yet.
        </p>
        
        <div className="bg-slate-50 dark:bg-white/5 border border-slate-200 dark:border-white/10 rounded-2xl p-6 mb-10 text-left">
          <div className="flex items-start gap-4">
            <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-500 flex-shrink-0">
              <ShieldAlert size={20} />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-1">What happens next?</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-normal">
                An administrator or HR manager will review your registration and set up your professional profile (department, position, etc.). Once completed, you'll have full access to the WorkforceFlow platform.
              </p>
            </div>
          </div>
        </div>
        
        <div className="flex flex-col gap-3">
          <button 
            onClick={() => window.location.reload()}
            className="btn-primary w-full py-3"
          >
            Check Status
          </button>
          <button 
            onClick={handleLogout}
            className="flex items-center justify-center gap-2 text-sm font-bold text-slate-500 hover:text-red-500 transition-colors"
          >
            <LogOut size={16} />
            Sign Out
          </button>
        </div>
      </div>
    </div>
  );
};

export default OnboardingStatus;
