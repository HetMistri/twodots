"""CV parsers: PDF and DOCX -> structured fields (in-memory only)."""

import logging
import os
import re
from datetime import date

logger = logging.getLogger("twodots.ml.parsers")


def _extract_text_pdf(file_path):
    import pdfplumber

    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_text_docx(file_path):
    from docx import Document

    doc = Document(file_path)
    parts = []
    for para in doc.paragraphs:
        if para.text:
            parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text:
                    parts.append(cell.text)
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------

# Section headings that end the skills block.  Category labels such as
# "Languages:" are intentionally not here: they carry values on the same line.
_SKILL_HEADING_TITLES = {
    "experience",
    "work experience",
    "professional experience",
    "relevant experience",
    "employment history",
    "education",
    "educational background",
    "academic background",
    "qualifications",
    "projects",
    "project",
    "personal projects",
    "certifications",
    "certification",
    "licenses",
    "license",
    "languages",
    "language",
    "interests",
    "interest",
    "awards",
    "honors",
    "honours",
    "publications",
    "publication",
    "courses",
    "course",
    "volunteer",
    "volunteering",
    "volunteer experience",
    "leadership",
    "activities",
    "achievements",
    "accomplishments",
    "skills",
    "skill",
    "technical skills",
    "summary",
    "profile",
    "objective",
    "about me",
    "details",
}

# Labels that only introduce a list and never carry a skill value on their own.
_SKILL_LABELS = {
    "languages",
    "language",
    "web",
    "ai / ml",
    "ai/ml",
    "databases",
    "database",
    "devops",
    "core cs",
    "frameworks",
    "tools",
    "platforms",
    "soft skills",
    "technical skills",
    "programming languages",
    "technologies",
}

_BULLET_CHARS = "-*\u2022\u2013\u2014"
_MAX_SKILLS = 60
_MAX_SKILL_TOKEN = 40

_MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

_MONTH_NAME = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
    r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
    r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)

# Month-name dates first, then numeric month/year, then a bare year.  Ordering
# matters so "21 Nov 2005" is not reduced to just "Nov 2005".
_DATE_RE = re.compile(
    r"(?P<iso>\d{4}-\d{2}-\d{2})"
    rf"|(?P<day_mon_year>\d{{1,2}}\s+{_MONTH_NAME}\.?\s+\d{{4}})"
    rf"|(?P<mon_day_year>{_MONTH_NAME}\.?\s+\d{{1,2}},?\s+\d{{4}})"
    rf"|(?P<mon_year>{_MONTH_NAME}\.?\s+\d{{4}})"
    r"|(?P<num_my>\d{1,2}/\d{4})"
    r"|(?P<year>(?<!\d)\d{4}(?!\d))",
    re.IGNORECASE,
)

_RANGE_ONLY_RE = re.compile(r"^\s*(?:[-\u2013\u2014]|to)\s*$", re.IGNORECASE)


# Decoration that may wrap a date-only line (bullets, quotes, brackets)
# and sentence punctuation that may trail one.  Both are stripped before the
# date-only check so variants such as "\u25aa 2015 - 2019" or
# "2015 - 2019." are rejected instead of being split into title/company or
# degree/institution built from dates.
_DATE_ONLY_LEADING = (
    "-*\u2022\u2013\u2014\u25aa\u25a0\u25a1\u25cf\u25cb\u25e6"
    "\u2023\u2043\u00b7\u00ab\u00bb\u2039\u203a"
    "\"'`\u2018\u2019\u201c\u201d([{"
)
_DATE_ONLY_TRAILING = ".;:!?,)]}\"'”’»›…\u2013\u2014-"


def _is_date_only_fragment(line):
    """True when a line carries only dates/range markers/status text.

    Such a line has no degree or institution and must never be treated as an
    education header, otherwise a date range like "2015 - 2019" would be split
    into a bogus degree ("2015") and institution ("2019").  Bullets/quotes and
    trailing sentence punctuation are ignored so variants such as
    "\u25aa 2015 - 2019" or "2015 - 2019." are rejected too.
    """
    text = line.strip()
    if not text:
        return False
    text = text.lstrip(_DATE_ONLY_LEADING).strip()
    if not text:
        return False
    text = text.rstrip(_DATE_ONLY_TRAILING).strip()
    if not text:
        return False
    remainder = _DATE_RE.sub(" ", text)
    remainder = re.sub(
        r"(?i)\b(?:present|current|expected|graduated|completed|ongoing|pursuing)\b",
        " ",
        remainder,
    )
    remainder = re.sub(r"[\s\-–—/,]+", " ", remainder)
    remainder = re.sub(r"(?i)^to$", "", remainder).strip()
    return not remainder


