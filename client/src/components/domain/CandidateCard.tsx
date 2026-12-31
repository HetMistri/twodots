import { Link } from 'react-router-dom'
import type { PreviewCandidate } from '../../lib/types'
import { MoneyText } from '../ui/MoneyText'
import { Button } from '../ui/Button'

export interface CandidateCardProps {
  c: PreviewCandidate
  /** Receives the candidate id (number in the current PreviewCandidate shape). Method syntax keeps handlers bivariant. */
  onAddToCart?(id: number): void
  inCart?: boolean
  href?: string
}

function initials(label: string): string {
  const words = label.replace(/[^A-Za-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean)
  if (words.length >= 2) return (words[0][0] + words[1][0]).toUpperCase()
  return (words[0] ?? '?').slice(0, 2).toUpperCase()
}

function experienceLabel(months?: number | null): string | undefined {
  if (months === undefined || months === null) return undefined
  if (months < 12) return `${months} mo experience`
  const years = Math.round((months / 12) * 10) / 10
  return `${years} yrs experience`
}

export function CandidateCard({ c, onAddToCart, inCart, href }: CandidateCardProps) {
  const previewHref = href ?? `/employer/candidates/${c.id}/preview`
  const meta = [c.city, experienceLabel(c.experience_months)].filter(Boolean).join(' · ')

  return (
    <article className="cand">
      <div className="top2">
        <span className="cavatar" aria-hidden="true">
          {initials(c.anonymous_label)}
        </span>
        <div style={{ minWidth: 0 }}>
          <h4>{c.anonymous_label}</h4>
          {c.headline ? <p className="mut small">{c.headline}</p> : null}
          {meta ? <p className="small mut">{meta}</p> : null}
        </div>
        {c.category ? (
          <span className="chip neu" style={{ marginLeft: 'auto' }}>
            {c.category}
          </span>
        ) : null}
      </div>

      {c.skills && c.skills.length > 0 ? (
        <div className="row" style={{ gap: 6 }}>
          {c.skills.slice(0, 4).map((s) => (
            <span key={s} className="chip neu">
              {s}
            </span>
          ))}
        </div>
      ) : null}

      <div className="spread">
        {typeof c.price_paise === 'number' ? (
          <MoneyText paise={c.price_paise} />
        ) : (
          <span className="mut small">Price on request</span>
        )}
        <span className="row">
          <Link to={previewHref} className="btn sec sm">
            View preview
          </Link>
          {inCart ? (
            <Button variant="secondary" size="sm" disabled>
              In cart ✓
            </Button>
          ) : onAddToCart ? (
            <Button size="sm" onClick={() => onAddToCart(c.id)}>
              Add to cart
            </Button>
          ) : null}
        </span>
      </div>
      <p className="small mut">Contact &amp; CV available after purchase</p>
    </article>
  )
}
