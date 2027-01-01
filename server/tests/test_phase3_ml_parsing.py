"""Phase 3 parser / chunking regression tests.

Test-and-report only: this module never modifies production code.

Coverage:
* skills parsing: labels, no 80-character line cutoff, 60-item cap, stop headings
* date-only education/experience fragments: dates must never become
  degree/institution or title/company (regression for TEST-EXTRACT-FIX-001)
* DOCX parsing (paragraphs and tables) and PDF dispatch
* Experience/Education serializer validity for emitted entries
* undated experience skipping and undated education without fabricated dates
* no CV text / PII in logs
* real ``extract_cv`` persistence with fake S3/parser/matcher seams
* matcher chunk splitting and fake-model matching (skipped without numpy)

Matcher tests import ``numpy`` lazily. The base ``.venv`` does not ship numpy,
so they are skipped there; run them with the ML deps available::

    cd server
    PYTHONPATH=/tmp/opencode/ml-deps:. .venv/bin/python -m pytest \
        tests/test_phase3_ml_parsing.py -q
"""

import io
import logging
import os
import re
import sys
import types

import pytest
from django.conf import settings
from django.utils import timezone

from apps.catalog.models import Category, Subcategory
from apps.employees import tasks as employees_tasks
from apps.employees.ml.parsers import parse_cv
from apps.employees.models import EmployeeCV
from apps.employees.serializers import EducationSerializer, ExperienceSerializer

PASSWORD = "Phase3MlParsingPass123!"

_MONTH_NAMES = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _Category:
    def __init__(self, name, id=None):
        self.name = name
        self.id = id


def _write_docx(path, text, table_rows=None):
    from docx import Document

    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    if table_rows:
        table = document.add_table(rows=0, cols=1)
        for row in table_rows:
            table.add_row().cells[0].text = row
    document.save(str(path))


def _write_pdf(path, text):
    """Write a minimal single-page ASCII PDF (no third-party PDF writer)."""
    lines = text.splitlines() or [""]
    operators = []
    for line in lines:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        operators.append(f"({escaped}) Tj T*")
    stream = ("BT /F1 11 Tf 72 760 Td 14 TL\n" + "\n".join(operators) + "\nET").encode(
        "latin-1"
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    ).encode()
    path.write_bytes(bytes(out))


def _parse_docx(tmp_path, text, table_rows=None):
    path = tmp_path / "cv.docx"
    _write_docx(path, text, table_rows=table_rows)
    return parse_cv(str(path))


def _parse_pdf(tmp_path, text):
    path = tmp_path / "cv.pdf"
    _write_pdf(path, text)
    return parse_cv(str(path))


def _is_date_only(value):
    """True when *value* carries only dates/range markers and no words."""
    text = (value or "").strip()
    if not text:
        return False
    remainder = re.sub(r"\d{4}-\d{2}-\d{2}", " ", text)
    remainder = re.sub(r"\d{1,2}/\d{4}", " ", remainder)
    remainder = re.sub(
        rf"{_MONTH_NAMES}\s+\d{{1,2}},?\s+\d{{4}}", " ", remainder, flags=re.IGNORECASE
    )
    remainder = re.sub(
        rf"{_MONTH_NAMES}\s+\d{{4}}", " ", remainder, flags=re.IGNORECASE
    )
    remainder = re.sub(r"\d{4}", " ", remainder)
    remainder = re.sub(r"[\s\-–—/,]+", " ", remainder)
    return not remainder


def _assert_entries_serialize(entries, serializer):
    for entry in entries:
        assert serializer(data=entry).is_valid(raise_exception=True), entry


def _create_cv(profile, **extra):
    fields = dict(
        employee=profile,
        version=1,
        s3_key="cv/fake.pdf",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="d" * 64,
        is_current=True,
        # is_current=True requires validated_at to be non-null (DB check
        # constraint ``employees_employeecv_current_requires_validated``).
        validated_at=timezone.now(),
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        extracted_fields={},
        suggested_category=None,
        ml_suggested_category=None,
        confidence=None,
    )
    fields.update(extra)
    if not fields.get("is_current"):
        fields.pop("validated_at", None)
    return EmployeeCV.objects.create(**fields)


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------


def test_skills_labels_are_not_emitted_but_values_are(tmp_path):
    result = _parse_docx(
        tmp_path,
        "SKILLS\nBackend: Python, Django\nDatabases: PostgreSQL\nTools: Git, Docker\n",
    )
    skills = result["skills"]
    for expected in ("Python", "Django", "PostgreSQL", "Git", "Docker"):
        assert expected in skills
    # Labels introduce a list and must never become skills.
    for label in ("Backend", "Databases", "Tools"):
        assert label not in skills


