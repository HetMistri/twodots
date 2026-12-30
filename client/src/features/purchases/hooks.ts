import { useQuery } from '@tanstack/react-query'
import { purchasesApi } from './api'

export function usePurchases() {
  return useQuery({ queryKey: ['purchases'], queryFn: () => purchasesApi.purchases() })
}
export function useOrders() {
  return useQuery({ queryKey: ['orders'], queryFn: () => purchasesApi.orders() })
}
export function useDownloads() {
  return useQuery({ queryKey: ['downloads'], queryFn: () => purchasesApi.downloads() })
}