import { useQuery } from '@tanstack/react-query'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { purchasesApi } from '../../features/purchases/api'
import { MoneyText } from '../../components/ui/MoneyText'

export default function Orders() {
  const { data, isLoading, isError } = useQuery({ queryKey: ['orders'], queryFn: () => purchasesApi.orders() })
  if (isLoading) return <LoadingState />
  if (isError || !data) return <ErrorState />
  if (data.length === 0) return <EmptyState />
  return (
    <div>
      <h1>Orders & payments</h1>
      <ul>
        {data.map((o) => (
          <li key={o.id}>
            Order {o.id} — {o.status} — <MoneyText paise={o.total_paise} /> {o.currency} — {new Date(o.created_at).toLocaleString()}
          </li>
        ))}
      </ul>
    </div>
  )
}