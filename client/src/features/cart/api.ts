import { discoveryApi } from '../discovery/api'

/* Compat shim: the cart lives under discovery on the backend. */
export const cartApi = {
  get: () => discoveryApi.cart(),
  add: (employee_id: number) => discoveryApi.addToCart(employee_id),
  addToCart: (employee_id: number) => discoveryApi.addToCart(employee_id),
  remove: (pk: number) => discoveryApi.removeFromCart(pk),
  removeFromCart: (pk: number) => discoveryApi.removeFromCart(pk),
}

export type { CartResponse } from './types'
