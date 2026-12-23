from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import SubadminProfile
from apps.catalog.models import Category, Skill, Subcategory
from apps.core.money import rupees_to_paise
from apps.pricing.models import ProfilePrice


class Command(BaseCommand):
    help = (
        "Seed development data (idempotent): categories, skills, sample "
        "profile prices, admin accounts, demo users. No sample package."
    )

    def handle(self, *args, **options):
        User = get_user_model()

        # Admin accounts (superadmin has Django admin access by role).
        user_specs = [
            (
                "superadmin@twodots.local",
                "Dev Superadmin",
                User.Role.SUPERADMIN,
                "DevPass123!",
                {"is_staff": True, "is_superuser": True},
            ),
            (
                "subadmin@twodots.local",
                "Dev Subadmin",
                User.Role.SUBADMIN,
                "DevPass123!",
                {},
            ),
            (
                "demo.employee@twodots.local",
                "Demo Employee",
                User.Role.EMPLOYEE,
                "DevPass123!",
                {},
            ),
            (
                "demo.employer@twodots.local",
                "Demo Employer",
                User.Role.EMPLOYER,
                "DevPass123!",
                {},
            ),
        ]
        users = {}
        for email, full_name, role, password, extra in user_specs:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"full_name": full_name, "role": role, **extra},
            )
            users[email] = user
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Created user {email} ({role})"))
            else:
                self.stdout.write(f"Exists  {email} ({role})")

        subadmin = users["subadmin@twodots.local"]
        SubadminProfile.objects.get_or_create(
            user=subadmin, defaults={"notes": "Phase 0 demo subadmin"}
        )

        # Categories with sample category-scope prices.
        category_specs = [
            ("engineering", "Engineering", "500.00"),
            ("design", "Design", "2500.00"),
            ("data-science", "Data Science", "10000.00"),
        ]
        categories = {}
        for slug, name, price in category_specs:
            category, created = Category.objects.get_or_create(slug=slug, defaults={"name": name})
            categories[slug] = category
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created category {slug}"))
            self._ensure_price(scope="category", ref=category, price_paise=rupees_to_paise(price))

        # Subcategories and sample subcategory-scope prices.
        subcat_specs = [
            ("backend", "Backend", "engineering", "750.00"),
            ("frontend", "Frontend", "engineering", "750.00"),
            ("ui-ux", "UI/UX", "design", "500.00"),
            ("ml", "ML", "data-science", "9000.00"),
        ]
        for slug, name, category_slug, price in subcat_specs:
            category = categories[category_slug]
            sub, created = Subcategory.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "category": category},
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created subcategory {slug}"))
            self._ensure_price(scope="subcategory", ref=sub, price_paise=rupees_to_paise(price))

        # Skills.
        skill_specs = [
            ("python", "Python"),
            ("django", "Django"),
            ("react", "React"),
            ("figma", "Figma"),
            ("sql", "SQL"),
            ("machine-learning", "Machine Learning"),
        ]
        for slug, name in skill_specs:
            skill, created = Skill.objects.get_or_create(slug=slug, defaults={"name": name})
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created skill {slug}"))

        self.stdout.write(self.style.SUCCESS("Seed complete."))

    def _ensure_price(self, scope, ref, price_paise):
        if scope == "category":
            price, created = ProfilePrice.objects.get_or_create(
                scope_type="category",
                category=ref,
                defaults={
                    "price_paise": price_paise,
                    "currency": "INR",
                    "effective_from": timezone.now(),
                    "is_active": True,
                    "version": 1,
                },
            )
        else:
            price, created = ProfilePrice.objects.get_or_create(
                scope_type="subcategory",
                subcategory=ref,
                defaults={
                    "price_paise": price_paise,
                    "currency": "INR",
                    "effective_from": timezone.now(),
                    "is_active": True,
                    "version": 1,
                },
            )
        if created:
            label = getattr(ref, "slug", None) or str(ref.pk)
            self.stdout.write(self.style.SUCCESS(f"Created sample price for {label}"))
        return price
