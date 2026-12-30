import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { pricingApi } from '../../features/pricing/api'
import type { PriceVersion } from '../../features/pricing/types'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'

function normalize<T>(d: unknown): T[] {
  if (Array.isArray(d)) return d as T[]
  const o = d as { items?: T[] } | null
  return o?.items ?? []
}

export default function Prices() {
  const auth = useAuth()
  const qc = useQueryClient()
  const canManage = auth.can('manage_profile_prices')
  const [amount, setAmount] = useState('')

  const q = useQuery({ queryKey: ['pricing', 'prices'], queryFn: pricingApi.list, enabled: canManage })
  const create = useMutation({
    mutationFn: (body: Partial<PriceVersion>) => pricingApi.create(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['pricing', 'prices'] }),
  })
  const retire = useMutation({
    mutationFn: (id: string) => pricingApi.retire(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['pricing', 'prices'] }),
  })

  if (!canManage) {
    return (
      <div className="disabled-with-reason">
        <span className="lock">🔒</span>
        <p>Price management requires manage_profile_prices — request from superadmin</p>
      </div>
    )
  }

  const items = normalize<PriceVersion>(q.data)

  return (
    <div>
      <h1>Profile prices</h1>
      <form onSubmit={(e) => { e.preventDefault(); create.mutate({ amount_paise: Number(amount) }) }}>
        <input value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="amount in paise" />
        <button type="submit" disabled={create.isPending}>Create version</button>
      </form>
      {q.isLoading ? <LoadingState /> : q.isError ? <ErrorState /> :
        items.length === 0 ? <EmptyState /> :
        <table>
          <caption>Price versions</caption>
          <thead><tr><th>Amount (paise)</th><th>Active</th><th>Actions</th></tr></thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.id}>
                <td>{p.amount_paise}</td>
                <td>{p.is_active ? 'yes' : 'no'}</td>
                <td>
                  <button onClick={() => retire.mutate(p.id)} disabled={retire.isPending || !p.is_active}>Retire</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      }
    </div>
  )
}