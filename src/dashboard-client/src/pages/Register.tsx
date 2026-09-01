import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion, useReducedMotion } from 'framer-motion';
import {
  User,
  Mail,
  Lock,
  Eye,
  EyeOff,
  TrendingUp,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { useRegister } from '../hooks/useAuth';

const registerSchema = z
  .object({
    name: z.string().min(2, 'Ad Soyad en az 2 karakter olmalıdır'),
    email: z.string().email('Geçerli bir e-posta adresi giriniz'),
    password: z
      .string()
      .min(8, 'Şifre en az 8 karakter olmalıdır')
      .regex(/[A-Z]/, 'En az bir büyük harf içermelidir')
      .regex(/[0-9]/, 'En az bir rakam içermelidir'),
    confirmPassword: z.string().min(1, 'Şifre tekrarı gereklidir'),
    terms: z.boolean().refine((val) => val === true, 'Kullanım koşullarını kabul etmelisiniz'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Şifreler birbiriyle eşleşmiyor',
    path: ['confirmPassword'],
  });

function calculatePasswordStrength(password?: string) {
  if (!password) return { score: 0, label: '', color: 'bg-slate-700' };
  let score = 0;
  if (password.length >= 8) score += 1;
  if (/[A-Z]/.test(password)) score += 1;
  if (/[0-9]/.test(password)) score += 1;
  if (/[^A-Za-z0-9]/.test(password)) score += 1;

  if (score <= 1) return { score: 25, label: 'Zayıf', color: 'bg-red-500' };
  if (score <= 3) return { score: 65, label: 'Orta', color: 'bg-amber-500' };
  return { score: 100, label: 'Güçlü', color: 'bg-emerald-500' };
}

export default function Register() {
  const navigate = useNavigate();
  const shouldReduceMotion = useReducedMotion();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const registerMutation = useRegister();

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      name: '',
      email: '',
      password: '',
      confirmPassword: '',
      terms: false,
    },
  });

  const passwordValue = watch('password');
  const strength = calculatePasswordStrength(passwordValue);

  const onSubmit = (data: z.infer<typeof registerSchema>) => {
    registerMutation.mutate(
      {
        username: data.name,
        email: data.email,
        password: data.password,
        confirm_password: data.confirmPassword,
      },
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
            className="mb-2 inline-flex items-center justify-center rounded-2xl border border-emerald-500/30 bg-gradient-to-tr from-emerald-600/20 to-blue-500/20 p-3 shadow-[0_0_20px_rgba(16,185,129,0.2)] backdrop-blur-md"
          >
            <TrendingUp className="h-8 w-8 text-[var(--color-success)]" />
          </motion.div>
          <h1 className="font-heading bg-gradient-to-r from-white via-slate-100 to-emerald-300 bg-clip-text text-3xl font-bold tracking-tight text-transparent">
            Hesap Oluşturun
          </h1>
          <p className="text-sm text-[var(--color-text-muted)]">
            Medici Quant platformuna katılarak yatırımlarınızı yönetin
          </p>
        </div>

        {/* Register Card */}
        <div className="relative overflow-hidden rounded-2xl border border-[var(--color-card-border)] bg-[var(--color-card-bg)] p-6 shadow-[0_8px_32px_rgba(0,0,0,0.37)] backdrop-blur-xl sm:p-8">
          {/* Subtle Ambient Background Gradient */}
          <div className="pointer-events-none absolute -top-24 -right-24 h-48 w-48 rounded-full bg-emerald-500/10 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -left-24 h-48 w-48 rounded-full bg-blue-500/10 blur-3xl" />

          {registerMutation.isError && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-6 flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400"
            >
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
              <span>
                {registerMutation.error?.response?.data?.detail ||
                  registerMutation.error?.message ||
                  'Kayıt işlemi başarısız. Lütfen bilgilerinizi kontrol edip tekrar deneyin.'}
              </span>
            </motion.div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {/* Full Name Field */}
            <div>
              <label
                htmlFor="name"
                className="mb-1.5 block text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                Ad Soyad
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[var(--color-text-muted)]">
                  <User className="h-4 w-4" />
                </div>
                <input
                  id="name"
                  type="text"
                  placeholder="Ahmet Yılmaz"
                  className={`w-full rounded-lg border bg-slate-900/60 py-2.5 pr-4 pl-10 ${
                    errors.name
                      ? 'border-red-500 focus:ring-red-500'
                      : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-sm text-white placeholder-slate-500 transition-all focus:ring-2 focus:ring-[var(--color-primary)]/40 focus:outline-none`}
                  {...register('name')}
                />
              </div>
              {errors.name && (
                <p className="mt-1 text-xs font-medium text-red-400">{errors.name.message}</p>
              )}
            </div>

            {/* Email Field */}
            <div>
              <label
                htmlFor="email"
                className="mb-1.5 block text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                E-posta Adresi
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[var(--color-text-muted)]">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  id="email"
                  type="email"
                  placeholder="ahmet@example.com"
                  className={`w-full rounded-lg border bg-slate-900/60 py-2.5 pr-4 pl-10 ${
                    errors.email
                      ? 'border-red-500 focus:ring-red-500'
                      : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-sm text-white placeholder-slate-500 transition-all focus:ring-2 focus:ring-[var(--color-primary)]/40 focus:outline-none`}
                  {...register('email')}
                />
              </div>
              {errors.email && (
                <p className="mt-1 text-xs font-medium text-red-400">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div>
              <label
                htmlFor="password"
                className="mb-1.5 block text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                Şifre
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[var(--color-text-muted)]">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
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

              {/* Password Strength Indicator */}
              {passwordValue && (
                <div className="mt-2 space-y-1">
                  <div className="flex items-center justify-between text-[10px] font-medium text-[var(--color-text-muted)]">
                    <span>Şifre Gücü</span>
                    <span className="capitalize">{strength.label}</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full ${strength.color} transition-all duration-300`}
                      style={{ width: `${strength.score}%` }}
                    />
                  </div>
                </div>
              )}
              {errors.password && (
                <p className="mt-1 text-xs font-medium text-red-400">{errors.password.message}</p>
              )}
            </div>

            {/* Confirm Password Field */}
            <div>
              <label
                htmlFor="confirmPassword"
                className="mb-1.5 block text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                Şifre Tekrarı
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[var(--color-text-muted)]">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  id="confirmPassword"
                  type={showConfirmPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  className={`w-full rounded-lg border bg-slate-900/60 py-2.5 pr-10 pl-10 ${
                    errors.confirmPassword
                      ? 'border-red-500 focus:ring-red-500'
                      : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-sm text-white placeholder-slate-500 transition-all focus:ring-2 focus:ring-[var(--color-primary)]/40 focus:outline-none`}
                  {...register('confirmPassword')}
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-[var(--color-text-muted)] transition-colors hover:text-white"
                  aria-label={
                    showConfirmPassword ? 'Şifre tekrarını gizle' : 'Şifre tekrarını göster'
                  }
                >
                  {showConfirmPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
              {errors.confirmPassword && (
                <p className="mt-1 text-xs font-medium text-red-400">
                  {errors.confirmPassword.message}
                </p>
              )}
            </div>

            {/* Terms Checkbox */}
            <div className="pt-1">
              <label className="flex cursor-pointer items-start gap-2.5 text-[var(--color-text-secondary)] select-none">
                <input
                  type="checkbox"
                  className="mt-0.5 h-4 w-4 cursor-pointer rounded border-slate-700 bg-slate-900 text-[var(--color-primary)] focus:ring-[var(--color-primary)]/40"
                  {...register('terms')}
                />
                <span className="text-xs leading-snug text-[var(--color-text-muted)]">
                  Kullanım şartlarını ve gizlilik politikasını okudum, kabul ediyorum.
                </span>
              </label>
              {errors.terms && (
                <p className="mt-1 text-xs font-medium text-red-400">{errors.terms.message}</p>
              )}
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              variant="success"
              disabled={registerMutation.isPending}
              className="mt-3 flex w-full items-center justify-center gap-2 py-3 text-sm font-semibold tracking-wide"
            >
              {registerMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Kayıt Yapılıyor...
                </>
              ) : (
                <>
                  Hesap Oluştur
                  <CheckCircle2 className="h-4 w-4" />
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 border-t border-[var(--color-card-border)] pt-6 text-center text-xs text-[var(--color-text-muted)]">
            Zaten hesabınız var mı?{' '}
            <Link
              to="/login"
              className="ml-1 font-semibold text-[var(--color-primary)] transition-colors hover:underline"
            >
              Giriş Yapın
            </Link>
          </div>
        </div>

        {/* Security Badge Footer */}
        <div className="flex items-center justify-center gap-2 text-xs text-[var(--color-text-muted)]">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>KVKK ve Güvenli Veri Muhafazası Standartlarına Uygundur</span>
        </div>
      </motion.div>
    </div>
  );
}
