import React, { useState, useEffect, useRef } from 'react';
import { Database, Upload, AlertCircle, CheckCircle2, Clock, Trash2, FileWarning } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

const DatasetPage = () => {
  const [datasets, setDatasets] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [selectedFailedRecords, setSelectedFailedRecords] = useState(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    fetchDatasets();
  }, []);

  const fetchDatasets = async () => {
    setIsLoading(true);
    try {
      const response = await api.get('/api/attrition/datasets');
      setDatasets(response.data || []);
    } catch (error) {
      toast.error('Failed to load datasets');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setIsUploading(true);
    try {
      await api.post('/api/attrition/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Dataset uploaded successfully');
      fetchDatasets();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to upload dataset');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleDelete = async (datasetId) => {
    if (!window.confirm('Are you sure you want to delete this dataset? All associated predictions will be removed.')) return;
    
    try {
      await api.delete(`/api/attrition/datasets/${datasetId}`);
      toast.success('Dataset deleted');
      fetchDatasets();
    } catch (error) {
      toast.error('Failed to delete dataset');
    }
  };

  const getStatusIcon = (status) => {
    switch(status) {
      case 'completed': return <CheckCircle2 className="text-emerald-500" size={18} />;
      case 'processing': return <div className="w-4 h-4 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div>;
      case 'failed': return <AlertCircle className="text-red-500" size={18} />;
      default: return <Clock className="text-slate-400" size={18} />;
    }
  };

  return (
    <div className="space-y-6 animate-fade-in relative h-full">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Database className="text-brand-500" /> Dataset Management
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Manage ML training datasets and version history.</p>
        </div>
        
        <input 
          type="file" 
          ref={fileInputRef} 
          onChange={handleFileUpload} 
          accept=".csv,.xlsx,.xls" 
          className="hidden" 
        />
        <button 
          onClick={() => fileInputRef.current?.click()}
          disabled={isUploading}
          className="btn-primary px-4 py-2 flex items-center gap-2 shadow-lg shadow-brand-500/30"
        >
          {isUploading ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div> : <Upload size={18} />}
          {isUploading ? 'Uploading...' : 'Upload Dataset'}
        </button>
      </div>

      <div className="glass-card p-6">
        {isLoading ? (
          <div className="flex justify-center p-12">
            <div className="w-8 h-8 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div>
          </div>
        ) : datasets.length === 0 ? (
          <div className="text-center p-12">
            <Database size={48} className="mx-auto text-slate-300 dark:text-slate-600 mb-4" />
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">No Datasets Found</h3>
            <p className="text-slate-500 mt-2">Upload a CSV or Excel file to begin analyzing attrition risk.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50/50 dark:bg-white/[0.02] border-b border-slate-200 dark:border-white/10 text-slate-500 dark:text-slate-400 text-sm">
                  <th className="p-4 font-medium">Dataset Name</th>
                  <th className="p-4 font-medium">Uploaded By</th>
                  <th className="p-4 font-medium">Upload Date</th>
                  <th className="p-4 font-medium text-center">Status</th>
                  <th className="p-4 font-medium text-center">Processed</th>
                  <th className="p-4 font-medium text-center">Issues</th>
                  <th className="p-4 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/60 dark:divide-white/5">
                {datasets.map((ds) => (
                  <tr key={ds.id} className="hover:bg-slate-50/50 dark:hover:bg-white/[0.02] transition-colors">
                    <td className="p-4 font-medium text-slate-900 dark:text-white">{ds.filename}</td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300">{ds.uploader_name || 'Unknown'}</td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300">
                      {format(new Date(ds.uploaded_at), 'MMM d, yyyy HH:mm')}
                    </td>
                    <td className="p-4">
                      <div className="flex justify-center">
                        <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                          {getStatusIcon(ds.status)}
                          <span className="capitalize">{ds.status}</span>
                        </span>
                      </div>
                    </td>
                    <td className="p-4 text-center font-mono text-sm text-slate-600 dark:text-slate-300">
                      {ds.processed_records} / {ds.total_records}
                    </td>
                    <td className="p-4 text-center">
                      {(ds.error_message || (ds.failed_records && ds.failed_records.length > 0)) ? (
                        <button 
                          onClick={() => setSelectedFailedRecords(ds)}
                          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold bg-red-50 text-red-600 border border-red-200 hover:bg-red-100 transition-colors dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20 dark:hover:bg-red-500/20"
                        >
                          <FileWarning size={14} />
                          View Errors
                        </button>
                      ) : (
                        <span className="text-slate-400 dark:text-slate-500 text-xs font-medium">None</span>
                      )}
                    </td>
                    <td className="p-4 text-right">
                      <button 
                        onClick={() => handleDelete(ds.id)}
                        className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-500/10 rounded-lg transition-colors"
                        title="Delete Dataset"
                      >
                        <Trash2 size={18} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Failed Records Modal */}
      {selectedFailedRecords && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fade-in">
          <div className="glass-panel w-full max-w-2xl max-h-[80vh] flex flex-col animate-scale-in">
            <div className="flex justify-between items-center p-6 border-b border-slate-200/60 dark:border-white/10">
              <h2 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <AlertCircle className="text-red-500" /> Validation Issues
              </h2>
              <button 
                onClick={() => setSelectedFailedRecords(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
              >
                ✕
              </button>
            </div>
            
            <div className="p-6 overflow-y-auto flex-1 space-y-4">
              {selectedFailedRecords.error_message && (
                <div className="bg-red-50 dark:bg-red-500/10 text-red-600 dark:text-red-400 p-4 rounded-xl border border-red-200 dark:border-red-500/20 text-sm font-medium">
                  <strong>System Error:</strong> {selectedFailedRecords.error_message}
                </div>
              )}
              
              {selectedFailedRecords.failed_records && selectedFailedRecords.failed_records.length > 0 && (
                <div>
                  <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Failed / Skipped Records ({selectedFailedRecords.failed_records.length})</h3>
                  <div className="bg-white dark:bg-slate-900/50 border border-slate-200 dark:border-white/10 rounded-xl overflow-hidden">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="bg-slate-50 dark:bg-white/[0.02] border-b border-slate-200 dark:border-white/10 text-slate-500 dark:text-slate-400">
                          <th className="px-4 py-2 font-medium">Employee Identifier</th>
                          <th className="px-4 py-2 font-medium">Reason</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-white/5">
                        {selectedFailedRecords.failed_records.map((record, idx) => (
                          <tr key={idx}>
                            <td className="px-4 py-2 font-mono text-slate-700 dark:text-slate-300">{record.employee_identifier}</td>
                            <td className="px-4 py-2 text-red-600 dark:text-red-400 font-medium">{record.reason}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DatasetPage;
