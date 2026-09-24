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
import { useTranslation } from 'react-i18next';

const loginSchema = z.object({
  email: z.string().min(1, 'E-posta veya kullanıcı adı gereklidir'),
  password: z.string().min(4, 'Şifre en az 4 karakter olmalıdır'),
  rememberMe: z.boolean().optional(),
});

export default function Login() {
  const { t } = useTranslation();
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
            className="border-primary/30 from-primary/20 to-accent-purple/20 shadow-glow-primary mb-2 inline-flex items-center justify-center rounded-2xl border bg-gradient-to-tr p-3 backdrop-blur-md"
          >
            <TrendingUp className="text-primary h-8 w-8" />
          </motion.div>
          <h1 className="font-heading from-text-main bg-gradient-to-r via-slate-100 to-indigo-300 bg-clip-text text-3xl font-bold tracking-tight text-transparent">
            Medici Quant
          </h1>
          <p className="text-text-muted text-sm">
            Algoritmik Portföy Yönetim Platformuna Giriş Yapın
          </p>
        </div>

        {/* Login Card */}
        <div className="border-border-card bg-surface-card shadow-modal relative overflow-hidden rounded-2xl border p-6 backdrop-blur-xl sm:p-8">
          {/* Subtle Ambient Background Gradient */}
          <div className="bg-primary/10 pointer-events-none absolute -top-24 -right-24 h-48 w-48 rounded-full blur-3xl" />
          <div className="bg-accent-purple/10 pointer-events-none absolute -bottom-24 -left-24 h-48 w-48 rounded-full blur-3xl" />

          {loginMutation.isError && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="border-danger-border bg-danger-muted text-danger mb-6 flex items-start gap-3 rounded-xl border p-4 text-sm"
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
                className="text-text-secondary mb-2 block text-xs font-semibold tracking-wider uppercase"
              >
                E-posta veya Kullanıcı Adı
              </label>
              <div className="relative">
                <div className="text-text-muted pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  id="email"
                  type="text"
                  autoComplete="username"
                  placeholder="ornek@medici.quant"
                  className={`bg-surface-input w-full rounded-lg border py-2.5 pr-4 pl-10 ${
                    errors.email
                      ? 'border-danger focus:ring-danger'
                      : 'border-border-card focus:border-primary'
                  } text-text-main placeholder-text-muted focus:ring-primary/40 text-sm transition-all focus:ring-2 focus:outline-none`}
                  {...register('email')}
                />
              </div>
              {errors.email && (
                <p className="text-danger mt-1.5 text-xs font-medium">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <label
                  htmlFor="password"
                  className="text-text-secondary block text-xs font-semibold tracking-wider uppercase"
                >
                  Şifre
                </label>
              </div>
              <div className="relative">
                <div className="text-text-muted pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  className={`bg-surface-input w-full rounded-lg border py-2.5 pr-10 pl-10 ${
                    errors.password
                      ? 'border-danger focus:ring-danger'
                      : 'border-border-card focus:border-primary'
                  } text-text-main placeholder-text-muted focus:ring-primary/40 text-sm transition-all focus:ring-2 focus:outline-none`}
                  {...register('password')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="text-text-muted hover:text-text-main absolute inset-y-0 right-0 flex cursor-pointer items-center pr-3 transition-colors"
                  aria-label={
                    showPassword
                      ? t('common:aria.hidePassword', 'Şifreyi gizle')
                      : t('common:aria.showPassword', 'Şifreyi göster')
                  }
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="text-danger mt-1.5 text-xs font-medium">{errors.password.message}</p>
              )}
            </div>

            {/* Options Row */}
            <div className="flex items-center justify-between text-sm">
              <label className="text-text-secondary flex cursor-pointer items-center gap-2 select-none">
                <input
                  type="checkbox"
                  className="border-border-card bg-surface-input text-primary focus:ring-primary/40 h-4 w-4 cursor-pointer rounded"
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

          <div className="border-border-subtle text-text-muted mt-6 border-t pt-6 text-center text-xs">
            Hesabınız yok mu?{' '}
            <Link
              to="/register"
              className="text-primary ml-1 font-semibold transition-colors hover:underline"
            >
              Hemen Kaydolun
            </Link>
          </div>
        </div>

        {/* Security Badge Footer */}
        <div className="text-text-muted flex items-center justify-center gap-2 text-xs">
          <ShieldCheck className="text-success h-4 w-4" />
          <span>256-bit SSL Güvenli Bağlantı & Şifreli Oturum</span>
        </div>
      </motion.div>
    </div>
  );
}
