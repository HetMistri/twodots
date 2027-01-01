"""Generated profile CV renderer (ReportLab Platypus).

Builds the ``twodots-profile-v1`` A4 template from an employee profile. All
user-provided text is XML-escaped before it enters a Paragraph. Never logs
profile data or PDF bytes.
"""

import io
from datetime import date
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

TEMPLATE_NAME = "twodots-profile-v1"
TEMPLATE_VERSION = "1.0"

_NAVY = colors.HexColor("#023E8A")
_HEADING = colors.HexColor("#0077B6")
_BODY = colors.HexColor("#0F172A")
_MUTED = colors.HexColor("#64748B")
_RULE = colors.HexColor("#D7E3EE")
_WHITE = colors.white

_PAGE_WIDTH, _PAGE_HEIGHT = A4
_LEFT_MARGIN = 18 * mm
_RIGHT_MARGIN = 18 * mm
_TOP_MARGIN = 16 * mm
_BOTTOM_MARGIN = 18 * mm
_CONTENT_WIDTH = _PAGE_WIDTH - _LEFT_MARGIN - _RIGHT_MARGIN
_THUMBNAIL_SIZE = 28 * mm
_HEADER_PADDING = 10

_STYLE_NAME = ParagraphStyle(
    "TwodotsName",
    fontName="Helvetica-Bold",
    fontSize=22,
    leading=26,
    textColor=_WHITE,
    spaceAfter=2,
)
_STYLE_HEADLINE = ParagraphStyle(
    "TwodotsHeadline",
    fontName="Helvetica",
    fontSize=11.5,
    leading=15,
    textColor=_WHITE,
    spaceAfter=2,
)
_STYLE_CONTACT = ParagraphStyle(
    "TwodotsContact",
    fontName="Helvetica",
    fontSize=9,
    leading=12,
    textColor=_RULE,
)
_STYLE_SECTION = ParagraphStyle(
    "TwodotsSection",
    fontName="Helvetica-Bold",
    fontSize=12.5,
    leading=16,
    textColor=_HEADING,
    spaceBefore=10,
    spaceAfter=2,
)
_STYLE_BODY = ParagraphStyle(
    "TwodotsBody",
    fontName="Helvetica",
    fontSize=9.5,
    leading=13.5,
    textColor=_BODY,
    spaceAfter=3,
)
_STYLE_ENTRY = ParagraphStyle(
    "TwodotsEntry",
    fontName="Helvetica",
    fontSize=10,
    leading=13.5,
    textColor=_BODY,
    spaceAfter=1,
)
_STYLE_MUTED = ParagraphStyle(
    "TwodotsMuted",
    fontName="Helvetica",
    fontSize=8.5,
    leading=11.5,
    textColor=_MUTED,
    spaceAfter=2,
)
_STYLE_PLACEHOLDER = ParagraphStyle(
    "TwodotsInitials",
    fontName="Helvetica-Bold",
    fontSize=18,
    leading=22,
    textColor=_NAVY,
    alignment=1,
)


def _escape(value):
    if value is None:
        return ""
    return _xml_escape(str(value)).strip()


def _paragraph_text(value):
    return _escape(value).replace("\n", "<br/>")


def _related_items(profile, attribute):
    value = getattr(profile, attribute, None)
    if value is None:
        return []
    if hasattr(value, "all"):
        try:
            return list(value.all())
        except Exception:
            return []
    try:
        return list(value)
    except TypeError:
        return []


def _skill_names(profile):
    names = set()
    for skill in _related_items(profile, "skills"):
        if isinstance(skill, str):
            name = skill.strip()
        else:
            if not getattr(skill, "is_active", True):
                continue
            name = str(getattr(skill, "name", "")).strip()
        if name:
            names.add(name)
    return sorted(names, key=str.casefold)


def _format_month(value):
    if not value:
        return ""
    if isinstance(value, (date,)):
        return value.strftime("%b %Y")
    return str(value)


def _date_range(item):
    start = _format_month(getattr(item, "start_date", None))
    is_current = bool(getattr(item, "is_current", False))
    end_date = getattr(item, "end_date", None)
    if is_current or end_date is None:
        end = "Present"
    else:
        end = _format_month(end_date)
    if start and end:
        return f"{start} \u2013 {end}"
    return start or end


def _initials(full_name):
    parts = [part for part in str(full_name or "").split() if part]
    if not parts:
        return "?"
    letters = "".join(part[0] for part in parts[:2]).upper()
    return letters or "?"


def _header_right_cell(thumbnail_bytes, initials):
    if thumbnail_bytes:
        try:
            reader = ImageReader(io.BytesIO(thumbnail_bytes))
            return Image(reader, width=_THUMBNAIL_SIZE, height=_THUMBNAIL_SIZE)
        except Exception:
            pass
    placeholder = Table(
        [[Paragraph(_escape(initials), _STYLE_PLACEHOLDER)]],
        colWidths=[_THUMBNAIL_SIZE],
        rowHeights=[_THUMBNAIL_SIZE],
    )
    placeholder.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _WHITE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return placeholder