def _normalize_heading(line):
    """Return a lowercase, punctuation-stripped heading candidate."""
    text = line.strip()
    text = text.lstrip("#*\u2022\u2013\u2014").strip()
    text = text.rstrip(":").strip()
    return text.lower()


def _is_heading_line(line):
    """True when a line is a section heading rather than content."""
    title = _normalize_heading(line)
    if not title:
        return False
    if title in _SKILL_HEADING_TITLES:
        return True
    # A short all-caps line with no list separators is a heading.  Explicit
    # keywords are checked first so "TECHNICAL SKILLS" style headings still work.
    # A "LABEL: value" line is content, not a heading (e.g. "CGPA: 8.6").
    if (
        line.isupper()
        and "," not in line
        and ";" not in line
        and len(title) <= 80
        and not line.startswith(("-", "*", "\u2022"))
    ):
        if ":" in line and line.split(":", 1)[1].strip():
            return False
        return True
    return False


def _is_skills_stop(line):
    """Heading that ends the skills block."""
    return _is_heading_line(line)


def _starts_with_bullet(line):
    return line.lstrip().startswith(_BULLET_CHARS)


def _clean_skill_token(token):
    token = token.strip(_BULLET_CHARS + " \t")
    token = token.strip()
    if not token:
        return None
    if len(token) > _MAX_SKILL_TOKEN:
        return None
    if token.lower() in _SKILL_LABELS:
        return None
    return token


def _parse_skill_line(line):
    """Extract skill tokens from one line, after any per-segment colon label."""
    tokens = []
    for segment in re.split(r"[,;]", line):
        segment = segment.strip()
        if ":" in segment:
            # "Languages: C, C++" -> value after the last colon.
            segment = segment.rsplit(":", 1)[-1]
        token = _clean_skill_token(segment)
        if token is not None:
            tokens.append(token)
    return tokens


def _parse_skills(lines):
    """Parse the skills block from the lines after its heading."""
    skills = []
    seen = set()
    for line in lines:
        if _is_skills_stop(line):
            break
        for token in _parse_skill_line(line):
            key = token.casefold()
            if key in seen:
                continue
            seen.add(key)
            skills.append(token)
            if len(skills) >= _MAX_SKILLS:
                return skills
    return skills


# ---------------------------------------------------------------------------
# Dates and experience/education entries
# ---------------------------------------------------------------------------


def _date_from_match(match):
    """Convert a regex match to a date, using day 01 when only a month/year."""
    if match.group("iso"):
        try:
            return date.fromisoformat(match.group("iso"))
        except ValueError:
            return None
    if match.group("day_mon_year"):
        parts = match.group("day_mon_year").replace(",", " ").split()
        if len(parts) == 3:
            day, month_name, year = parts
            month = _MONTHS.get(month_name.lower().rstrip("."))
            if month:
                try:
                    return date(int(year), month, int(day))
                except ValueError:
                    return None
    if match.group("mon_day_year"):
        parts = match.group("mon_day_year").replace(",", " ").split()
        if len(parts) == 3:
            month_name, day, year = parts
            month = _MONTHS.get(month_name.lower().rstrip("."))
            if month:
                try:
                    return date(int(year), month, int(day))
                except ValueError:
                    return None
    if match.group("mon_year"):
        parts = match.group("mon_year").replace(",", " ").split()
        if len(parts) == 2:
            month_name, year = parts
            month = _MONTHS.get(month_name.lower().rstrip("."))
            if month:
                try:
                    return date(int(year), month, 1)
                except ValueError:
                    return None
    if match.group("num_my"):
        month_str, year = match.group("num_my").split("/")
        try:
            month = int(month_str)
            return date(int(year), month, 1)
        except ValueError:
            return None
    if match.group("year"):
        try:
            return date(int(match.group("year")), 1, 1)
        except ValueError:
            return None
    return None


