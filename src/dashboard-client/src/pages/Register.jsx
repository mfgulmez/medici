import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion, useReducedMotion } from 'framer-motion';
import { User, Mail, Lock, Eye, EyeOff, TrendingUp, ShieldCheck, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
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

function calculatePasswordStrength(password) {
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

  const onSubmit = (data) => {
    registerMutation.mutate(
      { name: data.name, email: data.email, password: data.password },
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
            className="inline-flex items-center justify-center p-3 rounded-2xl bg-gradient-to-tr from-emerald-600/20 to-blue-500/20 border border-emerald-500/30 backdrop-blur-md mb-2 shadow-[0_0_20px_rgba(16,185,129,0.2)]"
          >
            <TrendingUp className="w-8 h-8 text-[var(--color-success)]" />
          </motion.div>
          <h1 className="text-3xl font-bold font-heading tracking-tight bg-gradient-to-r from-white via-slate-100 to-emerald-300 bg-clip-text text-transparent">
            Hesap Oluşturun
          </h1>
          <p className="text-sm text-[var(--color-text-muted)]">
            Medici Quant platformuna katılarak yatırımlarınızı yönetin
          </p>
        </div>

        {/* Register Card */}
        <div className="bg-[var(--color-card-bg)] backdrop-blur-xl border border-[var(--color-card-border)] rounded-2xl p-6 sm:p-8 shadow-[0_8px_32px_rgba(0,0,0,0.37)] relative overflow-hidden">
          {/* Subtle Ambient Background Gradient */}
          <div className="absolute -top-24 -right-24 w-48 h-48 bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute -bottom-24 -left-24 w-48 h-48 bg-blue-500/10 rounded-full blur-3xl pointer-events-none" />

          {registerMutation.isError && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-6 p-4 rounded-xl bg-red-500/10 border border-red-500/20 flex items-start gap-3 text-red-400 text-sm"
            >
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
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
              <label htmlFor="name" className="block text-xs font-semibold uppercase tracking-wider text-[var(--color-text-secondary)] mb-1.5">
                Ad Soyad
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--color-text-muted)]">
                  <User className="w-4 h-4" />
                </div>
                <input
                  id="name"
                  type="text"
                  placeholder="Ahmet Yılmaz"
                  className={`w-full pl-10 pr-4 py-2.5 rounded-lg bg-slate-900/60 border ${
                    errors.name ? 'border-red-500 focus:ring-red-500' : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-white placeholder-slate-500 text-sm transition-all focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]/40`}
                  {...register('name')}
                />
              </div>
              {errors.name && (
                <p className="mt-1 text-xs text-red-400 font-medium">{errors.name.message}</p>
              )}
            </div>

            {/* Email Field */}
            <div>
              <label htmlFor="email" className="block text-xs font-semibold uppercase tracking-wider text-[var(--color-text-secondary)] mb-1.5">
                E-posta Adresi
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--color-text-muted)]">
                  <Mail className="w-4 h-4" />
                </div>
                <input
                  id="email"
                  type="email"
                  placeholder="ahmet@example.com"
                  className={`w-full pl-10 pr-4 py-2.5 rounded-lg bg-slate-900/60 border ${
                    errors.email ? 'border-red-500 focus:ring-red-500' : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-white placeholder-slate-500 text-sm transition-all focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]/40`}
                  {...register('email')}
                />
              </div>
              {errors.email && (
                <p className="mt-1 text-xs text-red-400 font-medium">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div>
              <label htmlFor="password" className="block text-xs font-semibold uppercase tracking-wider text-[var(--color-text-secondary)] mb-1.5">
                Şifre
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--color-text-muted)]">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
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
              
              {/* Password Strength Indicator */}
              {passwordValue && (
                <div className="mt-2 space-y-1">
                  <div className="flex justify-between items-center text-[10px] text-[var(--color-text-muted)] font-medium">
                    <span>Şifre Gücü</span>
                    <span className="capitalize">{strength.label}</span>
                  </div>
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div
                      className={`h-full ${strength.color} transition-all duration-300`}
                      style={{ width: `${strength.score}%` }}
                    />
                  </div>
                </div>
              )}
              {errors.password && (
                <p className="mt-1 text-xs text-red-400 font-medium">{errors.password.message}</p>
              )}
            </div>

            {/* Confirm Password Field */}
            <div>
              <label htmlFor="confirmPassword" className="block text-xs font-semibold uppercase tracking-wider text-[var(--color-text-secondary)] mb-1.5">
                Şifre Tekrarı
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--color-text-muted)]">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  id="confirmPassword"
                  type={showConfirmPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  className={`w-full pl-10 pr-10 py-2.5 rounded-lg bg-slate-900/60 border ${
                    errors.confirmPassword ? 'border-red-500 focus:ring-red-500' : 'border-[var(--color-card-border)] focus:border-[var(--color-primary)]'
                  } text-white placeholder-slate-500 text-sm transition-all focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]/40`}
                  {...register('confirmPassword')}
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-[var(--color-text-muted)] hover:text-white transition-colors"
                  aria-label={showConfirmPassword ? 'Şifre tekrarını gizle' : 'Şifre tekrarını göster'}
                >
                  {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {errors.confirmPassword && (
                <p className="mt-1 text-xs text-red-400 font-medium">{errors.confirmPassword.message}</p>
              )}
            </div>

            {/* Terms Checkbox */}
            <div className="pt-1">
              <label className="flex items-start gap-2.5 cursor-pointer select-none text-[var(--color-text-secondary)]">
                <input
                  type="checkbox"
                  className="mt-0.5 w-4 h-4 rounded border-slate-700 bg-slate-900 text-[var(--color-primary)] focus:ring-[var(--color-primary)]/40 cursor-pointer"
                  {...register('terms')}
                />
                <span className="text-xs text-[var(--color-text-muted)] leading-snug">
                  Kullanım şartlarını ve gizlilik politikasını okudum, kabul ediyorum.
                </span>
              </label>
              {errors.terms && (
                <p className="mt-1 text-xs text-red-400 font-medium">{errors.terms.message}</p>
              )}
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              variant="success"
              disabled={registerMutation.isPending}
              className="w-full py-3 text-sm font-semibold tracking-wide flex items-center justify-center gap-2 mt-3"
            >
              {registerMutation.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Kayıt Yapılıyor...
                </>
              ) : (
                <>
                  Hesap Oluştur
                  <CheckCircle2 className="w-4 h-4" />
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 pt-6 border-t border-[var(--color-card-border)] text-center text-xs text-[var(--color-text-muted)]">
            Zaten hesabınız var mı?{' '}
            <Link
              to="/login"
              className="text-[var(--color-primary)] hover:underline font-semibold transition-colors ml-1"
            >
              Giriş Yapın
            </Link>
          </div>
        </div>

        {/* Security Badge Footer */}
        <div className="flex items-center justify-center gap-2 text-xs text-[var(--color-text-muted)]">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>KVKK ve Güvenli Veri Muhafazası Standartlarına Uygundur</span>
        </div>
      </motion.div>
    </div>
  );
}
