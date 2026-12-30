import type { PreviewCandidate } from '../../features/discovery/types'
import { formatPaise } from '../../lib/money'

export function CandidateCard({ c, onAddToCart }: { c: PreviewCandidate; onAddToCart?: (id: string) => void }) {
  return (
    <article>
      <h3>{c.anonymous_label}</h3>
      {c.headline && <p>{c.headline}</p>}
      <p>{c.city} · {c.experience_months ?? 0} months</p>
      {c.category && <p>{c.category}</p>}
      {c.skills && <p>{c.skills.join(', ')}</p>}
      <p>{formatPaise(c.price_paise)}</p>
      <p>Contact & CV available after purchase</p>
      {onAddToCart && <button onClick={() => onAddToCart(c.id)}>Add to cart</button>}
    </article>
  )
}