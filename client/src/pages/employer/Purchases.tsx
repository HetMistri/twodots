import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { purchasesApi } from '../../features/purchases/api'
import { EntitlementBadge } from '../../components/domain/EntitlementBadge'
import { MoneyText } from '../../components/ui/MoneyText'


type Tab = 'profiles' | 'orders' | 'downloads'

export default function Purchases() {
  const [tab, setTab] = useState<Tab>('profiles')
  const purchasesQ = useQuery({ queryKey: ['purchases'], queryFn: () => purchasesApi.purchases() })
  const ordersQ = useQuery({ queryKey: ['orders'], queryFn: () => purchasesApi.orders() })
  const downloadsQ = useQuery({ queryKey: ['downloads'], queryFn: () => purchasesApi.downloads() })

  return (
    <div>
      <h1>Purchases</h1>
      <div role="tablist">
        <button role="tab" aria-selected={tab === 'profiles'} onClick={() => setTab('profiles')}>Purchased profiles</button>
        <button role="tab" aria-selected={tab === 'orders'} onClick={() => setTab('orders')}>Orders & payments</button>
        <button role="tab" aria-selected={tab === 'downloads'} onClick={() => setTab('downloads')}>Downloads</button>
      </div>
      {tab === 'profiles' && (
        purchasesQ.isLoading ? <LoadingState /> :
        purchasesQ.isError ? <ErrorState /> :
        (purchasesQ.data?.length ?? 0) === 0 ? <EmptyState /> :
        <ul>
          {purchasesQ.data!.map((p) => (
            <li key={p.id}>
              {p.full_name ?? p.employee_id} {p.headline && <span>— {p.headline}</span>} <EntitlementBadge entitled />
            </li>
          ))}
        </ul>
      )}
      {tab === 'orders' && (
        ordersQ.isLoading ? <LoadingState /> :
        ordersQ.isError ? <ErrorState /> :
        (ordersQ.data?.length ?? 0) === 0 ? <EmptyState /> :
        <ul>
          {ordersQ.data!.map((o) => (
            <li key={o.id}>
              Order {o.id} — <MoneyText paise={o.total_paise} /> {o.currency} — {o.status} — {new Date(o.created_at).toLocaleString()}
            </li>
          ))}
        </ul>
      )}
      {tab === 'downloads' && (
        downloadsQ.isLoading ? <LoadingState /> :
        downloadsQ.isError ? <ErrorState /> :
        (downloadsQ.data?.length ?? 0) === 0 ? <EmptyState /> :
        <ul>
          {downloadsQ.data!.map((d) => (
            <li key={d.id}>{d.filename ?? d.employee_id} — {new Date(d.downloaded_at).toLocaleString()}</li>
          ))}
        </ul>
      )}
    </div>
  )
}