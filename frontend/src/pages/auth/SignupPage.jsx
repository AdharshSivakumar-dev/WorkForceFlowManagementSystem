import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import useAuthStore from '../../store/authStore';
import { Mail, Lock, User as UserIcon, UserPlus, Shield } from 'lucide-react';
import toast from 'react-hot-toast';

const SignupPage = () => {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    first_name: '',
    last_name: ''
  });

  const { signup, isLoading } = useAuthStore();
  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.email || !formData.password || !formData.first_name || !formData.last_name) {
      toast.error('Please fill in all required fields');
      return;
    }

    const passwordRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$/;
    if (!passwordRegex.test(formData.password)) {
      toast.error('Password must be at least 8 characters long and contain uppercase, lowercase, and a number.');
      return;
    }

    const result = await signup(formData);
    if (result.success) {
      toast.success('Account created successfully!');
      navigate('/dashboard');
    } else {
      toast.error(result.error || 'Signup failed');
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden p-4">
      {/* Background Mesh */}
      <div className="mesh-gradient"></div>

      <div className="w-full max-w-2xl animate-scale-in relative z-10">
        <div className="glass-panel p-10 md:p-14">
          <div className="text-center mb-12">
            <div className="flex justify-center mb-10">
              <div className="w-24 h-24 rounded-[2.5rem] bg-white/80 dark:bg-slate-800/80 flex items-center justify-center backdrop-blur-3xl shadow-2xl border-4 border-white/60 dark:border-white/10 p-5 transition-all duration-700 hover:rotate-[360deg] hover:scale-110">
                <img src="/logo.png" alt="WorkforceFlow" className="w-full h-full object-contain" />
              </div>
            </div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white mb-2 tracking-tight">Onboarding</h1>
            <p className="text-slate-700 dark:text-slate-300 font-semibold text-base">Create your employee identity</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-8">
            <div className="grid grid-cols-2 gap-8">
              <div>
                <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase tracking-widest mb-2 ml-1">First Name</label>
                <div className="relative group">
                  <div className="absolute inset-y-0 left-0 pl-6 flex items-center pointer-events-none text-slate-900 dark:text-slate-400 group-focus-within:text-brand-500 transition-colors">
                    <UserIcon size={22} strokeWidth={2.5} />
                  </div>
                  <input
                    type="text"
                    name="first_name"
                    value={formData.first_name}
                    onChange={handleChange}
                    className="glass-input pl-16"
                    placeholder="FirstName"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase tracking-widest mb-2 ml-1">Last Name</label>
                <div className="relative group">
                  <div className="absolute inset-y-0 left-0 pl-6 flex items-center pointer-events-none text-slate-900 dark:text-slate-400 group-focus-within:text-brand-500 transition-colors">
                    <UserIcon size={22} strokeWidth={2.5} />
                  </div>
                  <input
                    type="text"
                    name="last_name"
                    value={formData.last_name}
                    onChange={handleChange}
                    className="glass-input pl-16"
                    placeholder="LastName"
                  />
                </div>
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase tracking-widest mb-2 ml-1">Work Email</label>
              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-6 flex items-center pointer-events-none text-slate-900 dark:text-slate-400 group-focus-within:text-brand-500 transition-colors">
                  <Mail size={22} strokeWidth={2.5} />
                </div>
                <input
                  type="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  className="glass-input pl-16"
                  placeholder="yourmail@company.com"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase tracking-widest mb-2 ml-1">Password</label>
              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-6 flex items-center pointer-events-none text-slate-900 dark:text-slate-400 group-focus-within:text-brand-500 transition-colors">
                  <Lock size={22} strokeWidth={2.5} />
                </div>
                <input
                  type="password"
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  className="glass-input pl-16"
                  placeholder="**********"
                />
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-500 mt-3 font-bold tracking-wide ml-2">Min 8 characters, uppercase, lowercase, and a number.</p>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="btn-primary w-full flex items-center justify-center gap-3 py-3 text-base mt-4"
            >
              {isLoading ? (
                <div className="w-8 h-8 border-4 border-white/30 border-t-white rounded-full animate-spin"></div>
              ) : (
                <>
                  <UserPlus size={24} strokeWidth={3} />
                  <span>Register Account</span>
                </>
              )}
            </button>
          </form>

          <div className="mt-12 text-center">
            <p className="text-sm text-slate-900 dark:text-slate-300 font-semibold">
              Already a member?{' '}
              <Link to="/login" className="text-brand-600 dark:text-brand-400 font-bold hover:underline underline-offset-2 decoration-2">
                Log In
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SignupPage;
