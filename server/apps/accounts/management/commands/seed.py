from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import SubadminProfile
from apps.catalog.models import Category, Skill, Subcategory
from apps.core.money import rupees_to_paise
from apps.employees.models import Education, EmployeeProfile, EmployeeSkill, Experience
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
                "Aarav Sharma",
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
            category, created = Category.objects.get_or_create(
                slug=slug, defaults={"name": name}
            )
            categories[slug] = category
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created category {slug}"))
            self._ensure_price(
                scope="category", ref=category, price_paise=rupees_to_paise(price)
            )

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
            self._ensure_price(
                scope="subcategory", ref=sub, price_paise=rupees_to_paise(price)
            )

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
            skill, created = Skill.objects.get_or_create(
                slug=slug, defaults={"name": name}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created skill {slug}"))

        # Discoverable demo profiles. These are deliberately namespaced to
        # demo.* accounts so running seed never changes a genuine employee.
        demo_profiles = [
            {
                "email": "demo.employee@twodots.local",
                "name": "Aarav Sharma",
                "headline": "Frontend Engineer",
                "summary": "Frontend engineer building accessible React products and design systems.",
                "city": "Bengaluru",
                "experience_months": 54,
                "salary": "1800000.00",
                "category": "engineering",
                "subcategory": "frontend",
                "skills": ["react", "figma", "sql"],
                "experience": (
                    "Senior Frontend Engineer",
                    "Northstar Labs",
                    "2022-04-01",
                ),
                "education": (
                    "B.Tech",
                    "Computer Science",
                    "National Institute of Technology",
                ),
            },
            {
                "email": "demo.employee.design@twodots.local",
                "name": "Meera Iyer",
                "headline": "Product Designer",
                "summary": "Product designer focused on clear workflows, research, and scalable UI systems.",
                "city": "Pune",
                "experience_months": 42,
                "salary": "1500000.00",
                "category": "design",
                "subcategory": "ui-ux",
                "skills": ["figma", "react"],
                "experience": ("Product Designer", "Orbit Studio", "2021-08-01"),
                "education": (
                    "B.Des",
                    "Communication Design",
                    "Srishti Institute of Art",
                ),
            },
            {
                "email": "demo.employee.data@twodots.local",
                "name": "Rohan Kapoor",
                "headline": "Machine Learning Engineer",
                "summary": "ML engineer working across Python, data products, and reliable model delivery.",
                "city": "Hyderabad",
                "experience_months": 66,
                "salary": "2200000.00",
                "category": "data-science",
                "subcategory": "ml",
                "skills": ["python", "machine-learning", "sql"],
                "experience": ("Machine Learning Engineer", "DataSpring", "2020-01-15"),
                "education": ("M.Tech", "Data Science", "IIT Hyderabad"),
            },
            {
                "email": "demo.employee.backend@twodots.local",
                "name": "Nisha Patel",
                "headline": "Backend Engineer",
                "summary": "Backend engineer building maintainable Django APIs and secure business workflows.",
                "city": "Ahmedabad",
                "experience_months": 48,
                "salary": "1700000.00",
                "category": "engineering",
                "subcategory": "backend",
                "skills": ["python", "django", "sql"],
                "experience": ("Backend Engineer", "CivicStack", "2022-01-10"),
                "education": (
                    "B.E.",
                    "Information Technology",
                    "Gujarat Technological University",
                ),
            },
        ]
        for spec in demo_profiles:
            user, created = User.objects.get_or_create(
                email=spec["email"],
                defaults={"full_name": spec["name"], "role": User.Role.EMPLOYEE},
            )
            if created:
                user.set_password("DevPass123!")
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Created user {spec['email']}"))
            elif user.full_name != spec["name"]:
                user.full_name = spec["name"]
                user.save(update_fields=["full_name", "updated_at"])
            category = categories[spec["category"]]
            subcategory = Subcategory.objects.get(slug=spec["subcategory"])
            profile, profile_created = EmployeeProfile.objects.get_or_create(
                user=user,
                defaults={
                    "headline": spec["headline"],
                    "summary": spec["summary"],
                    "city": spec["city"],
                    "country": "India",
                    "experience_months": spec["experience_months"],
                    "expected_salary_paise": rupees_to_paise(spec["salary"]),
                    "job_status": EmployeeProfile.JobStatus.LOOKING,
                    "category": category,
                    "subcategory": subcategory,
                    "category_source": EmployeeProfile.CategorySource.EMPLOYEE_OVERRIDE,
                    "category_confidence": 1.0,
                    "category_assigned_at": timezone.now(),
                    "visibility": EmployeeProfile.Visibility.PUBLIC,
                    "completion_percent": 100,
                    "confirmed_at": timezone.now(),
                    "confirmed_by": user,
                },
            )
            if not profile_created:
                profile.visibility = EmployeeProfile.Visibility.PUBLIC
                profile.confirmed_at = profile.confirmed_at or timezone.now()
                profile.completion_percent = max(profile.completion_percent, 100)
                profile.save(
                    update_fields=[
                        "visibility",
                        "confirmed_at",
                        "completion_percent",
                        "updated_at",
                    ]
                )
            for skill_slug in spec["skills"]:
                EmployeeSkill.objects.get_or_create(
                    employee=profile,
                    skill=Skill.objects.get(slug=skill_slug),
                    defaults={"source": EmployeeSkill.Source.MANUAL, "confirmed": True},
                )
            title, company, start_date = spec["experience"]
            Experience.objects.get_or_create(
                employee=profile,
                title=title,
                company=company,
                defaults={"start_date": start_date, "is_current": True},
            )
            degree, field, institution = spec["education"]
            Education.objects.get_or_create(
                employee=profile,
                degree=degree,
                institution=institution,
                defaults={"field_of_study": field},
            )
            self.stdout.write(f"Ready demo profile {spec['email']}")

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
