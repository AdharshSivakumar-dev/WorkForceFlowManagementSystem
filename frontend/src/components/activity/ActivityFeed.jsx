import React, { useState, useEffect } from 'react';
import api from '../../lib/api';
import useAuthStore from '../../store/authStore';

const ActivityFeed = () => {
  const [activities, setActivities] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const { token } = useAuthStore();

  useEffect(() => {
    fetchActivities();
    
    if (token) {
      const ws = new WebSocket(`ws://localhost:8000/api/activities/ws/${token}`);
      
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'new_activity') {
          setActivities(prev => [data.activity, ...prev].slice(0, 50));
        }
      };

      return () => ws.close();
    }
  }, [token]);

  const fetchActivities = async () => {
    try {
      const response = await api.get('/api/activities?limit=20');
      setActivities(response.data.activities || []);
    } catch (error) {
      console.error('Failed to load activities', error);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return <div className="flex justify-center p-8"><div className="w-6 h-6 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div></div>;
  }

  if (activities.length === 0) {
    return <div className="text-center text-slate-500 mt-10">No recent activity</div>;
  }

  return (
    <div className="space-y-4 relative before:absolute before:inset-0 before:ml-2 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-slate-300 dark:before:via-slate-700 before:to-transparent pr-2">
      {activities.map((activity, i) => (
        <div key={activity.id || i} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active">
          <div className="flex items-center justify-center w-5 h-5 rounded-full border border-white dark:border-slate-900 bg-brand-500 text-white shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 shadow"></div>
          <div className="w-[calc(100%-2rem)] md:w-[calc(50%-1.5rem)] p-3 rounded-lg glass-panel shadow-sm">
            <div className="flex items-center justify-between mb-1">
              <span className="font-bold text-slate-900 dark:text-white text-sm">{activity.action}</span>
            </div>
            <div className="text-slate-500 dark:text-slate-400 text-xs mt-1">
              {activity.entity_type} {activity.entity_id ? `(${activity.entity_id.substring(0, 8)})` : ''}
            </div>
            <div className="text-slate-400 dark:text-slate-500 text-[10px] mt-2">
              {new Date(activity.created_at).toLocaleString()}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

export default ActivityFeed;