def _parse_date_range(text):
    """Return (start, end, is_current) for the first date range in text.

    The first date is the start.  A second date separated only by a range
    marker ("-", en/em dash, or "to") becomes the end with is_current=False.
    A single date, or anything without a clean range end, yields a null end and
    is_current=True (per the confirmation contract).
    """
    matches = list(_DATE_RE.finditer(text))
    if not matches:
        return None, None, True
    start = _date_from_match(matches[0])
    if start is None:
        return None, None, True
    first_end = matches[0].end()
    for match in matches[1:]:
        between = text[first_end : match.start()]
        if _RANGE_ONLY_RE.match(between):
            end = _date_from_match(match)
            if end is not None:
                return start, end, False
        first_end = match.end()
    return start, None, True


def _split_blocks(lines):
    """Split non-empty lines into blocks separated by blank lines."""
    blocks = []
    current = []
    for line in lines:
        if line.strip():
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def _looks_like_header(line):
    """Heuristic for a job/education header line without an explicit date."""
    if _starts_with_bullet(line):
        return False
    if " | " in line:
        before, after = line.split(" | ", 1)
        return (
            len(before) <= 120 and len(after) <= 200 and not line.rstrip().endswith(".")
        )
    return False


def _is_experience_header(line):
    """A job header line: 'Title | Company' or 'Title — Company'."""
    if _looks_like_header(line):
        return True
    if _starts_with_bullet(line) or " \u2014 " not in line:
        return False
    parts = [part.strip() for part in line.split(" \u2014 ") if part.strip()]
    return (
        len(parts) >= 2
        and len(parts[0]) <= 120
        and len(parts[1]) <= 200
        and not line.rstrip().endswith(".")
    )


def _is_education_header(line):
    """An education header line: 'Degree — Institution'."""
    if _starts_with_bullet(line):
        return False
    # Education entries are separated by the em-dash degree/institution
    # separator.  A plain hyphen is deliberately not used here because it also
    # appears inside date ranges ("2020 - 2024").
    return " \u2014 " in line


def _education_header_text(entry_lines):
    """Rebuild a wrapped education header (PDF line breaks) before parsing."""
    lines = [line for line in entry_lines if line.strip()]
    if not lines:
        return ""
    text = lines[0].strip()
    index = 1
    while index < len(lines):
        nxt = lines[index].strip()
        if not nxt or _starts_with_bullet(nxt):
            break
        if text.rstrip().endswith(","):
            text = text.rstrip() + " " + nxt
            index += 1
            continue
        break
    return text


def _strip_status_suffix(institution):
    """Remove a trailing " | Current Student"/" | Expected May 2026" note."""
    parts = re.split(r"\s+\|\s+", institution.strip())
    if len(parts) > 1:
        last = parts[-1].strip()
        if re.match(
            r"^(?:current|pursuing|expected|ongoing|graduated|completed|"
            r"pass|fail|final\s+year|intern)\b",
            last,
            re.IGNORECASE,
        ) or re.fullmatch(r"(?:19|20)\d{2}", last):
            return " | ".join(parts[:-1]).strip()
    return institution.strip()


def _split_education_header(first_line):
    """Return (degree, institution, field_of_study) from an education header."""
    text = first_line.strip()
    # A date-only fragment is not an education header: splitting it on " - "
    # would turn "2015 - 2019" into degree "2015" / institution "2019".
    if _is_date_only_fragment(text):
        return None, None, ""
    degree_part = None
    institution = None
    for separator in (" \u2014 ", " - "):
        if separator in text:
            degree_part, institution = text.split(separator, 1)
            break
    if degree_part is None:
        if "," in text:
            degree_part, institution = text.split(",", 1)
        else:
            return None, None, ""
    degree_part = degree_part.strip()
    institution = _strip_status_suffix(institution)
    field = ""
    if "," in degree_part:
        degree, field = degree_part.split(",", 1)
        degree = degree.strip()
        field = field.strip()
    else:
        degree = degree_part
    if degree and institution:
        return degree[:200], institution[:200], field[:200]
    return None, None, ""


