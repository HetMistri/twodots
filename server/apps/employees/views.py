"""Employee profile API views."""

import hashlib
import json
import logging
import time
import uuid

import razorpay
from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.utils import OperationalError
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from apps.catalog.models import Skill, Subcategory
from apps.core.audit import record_audit
from apps.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from apps.core.models import PlatformSetting
from apps.core.permissions import IsEmployee, IsEmployer
from apps.core.storage import (
    generate_presigned_download_url,
    generate_presigned_upload_url,
)
from apps.core.views import TwodotsAPIView
from apps.discovery.models import Cart
from apps.discovery.services import (
    authorize_download,
    get_cart,
    has_entitlement,
    resolve_cart_price_snapshot,
)
from apps.employees.models import (
    Education,
    EmployeeCV,
    EmployeeProfile,
    EmployeeSkill,
    Experience,
)
from apps.employees.serializers import (
    CartConfirmationSerializer,
    CVExtractionSerializer,
    CVUploadIntentSerializer,
    EducationSerializer,
    EmployeeCVSerializer,
    EmployeeDashboardSerializer,
    EmployeeProfileSerializer,
    ExperienceSerializer,
    OrderCheckoutSerializer,
    ProfileConfirmSerializer,
    VisibilitySerializer,
)
from apps.employees.services import (
    CONFIRMATION_TTL_SECONDS,
    clear_profile_picture,
    confirm_price_change,
    create_price_confirmation,
    invalidate_price_confirmation,
    recompute_completion,
    request_profile_cv_regeneration,
    store_profile_picture,
    validate_uploaded_object,
)
from apps.employers.models import EmployerProfile
from apps.payments.models import Order
from apps.payments.serializers import OrderDetailSerializer
from apps.payments.services import create_order_items
from apps.pricing.services import PriceUnavailable

logger = logging.getLogger("twodots.employees.views")

INTENT_TTL = 3600


def _create_razorpay_order(amount_paise, idempotency_key):
    """Create a Razorpay order server-side (amount in integer paise, INR).

    Kept as a separate function so tests can monkeypatch
    ``apps.employees.views._create_razorpay_order`` instead of calling the
    real Razorpay API.
    """
    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )
    return client.order.create(
        {
            "amount": int(amount_paise),
            "currency": "INR",
            "receipt": idempotency_key,
            "notes": {
                "idempotency_key": idempotency_key,
                "source": "twodots_checkout",
            },
        }
    )


