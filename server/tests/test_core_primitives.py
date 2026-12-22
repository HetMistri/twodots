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
    assert excinfo.value.message_dict["price_paise"] == ["Price must be a positive integer."]

    # Negative is rejected by the field itself — no duplicate custom message.
    with pytest.raises(ValidationError) as excinfo:
        ProfilePrice(price_paise=-5, **base).full_clean()
    assert "Price must be a positive integer." not in excinfo.value.message_dict["price_paise"]

    # Non-INR currency is a business rule fields cannot express.
    with pytest.raises(ValidationError) as excinfo:
        ProfilePrice(price_paise=100, **{**base, "currency": "USD"}).full_clean()
    assert excinfo.value.message_dict["currency"] == ["Only INR is supported."]
