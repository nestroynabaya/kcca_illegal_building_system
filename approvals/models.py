from django.conf import settings
from django.db import models
from complaints.models import Complaint
from accounts.models import HierarchyRecipient


class DirectorGoAheadRequest(models.Model):
    """
    Created when the Supervisor sends a complaint + the Physical Planner's
    recommendation to the Director for a go-ahead. The Director's decision
    here is a real, required gate - the Supervisor cannot approve the
    complaint until this is GO_AHEAD.
    """

    class Decision(models.TextChoices):
        PENDING = "pending", "Pending Director Review"
        GO_AHEAD = "go_ahead", "Go-Ahead Given"
        HOLD = "hold", "On Hold"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="go_ahead_requests")
    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="go_ahead_requests_sent"
    )
    sent_at = models.DateTimeField(auto_now_add=True)
    sent_notes = models.TextField(blank=True)

    # CC-only email contacts, informational, no action required from them.
    cc_recipients = models.ManyToManyField(HierarchyRecipient, blank=True, related_name="go_ahead_requests")

    decision = models.CharField(max_length=20, choices=Decision.choices, default=Decision.PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="go_ahead_requests_decided"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_comments = models.TextField(blank=True)

    class Meta:
        ordering = ["-sent_at"]

    def __str__(self):
        return f"{self.complaint.reference_number}: {self.get_decision_display()}"


class ApprovalAction(models.Model):
    """One row per Supervisor final-approval decision (only reachable after a Director go-ahead)."""

    class Decision(models.TextChoices):
        APPROVED = "approved", "Approved"
        RETURNED = "returned", "Returned to Physical Planner for Further Action"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="approval_actions")
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="approval_actions")
    decision = models.CharField(max_length=20, choices=Decision.choices)
    comments = models.TextField(blank=True)
    citizen_message = models.TextField(
        blank=True,
        help_text="Optional - shown to the citizen when tracking their complaint, describing how it was resolved."
    )
    decided_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["decided_at"]

    def __str__(self):
        return f"{self.complaint.reference_number}: {self.decision}"