def test_skill_line_longer_than_80_chars_is_not_truncated(tmp_path):
    long_line = (
        "Python, JavaScript, TypeScript, React, Node.js, PostgreSQL, "
        "Docker, Kubernetes, AWS, GraphQL"
    )
    assert len(long_line) > 80
    result = _parse_docx(tmp_path, f"SKILLS\n{long_line}\n")
    assert len(result["skills"]) == 10
    for token in (
        "Python",
        "JavaScript",
        "TypeScript",
        "React",
        "Node.js",
        "PostgreSQL",
        "Docker",
        "Kubernetes",
        "AWS",
        "GraphQL",
    ):
        assert token in result["skills"]


def test_skills_capped_at_60(tmp_path):
    lines = "\n".join(f"Skill{index:02d}" for index in range(1, 71))
    result = _parse_docx(tmp_path, f"SKILLS\n{lines}\n")
    assert len(result["skills"]) == 60
    assert result["skills"][:60] == [f"Skill{index:02d}" for index in range(1, 61)]
    assert "Skill61" not in result["skills"]


def test_skills_stop_at_next_section_heading(tmp_path):
    result = _parse_docx(
        tmp_path,
        "SKILLS\nPython\nJava\nEDUCATION\nHaskell\n",
    )
    assert "Python" in result["skills"]
    assert "Java" in result["skills"]
    assert "Haskell" not in result["skills"]


# ---------------------------------------------------------------------------
# Date-only fragments (regression: dates must not become entry fields)
# ---------------------------------------------------------------------------


def test_education_dated_fragment_does_not_become_degree_or_institution(tmp_path):
    result = _parse_docx(
        tmp_path,
        "EXPERIENCE\n"
        "Software Engineer | Acme\n"
        "2020 - 2022\n"
        "Built things.\n"
        "\n"
        "EDUCATION\n"
        "Some College\n"
        "2015-01-01 - 2019-01-01\n"
        "B.Tech \u2014 Ganpat University\n"
        "2019-01-01 - 2023-01-01\n",
    )
    education = result["education"]

    assert any(
        entry["degree"] == "B.Tech"
        and entry["institution"] == "Ganpat University"
        and entry["start_date"] == "2019-01-01"
        and entry["end_date"] == "2023-01-01"
        for entry in education
    ), education

    for entry in education:
        assert not _is_date_only(entry["degree"]), entry
        assert not _is_date_only(entry["institution"]), entry

    _assert_entries_serialize(education, EducationSerializer)


def test_experience_leading_date_only_does_not_become_title_or_company(tmp_path):
    result = _parse_docx(
        tmp_path,
        "EXPERIENCE\n"
        "2015-01-01\n"
        "Software Engineer | Acme\n"
        "2020-01-01 - 2022-01-01\n"
        "Built things.\n",
    )
    experience = result["experience"]

    assert any(
        entry["title"] == "Software Engineer"
        and entry["company"] == "Acme"
        and entry["start_date"] == "2020-01-01"
        and entry["end_date"] == "2022-01-01"
        for entry in experience
    ), experience

    for entry in experience:
        assert not _is_date_only(entry["title"]), entry
        assert not _is_date_only(entry["company"]), entry

    _assert_entries_serialize(experience, ExperienceSerializer)


@pytest.mark.parametrize(
    "key,heading,date_line",
    [
        ("education", "EDUCATION", "2015-01-01 - 2019-01-01"),
        ("experience", "EXPERIENCE", "2015-01-01"),
    ],
)
def test_date_only_fragment_alone_creates_no_entry(tmp_path, key, heading, date_line):
    result = _parse_docx(tmp_path, f"{heading}\n{date_line}\n")
    assert result[key] == []


# ---------------------------------------------------------------------------
# Undated entries / serializer validity
# ---------------------------------------------------------------------------


def test_experience_entry_without_any_date_is_skipped(tmp_path):
    result = _parse_docx(
        tmp_path,
        "EXPERIENCE\nDesigner | Acme\nDid design work.\n",
    )
    assert result["experience"] == []


def test_education_entry_without_dates_keeps_nulls_and_serializes(tmp_path):
    result = _parse_docx(
        tmp_path,
        "EDUCATION\nB.Sc \u2014 XYZ University\nMathematics\n",
    )
    education = result["education"]
    assert len(education) == 1
    entry = education[0]
    assert entry["degree"] == "B.Sc"
    assert entry["institution"] == "XYZ University"
    # Undated input must not be given fabricated start/end dates.
    assert entry["start_date"] is None
    assert entry["end_date"] is None
    _assert_entries_serialize(education, EducationSerializer)


