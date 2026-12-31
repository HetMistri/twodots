/* Compat shim: cross-feature types re-exported from their owning features
 * so existing page/component imports from "../../lib/types" keep compiling.
 * Canonical definitions live in the feature types modules. */

export type {
  CandidateListFilters,
  CartItem,
  CartResponse,
  FullProfile,
  PreviewCandidate,
} from '../../features/discovery/types'

import type { CandidateListFilters } from '../../features/discovery/types'

/** Legacy name used by FilterPanel props; identical to CandidateListFilters. */
export type FilterCandidateList = CandidateListFilters

export type { VerifyingState } from '../../features/checkout/types'

export type {
  DownloadRecord,
  DownloadResult,
  OrderRecord,
  Purchase,
} from '../../features/purchases/types'

export type { EmployeeProfile } from '../../features/employee/types'
export type { Category, Skill, Subcategory } from '../../features/catalog/types'
export type { PriceVersion } from '../../features/pricing/types'