def _split_entries(block_lines, header_predicate):
    """Split a block into entries.

    A header line always starts an entry.  A bare date line that directly
    follows a header belongs to that header ("Title | Company" newline
    "Jan 2022 - Present") rather than starting a new entry.  A date-only
    fragment (for example "2015 - 2019") is never an entry header either: it
    has no degree/institution or title/company, so it is appended to the
    current entry instead of being split into a bogus one.  A date-only
    fragment with no current entry is dropped: it cannot be a header, and
    splitting it would produce title/company (or degree/institution) derived
    from dates.  Bullet lines are always continuations.
    """
    entries = []
    current = []
    prev_was_header = False
    for line in block_lines:
        if not current and _is_date_only_fragment(line):
            # Leading/standalone date-only fragment: drop it instead of
            # starting an entry whose title/company would be dates.
            prev_was_header = False
            continue
        if _starts_with_bullet(line):
            current.append(line)
            prev_was_header = False
            continue
        if header_predicate(line):
            if current:
                entries.append(current)
            current = [line]
            prev_was_header = True
        elif _DATE_RE.search(line) and not prev_was_header:
            if _is_date_only_fragment(line):
                # A date-only line is a continuation, not an entry header: it
                # has no degree/institution (or title/company) of its own.
                current.append(line)
                prev_was_header = False
            else:
                if current:
                    entries.append(current)
                current = [line]
                prev_was_header = False
        else:
            current.append(line)
            prev_was_header = False
    if current:
        entries.append(current)
    return entries


def _clean_description_lines(lines):
    parts = []
    for line in lines:
        text = line.strip(_BULLET_CHARS + " \t")
        text = text.strip()
        if text:
            parts.append(text)
    description = " ".join(parts)
    return description[:1000]


def _split_title_company(first_line):
    """Return (title, company) from an entry header, or (None, None)."""
    if "|" in first_line:
        parts = [part.strip() for part in first_line.split("|")]
        parts = [part for part in parts if part]
        if len(parts) >= 2:
            # Contract: title = first part, company = second part.
            return parts[0], parts[1]
        return None, None
    for separator in (" \u2014 ", " - "):
        if separator in first_line:
            parts = [part.strip() for part in first_line.split(separator)]
            parts = [part for part in parts if part]
            if len(parts) >= 2:
                return parts[0], parts[1]
    return None, None


def _parse_experience_entries(lines):
    entries = []
    seen = set()
    for block in _split_blocks(lines):
        for entry_lines in _split_entries(block, _is_experience_header):
            first_line = entry_lines[0]
            if _is_date_only_fragment(first_line):
                # Defensive: a date-only header must never be emitted; splitting
                # it would derive title/company from dates.
                continue
            title, company = _split_title_company(first_line)
            if not title or not company:
                continue
            start, end, is_current = _parse_date_range("\n".join(entry_lines))
            if start is None:
                # No parseable start date: the entry cannot be confirmed.
                continue
            # Description starts after the line that carries the start date.
            date_line_index = None
            for index, line in enumerate(entry_lines):
                if _DATE_RE.search(line):
                    date_line_index = index
                    break
            if date_line_index is None:
                date_line_index = 0
            description = _clean_description_lines(entry_lines[date_line_index + 1 :])
            key = (
                title,
                company,
                start.isoformat(),
                end.isoformat() if end else None,
                is_current,
                description,
            )
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                {
                    "title": title[:200],
                    "company": company[:200],
                    "start_date": start.isoformat(),
                    "end_date": end.isoformat() if end else None,
                    "is_current": is_current,
                    "description": description,
                }
            )
    return entries


