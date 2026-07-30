from django.core.management.base import BaseCommand
from accounts.models import Division, User, HierarchyRecipient
from complaints.models import ComplaintCategory


class Command(BaseCommand):
    help = "Seeds reference data: divisions, categories, demo staff users, and hierarchy contacts."

    def handle(self, *args, **options):
        divisions = ["Central", "Kawempe", "Rubaga", "Makindye", "Nakawa"]
        for name in divisions:
            Division.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS(f"Divisions ready ({len(divisions)})"))

        categories = [
            "Unauthorized/Non-Compliant Construction",
            "Illegal Outdoor Advertising/Hoarding",
            "Unauthorized Land Subdivision",
            "Change of Use Violation",
            "Demolition/Excavation Without Permit",
            "General Building Safety Concern",
        ]
        for name in categories:
            ComplaintCategory.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS(f"Categories ready ({len(categories)})"))

        central = Division.objects.get(name="Central")
        kawempe = Division.objects.get(name="Kawempe")
        rubaga = Division.objects.get(name="Rubaga")
        makindye = Division.objects.get(name="Makindye")
        nakawa = Division.objects.get(name="Nakawa")

        # Rubaga, Makindye, Nakawa intentionally left without a Physical
        # Planner in the demo seed, so you can see the "no planner available"
        # fallback path.
        demo_users = [
            ("planner_central", "Physical Planner (Central)", User.Role.PHYSICAL_PLANNER, central),
            ("planner_kawempe", "Physical Planner (Kawempe)", User.Role.PHYSICAL_PLANNER, kawempe),
            ("planner_rubaga", "Physical Planner (Rubaga)", User.Role.PHYSICAL_PLANNER, rubaga),
            ("planner_makindye", "Physical Planner (Makindye)", User.Role.PHYSICAL_PLANNER, makindye),
            ("planner_nakawa", "Physical Planner (Nakawa)", User.Role.PHYSICAL_PLANNER, nakawa),
            ("supervisor1", "Supervisor, Building Control", User.Role.SUPERVISOR, None),  # covers all divisions
            ("director1", "Director, Physical Planning", User.Role.DIRECTOR, None),  # covers all divisions
        ]
        for username, full_name, role, division in demo_users:
            user, created = User.objects.get_or_create(
                username=username, defaults={"role": role, "division": division, "first_name": full_name}
            )
            if created:
                user.set_password("ksirs-demo-2026")
                user.save()
        self.stdout.write(self.style.SUCCESS(f"Demo staff users ready ({len(demo_users)}) - password: ksirs-demo-2026"))

        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={"role": User.Role.SYSTEM_ADMIN, "is_staff": True, "is_superuser": True},
        )
        if created:
            admin_user.set_password("ksirs-admin-2026")
            admin_user.save()
        self.stdout.write(self.style.SUCCESS(
            "Superuser 'admin' ready - password: ksirs-admin-2026 (change this before any real deployment)"
        ))

        hierarchy_contacts = [
            ("Manager, Building Control", "Manager, Building Control", "manager.buildingcontrol@kcca.go.ug", 1),
            ("Deputy Director, Physical Planning", "Deputy Director, Physical Planning", "deputy.director.pp@kcca.go.ug", 2),
        ]
        for name, title, email, order in hierarchy_contacts:
            HierarchyRecipient.objects.get_or_create(email=email, defaults={"name": name, "title": title, "order": order})
        self.stdout.write(self.style.SUCCESS(
            f"Hierarchy CC contacts ready ({len(hierarchy_contacts)}) - manage these in Django admin as System Admin."
        ))