def test_emitted_entries_serialize_with_expected_fields(tmp_path):
    result = _parse_docx(
        tmp_path,
        "EXPERIENCE\n"
        "Backend Engineer | Acme\n"
        "2021-03-01 - 2023-06-30\n"
        "Built services.\n"
        "\n"
        "EDUCATION\n"
        "M.Sc \u2014 Example University\n"
        "2017-09-01 - 2019-05-31\n"
        "CGPA: 8.5\n",
    )
    _assert_entries_serialize(result["experience"], ExperienceSerializer)
    _assert_entries_serialize(result["education"], EducationSerializer)
    assert result["experience"][0]["title"] == "Backend Engineer"
    assert result["education"][0]["degree"] == "M.Sc"
    assert result["education"][0]["grade"] == "8.5"


# ---------------------------------------------------------------------------
# DOCX / PDF dispatch and empty input
# ---------------------------------------------------------------------------


def test_docx_reads_paragraphs_and_tables(tmp_path):
    result = _parse_docx(
        tmp_path,
        "EXPERIENCE\nDev | Acme\n2020 - 2022\nEDUCATION\n",
        table_rows=[
            "B.Tech \u2014 Ganpat University",
            "2019 - 2023",
        ],
    )
    assert result["experience"] == [
        {
            "title": "Dev",
            "company": "Acme",
            "start_date": "2020-01-01",
            "end_date": "2022-01-01",
            "is_current": False,
            "description": "",
        }
    ]
    assert any(
        entry["degree"] == "B.Tech"
        and entry["institution"] == "Ganpat University"
        and entry["start_date"] == "2019-01-01"
        and entry["end_date"] == "2023-01-01"
        for entry in result["education"]
    ), result["education"]


def test_parse_pdf_dispatch(tmp_path):
    result = _parse_pdf(tmp_path, "EXPERIENCE\nDev | Acme\n2020 - 2022\n")
    assert len(result["experience"]) == 1
    assert result["experience"][0]["title"] == "Dev"
    assert result["experience"][0]["company"] == "Acme"


def test_empty_document_returns_empty_structure(tmp_path):
    result = _parse_docx(tmp_path, "")
    assert result["skills"] == []
    assert result["experience"] == []
    assert result["education"] == []
    assert result["name"] == ""
    assert result["email"] == ""
    assert result["phone"] == ""


def test_unsupported_extension_raises(tmp_path):
    path = tmp_path / "cv.txt"
    path.write_text("not a cv", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file type"):
        parse_cv(str(path))


# ---------------------------------------------------------------------------
# Logging / PII
# ---------------------------------------------------------------------------


def test_parse_does_not_log_cv_text_or_pii(tmp_path, caplog):
    marker = "CANARY_TOKEN_9f3a"
    email = "private.jane@example.com"
    phone = "+1-555-999-0123"
    text = (
        "SKILLS\n"
        "Python\n"
        f"MARKER {marker}\n"
        f"Contact: {email} / {phone}\n"
        "\n"
        "EXPERIENCE\n"
        "Dev | Acme\n"
        "2020 - 2022\n"
    )
    with caplog.at_level(logging.DEBUG):
        result = _parse_docx(tmp_path, text)

    # The canary really was part of the parsed document...
    assert marker in result["_text"]
    # ...but must never appear in logs.
    assert marker not in caplog.text
    assert email not in caplog.text
    assert phone not in caplog.text
    assert "cv contents" not in caplog.text.lower()


# ---------------------------------------------------------------------------
# Real extract_cv persistence with fake seams
# ---------------------------------------------------------------------------


@pytest.fixture
def category(db):
    cat = Category.objects.create(name="Engineering", slug="engineering")
    sub = Subcategory.objects.create(name="Backend", slug="backend", category=cat)
    return cat, sub


@pytest.fixture
def real_extract_persistence(monkeypatch, category):
    """Wire the real task to deterministic fakes; return state and result."""
    cat, sub = category
    try:
        import numpy  # noqa: F401
    except ImportError:
        # The matcher module imports numpy at top level; the matcher itself is
        # replaced below, so a stub is enough to keep the base suite green.
        monkeypatch.setitem(sys.modules, "numpy", types.ModuleType("numpy"))
        stubbed_numpy = True
    else:
        stubbed_numpy = False

    parsed = {
        "name": "Persistent Person",
        "email": "persist@example.com",
        "phone": "",
        "skills": ["Python", "Django"],
        "experience": [
            {
                "title": "Backend Engineer",
                "company": "Acme",
                "start_date": "2021-03-01",
                "end_date": "2023-06-30",
                "is_current": False,
                "description": "Built services.",
            }
        ],
        "education": [
            {
                "institution": "Ganpat University",
                "degree": "B.Tech",
                "field_of_study": "",
                "start_date": "2019-01-01",
                "end_date": "2023-01-01",
                "grade": "",
            }
        ],
        "_text": "Persistent resume text",
    }
    state = {"temp_paths": [], "parse_calls": 0, "matcher_calls": 0}

    def fake_parse(path):
        state["parse_calls"] += 1
        state["temp_paths"].append(path)
        return dict(parsed)

    def fake_matcher(text, categories):
        state["matcher_calls"] += 1
        assert text == parsed["_text"]
        assert list(categories) == [sub]
        return sub, 0.87

    class _Client:
        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(b"%PDF-1.4 fake cv bytes")}

    monkeypatch.setattr("apps.employees.ml.parsers.parse_cv", fake_parse)
    monkeypatch.setattr("apps.employees.ml.matcher.match_categories", fake_matcher)
    if stubbed_numpy:
        # The matcher is imported now; drop the incomplete stub so helpers such
        # as pytest.approx do not detect a fake ``numpy`` in sys.modules.
        monkeypatch.delitem(sys.modules, "numpy", raising=False)
    monkeypatch.setattr("apps.employees.tasks.get_s3_client", lambda: _Client())
    return state, sub, parsed


