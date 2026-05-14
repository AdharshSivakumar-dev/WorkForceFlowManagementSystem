import React, { useState } from 'react';
import { PieChart, Download, FileSpreadsheet, FileText } from 'lucide-react';
import api from '../../lib/api';
import toast from 'react-hot-toast';

const ReportsPage = () => {
  const [isGenerating, setIsGenerating] = useState(false);

  const handleDownload = async (type, format) => {
    setIsGenerating(true);
    try {
      const response = await api.get(`/api/reports/${type}`, {
        params: { format },
        responseType: 'blob',
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${type}_report.${format === 'excel' ? 'xlsx' : 'pdf'}`);
      document.body.appendChild(link);
      link.click();
      link.parentNode.removeChild(link);
      
      toast.success('Report downloaded successfully');
    } catch (error) {
      toast.error('Failed to generate report');
    } finally {
      setIsGenerating(false);
    }
  };

  const reportCards = [
    {
      title: 'Employee Report',
      description: 'Comprehensive data of all current employees, roles, and status.',
      type: 'employees'
    },
    {
      title: 'Attendance Report',
      description: 'Daily check-in and check-out times, late marks, and absences.',
      type: 'attendance'
    },
    {
      title: 'Leave Requests Report',
      description: 'Summary of all leave requests, types, and approval status.',
      type: 'leaves'
    }
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <PieChart className="text-brand-500" /> Export Reports
        </h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">Generate and download system reports in PDF or Excel.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {reportCards.map((card, idx) => (
          <div key={idx} className="glass-card p-6 flex flex-col">
            <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">{card.title}</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400 mb-6 flex-1">{card.description}</p>
            
            <div className="flex gap-3">
              <button 
                onClick={() => handleDownload(card.type, 'pdf')}
                disabled={isGenerating}
                className="flex-1 btn-secondary flex items-center justify-center gap-2 text-sm"
              >
                <FileText size={16} className="text-red-500" /> PDF
              </button>
              <button 
                onClick={() => handleDownload(card.type, 'excel')}
                disabled={isGenerating}
                className="flex-1 btn-secondary flex items-center justify-center gap-2 text-sm"
              >
                <FileSpreadsheet size={16} className="text-emerald-500" /> Excel
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ReportsPage;
