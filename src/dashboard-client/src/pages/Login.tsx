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
            className="mb-2 inline-flex items-center justify-center rounded-2xl border border-primary/30 bg-gradient-to-tr from-primary/20 to-accent-purple/20 p-3 shadow-glow-primary backdrop-blur-md"
          >
            <TrendingUp className="h-8 w-8 text-primary" />
          </motion.div>
          <h1 className="font-heading bg-gradient-to-r from-text-main via-slate-100 to-indigo-300 bg-clip-text text-3xl font-bold tracking-tight text-transparent">
            Medici Quant
          </h1>
          <p className="text-sm text-text-muted">
            Algoritmik Portföy Yönetim Platformuna Giriş Yapın
          </p>
        </div>

        {/* Login Card */}
        <div className="relative overflow-hidden rounded-2xl border border-border-card bg-surface-card p-6 shadow-modal backdrop-blur-xl sm:p-8">
          {/* Subtle Ambient Background Gradient */}
          <div className="pointer-events-none absolute -top-24 -right-24 h-48 w-48 rounded-full bg-primary/10 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -left-24 h-48 w-48 rounded-full bg-accent-purple/10 blur-3xl" />

          {loginMutation.isError && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-6 flex items-start gap-3 rounded-xl border border-danger-border bg-danger-muted p-4 text-sm text-danger"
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
                className="mb-2 block text-xs font-semibold tracking-wider text-text-secondary uppercase"
              >
                E-posta veya Kullanıcı Adı
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-text-muted">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  id="email"
                  type="text"
                  autoComplete="username"
                  placeholder="ornek@medici.quant"
                  className={`w-full rounded-lg border bg-surface-input py-2.5 pr-4 pl-10 ${
                    errors.email
                      ? 'border-danger focus:ring-danger'
                      : 'border-border-card focus:border-primary'
                  } text-sm text-text-main placeholder-text-muted transition-all focus:ring-2 focus:ring-primary/40 focus:outline-none`}
                  {...register('email')}
                />
              </div>
              {errors.email && (
                <p className="mt-1.5 text-xs font-medium text-danger">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <label
                  htmlFor="password"
                  className="block text-xs font-semibold tracking-wider text-text-secondary uppercase"
                >
                  Şifre
                </label>
              </div>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-text-muted">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  className={`w-full rounded-lg border bg-surface-input py-2.5 pr-10 pl-10 ${
                    errors.password
                      ? 'border-danger focus:ring-danger'
                      : 'border-border-card focus:border-primary'
                  } text-sm text-text-main placeholder-text-muted transition-all focus:ring-2 focus:ring-primary/40 focus:outline-none`}
                  {...register('password')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-text-muted transition-colors hover:text-text-main cursor-pointer"
                  aria-label={showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1.5 text-xs font-medium text-danger">{errors.password.message}</p>
              )}
            </div>

            {/* Options Row */}
            <div className="flex items-center justify-between text-sm">
              <label className="flex cursor-pointer items-center gap-2 text-text-secondary select-none">
                <input
                  type="checkbox"
                  className="h-4 w-4 cursor-pointer rounded border-border-card bg-surface-input text-primary focus:ring-primary/40"
                  {...register('rememberMe')}
                />
                <span className="text-xs">Beni Hatırla</span>
              </label>
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              variant="primary"
              isLoading={loginMutation.isPending}
              className="mt-2 flex w-full items-center justify-center gap-2 py-3 text-sm font-semibold tracking-wide"
            >
              <span>Giriş Yap</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <div className="mt-6 border-t border-border-subtle pt-6 text-center text-xs text-text-muted">
            Hesabınız yok mu?{' '}
            <Link
              to="/register"
              className="ml-1 font-semibold text-primary transition-colors hover:underline"
            >
              Hemen Kaydolun
            </Link>
          </div>
        </div>

        {/* Security Badge Footer */}
        <div className="flex items-center justify-center gap-2 text-xs text-text-muted">
          <ShieldCheck className="h-4 w-4 text-success" />
          <span>256-bit SSL Güvenli Bağlantı & Şifreli Oturum</span>
        </div>
      </motion.div>
    </div>
  );
}
