/* Server caps idempotency keys at 40 chars (OrderCheckoutSerializer). */
export function newIdempotencyKey(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID().slice(0, 40)
  }
  const raw = `${Date.now()}-${Math.random().toString(36).slice(2)}-${Math.random().toString(36).slice(2)}`
  return raw.slice(0, 40)
}
