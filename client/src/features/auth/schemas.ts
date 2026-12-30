import { z } from 'zod'

export const RegisterSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm: z.string(),
  fullName: z.string().min(1, 'Full name is required'),
  terms: z.literal(true, { error: 'You must accept the terms' }),
}).refine((d) => d.password === d.confirm, { message: 'Passwords do not match', path: ['confirm'] })

export const EmployerRegisterSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm: z.string(),
  companyName: z.string().min(1, 'Company name is required'),
  terms: z.literal(true, { error: 'You must accept the terms' }),
}).refine((d) => d.password === d.confirm, { message: 'Passwords do not match', path: ['confirm'] })

export const LoginSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(1, 'Password is required'),
})

export const ResetPasswordSchema = z.object({
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm: z.string(),
}).refine((d) => d.password === d.confirm, { message: 'Passwords do not match', path: ['confirm'] })

export const ForgotPasswordSchema = z.object({
  email: z.string().email('Enter a valid email'),
})

export type RegisterInput = z.infer<typeof RegisterSchema>
export type EmployerRegisterInput = z.infer<typeof EmployerRegisterSchema>
export type LoginInput = z.infer<typeof LoginSchema>
export type ResetPasswordInput = z.infer<typeof ResetPasswordSchema>
export type ForgotPasswordInput = z.infer<typeof ForgotPasswordSchema>