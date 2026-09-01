import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion, useReducedMotion } from 'framer-motion';
import {
  Lock,
  Mail,
  Eye,
  EyeOff,
  TrendingUp,
  ArrowRight,
  ShieldCheck,
  AlertCircle,
  Loader2,
} from 'lucide-react';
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

  const onSubmit = (data: z.infer<typeof loginSchema>) => {
    loginMutation.mutate(
      { username: data.email, password: data.password },
      {
        onSuccess: () => {
          navigate('/');
        },
      }
    );
  };

  return (
    <div className="flex min-h-[85vh] items-center justify-center px-4 py-10 sm:px-6 lg:px-8">
      <motion.div
        initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.25, 0.46, 0.45, 0.94] }}
        className="w-full max-w-md space-y-6"
      >
        {/* Brand Header */}
        <div className="space-y-2 text-center">
          <motion.div
            initial={{ scale: 0.9 }}
            animate={{ scale: 1 }}
            className="mb-2 inline-flex items-center justify-center rounded-2xl border border-blue-500/30 bg-gradient-to-tr from-blue-600/20 to-indigo-500/20 p-3 shadow-[0_0_20px_rgba(59,130,246,0.2)] backdrop-blur-md"
          >
            <TrendingUp className="h-8 w-8 text-[var(--color-primary)]" />
          </motion.div>
          <h1 className="font-heading bg-gradient-to-r from-white via-slate-100 to-indigo-300 bg-clip-text text-3xl font-bold tracking-tight text-transparent">
            Medici Quant
          </h1>
          <p className="text-sm text-[var(--color-text-muted)]">
            Algoritmik Portföy Yönetim Platformuna Giriş Yapın
          </p>
        </div>

        {/* Login Card */}
        <div className="relative overflow-hidden rounded-2xl border border-[var(--color-card-border)] bg-[var(--color-card-bg)] p-6 shadow-[0_8px_32px_rgba(0,0,0,0.37)] backdrop-blur-xl sm:p-8">
          {/* Subtle Ambient Background Gradient */}
          <div className="pointer-events-none absolute -top-24 -right-24 h-48 w-48 rounded-full bg-blue-500/10 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -left-24 h-48 w-48 rounded-full bg-indigo-500/10 blur-3xl" />

          {loginMutation.isError && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-6 flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400"
            >
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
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
              <label
                htmlFor="email"
                className="mb-2 block text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                E-posta veya Kullanıcı Adı
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[var(--color-text-muted)]">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  id="email"
                  type="text"
                  autoComplete="username"
                  placeholder="ornek@medici.quant"
                  className={`w-full rounded-lg border bg-slate-900/60 py-2.5 pr-4 pl-10 ${
                    errors.email
                      ? 'border-red-500 focus:ring-red-500'
                      : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-sm text-white placeholder-slate-500 transition-all focus:ring-2 focus:ring-[var(--color-primary)]/40 focus:outline-none`}
                  {...register('email')}
                />
              </div>
              {errors.email && (
                <p className="mt-1.5 text-xs font-medium text-red-400">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <label
                  htmlFor="password"
                  className="block text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase"
                >
                  Şifre
                </label>
              </div>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[var(--color-text-muted)]">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  className={`w-full rounded-lg border bg-slate-900/60 py-2.5 pr-10 pl-10 ${
                    errors.password
                      ? 'border-red-500 focus:ring-red-500'
                      : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-sm text-white placeholder-slate-500 transition-all focus:ring-2 focus:ring-[var(--color-primary)]/40 focus:outline-none`}
                  {...register('password')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-[var(--color-text-muted)] transition-colors hover:text-white"
                  aria-label={showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1.5 text-xs font-medium text-red-400">{errors.password.message}</p>
              )}
            </div>

            {/* Options Row */}
            <div className="flex items-center justify-between text-sm">
              <label className="flex cursor-pointer items-center gap-2 text-[var(--color-text-secondary)] select-none">
                <input
                  type="checkbox"
                  className="h-4 w-4 cursor-pointer rounded border-slate-700 bg-slate-900 text-[var(--color-primary)] focus:ring-[var(--color-primary)]/40"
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
              className="mt-2 flex w-full items-center justify-center gap-2 py-3 text-sm font-semibold tracking-wide"
            >
              {loginMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Giriş Yapılıyor...
                </>
              ) : (
                <>
                  Giriş Yap
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 border-t border-[var(--color-card-border)] pt-6 text-center text-xs text-[var(--color-text-muted)]">
            Hesabınız yok mu?{' '}
            <Link
              to="/register"
              className="ml-1 font-semibold text-[var(--color-primary)] transition-colors hover:underline"
            >
              Hemen Kaydolun
            </Link>
          </div>
        </div>

        {/* Security Badge Footer */}
        <div className="flex items-center justify-center gap-2 text-xs text-[var(--color-text-muted)]">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>256-bit SSL Güvenli Bağlantı & Şifreli Oturum</span>
        </div>
      </motion.div>
    </div>
  );
}
