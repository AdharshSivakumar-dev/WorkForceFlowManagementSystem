import React from 'react';

const ChartCard = ({ title, children }) => {
  return (
    <div className="glass-card p-6 h-full flex flex-col">
      <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-4">{title}</h3>
      <div className="flex-1 w-full h-[300px]">
        {children}
      </div>
    </div>
  );
};

export default ChartCard;
