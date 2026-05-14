import React from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import Navbar from './Navbar';
import useAuthStore from '../../store/authStore';
import OnboardingStatus from '../auth/OnboardingStatus';

const AppLayout = () => {
  const { user } = useAuthStore();

  // If user is logged in as an employee but has no employee record yet
  if (user && user.role === 'employee' && !user.is_employed) {
    return <OnboardingStatus />;
  }

  return (
    <div className="flex h-screen w-full bg-transparent overflow-hidden relative selection:bg-indigo-500/30">
      {/* Premium Background Layer */}
      <div className="mesh-gradient"></div>
      
      {/* Decorative background blobs - reduced opacity for better visibility */}
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-brand-500/20 dark:bg-brand-500/5 blur-[120px] pointer-events-none z-0"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] rounded-full bg-accent-500/20 dark:bg-accent-500/5 blur-[120px] pointer-events-none z-0"></div>
      
      {/* Sidebar - Fixed on the left */}
      <Sidebar />
      
      {/* Main Content Area - Needs margin to clear the fixed sidebar */}
      <div className="flex-1 flex flex-col h-full min-w-0 overflow-hidden ml-20 transition-all duration-300">
        <Navbar />
        
        <main className="flex-1 overflow-y-auto p-6 md:p-8 relative custom-scrollbar">
          <div className="max-w-7xl mx-auto w-full animate-slide-up">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};

export default AppLayout;
