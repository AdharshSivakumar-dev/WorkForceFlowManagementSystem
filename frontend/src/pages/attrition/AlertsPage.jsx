import React, { useState, useEffect } from 'react';
import { Bell, AlertTriangle, CheckCircle, Clock, User, FileText, Send } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

const AlertsPage = () => {
  const [alerts, setAlerts] = useState([]);
  const [interventions, setInterventions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedAlert, setSelectedAlert] = useState(null);
  
  // Intervention form state
  const [interventionType, setInterventionType] = useState('meeting');
  const [notes, setNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const [alertsRes, interventionsRes] = await Promise.all([
        api.get('/api/attrition/alerts'),
        api.get('/api/attrition/interventions')
      ]);
      setAlerts(alertsRes.data || []);
      setInterventions(interventionsRes.data || []);
    } catch (error) {
      toast.error('Failed to load alerts data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleMarkRead = async (alertId) => {
    try {
      await api.put(`/api/attrition/alerts/${alertId}/read`);
      setAlerts(alerts.map(a => a.id === alertId ? { ...a, is_read: true } : a));
    } catch (error) {
      toast.error('Failed to update alert');
    }
  };

  const handleCreateIntervention = async (e) => {
    e.preventDefault();
    if (!selectedAlert) return;
    
    setIsSubmitting(true);
    try {
      await api.post('/api/attrition/interventions', {
        prediction_id: selectedAlert.prediction_id,
        employee_identifier: selectedAlert.employee_identifier,
        intervention_type: interventionType,
        notes: notes
      });
      toast.success('Intervention logged successfully');
      setNotes('');
      setSelectedAlert(null);
      fetchData(); // Refresh to show new intervention
    } catch (error) {
      toast.error('Failed to log intervention');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleUpdateInterventionStatus = async (id, status) => {
    try {
      await api.put(`/api/attrition/interventions/${id}/status?status=${status}`);
      toast.success('Status updated');
      fetchData();
    } catch (error) {
      toast.error('Failed to update status');
    }
  };

  return (
    <div className="space-y-6 animate-fade-in h-full">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Bell className="text-red-500" /> High-Risk Alerts & Interventions
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Monitor high-risk employees and track HR follow-ups.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Alerts Section */}
        <div className="glass-card flex flex-col h-[70vh]">
          <div className="p-5 border-b border-slate-200/60 dark:border-white/10 flex justify-between items-center bg-white/50 dark:bg-white/5">
            <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <AlertTriangle className="text-red-500" size={20} /> Actionable Alerts
            </h3>
            <span className="bg-red-100 text-red-600 dark:bg-red-500/20 dark:text-red-400 text-xs font-bold px-2 py-1 rounded-full">
              {alerts.filter(a => !a.is_read).length} Unread
            </span>
          </div>
          
          <div className="flex-1 overflow-y-auto p-4 space-y-3 custom-scrollbar">
            {isLoading ? (
               <div className="flex justify-center p-8"><div className="w-8 h-8 border-2 border-red-500/30 border-t-red-500 rounded-full animate-spin"></div></div>
            ) : alerts.length === 0 ? (
              <div className="text-center p-8 text-slate-500">No alerts found.</div>
            ) : (
              alerts.map(alert => (
                <div 
                  key={alert.id} 
                  className={`p-4 rounded-xl border transition-all ${
                    !alert.is_read 
                      ? 'bg-red-50/50 border-red-200 dark:bg-red-500/5 dark:border-red-500/20 shadow-sm' 
                      : 'bg-white/50 border-slate-200 dark:bg-slate-800/50 dark:border-white/5 opacity-70'
                  }`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <div className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${!alert.is_read ? 'bg-red-500 animate-pulse' : 'bg-slate-300 dark:bg-slate-600'}`}></div>
                      <div className="flex flex-col">
                        <span className="font-bold text-slate-900 dark:text-white">{alert.employee_name || 'Unknown Employee'}</span>
                        <span className="text-[10px] text-slate-500 font-mono">{alert.employee_identifier}</span>
                      </div>
                      <span className="text-xs bg-red-100 text-red-600 dark:bg-red-500/20 dark:text-red-400 px-2 py-0.5 rounded uppercase font-bold tracking-wider">High Risk</span>
                    </div>
                    <span className="text-xs text-slate-500">{format(new Date(alert.created_at), 'MMM d, HH:mm')}</span>
                  </div>
                  <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
                    The AI prediction engine has flagged this employee as a high flight risk. Immediate HR intervention is recommended.
                  </p>
                  <div className="flex gap-2">
                    {!alert.is_read && (
                      <button 
                        onClick={() => handleMarkRead(alert.id)}
                        className="text-xs font-medium px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                      >
                        Mark Read
                      </button>
                    )}
                    <button 
                      onClick={() => { setSelectedAlert(alert); setInterventionType('meeting'); }}
                      className="text-xs font-bold px-3 py-1.5 rounded-lg bg-indigo-500 text-white hover:bg-indigo-600 shadow-sm shadow-indigo-500/20 transition-all flex items-center gap-1.5"
                    >
                      <User size={14} /> Log Follow-up
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Interventions History Section */}
        <div className="glass-card flex flex-col h-[70vh]">
          <div className="p-5 border-b border-slate-200/60 dark:border-white/10 bg-white/50 dark:bg-white/5">
            <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <FileText className="text-indigo-500" size={20} /> Active Interventions
            </h3>
          </div>
          
          <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
            {isLoading ? (
              <div className="flex justify-center p-8"><div className="w-8 h-8 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin"></div></div>
            ) : interventions.length === 0 ? (
              <div className="text-center p-8 text-slate-500">No interventions logged yet.</div>
            ) : (
              interventions.map(int => (
                <div key={int.id} className="relative pl-6 pb-2 border-l-2 border-slate-200 dark:border-slate-700 last:border-transparent">
                  <div className="absolute w-4 h-4 rounded-full bg-white dark:bg-slate-900 border-2 border-indigo-500 -left-[9px] top-1"></div>
                  
                  <div className="bg-white/60 dark:bg-slate-800/60 border border-slate-200/60 dark:border-white/5 rounded-xl p-4 shadow-sm">
                    <div className="flex justify-between items-start mb-2">
                      <div className="flex items-center gap-2">
                        <div className="flex flex-col">
                          <span className="font-bold text-slate-900 dark:text-white">{int.employee_name || 'Unknown Employee'}</span>
                          <span className="text-[10px] text-slate-500 font-mono">{int.employee_identifier}</span>
                        </div>
                        <span className="text-xs bg-indigo-50 text-indigo-600 dark:bg-indigo-500/10 dark:text-indigo-400 px-2 py-0.5 rounded capitalize font-medium border border-indigo-100 dark:border-indigo-500/20">
                          {int.intervention_type}
                        </span>
                      </div>
                      <span className="text-xs text-slate-500">{format(new Date(int.created_at), 'MMM d, yyyy')}</span>
                    </div>
                    
                    {int.notes && (
                      <p className="text-sm text-slate-600 dark:text-slate-400 mb-3 bg-slate-50 dark:bg-slate-900/50 p-3 rounded-lg border border-slate-100 dark:border-slate-800">
                        "{int.notes}"
                      </p>
                    )}
                    
                    <div className="flex justify-between items-center">
                      <span className="flex items-center gap-1.5 text-xs font-medium text-slate-500">
                        {int.status === 'completed' ? <CheckCircle className="text-emerald-500" size={14} /> : <Clock className="text-amber-500" size={14} />}
                        <span className="capitalize">{int.status.replace('_', ' ')}</span>
                      </span>
                      
                      {int.status !== 'completed' && (
                        <button 
                          onClick={() => handleUpdateInterventionStatus(int.id, 'completed')}
                          className="text-xs font-medium text-emerald-600 hover:bg-emerald-50 dark:text-emerald-400 dark:hover:bg-emerald-500/10 px-2 py-1 rounded transition-colors"
                        >
                          Mark Completed
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Log Intervention Modal */}
      {selectedAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fade-in">
          <div className="glass-panel w-full max-w-md animate-scale-in">
            <div className="flex justify-between items-center p-5 border-b border-slate-200/60 dark:border-white/10">
              <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Send className="text-indigo-500" size={20} /> Log Intervention
              </h2>
              <button 
                onClick={() => setSelectedAlert(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
              >✕</button>
            </div>
            
            <form onSubmit={handleCreateIntervention} className="p-5 space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Employee</label>
                <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg text-slate-900 dark:text-white text-sm border border-slate-200 dark:border-slate-700">
                  <span className="font-bold">{selectedAlert.employee_name || 'Unknown'}</span>
                  <span className="ml-2 text-xs text-slate-500 font-mono">({selectedAlert.employee_identifier})</span>
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Intervention Type</label>
                <select 
                  value={interventionType}
                  onChange={(e) => setInterventionType(e.target.value)}
                  className="input-field"
                  required
                >
                  <option value="meeting">1-on-1 Meeting</option>
                  <option value="email">Email Outreach</option>
                  <option value="survey">Retention Survey</option>
                  <option value="manager_review">Manager Review</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">HR Notes / Strategy</label>
                <textarea 
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="input-field min-h-[100px] resize-y"
                  placeholder="E.g., Scheduling a check-in to discuss career growth..."
                  required
                ></textarea>
              </div>
              
              <div className="pt-2 flex gap-3">
                <button type="button" onClick={() => setSelectedAlert(null)} className="btn-secondary flex-1">Cancel</button>
                <button type="submit" disabled={isSubmitting} className="btn-primary flex-1 flex items-center justify-center gap-2">
                  {isSubmitting ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div> : 'Save Record'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default AlertsPage;
