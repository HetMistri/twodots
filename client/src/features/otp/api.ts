import { authApi } from '../auth/api'
import type { OtpPurpose } from './types'

export const otpApi = {
  verify: (code: string, purpose: OtpPurpose) => authApi.otpVerify({ code, purpose }),
}