def _perform_checkout(*, employer, idempotency_key):
    """One checkout attempt inside a transaction.

    Returns a DRF Response (HTTP 200 on idempotent replay, HTTP 201 on
    creation). Conflict/not-found errors are raised so the caller can convert
    them to HTTP responses. ``OperationalError`` is allowed to propagate so a
    concurrent caller can retry: SQLite serializes writers at the database
    level and ``select_for_update()`` is a no-op there, so concurrent attempts
    for the same idempotency key can surface "database table is locked".

    The idempotency check at the top of the transaction returns the concurrent
    winner's existing order (HTTP 200), and the unique constraint on
    (employer, idempotency_key) backstops any race that reaches the create, so
    exactly one Order row is persisted.
    """
    with transaction.atomic():
        # Serialize concurrent checkout attempts for the same employer so the
        # check-then-create cannot interleave (PostgreSQL). The unique
        # (employer, idempotency_key) constraint backstops any remaining race
        # (SQLite, where select_for_update() is a no-op).
        employer_profile = (
            EmployerProfile.objects.select_for_update().filter(user=employer).first()
        )
        if employer_profile is None:
            raise NotFoundError("Employer profile not found.")

        existing = Order.objects.filter(
            idempotency_key=idempotency_key, employer=employer
        ).first()
        if existing is not None:
            # Idempotent replay: return the existing order (200) without
            # re-validating prices -- the stored order is authoritative and
            # must not regress on a later price change.
            return Response(
                OrderDetailSerializer(existing).data,
                status=status.HTTP_200_OK,
            )

        # Read the cart and revalidate every price inside the transaction,
        # after the employer row lock and before any order write. Raising
        # here rolls the whole transaction back, so a price change detected
        # now leaves no Order/order-item behind (BR-CAT-008).
        cart = get_cart(employer=employer)
        if cart is None:
            raise ConflictError("cart_empty", code="cart_empty")
        cart_items = list(cart.items.all())
        if not cart_items:
            raise ConflictError("cart_empty", code="cart_empty")

        # BR-CAT-008: If confirmation is required but the employer has not
        # yet confirmed, return 409 with the existing confirmation token.
        if cart.price_confirmation_required:
            return Response(
                {
                    "code": "price_changed",
                    "message": "Price changed. Confirm the revised price to proceed.",
                    "fields": {"confirmation_token": cart.confirmation_token},
                },
                status=status.HTTP_409_CONFLICT,
            )

        # BR-CAT-008: If a valid confirmation exists, proceed at the
        # confirmed price without re-validating individual item prices.
        use_confirmed_price = False
        if cart.price_confirmed_at and cart.confirmation_token:
            elapsed = (timezone.now() - cart.price_confirmed_at).total_seconds()
            if elapsed <= CONFIRMATION_TTL_SECONDS:
                use_confirmed_price = True
            else:
                # Expired confirmation: invalidate and fall through to normal
                # validation (which will detect the mismatch and offer a new
                # confirmation).
                invalidate_price_confirmation(cart=cart, employer=employer)

        resolved_items = []
        total_paise = 0
        for cart_item in cart_items:
            try:
                current_price = resolve_cart_price_snapshot(cart_item=cart_item)
            except PriceUnavailable:
                raise ConflictError("price_unavailable", code="price_unavailable")

            if not use_confirmed_price:
                if current_price.price_paise != cart_item.unit_price_paise:
                    # Price changed: bind a confirmation to the cart and
                    # return 409 with the confirmation token (BR-CAT-008).
                    new_total = 0
                    for ci in cart_items:
                        try:
                            cp = resolve_cart_price_snapshot(cart_item=ci)
                            new_total += cp.price_paise
                        except PriceUnavailable:
                            new_total += ci.unit_price_paise
                    token = create_price_confirmation(
                        cart=cart,
                        employer=employer,
                        confirmed_price_paise=new_total,
                    )
                    # Return normally so the outer transaction commits and
                    # persists the cart confirmation fields.
                    return Response(
                        {
                            "code": "price_changed",
                            "message": "Price changed. Confirm the revised price to proceed.",
                            "fields": {"confirmation_token": token},
                        },
                        status=status.HTTP_409_CONFLICT,
                    )
                total_paise += cart_item.unit_price_paise
            # When use_confirmed_price is True, total_paise is overridden
            # below with cart.confirmed_price_paise.

            # Snapshot the resolved ProfilePrice version on the cart item at
            # checkout time (BR-CAT-008 / TOCTOU closure). Saved atomically
            # with the order creation below; if any later check raises, the
            # whole transaction rolls back including these price_version
            # updates.
            cart_item.price_version = current_price.version
            cart_item.save(update_fields=["price_version"])
            resolved_items.append(
                {
                    "employee_id": cart_item.employee_id,
                    "unit_price_paise": cart_item.unit_price_paise,
                    "currency": cart_item.currency,
                }
            )

            if has_entitlement(employer=employer, employee=cart_item.employee):
                raise ConflictError("already_purchased", code="already_purchased")

        if use_confirmed_price:
            total_paise = cart.confirmed_price_paise

        cart_contents_hash = hashlib.sha256(
            json.dumps(resolved_items, sort_keys=True).encode()
        ).hexdigest()

        # Create the Razorpay order server-side (amount in integer paise).
        razorpay_order = _create_razorpay_order(total_paise, idempotency_key)

        try:
            # Nested savepoint: an IntegrityError here (a concurrent
            # request won the idempotency key) must not poison the outer
            # transaction, otherwise the re-fetch below would fail.
            with transaction.atomic():
                order = Order.objects.create(
                    employer=employer,
                    idempotency_key=idempotency_key,
                    cart_contents_hash=cart_contents_hash,
                    total_paise=total_paise,
                    currency="INR",
                    status=Order.Status.PENDING_PAYMENT,
                    razorpay_order_id=razorpay_order["id"],
                )
                create_order_items(order=order, cart_items=cart_items)
        except IntegrityError:
            # Duplicate idempotency key created by a concurrent request.
            # The savepoint was rolled back; re-fetch and return the
            # winner's order instead of creating a duplicate.
            existing = Order.objects.filter(
                idempotency_key=idempotency_key, employer=employer
            ).first()
            if existing is not None:
                return Response(
                    OrderDetailSerializer(existing).data,
                    status=status.HTTP_200_OK,
                )
            raise

        # BR-CAT-008: Consume the confirmation (single-use) after a
        # successful order creation at the confirmed price.
        if use_confirmed_price:
            invalidate_price_confirmation(cart=cart, employer=employer)

        return Response(
            OrderDetailSerializer(order).data, status=status.HTTP_201_CREATED
        )


_EXTENSION_MIME_TYPES = {
    "pdf": "application/pdf",
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
}

_SCALAR_DRAFT_FIELDS = (
    "headline",
    "summary",
    "city",
    "country",
    "experience_months",
    "expected_salary_paise",
    "job_status",
)


def _profile(request):
    try:
        return request.user.employee_profile
    except EmployeeProfile.DoesNotExist as exc:
        # RelatedObjectDoesNotExist (a subclass) raised when the reverse
        # OneToOne row is missing.
        raise NotFoundError("Employee profile not found") from exc