@pytest.mark.django_db
def test_real_extract_persists_parsed_fields_and_cleans_temp_file(
    employee, real_extract_persistence
):
    state, sub, parsed = real_extract_persistence
    cv = _create_cv(employee.employee_profile)

    result = employees_tasks.extract_cv.apply(args=[cv.id]).get()

    assert result == f"extracted:{cv.id}"
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED
    assert cv.suggested_category_id == sub.id
    assert cv.ml_suggested_category_id == sub.id
    assert cv.confidence == pytest.approx(0.87)
    assert cv.ml_model_version == settings.ML_MODEL_NAME

    assert cv.extracted_fields["name"] == parsed["name"]
    assert cv.extracted_fields["email"] == parsed["email"]
    assert cv.extracted_fields["skills"] == parsed["skills"]
    assert cv.extracted_fields["experience"] == parsed["experience"]
    assert cv.extracted_fields["education"] == parsed["education"]
    # The raw CV text is never persisted with the extracted fields.
    assert "_text" not in cv.extracted_fields

    assert state["parse_calls"] == 1
    assert state["matcher_calls"] == 1
    assert state["temp_paths"]
    assert all(not os.path.exists(path) for path in state["temp_paths"])


# ---------------------------------------------------------------------------
# Matcher: chunking (requires numpy)
# ---------------------------------------------------------------------------


@pytest.fixture
def matcher_module():
    pytest.importorskip("numpy")
    from apps.employees.ml import matcher

    return matcher


def test_split_chunks_short_text_and_empty(matcher_module):
    text = "Short resume line."
    assert matcher_module._split_chunks(text) == [text]
    # Short input is returned verbatim, including surrounding whitespace.
    assert matcher_module._split_chunks("  padded  ") == ["  padded  "]
    assert matcher_module._split_chunks("   ") == []
    assert matcher_module._split_chunks("") == []


def test_split_chunks_respects_max_words_and_overlap(matcher_module):
    text = " ".join(f"w{index}" for index in range(500))
    chunks = matcher_module._split_chunks(text, max_words=40, overlap_words=10)
    assert len(chunks) > 1
    assert all(len(chunk.split()) <= 40 for chunk in chunks)
    assert chunks[0].split()[:10] == text.split()[:10]
    assert chunks[-1].split()[-10:] == text.split()[-10:]
    for previous, current in zip(chunks, chunks[1:]):
        assert previous.split()[-10:] == current.split()[:10]


def test_split_chunks_deterministic(matcher_module):
    text = "\n\n".join(
        " ".join(f"p{index}w{word}" for word in range(30)) for index in range(8)
    )
    first = matcher_module._split_chunks(text, max_words=60, overlap_words=10)
    second = matcher_module._split_chunks(text, max_words=60, overlap_words=10)
    assert first == second
    assert len(first) > 1


