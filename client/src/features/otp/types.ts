export type OtpPurpose = 'register' | 'reset' | 'deletion' | 'invite'

export interface OtpVerifyBody {
  code: string
  purpose: OtpPurpose
}