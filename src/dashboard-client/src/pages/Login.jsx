import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion, useReducedMotion } from 'framer-motion';
import { Lock, Mail, Eye, EyeOff, TrendingUp, ArrowRight, ShieldCheck, AlertCircle, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { useLogin } from '../hooks/useAuth';

const loginSchema = z.object({
  email: z.string().min(1, 'E-posta veya kullanıcı adı gereklidir'),
  password: z.string().min(4, 'Şifre en az 4 karakter olmalıdır'),
  rememberMe: z.boolean().optional(),
});

export default function Login() {
  const navigate = useNavigate();
  const shouldReduceMotion = useReducedMotion();
  const [showPassword, setShowPassword] = useState(false);
  const loginMutation = useLogin();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: '',
      password: '',
      rememberMe: false,
    },
  });

  const onSubmit = (data) => {
    loginMutation.mutate(
      { email: data.email, password: data.password },
      {
        onSuccess: () => {
          navigate('/');
        },
      }
    );
  };

  return (
    <div className="min-h-[85vh] flex items-center justify-center py-10 px-4 sm:px-6 lg:px-8">
      <motion.div
        initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.25, 0.46, 0.45, 0.94] }}
        className="w-full max-w-md space-y-6"
      >
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <motion.div
            initial={{ scale: 0.9 }}
            animate={{ scale: 1 }}
            className="inline-flex items-center justify-center p-3 rounded-2xl bg-gradient-to-tr from-blue-600/20 to-indigo-500/20 border border-blue-500/30 backdrop-blur-md mb-2 shadow-[0_0_20px_rgba(59,130,246,0.2)]"
          >
            <TrendingUp className="w-8 h-8 text-[var(--color-primary)]" />
          </motion.div>
          <h1 className="text-3xl font-bold font-heading tracking-tight bg-gradient-to-r from-white via-slate-100 to-indigo-300 bg-clip-text text-transparent">
            Medici Quant
          </h1>
          <p className="text-sm text-[var(--color-text-muted)]">
            Algoritmik Portföy Yönetim Platformuna Giriş Yapın
          </p>
        </div>

        {/* Login Card */}
        <div className="bg-[var(--color-card-bg)] backdrop-blur-xl border border-[var(--color-card-border)] rounded-2xl p-6 sm:p-8 shadow-[0_8px_32px_rgba(0,0,0,0.37)] relative overflow-hidden">
          {/* Subtle Ambient Background Gradient */}
          <div className="absolute -top-24 -right-24 w-48 h-48 bg-blue-500/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute -bottom-24 -left-24 w-48 h-48 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />

          {loginMutation.isError && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-6 p-4 rounded-xl bg-red-500/10 border border-red-500/20 flex items-start gap-3 text-red-400 text-sm"
            >
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <span>
                {loginMutation.error?.response?.data?.detail ||
                  loginMutation.error?.message ||
                  'Giriş başarısız. Lütfen bilgilerinizi kontrol edin.'}
              </span>
            </motion.div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
            {/* Email Field */}
            <div>
              <label htmlFor="email" className="block text-xs font-semibold uppercase tracking-wider text-[var(--color-text-secondary)] mb-2">
                E-posta veya Kullanıcı Adı
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--color-text-muted)]">
                  <Mail className="w-4 h-4" />
                </div>
                <input
                  id="email"
                  type="text"
                  autoComplete="username"
                  placeholder="ornek@medici.quant"
                  className={`w-full pl-10 pr-4 py-2.5 rounded-lg bg-slate-900/60 border ${
                    errors.email ? 'border-red-500 focus:ring-red-500' : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-white placeholder-slate-500 text-sm transition-all focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]/40`}
                  {...register('email')}
                />
              </div>
              {errors.email && (
                <p className="mt-1.5 text-xs text-red-400 font-medium">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <label htmlFor="password" className="block text-xs font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                  Şifre
                </label>
              </div>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--color-text-muted)]">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  className={`w-full pl-10 pr-10 py-2.5 rounded-lg bg-slate-900/60 border ${
                    errors.password ? 'border-red-500 focus:ring-red-500' : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-white placeholder-slate-500 text-sm transition-all focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]/40`}
                  {...register('password')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-[var(--color-text-muted)] hover:text-white transition-colors"
                  aria-label={showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1.5 text-xs text-red-400 font-medium">{errors.password.message}</p>
              )}
            </div>

            {/* Options Row */}
            <div className="flex items-center justify-between text-sm">
              <label className="flex items-center gap-2 cursor-pointer select-none text-[var(--color-text-secondary)]">
                <input
                  type="checkbox"
                  className="w-4 h-4 rounded border-slate-700 bg-slate-900 text-[var(--color-primary)] focus:ring-[var(--color-primary)]/40 cursor-pointer"
                  {...register('rememberMe')}
                />
                <span className="text-xs">Beni Hatırla</span>
              </label>
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              variant="primary"
              disabled={loginMutation.isPending}
              className="w-full py-3 text-sm font-semibold tracking-wide flex items-center justify-center gap-2 mt-2"
            >
              {loginMutation.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Giriş Yapılıyor...
                </>
              ) : (
                <>
                  Giriş Yap
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 pt-6 border-t border-[var(--color-card-border)] text-center text-xs text-[var(--color-text-muted)]">
            Hesabınız yok mu?{' '}
            <Link
              to="/register"
              className="text-[var(--color-primary)] hover:underline font-semibold transition-colors ml-1"
            >
              Hemen Kaydolun
            </Link>
          </div>
        </div>

        {/* Security Badge Footer */}
        <div className="flex items-center justify-center gap-2 text-xs text-[var(--color-text-muted)]">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>256-bit SSL Güvenli Bağlantı & Şifreli Oturum</span>
        </div>
      </motion.div>
    </div>
  );
}
