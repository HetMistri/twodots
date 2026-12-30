import { discoveryApi } from '../discovery/api'
import type { CartResponse } from './types'

export const cartApi = {
  get: () => discoveryApi.cart(),
  add: (employee_id: string) => discoveryApi.addToCart(employee_id),
  remove: (pk: string) => discoveryApi.removeFromCart(pk),
}

export type { CartResponse }