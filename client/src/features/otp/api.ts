import { authApi } from '../auth/api'
import type { OtpVerifyBody } from './types'

/* Single source for the OTP endpoint: delegates to authApi (no duplicate path). */
export const otpApi = {
  verify: (body: OtpVerifyBody) => authApi.otpVerify(body),
}
