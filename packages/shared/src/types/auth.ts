import { z } from 'zod';

export const UserSchema = z.object({
  id: z.string(),
  email: z.string().email(),
  username: z.string().optional(),
  tier: z.enum(['Free', 'Pro', 'Enterprise']).default('Free'),
  is_active: z.boolean().default(true),
  created_at: z.string().optional(),
});

export type User = z.infer<typeof UserSchema>;

export const LoginCredentialsSchema = z.object({
  username: z.string().min(1, 'Kullanıcı adı veya e-posta gereklidir'),
  password: z.string().min(6, 'Şifre en az 6 karakter olmalıdır'),
});

export type LoginCredentials = z.infer<typeof LoginCredentialsSchema>;

export const RegisterCredentialsSchema = z
  .object({
    username: z.string().min(3, 'Kullanıcı adı en az 3 karakter olmalıdır'),
    email: z.string().email('Geçerli bir e-posta adresi giriniz'),
    password: z.string().min(6, 'Şifre en az 6 karakter olmalıdır'),
    confirm_password: z.string().min(6, 'Şifre tekrarı gereklidir'),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: 'Şifreler eşleşmiyor',
    path: ['confirm_password'],
  });

export type RegisterCredentials = z.infer<typeof RegisterCredentialsSchema>;
