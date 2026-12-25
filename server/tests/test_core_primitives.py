import pytest
from django.core.exceptions import ValidationError

from apps.core.money import format_inr_paise, paise_to_rupees, rupees_to_paise
from apps.core.validators import (
    validate_cv_extension,
    validate_cv_mime_type,
    validate_file_size,
)


def test_rupees_to_paise():
    assert rupees_to_paise("199.99") == 19999
    assert rupees_to_paise(100) == 10000
    assert rupees_to_paise("0") == 0


def test_paise_to_rupees():
    assert str(paise_to_rupees(19999)) == "199.99"
    assert paise_to_rupees(0) == 0


def test_format_inr_paise():
    assert format_inr_paise(19999) == "INR 199.99"


def test_validate_file_size_ok():
    validate_file_size(10, 100)


def test_validate_file_size_too_large():
    with pytest.raises(ValidationError):
        validate_file_size(101, 100)


def test_validate_file_size_empty():
    with pytest.raises(ValidationError):
        validate_file_size(0, 100)


def test_validate_cv_extension_ok():
    assert validate_cv_extension("cv.pdf") == ".pdf"


def test_validate_cv_extension_rejected():
    with pytest.raises(ValidationError):
        validate_cv_extension("cv.exe")


def test_validate_cv_mime_type_ok():
    assert validate_cv_mime_type("application/pdf") == "application/pdf"


def test_validate_cv_mime_type_rejected():
    with pytest.raises(ValidationError):
        validate_cv_mime_type("text/plain")


# --- TD-fixall-001: settings-driven CV validators ---------------------------
# Resolution order: explicit ``allowed`` param > PlatformSetting pk=1
# (bare extensions like "pdf" normalized to ".pdf") > hardcoded defaults
# {".pdf", ".docx"} on a missing row / empty setting / DB error.


def test_cv_extension_explicit_allowed_wins():
    # Only pdf allowed explicitly: docx (a default) is rejected.
    assert validate_cv_extension("cv.pdf", allowed=["pdf"]) == ".pdf"
    with pytest.raises(ValidationError):
        validate_cv_extension("cv.docx", allowed=["pdf"])
    # An explicit set may also widen beyond the defaults.
    assert validate_cv_extension("cv.txt", allowed=["txt"]) == ".txt"


def test_cv_extension_normalization_uppercase_and_dotted():
    # Uppercase filename + uppercase bare allowed value.
    assert validate_cv_extension("CV.PDF", allowed=["PDF"]) == ".pdf"
    # Dotted, mixed-case allowed entry.
    assert validate_cv_extension("cv.Docx", allowed=[".Docx"]) == ".docx"


def test_cv_mime_type_explicit_allowed_wins():
    docx_mime = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert (
        validate_cv_mime_type("application/pdf", allowed=["pdf"]) == "application/pdf"
    )
    with pytest.raises(ValidationError):
        validate_cv_mime_type(docx_mime, allowed=["pdf"])
    assert validate_cv_mime_type(docx_mime, allowed=["docx"]) == docx_mime
    with pytest.raises(ValidationError):
        validate_cv_mime_type("application/pdf", allowed=["docx"])
    # MIME input is case-normalized before comparison.
    assert (
        validate_cv_mime_type("APPLICATION/PDF", allowed=["PDF"]) == "application/pdf"
    )


# --- TD-fixall-minors-001: strict extension -> MIME mapping (MINOR-1) --------
# Invariant: permitted MIME types are ONLY the entries in
# CV_EXTENSION_MIME_TYPES for the resolved extensions. An allowed extension
# with no mapping contributes nothing (no ALLOWED_CV_MIME_TYPES legacy
# fallback). Defaults stay pdf+docx; explicit ``allowed`` still wins.


def test_cv_mime_type_unmapped_extension_permits_no_mime():
    # MINOR-1: allowed={".xyz"} maps to NO mime type at all.
    docx_mime = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    with pytest.raises(ValidationError):
        validate_cv_mime_type("application/pdf", allowed=[".xyz"])
    with pytest.raises(ValidationError):
        validate_cv_mime_type(docx_mime, allowed=[".xyz"])
    # The extension itself remains valid under the separate extension check.
    assert validate_cv_extension("cv.xyz", allowed=[".xyz"]) == ".xyz"


def test_cv_mime_type_mixed_set_maps_only_known_extensions():
    pdf_mime = "application/pdf"
    docx_mime = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    # .pdf + .xyz -> only application/pdf; unmapped .xyz contributes nothing.
    assert validate_cv_mime_type(pdf_mime, allowed=[".pdf", ".xyz"]) == pdf_mime
    with pytest.raises(ValidationError):
        validate_cv_mime_type(docx_mime, allowed=[".pdf", ".xyz"])
    # Bare extensions normalize the same way.
    assert validate_cv_mime_type(pdf_mime, allowed=["pdf", "xyz"]) == pdf_mime
    with pytest.raises(ValidationError):
        validate_cv_mime_type(docx_mime, allowed=["pdf", "xyz"])
    # .docx alone still maps to the docx MIME (default mapping unchanged).
    assert validate_cv_mime_type(docx_mime, allowed=[".docx"]) == docx_mime


def test_cv_mime_type_defaults_remain_pdf_and_docx():
    pdf_mime = "application/pdf"
    docx_mime = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    # Explicit defaults via the allowed param (no PlatformSetting required).
    assert validate_cv_mime_type(pdf_mime, allowed=[".pdf", ".docx"]) == pdf_mime
    assert validate_cv_mime_type(docx_mime, allowed=[".pdf", ".docx"]) == docx_mime
    with pytest.raises(ValidationError):
        validate_cv_mime_type("text/plain", allowed=[".pdf", ".docx"])


