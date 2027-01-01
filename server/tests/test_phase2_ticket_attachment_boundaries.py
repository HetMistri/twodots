"""OQ-014: ticket attachment size boundary at the API (10 MB default limit).

The platform default for ``ticket_attachment_max_size_bytes`` is 10 MB (1-20 MB
configurable). An attachment at the limit is accepted; one byte above it is
rejected without persisting an attachment row.
"""

import pytest

from apps.tickets.models import TicketAttachment

TICKETS = "/api/v1/tickets/"
ATTACHMENTS = "/api/v1/tickets/{ticket_pk}/attachments"

TEN_MB = 10 * 1024 * 1024


def _create_ticket(client) -> int:
    resp = client.post(
        TICKETS,
        {"subject": "Refund request", "description": "Please refund the order."},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    return resp.data["id"]


def _attach(client, ticket_id: int, file_size: int):
    return client.post(
        ATTACHMENTS.format(ticket_pk=ticket_id),
        {
            "file_name": "note.pdf",
            "file_key": f"tickets/{ticket_id}/note.pdf",
            "file_size": file_size,
            "content_type": "application/pdf",
        },
        format="json",
    )


@pytest.mark.django_db
def test_ticket_attachment_accepts_default_ten_mb_limit(
    employee_client, platform_setting
):
    assert platform_setting.ticket_attachment_max_size_bytes == TEN_MB
    ticket_id = _create_ticket(employee_client)

    resp = _attach(employee_client, ticket_id, TEN_MB)

    assert resp.status_code == 201, resp.content
    assert resp.data["file_size"] == TEN_MB
    assert TicketAttachment.objects.filter(
        ticket_id=ticket_id, file_size=TEN_MB
    ).exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "size",
    [TEN_MB + 1, 20 * 1024 * 1024 + 1],
    ids=["10mb-plus-1", "20mb-plus-1"],
)
def test_ticket_attachment_rejects_oversized(employee_client, platform_setting, size):
    assert platform_setting.ticket_attachment_max_size_bytes == TEN_MB
    ticket_id = _create_ticket(employee_client)

    resp = _attach(employee_client, ticket_id, size)

    assert resp.status_code == 400, resp.content
    assert not TicketAttachment.objects.filter(
        ticket_id=ticket_id, file_size=size
    ).exists()
