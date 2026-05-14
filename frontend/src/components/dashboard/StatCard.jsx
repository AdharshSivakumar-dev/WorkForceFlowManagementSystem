import React, { useRef, useState } from 'react';

const StatCard = ({ title, value, icon: Icon, colorTheme, trend }) => {
  const cardRef = useRef(null);
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });
  const [isHovered, setIsHovered] = useState(false);

  const handleMouseMove = (e) => {
    if (!cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    setMousePos({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
    });
  };

  const themeConfig = {
    brand: {
      bg: 'from-brand-500/10 to-brand-600/5',
      glow: 'rgba(99, 102, 241, 0.15)',
      text: 'text-indigo-600 dark:text-indigo-400',
      border: 'border-indigo-500/20'
    },
    accent: {
      bg: 'from-accent-500/10 to-accent-600/5',
      glow: 'rgba(20, 184, 166, 0.15)',
      text: 'text-teal-600 dark:text-teal-400',
      border: 'border-teal-500/20'
    },
    amber: {
      bg: 'from-amber-500/10 to-amber-600/5',
      glow: 'rgba(245, 158, 11, 0.15)',
      text: 'text-amber-600 dark:text-amber-400',
      border: 'border-amber-500/20'
    },
    emerald: {
      bg: 'from-emerald-500/10 to-emerald-600/5',
      glow: 'rgba(16, 185, 129, 0.15)',
      text: 'text-emerald-600 dark:text-emerald-400',
      border: 'border-emerald-500/20'
    }
  };

  const config = themeConfig[colorTheme] || themeConfig.brand;

  return (
    <div 
      ref={cardRef}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className="glass-card group p-5 hover:translate-y-[-4px] transition-all duration-500 cursor-default overflow-hidden relative"
    >
      {/* Dynamic Glow Background */}
      <div 
        className="absolute pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity duration-700 blur-[100px] rounded-full"
        style={{
          left: mousePos.x,
          top: mousePos.y,
          width: '200px',
          height: '200px',
          background: config.glow,
          transform: 'translate(-50%, -50%)',
          zIndex: 0
        }}
      />

      <div className="flex justify-between items-start relative z-10">
        <div className="space-y-2">
          <p className="text-[11px] font-bold tracking-[0.2em] text-slate-600 dark:text-slate-400 uppercase">{title}</p>
          <div className="flex items-baseline gap-2">
            <h3 className="text-3xl font-bold text-slate-900 dark:text-white tabular-nums tracking-tight">{value}</h3>
            {trend !== undefined && (
              <div className={`flex items-center text-[10px] font-bold px-1.5 py-0.5 rounded-md ${trend > 0 ? 'bg-emerald-500/10 text-emerald-600' : 'bg-red-500/10 text-red-600'}`}>
                {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
              </div>
            )}
          </div>
        </div>
        <div className={`p-3 rounded-xl border ${config.border} bg-white/50 dark:bg-white/5 backdrop-blur-md transition-all duration-500 group-hover:scale-110 group-hover:rotate-12 ${config.text} shadow-sm shadow-black/5`}>
          <Icon size={20} strokeWidth={2.5} />
        </div>
      </div>
      
      {/* Subtle bottom accent line */}
      <div className={`absolute bottom-0 left-0 h-[3px] w-0 group-hover:w-full transition-all duration-700 bg-gradient-to-r ${config.bg} opacity-50`}></div>
    </div>
  );
};

export default StatCard;