@pytest.mark.django_db
def test_cv_mime_type_settings_with_unmapped_extension_permits_no_mime(
    platform_setting,
):
    """MINOR-1: strict mapping applies when the allowed set comes from PlatformSetting."""
    # Admin enables only .xyz (unmapped): no MIME is permitted, but the
    # extension itself remains valid for the separate extension check.
    platform_setting.allowed_cv_types = ["xyz"]
    platform_setting.save()
    with pytest.raises(ValidationError):
        validate_cv_mime_type("application/pdf")
    with pytest.raises(ValidationError):
        validate_cv_mime_type(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    assert validate_cv_extension("cv.xyz") == ".xyz"


@pytest.mark.django_db
def test_cv_validators_respect_platform_setting_allowed_types(platform_setting):
    from apps.core.models import PlatformSetting

    # Bare ["pdf"] in the stored setting rejects docx everywhere.
    platform_setting.allowed_cv_types = ["pdf"]
    platform_setting.save()
    assert PlatformSetting.objects.get(pk=1).allowed_cv_types == ["pdf"]
    assert validate_cv_extension("cv.pdf") == ".pdf"
    with pytest.raises(ValidationError):
        validate_cv_extension("cv.docx")
    assert validate_cv_mime_type("application/pdf") == "application/pdf"
    with pytest.raises(ValidationError):
        validate_cv_mime_type(
            "application/vnd.openxmlformats-officedocument" ".wordprocessingml.document"
        )

    # Dotted/uppercase stored values normalize the same way.
    platform_setting.allowed_cv_types = [".PDF"]
    platform_setting.save()
    assert validate_cv_extension("cv.pdf") == ".pdf"
    with pytest.raises(ValidationError):
        validate_cv_extension("cv.docx")


@pytest.mark.django_db
def test_cv_validators_default_when_platform_setting_row_missing(platform_setting):
    from apps.core.models import PlatformSetting

    # The pk=1 row is deletable inside this test's transaction; the
    # rollback afterwards restores the seeded singleton (no state leak).
    PlatformSetting.objects.filter(pk=1).delete()
    assert not PlatformSetting.objects.filter(pk=1).exists()

    # Hardcoded defaults accept both pdf and docx.
    assert validate_cv_extension("cv.pdf") == ".pdf"
    assert validate_cv_extension("cv.docx") == ".docx"
    assert validate_cv_mime_type("application/pdf") == "application/pdf"
    assert (
        validate_cv_mime_type(
            "application/vnd.openxmlformats-officedocument" ".wordprocessingml.document"
        )
        == "application/vnd.openxmlformats-officedocument"
        ".wordprocessingml.document"
    )
    with pytest.raises(ValidationError):
        validate_cv_extension("cv.exe")


@pytest.mark.django_db
def test_cv_validators_empty_setting_falls_back_to_defaults(platform_setting):
    platform_setting.allowed_cv_types = []
    platform_setting.save()
    assert validate_cv_extension("cv.pdf") == ".pdf"
    assert validate_cv_extension("cv.docx") == ".docx"


@pytest.mark.django_db
def test_category_blank_name_field_message_only():
    # Field validation rejects "" — clean() must not add a duplicate message.
    from apps.catalog.models import Category

    with pytest.raises(ValidationError) as excinfo:
        Category(name="", slug="blank-name").full_clean()
    assert excinfo.value.message_dict["name"] == ["This field cannot be blank."]


@pytest.mark.django_db
def test_category_whitespace_name_rejected_by_clean():
    # Whitespace-only slips past field validation; clean() catches it.
    from apps.catalog.models import Category

    with pytest.raises(ValidationError) as excinfo:
        Category(name="   ", slug="whitespace-name").full_clean()
    assert excinfo.value.message_dict["name"] == ["Name cannot be blank."]


@pytest.mark.django_db
def test_subcategory_without_category_is_valid():
    # Subcategory.category is nullable since the Phase 0 remediation:
    # deleting a Category deactivates (not deletes) referencing
    # Subcategory rows, severing their category FK.
    from apps.catalog.models import Subcategory

    sub = Subcategory(name="Backend", slug="backend-nocat")
    sub.full_clean()
    sub.save()
    sub.refresh_from_db()
    assert sub.category is None


@pytest.mark.django_db
def test_profile_price_zero_and_negative_messages():
    from django.utils import timezone

    from apps.catalog.models import Category
    from apps.pricing.models import ProfilePrice

    category = Category.objects.create(name="Engineering", slug="engineering-price")
    base = {
        "scope_type": "category",
        "category": category,
        "currency": "INR",
        "effective_from": timezone.now(),
    }

    # Zero passes field validation (non-negative) but violates the business rule.
    with pytest.raises(ValidationError) as excinfo:
        ProfilePrice(price_paise=0, **base).full_clean()
    assert excinfo.value.message_dict["price_paise"] == [
        "Price must be a positive integer."
    ]

    # Negative is rejected by the field itself — no duplicate custom message.
    with pytest.raises(ValidationError) as excinfo:
        ProfilePrice(price_paise=-5, **base).full_clean()
    assert (
        "Price must be a positive integer."
        not in excinfo.value.message_dict["price_paise"]
    )

    # Non-INR currency is a business rule fields cannot express.
    with pytest.raises(ValidationError) as excinfo:
        ProfilePrice(price_paise=100, **{**base, "currency": "USD"}).full_clean()
    assert excinfo.value.message_dict["currency"] == ["Only INR is supported."]
