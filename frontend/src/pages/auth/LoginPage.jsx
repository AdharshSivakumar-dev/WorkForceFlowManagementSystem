import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import useAuthStore from '../../store/authStore';
import { Mail, Lock, LogIn, Shield } from 'lucide-react';
import toast from 'react-hot-toast';

const LoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const { login, isLoading } = useAuthStore();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      toast.error('Please enter both email and password');
      return;
    }

    const result = await login(email, password);
    if (result.success) {
      toast.success('Login successful!');
      navigate('/dashboard');
    } else {
      toast.error(result.error || 'Invalid credentials');
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden p-4">
      {/* Background Mesh */}
      <div className="mesh-gradient"></div>

      <div className="w-full max-w-md animate-scale-in relative z-10">
        <div className="glass-panel p-10 md:p-14">
          <div className="text-center mb-12">
            <div className="flex justify-center mb-10">
              <div className="w-24 h-24 rounded-[2.5rem] bg-white/80 dark:bg-slate-800/80 flex items-center justify-center backdrop-blur-3xl shadow-2xl border-4 border-white/60 dark:border-white/10 p-5 transition-all duration-700 hover:rotate-[360deg] hover:scale-110">
                <img src="/logo.png" alt="WorkforceFlow" className="w-full h-full object-contain" />
              </div>
            </div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white mb-2 tracking-tight">Access Portal</h1>
            <p className="text-slate-700 dark:text-slate-300 font-semibold text-base">Continue to your workspace</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-8">
            <div>
              <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase tracking-widest mb-2 ml-1">Email ID</label>
              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-6 flex items-center pointer-events-none text-slate-900 dark:text-slate-400 group-focus-within:text-brand-500 transition-colors">
                  <Mail size={22} strokeWidth={2.5} />
                </div>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="glass-input pl-16"
                  placeholder="name@company.com"
                  autoComplete="email"
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between items-center mb-2 ml-1">
                <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase tracking-widest">Password</label>
                <Link to="/forgot-password" disabled className="text-xs text-brand-600 dark:text-brand-400 font-bold hover:underline transition-all">
                  Forgot Password?
                </Link>
              </div>
              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-6 flex items-center pointer-events-none text-slate-900 dark:text-slate-400 group-focus-within:text-brand-500 transition-colors">
                  <Lock size={22} strokeWidth={2.5} />
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="glass-input pl-16"
                  placeholder="••••••••"
                  autoComplete="current-password"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="btn-primary w-full flex items-center justify-center gap-3 py-3 text-base mt-2"
            >
              {isLoading ? (
                <div className="w-8 h-8 border-4 border-white/30 border-t-white rounded-full animate-spin"></div>
              ) : (
                <>
                  <LogIn size={24} strokeWidth={3} />
                  <span>Authenticate</span>
                </>
              )}
            </button>
          </form>

          <div className="mt-12 text-center">
            <p className="text-sm text-slate-900 dark:text-slate-300 font-semibold">
              New to the platform?{' '}
              <Link to="/signup" className="text-brand-600 dark:text-brand-400 font-bold hover:underline underline-offset-2 decoration-2">
                Sign Up Account
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
