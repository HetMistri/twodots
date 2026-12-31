import type { Page } from '../../lib/api/pagination'

export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed' | 'rejected'
export type TicketPriority = 'low' | 'medium' | 'high' | 'urgent'

/** Verified against tickets/serializers.py TicketSerializer field list. */
export interface Ticket {
  id: number
  user: number
  user_email: string
  subject: string
  description: string
  category: string
  status: TicketStatus
  priority: TicketPriority
  assigned_to: number | null
  assigned_to_email: string | null
  resolved_at: string | null
  created_at: string
  updated_at: string
}

export interface CreateTicketBody {
  subject: string
  description: string
  category?: string
  priority?: TicketPriority
}

export interface UpdateTicketBody {
  status?: TicketStatus
  priority?: TicketPriority
}

export interface TicketMessage {
  id: number
  ticket: number
  author: number
  author_email: string
  body: string
  is_internal: boolean
  created_at: string
  updated_at: string
}

export interface CreateMessageBody {
  body: string
  is_internal?: boolean
}

export interface TicketAttachment {
  id: number
  ticket: number
  message: number | null
  file_name: string
  file_key: string
  file_size: number
  content_type: string
  uploaded_by: number
  uploaded_by_email: string
  created_at: string
}

/** Attachments are metadata-only references (no binary upload here). */
export interface CreateAttachmentBody {
  file_name: string
  file_key: string
  file_size: number
  content_type?: string
  message?: number | null
}

export interface TicketEvent {
  id: number
  ticket: number
  actor: number | null
  actor_email: string | null
  event_type: string
  description: string
  metadata: Record<string, unknown>
  created_at: string
}

/* VERIFIED (tickets/views.py): every list action paginates via
 * TwodotsPagination and returns get_paginated_response when a page is
 * present (default page_size=20), i.e. a Page<T> envelope. A raw-array
 * fallback exists only when paginate_queryset returns None. */
export type TicketPage = Page<Ticket>
export type TicketMessagePage = Page<TicketMessage>
export type TicketAttachmentPage = Page<TicketAttachment>
export type TicketEventPage = Page<TicketEvent>