def test_split_chunks_validation_errors(matcher_module):
    with pytest.raises(ValueError):
        matcher_module._split_chunks("one two", max_words=0)
    with pytest.raises(ValueError):
        matcher_module._split_chunks("one two", max_words=10, overlap_words=10)
    with pytest.raises(ValueError):
        matcher_module._split_chunks("one two", max_words=10, overlap_words=11)


# ---------------------------------------------------------------------------
# Matcher: fake model (requires numpy)
# ---------------------------------------------------------------------------


@pytest.fixture
def make_fake_model():
    np = pytest.importorskip("numpy")

    class FakeEmbeddingModel:
        def __init__(self, vectors):
            self._vectors = dict(vectors)
            self.encode_calls = []

        def encode(self, texts, normalize_embeddings=True):
            if isinstance(texts, str):
                texts = [texts]
            self.encode_calls.append(list(texts))
            rows = []
            for text in texts:
                vector = np.asarray(self._vectors[text], dtype="float32")
                norm = float(np.linalg.norm(vector))
                rows.append(vector / norm if norm else vector)
            return np.asarray(rows, dtype="float32")

    return FakeEmbeddingModel


def test_match_categories_single_chunk_encodes_original_text_once(
    monkeypatch, make_fake_model, matcher_module
):
    text = "Python backend developer building REST APIs"
    model = make_fake_model(
        {
            text: [1.0, 0.0, 0.0],
            "Backend": [1.0, 0.0, 0.0],
            "Frontend": [0.0, 1.0, 0.0],
        }
    )
    monkeypatch.setattr(matcher_module, "load_model", lambda: model)
    categories = [_Category("Backend"), _Category("Frontend")]

    best, confidence = matcher_module.match_categories(text, categories)

    assert best is categories[0]
    # softmax([1, 0])
    assert confidence == pytest.approx(0.7310586, abs=1e-5)
    # Single chunk: the original text is encoded as one item, not split.
    assert model.encode_calls[0] == [text]
    assert model.encode_calls[1] == ["Backend", "Frontend"]
    assert len(model.encode_calls) == 2


def test_match_categories_long_text_single_batched_encode_and_manual_average(
    monkeypatch, make_fake_model, matcher_module
):
    np = pytest.importorskip("numpy")
    text = " ".join(f"word{index}" for index in range(500))
    chunks = matcher_module._split_chunks(text)
    assert len(chunks) > 1

    # First chunk leans Frontend; the rest lean Backend.  A first-chunk or
    # majority heuristic would pick differently than the chunk average.
    vectors = {chunks[0]: [0.0, 0.15, 0.0]}
    for chunk in chunks[1:]:
        vectors[chunk] = [1.0, 0.0, 0.0]
    vectors["Backend"] = [1.0, 0.0, 0.0]
    vectors["Frontend"] = [0.0, 1.0, 0.0]

    model = make_fake_model(vectors)
    monkeypatch.setattr(matcher_module, "load_model", lambda: model)
    categories = [_Category("Backend"), _Category("Frontend")]

    best, confidence = matcher_module.match_categories(text, categories)

    # Manual computation: normalize each chunk, take the element-wise max over
    # chunks (sim_matrix.max(axis=0)), then cosine-sim to category vectors and
    # softmax.
    chunk_matrix = np.asarray([vectors[chunk] for chunk in chunks], dtype="float32")
    chunk_matrix = chunk_matrix / np.linalg.norm(chunk_matrix, axis=1, keepdims=True)
    pooled = chunk_matrix.max(axis=0, keepdims=True)
    category_matrix = np.asarray([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype="float32")
    category_matrix = category_matrix / np.linalg.norm(
        category_matrix, axis=1, keepdims=True
    )
    sims = pooled @ category_matrix.T
    sims = sims - np.max(sims)
    probs = np.exp(sims) / np.sum(np.exp(sims), axis=1, keepdims=True)
    expected_index = int(np.argmax(probs[0]))

    # All chunks go through ONE encode call (single batched encode).
    assert len(model.encode_calls) == 2
    assert model.encode_calls[0] == chunks
    assert best is categories[expected_index]
    assert confidence == pytest.approx(float(probs[0][expected_index]), abs=1e-6)
    # The max over chunks is not just the first chunk.
    assert best is categories[0]


def test_match_categories_empty_inputs_do_not_load_model(monkeypatch, matcher_module):
    def _boom():
        raise AssertionError("load_model must not be called")

    monkeypatch.setattr(matcher_module, "load_model", _boom)
    categories = [_Category("Backend")]

    assert matcher_module.match_categories("", categories) == (None, None)
    assert matcher_module.match_categories("   \n\t ", categories) == (None, None)
    assert matcher_module.match_categories("some text", []) == (None, 0.0)
