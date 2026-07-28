from django.contrib.auth.models import AbstractUser
from django.db import models


class Division(models.Model):
    """One of Kampala's 5 divisions. Used to auto-route complaints to the right Physical Planner."""
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class HierarchyRecipient(models.Model):
    """
    Email-only CC contacts (e.g. Manager, Deputy Director) added and
    maintained by the System Administrator. They receive an FYI email
    whenever a complaint goes to the Director for a go-ahead, but they are
    NOT system users and take no action in the system themselves.
    """
    name = models.CharField(max_length=150)
    title = models.CharField(max_length=150, help_text="e.g. Manager, Building Control")
    email = models.EmailField()
    order = models.PositiveSmallIntegerField(default=0, help_text="Controls display order only.")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return f"{self.name} ({self.title}) <{self.email}>"


class User(AbstractUser):
    """
    Custom user for all STAFF accounts. Citizens never get an account - they
    interact with the system anonymously.
    """

    class Role(models.TextChoices):
        PHYSICAL_PLANNER = "physical_planner", "Physical Planner"
        SUPERVISOR = "supervisor", "Supervisor, Building Control"
        DIRECTOR = "director", "Director, Physical Planning"
        SYSTEM_ADMIN = "system_admin", "System Administrator"

    role = models.CharField(max_length=30, choices=Role.choices)
    division = models.ForeignKey(
        Division, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="staff",
        help_text="Required for Physical Planners - determines which complaints are auto-assigned to them. "
                   "Optional for Supervisors/Directors (none set means they cover all divisions)."
    )
    phone_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