def _sanitize_filename(raw_filename):
    """Return the sanitized basename for an uploaded CV, or raise 400."""
    basename = (raw_filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not basename:
        raise ValidationError(
            "Filename is required.", fields={"filename": "Filename is required."}
        )
    if (
        "/" in basename
        or "\\" in basename
        or '"' in basename
        or ";" in basename
        or any(ord(char) < 32 or ord(char) == 127 for char in basename)
    ):
        raise ValidationError(
            "Filename is invalid.", fields={"filename": "Filename is invalid."}
        )
    if len(basename) > 255:
        raise ValidationError(
            "Filename is too long.", fields={"filename": "Filename is too long."}
        )
    return basename


def _normalized_allowed_extensions(allowed_cv_types):
    normalized = set()
    for item in allowed_cv_types or []:
        if not isinstance(item, str):
            continue
        value = item.strip().lower().lstrip(".")
        if value:
            normalized.add(value)
    return normalized


def _serializer_error_fields(errors):
    fields = {}
    for field, messages in errors.items():
        if isinstance(messages, (list, tuple)):
            fields[field] = [str(message) for message in messages]
        else:
            fields[field] = str(messages)
    return fields


def _trigger_profile_cv_regeneration(profile_id, reason):
    try:
        return request_profile_cv_regeneration(profile_id, reason=reason)
    except Exception:
        logger.warning(
            "profile CV regeneration trigger failed for profile %s reason %s",
            profile_id,
            reason,
        )
        return None


def _extracted_skills_review(extracted_fields):
    """Map draft skills against active catalog skills without creating rows."""
    if not isinstance(extracted_fields, dict):
        return []
    raw_skills = extracted_fields.get("skills")
    if not isinstance(raw_skills, list):
        return []
    active_skills = list(Skill.objects.filter(is_active=True).order_by("pk"))
    by_name = {}
    by_pk = {}
    for skill in active_skills:
        by_pk[skill.pk] = skill
        key = (skill.name or "").strip().lower()
        if key and key not in by_name:
            by_name[key] = skill
    results = []
    seen = set()
    for entry in raw_skills:
        if isinstance(entry, bool):
            continue
        skill = None
        if isinstance(entry, str):
            name = entry.strip()
            if not name:
                continue
            skill = by_name.get(name.lower())
            resolved_name = skill.name if skill is not None else name
        elif isinstance(entry, int):
            skill = by_pk.get(entry)
            resolved_name = skill.name if skill is not None else str(entry)
        else:
            continue
        dedupe_key = resolved_name.strip().lower()
        if not dedupe_key or dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        results.append(
            {
                "name": resolved_name,
                "skill_id": skill.pk if skill is not None else None,
                "in_catalog": skill is not None,
            }
        )
    return results


def _extraction_payload(cv):
    subcategory = cv.suggested_category
    if subcategory is not None:
        parent_category = subcategory.category
        primary_category = (
            parent_category.pk
            if parent_category is not None
            else subcategory.category_id
        )
        primary_category_name = (
            parent_category.name if parent_category is not None else None
        )
        sub_category_name = subcategory.name
    else:
        primary_category = None
        primary_category_name = None
        sub_category_name = None
    return {
        "extracted_fields": cv.extracted_fields,
        "suggested_category": cv.suggested_category_id,
        "confidence": cv.confidence,
        "ml_model_version": cv.ml_model_version,
        "primary_category": primary_category,
        "primary_category_name": primary_category_name,
        "sub_category_name": sub_category_name,
        "skills": _extracted_skills_review(cv.extracted_fields),
    }


class EmployeeProfileView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        profile = _profile(request)
        return Response(EmployeeProfileSerializer(profile).data)

    def patch(self, request):
        profile = _profile(request)
        ser = EmployeeProfileSerializer(profile, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        skills = data.pop("skills", None)
        # Only recompute completion when the PATCH actually supplies writable
        # profile data. A readonly-only patch (e.g. attempting to set
        # completion_percent/confirmed_at/category_source) must not reset the
        # stored completion_percent, since fields such as job_status carry a
        # server default and are not user-filled.
        dirty = bool(data)
        for field, value in data.items():
            if field not in ("skills",):
                setattr(profile, field, value)
        if skills is not None:
            profile.skills.set(skills)
            dirty = True
        profile.save()
        if dirty:
            recompute_completion(profile.id)
            _trigger_profile_cv_regeneration(profile.id, "profile_updated")
        record_audit(
            actor=request.user,
            action="profile.updated",
            target_type="employee_profile",
            target_id=profile.id,
        )
        return Response(EmployeeProfileSerializer(profile).data)


class ProfilePictureView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def post(self, request):
        profile = _profile(request)
        upload = request.FILES.get("file")
        if upload is None:
            raise ValidationError(
                "file is required.", fields={"file": "This field is required."}
            )
        store_profile_picture(profile, upload)
        _trigger_profile_cv_regeneration(profile.id, "profile_picture_updated")
        record_audit(
            actor=request.user,
            action="profile_picture.updated",
            target_type="employee_profile",
            target_id=profile.id,
        )
        url = generate_presigned_download_url(
            key=profile.profile_picture_key, expires_in=300
        )
        return Response(
            {
                "profile_picture_url": url,
                "profile_picture_updated_at": profile.profile_picture_updated_at,
                "profile_picture_mime_type": profile.profile_picture_mime_type,
                "profile_picture_size_bytes": profile.profile_picture_size_bytes,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request):
        profile = _profile(request)
        cleared = clear_profile_picture(profile)
        if not cleared:
            return Response(status=status.HTTP_204_NO_CONTENT)
        _trigger_profile_cv_regeneration(profile.id, "profile_picture_deleted")
        record_audit(
            actor=request.user,
            action="profile_picture.deleted",
            target_type="employee_profile",
            target_id=profile.id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmployerFullProfileView(TwodotsAPIView):
    """GET /api/v1/employees/<employee_id>/full - full candidate profile.

    Employer-facing counterpart of the privacy-safe preview endpoints. The
    employer must hold an active ``PurchaseEntitlement`` for the target
    employee; ``authorize_download`` enforces that server-side and raises
    404 ``not_found`` otherwise (not 403, so profile/entitlement existence is
    not disclosed). There is no unentitled path
    that serializes profile data, and CV access remains on the separate
    entitlement-checked download endpoint.
    """

    permission_classes = [IsEmployer]

    def get(self, request, employee_id):
        try:
            employee = EmployeeProfile.objects.select_related(
                "user", "category", "subcategory"
            ).get(pk=employee_id, user__is_active=True)
        except EmployeeProfile.DoesNotExist:
            raise NotFoundError("Employee not found.")

        # Raises NotFoundError (404, code=not_found) when
        # the employer has no active entitlement for this employee.
        authorize_download(employer=request.user, employee=employee)

        payload = EmployeeProfileSerializer(employee).data
        payload["experiences"] = ExperienceSerializer(
            employee.experiences.all(), many=True
        ).data
        payload["educations"] = EducationSerializer(
            employee.educations.all(), many=True
        ).data

        record_audit(
            actor=request.user,
            action="profile.viewed_full",
            target_type="employee_profile",
            target_id=employee.id,
        )
        return Response(payload)


class ExperienceListView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        profile = _profile(request)
        qs = profile.experiences.all()
        return Response(ExperienceSerializer(qs, many=True).data)

    def post(self, request):
        profile = _profile(request)
        ser = ExperienceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        exp = Experience.objects.create(employee=profile, **ser.validated_data)
        record_audit(
            actor=request.user,
            action="experience.created",
            target_type="experience",
            target_id=exp.id,
        )
        recompute_completion(profile.id)
        _trigger_profile_cv_regeneration(profile.id, "experience_created")
        return Response(ExperienceSerializer(exp).data, status=status.HTTP_201_CREATED)


class ExperienceDetailView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def _get(self, request, pk):
        profile = _profile(request)
        try:
            return profile.experiences.get(pk=pk)
        except Experience.DoesNotExist:
            raise NotFoundError("Experience not found")

    def get(self, request, pk):
        return Response(ExperienceSerializer(self._get(request, pk)).data)

    def patch(self, request, pk):
        exp = self._get(request, pk)
        ser = ExperienceSerializer(exp, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        for field, value in ser.validated_data.items():
            setattr(exp, field, value)
        exp.save()
        recompute_completion(exp.employee_id)
        _trigger_profile_cv_regeneration(exp.employee_id, "experience_updated")
        record_audit(
            actor=request.user,
            action="experience.updated",
            target_type="experience",
            target_id=exp.id,
        )
        return Response(ExperienceSerializer(exp).data)

    def delete(self, request, pk):
        exp = self._get(request, pk)
        employee_id = exp.employee_id
        exp.delete()
        record_audit(
            actor=request.user,
            action="experience.deleted",
            target_type="experience",
            target_id=pk,
        )
        recompute_completion(employee_id)
        _trigger_profile_cv_regeneration(employee_id, "experience_deleted")
        return Response(status=status.HTTP_204_NO_CONTENT)


class EducationListView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        profile = _profile(request)
        qs = profile.educations.all()
        return Response(EducationSerializer(qs, many=True).data)

    def post(self, request):
        profile = _profile(request)
        ser = EducationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        edu = Education.objects.create(employee=profile, **ser.validated_data)
        record_audit(
            actor=request.user,
            action="education.created",
            target_type="education",
            target_id=edu.id,
        )
        recompute_completion(profile.id)
        _trigger_profile_cv_regeneration(profile.id, "education_created")
        return Response(EducationSerializer(edu).data, status=status.HTTP_201_CREATED)


class EducationDetailView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def _get(self, request, pk):
        profile = _profile(request)
        try:
            return profile.educations.get(pk=pk)
        except Education.DoesNotExist:
            raise NotFoundError("Education not found")

    def get(self, request, pk):
        return Response(EducationSerializer(self._get(request, pk)).data)

    def patch(self, request, pk):
        edu = self._get(request, pk)
        ser = EducationSerializer(edu, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        for field, value in ser.validated_data.items():
            setattr(edu, field, value)
        edu.save()
        recompute_completion(edu.employee_id)
        _trigger_profile_cv_regeneration(edu.employee_id, "education_updated")
        record_audit(
            actor=request.user,
            action="education.updated",
            target_type="education",
            target_id=edu.id,
        )
        return Response(EducationSerializer(edu).data)

    def delete(self, request, pk):
        edu = self._get(request, pk)
        employee_id = edu.employee_id
        edu.delete()
        record_audit(
            actor=request.user,
            action="education.deleted",
            target_type="education",
            target_id=pk,
        )
        recompute_completion(employee_id)
        _trigger_profile_cv_regeneration(employee_id, "education_deleted")
        return Response(status=status.HTTP_204_NO_CONTENT)


class CVUploadIntentView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def post(self, request):
        ser = CVUploadIntentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        filename = _sanitize_filename(data["filename"])
        content_type = (data["content_type"] or "").strip().lower()
        setting = PlatformSetting.objects.filter(pk=1).first()
        if setting is None:
            raise ValidationError("Platform settings not initialized.")
        if data["size_bytes"] > setting.cv_max_size_bytes:
            raise ValidationError(
                "File too large.", fields={"size_bytes": "Exceeds max size."}
            )
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in _normalized_allowed_extensions(setting.allowed_cv_types):
            raise ValidationError(
                "File type not allowed.", fields={"content_type": "Unsupported type."}
            )
        if _EXTENSION_MIME_TYPES.get(ext) != content_type:
            raise ValidationError(
                "Declared content type does not match file extension.",
                fields={
                    "content_type": "Declared content type does not match file extension."
                },
            )
        profile = _profile(request)
        intent_id = str(uuid.uuid4())
        key = f"cv/{profile.id}/{intent_id}/{filename}"
        presigned = generate_presigned_upload_url(
            key=key, content_type=content_type, max_bytes=setting.cv_max_size_bytes
        )
        cache.set(
            f"cv_intent:{intent_id}",
            {
                "employee_id": profile.id,
                "key": key,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": data["size_bytes"],
            },
            timeout=INTENT_TTL,
        )
        return Response(
            {
                "intent_id": intent_id,
                "url": presigned["url"],
                "fields": presigned["fields"],
            },
            status=status.HTTP_201_CREATED,
        )


class CVConfirmUploadView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def post(self, request):
        intent_id = request.data.get("intent_id")
        if not intent_id:
            raise ValidationError("intent_id required.")
        cached = cache.get(f"cv_intent:{intent_id}")
        if not cached:
            raise ValidationError("Invalid or expired intent.")
        profile = _profile(request)
        if cached["employee_id"] != profile.id:
            raise ValidationError("Intent does not belong to you.")
        # Validate the stored object first, outside any DB transaction. On
        # failure no CV row is created and the current CV is untouched.
        validated = validate_uploaded_object(cached, intent_id=intent_id)
        with transaction.atomic():
            locked_profile = EmployeeProfile.objects.select_for_update().get(
                pk=profile.id
            )
            last = locked_profile.cvs.order_by("-version").first()
            next_version = (last.version + 1) if last else 1
            locked_profile.cvs.filter(
                kind=EmployeeCV.Kind.UPLOADED, is_current=True
            ).update(is_current=False)
            cv = EmployeeCV.objects.create(
                employee=locked_profile,
                version=next_version,
                s3_key=cached["key"],
                original_filename=cached["filename"],
                mime_type=validated["mime_type"],
                size_bytes=validated["size_bytes"],
                sha256=validated["sha256"],
                is_current=True,
                validated_at=timezone.now(),
                extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
                kind=EmployeeCV.Kind.UPLOADED,
            )

            def _post_commit(cv_id=cv.id, post_intent_id=intent_id):
                cache.delete(f"cv_intent:{post_intent_id}")
                from apps.employees.tasks import extract_cv

                extract_cv.delay(cv_id)

            transaction.on_commit(_post_commit)
        record_audit(
            actor=request.user,
            action="cv.uploaded",
            target_type="employee_cv",
            target_id=cv.id,
        )
        return Response(EmployeeCVSerializer(cv).data, status=status.HTTP_201_CREATED)


class CVListView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        profile = _profile(request)
        qs = profile.cvs.order_by("-version")
        return Response(EmployeeCVSerializer(qs, many=True).data)


class CVExtractionView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        profile = _profile(request)
        cv = (
            profile.cvs.filter(kind=EmployeeCV.Kind.UPLOADED)
            .order_by("-version")
            .first()
        )
        if not cv:
            raise NotFoundError("No current CV.")
        return Response(_extraction_payload(cv))

    def patch(self, request):
        profile = _profile(request)
        cv = (
            profile.cvs.filter(kind=EmployeeCV.Kind.UPLOADED)
            .order_by("-version")
            .first()
        )
        if not cv:
            raise NotFoundError("No current CV.")
        ser = CVExtractionSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        if "extracted_fields" in data:
            cv.extracted_fields = data["extracted_fields"]
        if "suggested_category" in data:
            cv.suggested_category = data["suggested_category"]
        cv.save()
        record_audit(
            actor=request.user,
            action="cv.extracted",
            target_type="employee_cv",
            target_id=cv.id,
        )
        return Response(_extraction_payload(cv))


class ProfileConfirmView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def post(self, request):
        profile = _profile(request)
        cv = (
            profile.cvs.filter(kind=EmployeeCV.Kind.UPLOADED)
            .order_by("-version")
            .first()
        )
        if not cv:
            raise ValidationError("No current CV to confirm.")
        if cv.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED:
            raise ValidationError(
                "Profile already confirmed.",
                fields={"extraction_status": "Already confirmed."},
            )
        if cv.extraction_status != EmployeeCV.ExtractionStatus.EXTRACTED:
            raise ValidationError(
                "CV extraction has not completed.",
                fields={
                    "extraction_status": "Extraction must complete before confirmation."
                },
            )
        ser = ProfileConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        # Distinguish absent (fall back to working suggestion) from
        # present-null (explicit clear to UNCLASSIFIED, no fallback).
        category_present = "category_id" in ser.validated_data
        explicit_subcategory = ser.validated_data.get("category_id")
        with transaction.atomic():
            locked_profile = EmployeeProfile.objects.select_for_update().get(
                pk=profile.id
            )
            locked_cv = EmployeeCV.objects.select_for_update().get(pk=cv.id)
            if locked_cv.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED:
                raise ValidationError(
                    "Profile already confirmed.",
                    fields={"extraction_status": "Already confirmed."},
                )
            if locked_cv.extraction_status != EmployeeCV.ExtractionStatus.EXTRACTED:
                raise ValidationError(
                    "CV extraction has not completed.",
                    fields={
                        "extraction_status": "Extraction must complete before confirmation."
                    },
                )

            # Category resolution: an explicit active subcategory wins;
            # present-null is an explicit clear (UNCLASSIFIED, never falls
            # back to the working suggestion); absent key falls back to the
            # working suggested subcategory, only if still active.
            if category_present:
                if explicit_subcategory is None:
                    final_subcategory = None
                else:
                    # Recheck active under the lock: the instance validated
                    # outside the transaction may have been deactivated.
                    final_subcategory = Subcategory.objects.filter(
                        pk=explicit_subcategory.pk, is_active=True
                    ).first()
                    if final_subcategory is None:
                        raise ValidationError(
                            "Selected category is no longer active.",
                            fields={
                                "category_id": "Selected category is no longer active."
                            },
                        )
            elif locked_cv.suggested_category_id:
                final_subcategory = Subcategory.objects.filter(
                    pk=locked_cv.suggested_category_id, is_active=True
                ).first()
            else:
                final_subcategory = None

            # Provenance is judged against the immutable ML snapshot, not
            # the employee-editable suggested_category.
            snapshot_id = locked_cv.ml_suggested_category_id
            if final_subcategory is None:
                source = EmployeeProfile.CategorySource.UNCLASSIFIED
            elif snapshot_id is not None and final_subcategory.pk == snapshot_id:
                source = EmployeeProfile.CategorySource.ML_SUGGESTED
            else:
                source = EmployeeProfile.CategorySource.EMPLOYEE_OVERRIDE

            fields = locked_cv.extracted_fields or {}
            if not isinstance(fields, dict):
                raise ValidationError(
                    "Extracted fields are invalid.",
                    fields={"extracted_fields": "Extracted fields must be an object."},
                )
            candidates = {
                key: fields[key]
                for key in _SCALAR_DRAFT_FIELDS
                if key in fields and fields[key] is not None and fields[key] != ""
            }
            draft_ser = EmployeeProfileSerializer(
                locked_profile, data=candidates, partial=True
            )
            if not draft_ser.is_valid():
                raise ValidationError(
                    "Extracted profile fields are invalid.",
                    fields=_serializer_error_fields(draft_ser.errors),
                )

            for key, value in draft_ser.validated_data.items():
                setattr(locked_profile, key, value)

            if final_subcategory is None:
                locked_profile.subcategory = None
                locked_profile.category = None
            else:
                locked_profile.subcategory = final_subcategory
                locked_profile.category = final_subcategory.category
            locked_profile.category_source = source
            locked_profile.category_confidence = (
                locked_cv.confidence
                if source == EmployeeProfile.CategorySource.ML_SUGGESTED
                else None
            )
            locked_profile.ml_model_version = (
                locked_cv.ml_model_version
                if source == EmployeeProfile.CategorySource.ML_SUGGESTED
                else None
            )
            locked_profile.category_assigned_at = (
                timezone.now() if final_subcategory is not None else None
            )
            locked_profile.confirmed_at = timezone.now()
            locked_profile.confirmed_by = request.user
            locked_profile.save()

            # Draft skills: match active catalog skills only; never create
            # catalog Skill rows, and silently skip unknown entries.
            raw_skills = fields.get("skills")
            if isinstance(raw_skills, list):
                for entry in raw_skills:
                    if isinstance(entry, bool):
                        continue
                    if isinstance(entry, str):
                        if not entry.strip():
                            continue
                        skill = (
                            Skill.objects.filter(is_active=True, name__iexact=entry)
                            .order_by("pk")
                            .first()
                        )
                    elif isinstance(entry, int):
                        skill = Skill.objects.filter(is_active=True, pk=entry).first()
                    else:
                        continue
                    if skill is None:
                        continue
                    employee_skill, created = EmployeeSkill.objects.get_or_create(
                        employee=locked_profile,
                        skill=skill,
                        defaults={
                            "source": EmployeeSkill.Source.ML,
                            "confirmed": True,
                        },
                    )
                    if not created and not employee_skill.confirmed:
                        employee_skill.confirmed = True
                        employee_skill.save(update_fields=["confirmed", "updated_at"])

            # Draft experience/education rows: each entry must validate,
            # otherwise the whole confirmation rolls back.
            for section, serializer_class, model in (
                ("experience", ExperienceSerializer, Experience),
                ("education", EducationSerializer, Education),
            ):
                raw_entries = fields.get(section)
                if raw_entries is None:
                    continue
                if not isinstance(raw_entries, list):
                    raise ValidationError(
                        "Extracted profile fields are invalid.",
                        fields={section: "Must be a list."},
                    )
                for entry in raw_entries:
                    if not isinstance(entry, dict):
                        raise ValidationError(
                            "Extracted profile fields are invalid.",
                            fields={section: "Each entry must be an object."},
                        )
                    entry_data = {k: v for k, v in entry.items() if k != "id"}
                    entry_ser = serializer_class(data=entry_data)
                    if not entry_ser.is_valid():
                        raise ValidationError(
                            "Extracted profile fields are invalid.",
                            fields=_serializer_error_fields(entry_ser.errors),
                        )
                    model.objects.create(
                        employee=locked_profile, **entry_ser.validated_data
                    )

            locked_cv.extraction_status = EmployeeCV.ExtractionStatus.CONFIRMED
            locked_cv.save(update_fields=["extraction_status"])
            profile = locked_profile
        # Post-commit only: the confirm is already committed, so a failure
        # here must not 500 the response. Log IDs only and still return the
        # confirmed profile.
        try:
            recompute_completion(profile.id)
        except Exception:
            logger.warning(
                "ProfileConfirmView: recompute_completion failed for profile %s",
                profile.id,
            )
        try:
            _trigger_profile_cv_regeneration(profile.id, "profile_confirmed")
        except Exception:
            logger.warning(
                "ProfileConfirmView: CV regeneration trigger failed for profile %s",
                profile.id,
            )
        try:
            profile.refresh_from_db()
        except Exception:
            logger.warning(
                "ProfileConfirmView: refresh failed for profile %s", profile.id
            )
        try:
            record_audit(
                actor=request.user,
                action="profile.confirmed",
                target_type="employee_profile",
                target_id=profile.id,
            )
        except Exception:
            logger.warning(
                "ProfileConfirmView: audit failed for profile %s", profile.id
            )
        return Response(EmployeeProfileSerializer(profile).data)


class EmployeeDashboardView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        profile = _profile(request)
        uploaded_cv = (
            profile.cvs.filter(kind=EmployeeCV.Kind.UPLOADED)
            .order_by("-version")
            .first()
        )
        current_ready_generated = profile.cvs.filter(
            kind=EmployeeCV.Kind.GENERATED,
            is_current=True,
            generation_status=EmployeeCV.GenerationStatus.READY,
        ).first()

        if profile.confirmed_at:
            profile_status = "confirmed"
            if (
                current_ready_generated is not None
                and current_ready_generated.profile_version == profile.profile_version
            ):
                next_step = "complete"
            else:
                ready_for_current = profile.cvs.filter(
                    kind=EmployeeCV.Kind.GENERATED,
                    profile_version=profile.profile_version,
                    generation_status=EmployeeCV.GenerationStatus.READY,
                ).exists()
                latest_for_current = (
                    profile.cvs.filter(
                        kind=EmployeeCV.Kind.GENERATED,
                        profile_version=profile.profile_version,
                    )
                    .order_by("-version")
                    .first()
                )
                if (
                    not ready_for_current
                    and latest_for_current is not None
                    and latest_for_current.generation_status
                    == EmployeeCV.GenerationStatus.FAILED
                ):
                    next_step = "cv_failed"
                else:
                    next_step = "cv_generating"
        else:
            profile_status = "draft"
            next_step = "confirm_profile"

        if not uploaded_cv:
            cv_status = "none"
        elif uploaded_cv.extraction_status == EmployeeCV.ExtractionStatus.FAILED:
            cv_status = "failed"
        else:
            cv_status = uploaded_cv.extraction_status

        if current_ready_generated is not None:
            generated_cv_status = EmployeeCV.GenerationStatus.READY
        else:
            latest_generated = (
                profile.cvs.filter(kind=EmployeeCV.Kind.GENERATED)
                .order_by("-version")
                .first()
            )
            generated_cv_status = (
                latest_generated.generation_status
                if latest_generated is not None
                else "none"
            )

        payload = {
            "completion_percent": profile.completion_percent,
            "profile_status": profile_status,
            "next_step": next_step,
            "cv_status": cv_status,
            "cv_version": uploaded_cv.version if uploaded_cv else None,
            "cv_extraction_status": (
                uploaded_cv.extraction_status if uploaded_cv else None
            ),
            "generated_cv_status": generated_cv_status,
            "generated_cv_version": (
                current_ready_generated.version
                if current_ready_generated is not None
                else None
            ),
            "profile_version": profile.profile_version,
        }
        return Response(EmployeeDashboardSerializer(payload).data)


class EmployeeCVDownloadView(TwodotsAPIView):
    permission_classes = [IsEmployee]
    EXPIRES_IN = 3600

    def post(self, request, cv_id):
        profile = _profile(request)
        cv = profile.cvs.filter(
            pk=cv_id,
            kind=EmployeeCV.Kind.GENERATED,
            generation_status=EmployeeCV.GenerationStatus.READY,
        ).first()
        if cv is None:
            raise NotFoundError("CV not found.")
        download_url = generate_presigned_download_url(
            key=cv.s3_key,
            expires_in=self.EXPIRES_IN,
            filename=cv.original_filename,
        )
        record_audit(
            actor=request.user,
            action="cv.downloaded",
            target_type="employee_cv",
            target_id=cv.id,
            metadata={
                "cv_id": cv.id,
                "cv_version": cv.version,
                "source": "employee",
            },
        )
        return Response(
            {
                "download_url": download_url,
                "cv_version": cv.version,
                "expires_in": self.EXPIRES_IN,
            }
        )


class CVGenerateView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def post(self, request):
        profile = _profile(request)
        if profile.confirmed_at is None:
            raise ValidationError(
                "Profile must be confirmed before generating a CV.",
                fields={"profile": "Profile must be confirmed first."},
            )
        version = request_profile_cv_regeneration(profile.id, reason="manual_generate")
        if version is None:
            raise ValidationError(
                "Profile must be confirmed before generating a CV.",
                fields={"profile": "Profile must be confirmed first."},
            )
        return Response(
            {"profile_version": version, "generation_status": "queued"},
            status=status.HTTP_202_ACCEPTED,
        )


class VisibilityView(TwodotsAPIView):
    permission_classes = [IsEmployee]

    def patch(self, request):
        profile = _profile(request)
        ser = VisibilitySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        profile.visibility = ser.validated_data["visibility"]
        profile.save(update_fields=["visibility"])
        record_audit(
            actor=request.user,
            action="profile.updated",
            target_type="employee_profile",
            target_id=profile.id,
            metadata={"visibility": profile.visibility},
        )
        return Response({"visibility": profile.visibility})


class OrderCheckoutView(TwodotsAPIView):
    """Idempotent Razorpay order creation for an employer cart.

    POST /api/v1/employees/me/orders/checkout
    Body: {"idempotency_key": str}

    Items are read from the employer's cart (not the request body). Prices
    are revalidated and already-purchased profiles are rejected with 409.

    Returns the existing order (HTTP 200) when the idempotency key was
    already used -- idempotent replay returns the same result instead of
    creating a duplicate. Otherwise creates exactly one Razorpay order plus
    one Order row (HTTP 201).

    Idempotency is enforced by the unique ``(employer, idempotency_key)``
    constraint on ``Order``, with ``select_for_update`` on the employer profile
    row to serialize concurrent checkout attempts for the same employer. Price
    revalidation and the order/razorpay/order-item writes all happen inside
    a single ``transaction.atomic()`` block after that lock, so a price
    change cannot slip between the revalidation and the order creation
    (BR-CAT-008 TOCTOU): a detected change rolls the transaction back and
    returns 409 with no order persisted. Monetary values are integer paise
    (INR only).
    """

    permission_classes = [IsEmployer]

    def post(self, request):
        ser = OrderCheckoutSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        idempotency_key = data["idempotency_key"]

        if len(idempotency_key) > 40:
            raise ValidationError("idempotency_key must be 40 characters or fewer.")

        employer = request.user

        last_error = None
        for _attempt in range(5):
            try:
                return _perform_checkout(
                    employer=employer, idempotency_key=idempotency_key
                )
            except OperationalError as exc:
                # SQLite serializes writers at the database level and
                # select_for_update() is a no-op there, so concurrent attempts
                # can surface "database table is locked". Yield so the
                # concurrent transaction can release its lock, then retry. The
                # idempotency check at the start of _perform_checkout returns
                # the concurrent winner's existing order (HTTP 200).
                last_error = exc
                time.sleep(0.01)
        if last_error is not None:
            raise last_error


class CartConfirmationView(TwodotsAPIView):
    """POST /api/v1/employees/checkout/confirm/<cart_id>/

    Employer confirms a price change on their cart. Requires authentication
    and cart ownership. Validates the confirmation token, sets
    ``price_confirmed_at`` and ``confirmed_price_paise``, and clears
    ``price_confirmation_required``. The confirmation remains consumable
    (single-use) until checkout consumes it.

    The response contains no PII.
    """

    permission_classes = [IsEmployer]

    def post(self, request, cart_id):
        ser = CartConfirmationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        token = ser.validated_data["token"]

        try:
            cart = Cart.objects.get(pk=cart_id)
        except Cart.DoesNotExist:
            raise NotFoundError("Cart not found.")

        if cart.employer_id != request.user.id:
            raise PermissionDeniedError("cart_owner_only", code="cart_owner_only")

        confirmed_price = confirm_price_change(
            cart=cart, employer=request.user, token=token
        )

        return Response(
            {
                "confirmed": True,
                "message": "Price confirmed.",
                "confirmed_price_paise": confirmed_price,
            },
            status=status.HTTP_200_OK,
        )
