import React, { useState, useEffect } from 'react';
import { Files, Upload, Download, Trash2, File as FileIcon } from 'lucide-react';
import api from '../../lib/api';
import useAuthStore from '../../store/authStore';
import toast from 'react-hot-toast';

const DocumentListPage = () => {
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const { user } = useAuthStore();

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await api.get('/api/documents');
      setDocuments(response.data.documents || []);
    } catch (error) {
      toast.error('Failed to load documents');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', 'general');

    setIsUploading(true);
    try {
      await api.post('/api/documents', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Document uploaded successfully');
      fetchDocuments();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to upload document');
    } finally {
      setIsUploading(false);
      e.target.value = ''; // reset input
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this document?')) return;
    try {
      await api.delete(`/api/documents/${id}`);
      toast.success('Document deleted');
      fetchDocuments();
    } catch (error) {
      toast.error('Failed to delete document');
    }
  };

  const formatSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Files className="text-brand-500" /> Document Repository
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Securely manage company files and policies.</p>
        </div>
        
        <div>
          <input 
            type="file" 
            id="file-upload" 
            className="hidden" 
            onChange={handleFileUpload} 
            disabled={isUploading}
          />
          <label htmlFor="file-upload" className="btn-primary flex items-center gap-2 cursor-pointer">
            {isUploading ? (
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
            ) : (
              <><Upload size={18} /> Upload Document</>
            )}
          </label>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {isLoading ? (
          <div className="col-span-full flex justify-center p-8"><div className="w-8 h-8 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div></div>
        ) : documents.length === 0 ? (
          <div className="col-span-full glass-card p-12 text-center text-slate-500 flex flex-col items-center">
            <Files size={48} className="text-slate-300 dark:text-slate-600 mb-4" />
            <p className="text-lg">No documents found</p>
            <p className="text-sm mt-1">Upload files to share with the team.</p>
          </div>
        ) : (
          documents.map((doc) => (
            <div key={doc.id} className="glass-card p-5 flex flex-col group">
              <div className="flex items-start gap-4 mb-4">
                <div className="p-3 rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-400 shrink-0">
                  <FileIcon size={24} />
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-bold text-slate-900 dark:text-white truncate" title={doc.original_name}>
                    {doc.original_name}
                  </h3>
                  <p className="text-xs text-slate-500 mt-1">{formatSize(doc.file_size)} • {doc.category}</p>
                </div>
              </div>
              
              <div className="mt-auto pt-4 border-t border-slate-200 dark:border-white/10 flex items-center justify-between">
                <p className="text-xs text-slate-400">By {doc.uploaded_by_name}</p>
                <div className="flex items-center gap-2">
                  <a 
                    href={`/api/documents/${doc.id}/download`} 
                    target="_blank" 
                    rel="noreferrer"
                    className="p-2 text-slate-400 hover:text-brand-500 hover:bg-brand-50 dark:hover:bg-brand-500/10 rounded-lg transition-colors"
                    title="Download"
                  >
                    <Download size={18} />
                  </a>
                  {(user?.role === 'admin' || String(doc.uploaded_by) === String(user?.id)) && (
                    <button 
                      onClick={() => handleDelete(doc.id)}
                      className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-500/10 rounded-lg transition-colors"
                      title="Delete"
                    >
                      <Trash2 size={18} />
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default DocumentListPage;
