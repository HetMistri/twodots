import { apiClient } from '../../lib/api/client'
import type {
  CreateAttachmentBody,
  CreateMessageBody,
  CreateTicketBody,
  Ticket,
  TicketAttachment,
  TicketAttachmentPage,
  TicketEventPage,
  TicketMessage,
  TicketMessagePage,
  TicketPage,
  UpdateTicketBody,
} from './types'

/* List path keeps the trailing slash ("/tickets/"); detail paths do not. */
export const ticketsApi = {
  list: () => apiClient.get<TicketPage>('/v1/tickets/'),
  create: (body: CreateTicketBody) => apiClient.post<Ticket>('/v1/tickets/', body),
  detail: (id: number) => apiClient.get<Ticket>(`/v1/tickets/${id}`),
  update: (id: number, body: UpdateTicketBody) =>
    apiClient.patch<Ticket>(`/v1/tickets/${id}`, body),
  assign: (id: number, body: { staff_id: number }) =>
    apiClient.post<Ticket>(`/v1/tickets/${id}/assign`, body),
  messages: (id: number) =>
    apiClient.get<TicketMessagePage>(`/v1/tickets/${id}/messages`),
  createMessage: (id: number, body: CreateMessageBody) =>
    apiClient.post<TicketMessage>(`/v1/tickets/${id}/messages`, body),
  attachments: (id: number) =>
    apiClient.get<TicketAttachmentPage>(`/v1/tickets/${id}/attachments`),
  createAttachment: (id: number, body: CreateAttachmentBody) =>
    apiClient.post<TicketAttachment>(`/v1/tickets/${id}/attachments`, body),
  events: (id: number) =>
    apiClient.get<TicketEventPage>(`/v1/tickets/${id}/events`),
}