def _parse_education_entries(lines):
    entries = []
    seen = set()
    for block in _split_blocks(lines):
        for entry_lines in _split_entries(block, _is_education_header):
            header_lines = [line for line in entry_lines if line.strip()]
            if not header_lines:
                continue
            first_line = _education_header_text(entry_lines)
            degree, institution, field = _split_education_header(first_line)
            if not degree or not institution:
                continue
            # Never derive degree/institution from dates, even if a header
            # contains a date range that was split by a separator.
            if _is_date_only_fragment(degree) or _is_date_only_fragment(institution):
                continue
            start = end = None
            # Scan entry lines for optional dates, ignoring birth metadata.
            for line in header_lines:
                if re.match(r"^\s*(?:born|date\s+of\s+birth|dob)\b", line, re.I):
                    continue
                line_start, line_end, _ = _parse_date_range(line)
                if line_start is not None and start is None:
                    start = line_start
                if line_end is not None and end is None:
                    end = line_end
            grade = ""
            match = re.search(
                r"\b(?:grade|cgpa|percentage|percent)\s*[:\-]\s*([^\n|]+)",
                "\n".join(header_lines),
                re.IGNORECASE,
            )
            if match:
                grade = match.group(1).strip()[:50]
            key = (
                degree,
                institution,
                start.isoformat() if start else None,
                end.isoformat() if end else None,
                field,
                grade,
            )
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                {
                    "institution": institution[:200],
                    "degree": degree[:200],
                    "field_of_study": field[:200],
                    "start_date": start.isoformat() if start else None,
                    "end_date": end.isoformat() if end else None,
                    "grade": grade[:50],
                }
            )
    return entries


def _find_section_heading(lines, predicate):
    for index, line in enumerate(lines):
        if predicate(line):
            return index
    return None


def _parse_experience_section(lines):
    start = _find_section_heading(
        lines,
        lambda line: (
            _normalize_heading(line)
            in {
                "experience",
                "work experience",
                "professional experience",
                "relevant experience",
                "employment history",
                "career history",
                "work history",
            }
        ),
    )
    if start is None:
        return []
    section = []
    for line in lines[start + 1 :]:
        if _is_heading_line(line) and _normalize_heading(line) not in {
            "experience",
            "work experience",
            "professional experience",
            "relevant experience",
        }:
            break
        section.append(line)
    return _parse_experience_entries(section)


def _parse_education_section(lines):
    start = _find_section_heading(
        lines,
        lambda line: (
            _normalize_heading(line)
            in {
                "education",
                "educational background",
                "academic background",
                "qualifications",
            }
        ),
    )
    if start is None:
        return []
    section = []
    for line in lines[start + 1 :]:
        if _is_heading_line(line):
            break
        section.append(line)
    return _parse_education_entries(section)


def _parse_common(text):
    """Extract structured fields from raw text. Text is never logged."""
    if not text or not text.strip():
        return {
            "name": "",
            "email": "",
            "phone": "",
            "skills": [],
            "experience": [],
            "education": [],
            "_text": text or "",
        }

    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(\+?\d[\d\s\-()]{7,}\d)", text)

    raw_lines = text.splitlines()
    lines = [ln.strip() for ln in raw_lines]
    non_empty_lines = [ln for ln in lines if ln]

    # Name: first short non-contact line heuristic (unchanged behaviour).
    name = ""
    for ln in non_empty_lines[:5]:
        if len(ln.split()) in (2, 3) and "@" not in ln and not ln.isdigit():
            name = ln
            break

    # Skills: find a heading containing "skill" and parse the following block.
    skills_start = None
    for index, line in enumerate(non_empty_lines):
        if "skill" in line.lower():
            skills_start = index
            break
    skills = []
    if skills_start is not None:
        heading = non_empty_lines[skills_start]
        # "Skills: Python, Java" carries values on the heading line itself.
        if ":" in heading:
            skills.extend(_parse_skill_line(heading))
        skills.extend(_parse_skills(non_empty_lines[skills_start + 1 :]))

    experience = _parse_experience_section(raw_lines)
    education = _parse_education_section(raw_lines)

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "skills": skills,
        "experience": experience,
        "education": education,
        "_text": text,  # kept in memory only; callers must not log
    }


def parse_pdf(file_path):
    text = _extract_text_pdf(file_path)
    return _parse_common(text)


def parse_docx(file_path):
    text = _extract_text_docx(file_path)
    return _parse_common(text)


def parse_cv(file_path):
    """Dispatch by extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return parse_pdf(file_path)
    if ext == ".docx":
        return parse_docx(file_path)
    raise ValueError(f"Unsupported file type: {ext}")