def _build_header(profile, thumbnail_bytes):
    user = getattr(profile, "user", None)
    full_name = str(getattr(user, "full_name", "") or "").strip()
    email = str(getattr(user, "email", "") or "").strip()
    phone = str(getattr(user, "phone", "") or "").strip()
    headline = str(getattr(profile, "headline", "") or "").strip()

    left_content = [Paragraph(_escape(full_name or "-"), _STYLE_NAME)]
    if headline:
        left_content.append(Paragraph(_escape(headline), _STYLE_HEADLINE))
    contact_parts = [part for part in (email, phone) if part]
    city = str(getattr(profile, "city", "") or "").strip()
    country = str(getattr(profile, "country", "") or "").strip()
    location = ", ".join(part for part in (city, country) if part)
    if location:
        contact_parts.append(location)
    if contact_parts:
        left_content.append(
            Paragraph(
                " \u00b7 ".join(_escape(part) for part in contact_parts), _STYLE_CONTACT
            )
        )

    right_cell = _header_right_cell(thumbnail_bytes, _initials(full_name))
    right_col_width = _THUMBNAIL_SIZE + (2 * _HEADER_PADDING)
    header = Table(
        [[left_content, right_cell]],
        colWidths=[_CONTENT_WIDTH - right_col_width, right_col_width],
    )
    header.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _NAVY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), _HEADER_PADDING),
                ("RIGHTPADDING", (0, 0), (-1, -1), _HEADER_PADDING),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return header


def _section_heading(title):
    return [
        Paragraph(title, _STYLE_SECTION),
        HRFlowable(
            width="100%", thickness=0.6, color=_RULE, spaceBefore=0, spaceAfter=6
        ),
    ]


def _sorted_reverse_chronological(items):
    def _key(item):
        start = getattr(item, "start_date", None) or date.min
        end = getattr(item, "end_date", None) or date.min
        return (start, end, getattr(item, "id", 0) or 0)

    return sorted(items, key=_key, reverse=True)


def _build_summary(profile):
    summary = str(getattr(profile, "summary", "") or "").strip()
    if not summary:
        return []
    return [
        *_section_heading("Summary"),
        Paragraph(_paragraph_text(summary), _STYLE_BODY),
        Spacer(1, 2),
    ]


def _build_category_and_skills(profile):
    category = getattr(profile, "category", None)
    subcategory = getattr(profile, "subcategory", None)
    category_name = str(getattr(category, "name", "") or "").strip()
    if not category_name and subcategory is not None:
        parent = getattr(subcategory, "category", None)
        category_name = str(getattr(parent, "name", "") or "").strip()
    subcategory_name = str(getattr(subcategory, "name", "") or "").strip()
    skills = _skill_names(profile)
    if not (category_name or subcategory_name or skills):
        return []

    story = _section_heading("Category &amp; Skills")
    if category_name or subcategory_name:
        parts = []
        if category_name:
            parts.append(f"<b>Category:</b> {_escape(category_name)}")
        if subcategory_name:
            parts.append(f"<b>Subcategory:</b> {_escape(subcategory_name)}")
        story.append(Paragraph(" \u00b7 ".join(parts), _STYLE_BODY))
    if skills:
        story.append(
            Paragraph(
                f"<b>Skills:</b> {', '.join(_escape(name) for name in skills)}",
                _STYLE_BODY,
            )
        )
    story.append(Spacer(1, 2))
    return story


def _build_experience(profile):
    experiences = _sorted_reverse_chronological(_related_items(profile, "experiences"))
    if not experiences:
        return []
    story = _section_heading("Experience")
    for exp in experiences:
        title = _escape(getattr(exp, "title", ""))
        company = _escape(getattr(exp, "company", ""))
        heading = f"<b>{title}</b>"
        if company:
            heading += f" \u2014 {company}"
        story.append(Paragraph(heading, _STYLE_ENTRY))
        dates = _escape(_date_range(exp))
        if dates:
            story.append(Paragraph(dates, _STYLE_MUTED))
        description = str(getattr(exp, "description", "") or "").strip()
        if description:
            story.append(Paragraph(_paragraph_text(description), _STYLE_BODY))
        story.append(Spacer(1, 4))
    return story


def _build_education(profile):
    educations = _sorted_reverse_chronological(_related_items(profile, "educations"))
    if not educations:
        return []
    story = _section_heading("Education")
    for edu in educations:
        degree = _escape(getattr(edu, "degree", ""))
        field_of_study = _escape(getattr(edu, "field_of_study", ""))
        institution = _escape(getattr(edu, "institution", ""))
        heading = f"<b>{degree}</b>"
        if field_of_study:
            heading += f", {field_of_study}"
        if institution:
            heading += f" \u2014 {institution}"
        story.append(Paragraph(heading, _STYLE_ENTRY))
        detail_parts = []
        dates = _escape(_date_range(edu))
        if dates:
            detail_parts.append(dates)
        grade = _escape(getattr(edu, "grade", ""))
        if grade:
            detail_parts.append(f"Grade: {grade}")
        if detail_parts:
            story.append(Paragraph(" \u00b7 ".join(detail_parts), _STYLE_MUTED))
        story.append(Spacer(1, 4))
    return story


def _make_footer(profile_version):
    footer_text = f"Generated by Twodots \u00b7 Profile v{profile_version}"

    def _draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(_MUTED)
        canvas.drawString(_LEFT_MARGIN, 10 * mm, footer_text)
        canvas.restoreState()

    return _draw_footer


def render_profile_cv(profile, *, thumbnail_bytes=None):
    """Render the profile CV PDF and return its bytes."""
    profile_version = getattr(profile, "profile_version", 0) or 0
    story = [
        _build_header(profile, thumbnail_bytes),
        Spacer(1, 6),
        *_build_summary(profile),
        *_build_category_and_skills(profile),
        *_build_experience(profile),
        *_build_education(profile),
    ]

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=_LEFT_MARGIN,
        rightMargin=_RIGHT_MARGIN,
        topMargin=_TOP_MARGIN,
        bottomMargin=_BOTTOM_MARGIN,
        title="Twodots Profile CV",
        author="Twodots",
    )
    footer = _make_footer(profile_version)
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
