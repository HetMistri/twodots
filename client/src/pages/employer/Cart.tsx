import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { discoveryApi } from '../../features/discovery/api'
import { CartLineItem } from '../../components/domain/CartLineItem'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { formatPaise } from '../../lib/money'

export default function Cart() {
  const qc = useQueryClient()
  const { data, isLoading, isError } = useQuery({
    queryKey: ['cart'],
    queryFn: () => discoveryApi.cart(),
  })
  const remove = useMutation({
    mutationFn: (pk: string) => discoveryApi.removeFromCart(pk),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['cart'] }),
  })

  if (isLoading) return <LoadingState />
  if (isError || !data) return <ErrorState />

  return (
    <div>
      <ul>
        {data.items.map((it) => (
          <CartLineItem key={it.id} item={it} onRemove={(pk) => remove.mutate(pk)} />
        ))}
      </ul>
      <p>Total: {formatPaise(data.total_paise)}</p>
    </div>
  )
}