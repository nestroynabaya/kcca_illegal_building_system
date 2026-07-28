import datetime
from django.db import models
from django.conf import settings
from accounts.models import Division


class ComplaintCategory(models.Model):
    """e.g. Unauthorized Construction, Illegal Outdoor Advertising, Unauthorized Land Subdivision, etc."""
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Complaint categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Complaint(models.Model):

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        ASSIGNED = "assigned", "Assigned to Physical Planner"
        UNDER_REVIEW = "under_review", "Under Review by Physical Planner"
        RECOMMENDATION_SUBMITTED = "recommendation_submitted", "Recommendation Submitted to Supervisor"
        AWAITING_DIRECTOR_GO_AHEAD = "awaiting_go_ahead", "Awaiting Director's Go-Ahead"
        ON_HOLD = "on_hold", "On Hold by Director"
        GO_AHEAD_GIVEN = "go_ahead_given", "Go-Ahead Given \u2013 Awaiting Supervisor Approval"
        APPROVED = "approved", "Approved by Supervisor"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    reference_number = models.CharField(max_length=20, unique=True, blank=True, editable=False)

    category = models.ForeignKey(ComplaintCategory, on_delete=models.PROTECT, related_name="complaints")
    division = models.ForeignKey(Division, on_delete=models.PROTECT, related_name="complaints")

    location_description = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    description = models.TextField()

    # Citizen details - required (no login, but contact info is now mandatory)
    citizen_name = models.CharField(max_length=150)
    citizen_phone = models.CharField(max_length=20)
    citizen_email = models.EmailField()

    status = models.CharField(max_length=30, choices=Status.choices, default=Status.SUBMITTED)

    assigned_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="assigned_complaints",
        help_text="The Physical Planner responsible for this complaint's division. Set automatically on submission."
    )

    satisfaction_rating = models.PositiveSmallIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.reference_number or f"Complaint #{self.pk}"

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = self._generate_reference_number()
        super().save(*args, **kwargs)

    def _generate_reference_number(self):
        year = datetime.date.today().year
        prefix = f"PP-{year}-"
        last = (
            Complaint.objects
            .filter(reference_number__startswith=prefix)
            .order_by("-reference_number")
            .first()
        )
        next_seq = 1
        if last:
            next_seq = int(last.reference_number.replace(prefix, "")) + 1
        return f"{prefix}{next_seq:05d}"


class Attachment(models.Model):

    class AttachmentType(models.TextChoices):
        FORMAL_LETTER = "formal_letter", "Formal Letter Reporting the Issue"
        CITIZEN_EVIDENCE = "citizen_evidence", "Citizen-submitted evidence"
        INSPECTION_EVIDENCE = "inspection_evidence", "Inspection evidence"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="attachments/%Y/%m/")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        help_text="Null means the citizen uploaded this at submission time."
    )
    attachment_type = models.CharField(max_length=30, choices=AttachmentType.choices)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_attachment_type_display()} for {self.complaint.reference_number}"


class ComplaintStatusHistory(models.Model):
    """The audit trail that closes the accountability/deniability gap from the AS-IS manual process."""
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="status_history")
    old_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        help_text="Null means the change was made automatically by the system."
    )
    changed_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["changed_at"]
        verbose_name_plural = "Complaint status histories"

    def __str__(self):
        return f"{self.complaint.reference_number}: {self.old_status} -> {self.new_status}"
