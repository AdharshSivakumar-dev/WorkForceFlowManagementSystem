import React from 'react';
import { Activity } from 'lucide-react';
import ActivityFeed from '../../components/activity/ActivityFeed';

const ActivityPage = () => {
  return (
    <div className="space-y-6 animate-fade-in h-full flex flex-col">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Activity className="text-brand-500" /> Recent Activity
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Real-time feed of system events and updates.
          </p>
        </div>
      </div>

      <div className="glass-card flex-1 overflow-hidden p-6 flex flex-col min-h-[600px]">
        <div className="flex-1 overflow-y-auto pr-4 custom-scrollbar">
          <ActivityFeed />
        </div>
      </div>
    </div>
  );
};

export default ActivityPage;
